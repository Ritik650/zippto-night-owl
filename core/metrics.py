"""The only place a KPI is computed. The dashboard, the report, the chat and tests/check.py all import from here."""
import json, duckdb
BANDS = ['Night 00-04', 'Morning 06-12', 'Afternoon 12-18', 'Evening 18-22', 'Late 22-24']
CITIES = ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']
GROUPS = {'All': None, 'Free delivery': 'free_delivery', 'Control': 'control'}
NIGHTS, STORES = 56, 4
PLANS = {'Today: half the users get free delivery': dict(fee='test'), 'Free delivery for everyone': dict(fee='none'), '₹25 fee for everyone, all 16 stores': dict(fee='all'),
         'Recommended: ₹25 fee, only Bengaluru and Mumbai': dict(fee='all', open_stores={'Gurugram': 0, 'Hyderabad': 0}),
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
