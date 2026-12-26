"""The only place a KPI is computed. The dashboard, the report, the chat and tests/check.py all import from here."""
import json, duckdb
BANDS = ['Night 00-04', 'Morning 06-12', 'Afternoon 12-18', 'Evening 18-22', 'Late 22-24']
CITIES = ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']
GROUPS = {'All': None, 'Free delivery': 'free_delivery', 'Control': 'control'}
NIGHTS, STORES = 56, 4
# Night stores left open in each city. TRY is the four-week trial. No store has closed, so MOVE is an assumption: the share of a closed store's orders that go to the next one
KEEP, TRY = dict(zip(CITIES, (3, 3, 0, 0))), dict(zip(CITIES, (0, 0, 2, 2)))
TEN, EIGHT = dict(zip(CITIES, (3, 3, 2, 2))), dict(zip(CITIES, (4, 4, 0, 0)))
MOVE = .8
SQL = {'orders': 'count(*)', 'gmv': 'sum(gmv)', 'net_gmv': 'sum(gmv-refund)', 'aov': 'avg(gmv)', 'cm_before_store': 'avg(cm_var)', 'cm': 'avg(cm_var-store_alloc)',
       'on_time': '100*avg((delivered<=promised)::int)', 'refund_rate': '100*sum(refund)/sum(gmv)'}
# Measures only the chat needs. The totals can be divided: per order, per customer, per night
MORE = {'cm_total': 'sum(cm_var-store_alloc)', 'rider': 'sum(rider_cost)', 'packaging': 'sum(packaging)', 'store_cost': 'sum(store_alloc)', 'discount': 'sum(discount)', 'refunds': 'sum(refund)', 'customers': 'count(distinct customer_id)', 'stores': 'count(distinct store_id)',
        'late': '100*avg((delivered>promised)::int)', 'night_share': '100*avg(is_night::int)', 'median': 'median(gmv)', 'minutes': 'avg(delivered)', 'break_even': '2300/avg(cm_var)'}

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

def kept(stores, move):
    """Share of a city's night orders that survive when it keeps this many of its 4 night stores and `move` of the closed stores' orders go to the others."""
    return (stores+(STORES-stores)*move)/STORES if stores else 0

def simulate(arms, fee='test', stores=None, move=1.0, store_cost=2300.0, refunds_written_off=False):
    """8-week night P&L per city. fee: 'test' = today's 50/50 split, 'all' = everyone pays 25 (control arm), 'none' = free for everyone. stores: night stores open per city, all 4 unless given."""
    m, s = ('cm_ref_pu', 'cm_ref_se') if refunds_written_off else ('cm_pu', 'cm_se'); out = []
    for c in CITIES:
        a = {r['grp']: r for r in arms if r['city'] == c}; n = a['control']['city_users']; k = (stores or {}).get(c, STORES); keep = kept(k, move)
        w = {'all': {'control': 1}, 'none': {'free_delivery': 1}, 'test': {g: a[g]['users']/n for g in a}}[fee]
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

def move_needed(arms, stores, against=0):
    """Share of orders that must move for this plan to make `against` rupees. The result is a straight line in `move`, so two points give it."""
    a, b = (total(simulate(arms, 'all', stores, x))[0]-against for x in (0, 1)); return -a/(b-a)

def must_stop(arms, stores=KEEP, move=MOVE, against=0):
    """Share of the closed stores' cost that has to really stop for this plan to make `against` rupees. Every other result counts all of it as saved."""
    return 1-(total(simulate(arms, 'all', stores, move))[0]-against)/(2300*NIGHTS*sum(STORES-stores[c] for c in CITIES))

def gain(arms, stores=KEEP, move=MOVE):
    """The plan minus today, with its 95% range. The same control customers are in both, so their errors partly cancel."""
    a = {(r['city'], r['grp']): r for r in arms}; d = v = 0
    for c in CITIES:
        k, t = a[c, 'control'], a[c, 'free_delivery']; extra = kept(stores[c], move)*k['city_users']-k['users']
        d += extra*k['cm_pu']-t['users']*t['cm_pu']+2300*NIGHTS*(STORES-stores[c]); v += (extra*k['cm_se'])**2+(t['users']*t['cm_se'])**2
    return d, d-1.96*v**.5, d+1.96*v**.5

STRESS = {'As the brief costs it': {}, 'Riders cost ₹5 more': dict(per_order=5), 'Stores cost 10% more': dict(store=2530), '10% fewer night orders': dict(vol=.9), 'Zippto pays all discounts': dict(disc=.78),
          'Refunds written off in full': dict(ref=1), 'Fee puts off 20% more orders': dict(plan_vol=.8), 'Refunds, discounts, stores': dict(ref=1, disc=.78, store=2530)}
def stress(con, arms, stores=KEEP, move=MOVE, store=2300, vol=1, plan_vol=1, per_order=0, disc=0, ref=0):
    """8-week result of today's set-up and of the plan under the same harsher rule."""
    u = {(r['city'], r['grp']): r['city_users']/r['users'] for r in arms}
    q = con.execute('select city, grp, sum(cm_var-?-?*discount-?*refund) from orders where post and is_night group by 1, 2', [per_order, disc, ref]).fetchall()
    return vol*sum(x for *_, x in q)-store*NIGHTS*STORES*4, vol*plan_vol*sum(kept(stores[c], move)*x*u[c, g] for c, g, x in q if g == 'control')-store*NIGHTS*sum(stores.values())
