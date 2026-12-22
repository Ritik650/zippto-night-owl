"""The only place a KPI is computed. The dashboard, the report, the chat and tests/check.py all import from here."""
import json, duckdb
BANDS = ['Night 00-04', 'Morning 06-12', 'Afternoon 12-18', 'Evening 18-22', 'Late 22-24']
CITIES = ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']
GROUPS = {'All': None, 'Free delivery': 'free_delivery', 'Control': 'control'}
NIGHTS, STORES = 56, 4
STOP = {'Gurugram': 0, 'Hyderabad': 0}
PLANS = {'Today: half the users get free delivery': dict(fee='test'), 'Free delivery for everyone': dict(fee='none'), '₹25 fee for everyone, all 16 stores': dict(fee='all'),
         'Recommended: ₹25 fee, only Bengaluru and Mumbai': dict(fee='all', open_stores=STOP),
         'Pilot: ₹25 fee, Gurugram and Hyderabad on 2 stores each, 85% of orders kept': dict(fee='all', open_stores={'Gurugram': 2, 'Hyderabad': 2}, kept=.85)}
SQL = {'orders': 'count(*)', 'gmv': 'sum(gmv)', 'net_gmv': 'sum(gmv-refund)', 'aov': 'avg(gmv)', 'cm_before_store': 'avg(cm_var)', 'cm': 'avg(cm_var-store_alloc)',
       'on_time': '100*avg((delivered<=promised)::int)', 'refund_rate': '100*sum(refund)/sum(gmv)'}

def connect(folder='data'):
    con = duckdb.connect()
    con.execute(f"create table orders as select * from '{folder}/orders.parquet'; create table store_nights as select * from '{folder}/store_nights.parquet'")
    return con

def where(cities=None, bands=None, weeks=(9, 16), group='All', store=None, night=None):
    w, p = ['wk between ? and ?'], [weeks[0], weeks[1]]
    for col, vals in (('city', cities), ('band', bands)):
        if vals: w.append(f"{col} in ({','.join('?'*len(vals))})"); p += list(vals)
    for col, v in (('grp', GROUPS.get(group)), ('store_id', store), ('dt', night)):
        if v is not None: w.append(f'{col} = ?'); p.append(v)
    return ' and '.join(w), p

def by(con, dim, **f):
    """All KPIs per value of dim. Repeat rate is counted from customers each time; averaging pre-computed rates would be wrong."""
    w, p = where(**f); cols = ', '.join(f'{v} {k}' for k, v in SQL.items())
    return con.execute(f"""with a as (select {dim} k, {cols} from orders where {w} group by 1),
      r as (select k, count(*) customers, 100*avg((n>=2)::int) repeat_rate from (select {dim} k, customer_id, count(*) n from orders where {w} group by 1, 2) group by 1)
      select a.*, r.customers, r.repeat_rate from a join r using (k) order by k""", p+p).df()

def kpis(con, **f):
    d = by(con, "'all'", **f)
    return d.iloc[0].drop('k').to_dict() if len(d) else None

def simulate(arms, fee='test', open_stores=None, kept=1.0, store_cost=2300.0, refunds_written_off=False):
    """8-week night P&L per city. fee: 'test' = today's 50/50 split, 'all' = everyone pays 25 (control arm), 'none' = free for everyone.
    kept = share of a city's night orders that survive when only some of its stores stay open (an assumption, not data)."""
    m, s = ('cm_ref_pu', 'cm_ref_se') if refunds_written_off else ('cm_pu', 'cm_se'); out = []
    for c in CITIES:
        a = {r['grp']: r for r in arms if r['city'] == c}; n = a['control']['city_users']; k = (open_stores or {}).get(c, STORES)
        w = {'all': {'control': 1}, 'none': {'free_delivery': 1}, 'test': {g: a[g]['users']/n for g in a}}[fee]
        keep = 0 if k == 0 else 1 if k == STORES else kept
        orders = keep*n*sum(w[g]*a[g]['orders_pu'] for g in w); cm = keep*n*sum(w[g]*a[g][m] for g in w); se = keep*n*sum((w[g]*a[g][s])**2 for g in w)**.5
        out.append(dict(city=c, stores=k, orders=orders, per_store_night=orders/(NIGHTS*k) if k else 0, breakeven=store_cost*orders/cm if orders else None, pnl=cm-store_cost*NIGHTS*k, se=se))
    return out

def total(rows):
    """Sum of the cities with its 95% range."""
    v, e = sum(r['pnl'] for r in rows), 1.96*sum(r['se']**2 for r in rows)**.5
    return v, v-e, v+e

def bill(con, **f):
    """The average order as an itemised bill; the lines add up to the margin per order."""
    w, p = where(**f); g, fee, r, k, st, n = con.execute(f'select avg(0.22*(gmv-discount)), avg(fee), avg(rider_cost), avg(packaging), avg(store_alloc), count(*) from orders where {w}', p).fetchone()
    return dict(n=n, lines=[('Goods margin, 22%', g), ('Delivery fee', fee), ('Rider', -r), ('Packaging', -k), ('Night store', -st)], total=g+fee-r-k-st) if n else None

def gain(arms):
    """Recommended plan minus today, with its 95% range. Both use the same customers, so the errors are paired."""
    a = {(r['city'], r['grp']): r for r in arms}; d = v = 0
    for c in CITIES:
        k, t = a[c, 'control'], a[c, 'free_delivery']
        if c in STOP: d += 2300*NIGHTS*STORES-k['users']*k['cm_pu']-t['users']*t['cm_pu']; v += (k['users']*k['cm_se'])**2+(t['users']*t['cm_se'])**2
        else: d += t['users']*(k['cm_pu']-t['cm_pu']); v += t['users']**2*(k['cm_se']**2+t['cm_se']**2)
    return d, d-1.96*v**.5, d+1.96*v**.5

STRESS = {'As the brief costs it': {}, 'Riders cost ₹5 more': dict(per_order=5), 'Stores cost 10% more': dict(store=2530), '10% fewer night orders': dict(vol=.9), 'Zippto pays all discounts': dict(disc=.78),
          'Refunds written off in full': dict(ref=1), 'Fee puts off 20% more orders': dict(plan_vol=.8), 'Refunds, discounts, stores': dict(ref=1, disc=.78, store=2530)}
def stress(con, arms, store=2300, vol=1, plan_vol=1, per_order=0, disc=0, ref=0):
    """8-week result of today's set-up and of the plan under the same harsher rule."""
    u = {(r['city'], r['grp']): r['city_users']/r['users'] for r in arms}
    q = con.execute('select city, grp, sum(cm_var-?-?*discount-?*refund) from orders where post and is_night group by 1, 2', [per_order, disc, ref]).fetchall()
    return vol*sum(x for *_, x in q)-store*NIGHTS*STORES*4, vol*plan_vol*sum(x*u[c, g] for c, g, x in q if g == 'control' and c not in STOP)-store*NIGHTS*STORES*2
