"""python -m pipeline.store_tests  -> outputs/store_tests.json
The tests behind closing stores: do customers belong to a store, and could fewer stores carry the orders? Then two claims about the experiment.
Most of them compare the real orders with what chance alone would give. No store has closed yet, so they support the plan but can't prove it."""
import json, math
import numpy as np
from core import metrics as m

con = m.connect(); q = lambda sql: con.execute(sql).df()
arms = json.load(open('outputs/arm_city.json')); users = {g: sum(r['users'] for r in arms if r['grp'] == g) for g in ('free_delivery', 'control')}
orders = q('select customer_id, city, store_id, dt, hr, wk, is_night, post, delivered, promised, cm_var from orders order by customer_id, ts, order_id')
night, day = orders[orders.is_night & orders.post], orders[~orders.is_night]
# Orders are sorted by customer and time, so these compare each order with the row above it
same_customer = lambda d: d.customer_id.eq(d.customer_id.shift())
same_store = lambda d: d.store_id.eq(d.store_id.shift())

def loyalty(d):
    """Does a customer's next order come from the same store? Chance: every order goes to a random store in the customer's city."""
    share = d.groupby('city').store_id.value_counts(normalize=True); again = same_customer(d)
    same, chance = same_store(d)[again], d.city[again].map((share**2).groupby('city').sum())
    c = d.groupby('customer_id').agg(orders=('store_id', 'size'), stores=('store_id', 'nunique'), city=('city', 'first')).query('orders > 1')
    one_store = sum((share[x].values[:, None]**c.orders[c.city == x].values).sum() for x in c.city.unique())
    return dict(next_order_same_store_pct=100*same.mean(), by_chance_pct=100*chance.mean(), margin_of_error=196*math.sqrt((chance*(1-chance)).mean()/len(chance)),
                used_2plus_stores_pct=100*(c.stores > 1).mean(), used_2plus_by_chance_pct=100*(1-one_store/len(c)))

def distance(d, planted=0):
    """Does distance matter? We have no locations, but if some stores were nearer to a customer, two deliveries from the same store
    would take more similar times than two from different stores. `planted` adds a made-up difference, to see if the test would notice."""
    late = d.delivered-d.groupby(['city', 'hr']).delivered.transform('mean')+planted
    again = same_customer(d); same = same_store(d)[again]; now, before = late[again], late.shift()[again]
    link = lambda k: dict(pairs=k.sum(), correlation=np.corrcoef(now[k], before[k])[0, 1], margin_of_error=1.96/math.sqrt(k.sum()))
    return dict(same_store=link(same), different_store=link(~same), smallest_gap_it_would_catch_seconds=60*math.sqrt(2.8/math.sqrt(same.sum())*late.var()))

def times_caught(d, seconds, runs=20):
    """Plant a difference of about this many seconds between each customer's stores, and count how often the distance test catches it."""
    rng = np.random.default_rng(3); pair = d.groupby(['customer_id', 'store_id']).ngroup().values; hits = 0
    for _ in range(runs): r = distance(d, rng.normal(0, seconds/60, pair.max()+1)[pair])['same_store']; hits += r['correlation'] > r['margin_of_error']
    return hits

def stores_that_close():
    """Three of each city's seven stores already close at midnight. Do the customers they serve by day order less at night?"""
    open_at_night = set(night.store_id); before = orders[~orders.is_night & ~orders.post]
    d = before.assign(closing=~before.store_id.isin(open_at_night)).groupby('customer_id').agg(city=('city', 'first'), n=('city', 'size'), closing=('closing', 'mean'))
    y = night.groupby('customer_id').size().reindex(d.index, fill_value=0).values.astype(float)
    X = np.column_stack([np.ones(len(d)), d.closing, d.n]+[(d.city == c).astype(float) for c in m.CITIES[1:]]); inv = np.linalg.inv(X.T@X); b = inv@X.T@y
    se = math.sqrt((inv@(X.T*(y-X@b)**2)@X@inv)[1, 1]); rest = y.mean()-b[1]*d.closing.mean(); pct = lambda z: 100*(1+(b[1]+z*se)/rest)
    return dict(customers=len(d), night_orders_vs_rest_pct=pct(0), low=pct(-1.96), high=pct(1.96))

def on_time_by_load(by):
    """Are busy nights or hours late? Five groups from quietest to busiest. Equally busy ones always share a group."""
    n = night.assign(ok=night.delivered <= night.promised).groupby(by).agg(n=('ok', 'size'), ok=('ok', 'sum')); fifth = np.ceil(5*n.n.rank(pct=True))
    return [dict(orders=f'{x.n.min()} to {x.n.max()}', on_time_pct=100*x.ok.sum()/x.n.sum()) for _, x in n.groupby(fifth)]

def pace_rule(d):
    """27 orders by 2 AM says a store will reach the 38 it needs. How often is that right, against always guessing the usual outcome?"""
    on, made = d.by2 >= 27, d.n >= 38
    return dict(right_pct=100*(on == made).mean(), on_pace_and_made_it_pct=100*made[on].mean(), behind_and_missed_pct=100*(~made[~on]).mean(), always_guessing_the_usual_pct=100*max(made.mean(), 1-made.mean()))

def fewer_stores(city, stores, move=.8, runs=400):
    """How busy would fewer stores get if everyone pays? Splits each hour's orders at random between the stores left open, which is how they fall today."""
    c = next(r for r in arms if r['city'] == city and r['grp'] == 'control'); rng = np.random.default_rng(11); d = night[night.city == city]
    hours = d.groupby(['dt', 'hr']).size().unstack(fill_value=0).values; keep = (stores+(m.STORES-stores)*move)/m.STORES*c['city_users']*c['orders_pu']/len(d)
    split = lambda n, k: rng.multinomial(n, [1/k]*k); every = np.broadcast_to(hours, (runs, *hours.shape)); today = split(every, m.STORES); then = split(rng.binomial(every, keep), stores)
    record_night, record_hour = store_nights.n.max(), night.groupby(['store_id', 'dt', 'hr']).size().max()
    return dict(stores=stores, orders_a_night=then.sum(2).mean(), nights_a_store_passes_the_record=(then.sum(2) > record_night).any(2).sum()/runs, store_hours_past_the_record=(then > record_hour).sum()/runs,
                store_hours=m.NIGHTS*4*stores, spread_today=store_nights[store_nights.city == city].n.std(), spread_if_split_at_random=today.sum(2).std())

def lift(first, last):
    """The free-delivery lift over several weeks together, so one noisy week can't carry the claim. Counts every assigned customer, orders or not."""
    x = q(f'select grp, sum(k) s, sum(k*k) ss from (select grp, count(*) k from orders where is_night and post and wk between {first} and {last} group by customer_id, grp) group by 1').set_index('grp')
    mean = {g: x.s[g]/n for g, n in users.items()}; var = {g: (x.ss[g]-x.s[g]**2/n)/(n-1)/n for g, n in users.items()}; f, k = mean.values(); vf, vk = var.values()
    e = 1.96*f/k*math.sqrt(vf/f**2+vk/k**2); return dict(lift_pct=100*(f/k-1), low=100*(f/k-1-e), high=100*(f/k-1+e))

def repeat_by_chance(per_customer):
    """Share with 2 or more orders if people ordered at a steady random rate (a Poisson count, given at least one order)."""
    low, high = 1e-6, 50
    for _ in range(80): mid = (low+high)/2; low, high = (mid, high) if mid/(1-math.exp(-mid)) < per_customer.mean() else (low, mid)
    return dict(actual_pct=100*(per_customer > 1).mean(), by_chance_pct=100*(1-low*math.exp(-low)/(1-math.exp(-low))))

def weekly_return(runs=200):
    """Of the customers who ordered at night in launch week, how many order at night again in each later week? Chance: the same orders fall in random weeks."""
    rng = np.random.default_rng(7); who, week = night.customer_id.factorize()[0], night.wk.values-9
    def share(w): seen = np.zeros((who.max()+1, 8), bool); seen[who, w] = True; return 100*seen[seen[:, 0], 1:].mean(0)
    return dict(actual_pct=share(week), by_chance_pct=np.mean([share(rng.permutation(week)) for _ in range(runs)], 0))

store_nights = night.assign(early=night.hr < 2).groupby(['city', 'store_id', 'dt']).agg(n=('hr', 'size'), by2=('early', 'sum'), cm=('cm_var', 'sum')).reset_index()
out = dict(
    loyalty_night=loyalty(night), loyalty_day_before_launch=loyalty(orders[~orders.is_night & ~orders.post]),
    distance_day=distance(day), distance_night=distance(orders[orders.is_night]), planted_difference={f'{s} seconds': f'caught {times_caught(day, s)} times in 20' for s in (15, 20, 30)},
    stores_that_close=stores_that_close(), load=on_time_by_load(['store_id', 'dt']), load_by_hour=on_time_by_load(['store_id', 'dt', 'hr']), busiest_night=store_nights.n.max(),
    store_nights_paid_off_pct=100*(store_nights.cm >= 2300).mean(), pace_rule_2am=pace_rule(store_nights), pace_rule_2am_big_cities=pace_rule(store_nights[store_nights.city.isin(m.CITIES[:2])]),
    fewer_stores={c: fewer_stores(c, k) for c, k in zip(m.CITIES, (3, 3, 2, 2))},
    lift={name: lift(*w) for name, w in {'all 8 weeks': (9, 16), 'weeks 1-4': (9, 12), 'weeks 5-8': (13, 16), 'weeks 7-8': (15, 16), 'week 8 alone': (16, 16)}.items()},
    repeat={g: repeat_by_chance(q(f"select count(*) n from orders where is_night and post and grp = '{g}' group by customer_id").n) for g in ('control', 'free_delivery')},
    weekly_return=weekly_return())

# Rounded, so running it on another computer gives exactly the same file
tidy = lambda x: {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else [tidy(v) for v in x] if isinstance(x, (list, np.ndarray)) else x if isinstance(x, str) else round(float(x), 4)
json.dump(tidy(out), open('outputs/store_tests.json', 'w'), indent=1); print(json.dumps(tidy(out), indent=1))
