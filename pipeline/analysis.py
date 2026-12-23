"""python -m pipeline.analysis  (run pipeline.build first)  -> writes outputs/answer_table.md, prints DQ log, experiment readout, policy P&L, forecast.
Needs: pip install duckdb pandas scipy statsmodels"""
import json, re, sys, math, duckdb, numpy as np, pandas as pd, statsmodels.formula.api as smf
from scipy.optimize import curve_fit
from core.metrics import CITIES, KEEP, MOVE, kept
sys.stdout.reconfigure(encoding='utf-8'); con = duckdb.connect(); sql = open('sql/night_owl.sql', encoding='utf8').read().replace('${DATA}', 'data/raw')
clean, qs = sql.split('-- ========== THE 12 QUESTIONS ==========')
con.execute(clean); df = lambda s: con.execute(s).df()

# ---- M3 answer table, generated from the SQL so numbers and queries always match
fmt = lambda v: f'{int(v):,}' if isinstance(v,float) and v==int(v) and abs(v)>999 else f'{v:,}' if isinstance(v,(int,float)) else str(v)
tbl = lambda r: f"|{'|'.join(r.columns)}|\n|{'---|'*len(r.columns)}\n" + '\n'.join('|'+'|'.join(map(fmt,x))+'|' for x in r.values.tolist())
out = ['# Answer table\n']; saved = []
for q, title, body in re.findall(r'-- (Q\d+): (.*)\n([\s\S]*?;)', qs):
    r = df(body); print(f'\n{q} {title}\n{r.to_string(index=False)}')
    saved.append(dict(q=q, title=title, rows=json.loads(r.to_json(orient='records')), sql=body)); out.append(f"## {q}. {title}\n\n{tbl(r)}\n\n```sql\n{body}\n```\n")
m2 = df('select * from unit_econ'); print('\nM2 margin per order\n', m2.to_string(index=False)); out.append('## M2. Margin build-up per order, by hour band and city (view `unit_econ`)\n\n'+tbl(m2)+'\n')
open('outputs/answer_table.md', 'w', encoding='utf8').write('\n'.join(out))

# ---- M1 data-quality funnel
print('\nDQ', df("""select (select count(*) from raw) raw, (select count(*) from dedup) after_dedup, (select count(*) from dedup where not is_test) after_tests,
 (select count(*) from dedup where not is_test and status='REFUNDED') refund_rows, (select count(*) from dedup where not is_test and status='CANCELLED') cancelled, (select count(*) from orders) delivered,
 (select count(*) from raw r join typed t using(rn) where r.city<>t.city) city_fixed, (select count(*) from raw where is_test='True') raw_test""").T.to_string(header=False))

one = lambda s: con.execute(s).fetchone()
print('UTC proof: orders logged by both systems, and min/max minutes apart', one("select count(*), min(m), max(m) from (select date_diff('minute', max(ts) filter (where was_utc)-interval 330 minute, max(ts) filter (where not was_utc)) m from typed group by order_id having count(distinct was_utc)=2)"))
print('duplicates if test orders are removed first', one("select count(*)-count(distinct order_id) from raw where is_test='False'")[0], '| refund lag hours min/max', one("select min(date_diff('hour',o.ts,r.ts)), max(date_diff('hour',o.ts,r.ts)) from dedup o join dedup r on r.order_id=o.order_id||'-R'"))
print('night orders delivered within 10 min %', one("select round(100*avg((delivered<=10)::int),2) from orders where post and is_night")[0], '| store-nights with no orders', one("select count(*) filter (where n=0) from store_nights")[0])
c0, n0 = one("select avg(cm_var), count(*)/(select count(*) from store_nights) from orders where post and is_night"); print(f'night margin before store cost {c0:.2f} | orders per store-night {n0:.1f}, break-even {2300/c0:.1f}')

# ---- M4 experiment: one row per assigned user (the unit that was randomised)
u = df("""select a.customer_id, (a.grp='free_delivery')::int t, any_value(c.city) city, any_value(date_diff('day',c.signup_date::date,date '2026-09-28')) tenure,
 count(o.order_id) filter (where not post) pre, count(o.order_id) filter (where post and not is_night) day_orders, count(o.order_id) filter (where post and is_night) night_orders,
 coalesce(sum(cm_var) filter (where post and is_night),0) night_cm, coalesce(sum(gmv) filter (where post and is_night),0) night_gmv,
 coalesce(sum(refund) filter (where post and is_night),0) night_ref from assignment a join customers c using(customer_id) left join orders o using(customer_id) group by 1,2 order by 1""")
u['converted'] = (u.night_orders > 0)*1; u['no_pre'] = (u.pre == 0)*1; T, K = u[u.t==1], u[u.t==0]
P = lambda z: 'p<0.0001' if math.erfc(abs(z)/2**.5) < 1e-4 else f'p={math.erfc(abs(z)/2**.5):.2g}'
def eff(n, a, b):
    d, s = a.mean()-b.mean(), np.sqrt(a.var()/len(a)+b.var()/len(b)); print(f'{n:26s} free {a.mean():8.4f}  control {b.mean():8.4f}  diff {d:+8.4f} [{d-1.96*s:+.4f}, {d+1.96*s:+.4f}]  rel {100*d/b.mean():+6.1f}%  {P(d/s)}')
print(f'\nSRM: {len(T)} vs {len(K)}, z = {(len(T)-len(K))/np.sqrt(len(u)):.2f}')
for c in ['pre','no_pre','tenure','converted','night_orders','day_orders','night_cm']: eff(c, T[c]*1., K[c]*1.)
eff('orders per night customer', T[T.converted==1].night_orders*1., K[K.converted==1].night_orders*1.)
def ratio(n, x):   # per-order metric, clustered by customer (delta method)
    (a, va), (b, vb) = [(r := d[x].sum()/d.night_orders.sum(), ((d[x]-r*d.night_orders)**2).sum()/d.night_orders.sum()**2) for d in (T, K)]; s = (va+vb)**.5
    print(f'{n:26s} free {a:8.2f}  control {b:8.2f}  diff {a-b:+8.2f} [{a-b-1.96*s:+.2f}, {a-b+1.96*s:+.2f}]  {P((a-b)/s)}')
ratio('night AOV', 'night_gmv'); ratio('night margin per order', 'night_cm')
m = smf.ols('night_orders ~ t + pre + no_pre + tenure + C(city)', u).fit(cov_type='HC1'); print('covariate-adjusted night-order effect', round(m.params['t'],4), m.conf_int().loc['t'].round(4).tolist())
w = df("select wk, (grp='free_delivery')::int t, count(*) n from orders where is_night and post group by all").pivot(index='wk', columns='t', values='n'); w['lift_pct'] = 100*((w[1]/len(T))/(w[0]/len(K))-1)
q = df("select wk, t, sum(n*n) q from (select wk, customer_id, (grp='free_delivery')::int t, count(*) n from orders where is_night and post group by all) group by all").pivot(index='wk', columns='t', values='q')
v = lambda i, N: (q[i]/N-(w[i]/N)**2)/N/(w[i]/N)**2; h = 196*(1+w.lift_pct/100)*np.sqrt(v(1,len(T))+v(0,len(K))); w['lo'], w['hi'] = w.lift_pct-h, w.lift_pct+h; print('\nnovelty check: weekly lift with 95% CI\n', w.round(1).to_string())
cmo = lambda d: d.night_cm.sum()/d.night_orders.sum(); print(f'break-even lift for free delivery: +{100*(cmo(K)/cmo(T)-1):.0f}%')

# ---- Policy P&L (8 weeks): the control arm shows what happens if everyone pays the fee
S = 2300*56*4; pt = {}; se = {}
for c, g in u.groupby('city'):
    k = g[g.t==0].night_cm; pt[c] = k.mean()*len(g)-S; se[c] = k.std()/len(k)**.5*len(g)
    print(f'{c:10s} now {g.night_cm.sum()-S:+10,.0f} | fee for all {pt[c]:+10,.0f} [{pt[c]-1.96*se[c]:+,.0f}, {pt[c]+1.96*se[c]:+,.0f}] | orders/store-night now {g.night_orders.sum()/224:.1f}, fee for all {g[g.t==0].night_orders.mean()*len(g)/224:.1f}, break-even with fee {2300/cmo(g[g.t==0]):.1f}')
two = pt['Bengaluru']+pt['Mumbai']; s2 = 1.96*(se['Bengaluru']**2+se['Mumbai']**2)**.5; print(f"all four cities: now {sum(g.night_cm.sum()-S for _, g in u.groupby('city')):+,.0f}, fee for all {sum(pt.values()):+,.0f}")
print(f"Bengaluru + Mumbai only, fee for all: {two:+,.0f} [{two-s2:+,.0f}, {two+s2:+,.0f}]")
print(f"  same plan if every refund is written off in full: {sum(((g:=u[u.city==c])[g.t==0].night_cm-g[g.t==0].night_ref).mean()*len(g)-S for c in ['Bengaluru','Mumbai']):+,.0f}")

# ---- Habit: of customers whose first night order was in launch week 1, % ordering at night again in each later week
print('\nweekly retention %', df("with f as (select customer_id from orders where is_night and wk=9 group by 1) select wk, round(100.0*count(distinct customer_id)/(select count(*) from f),1) pct from orders join f using(customer_id) where is_night and wk>9 group by 1 order by 1").pct.tolist())

# ---- Bonus 1: do night users order more in the day? (difference-in-differences)
print('\nday orders per user, 8 weeks before vs after launch\n', u.groupby('converted')[['pre','day_orders']].mean().round(3).to_string()); u['chg'] = u.day_orders-u.pre; m = smf.ols('chg ~ converted', u).fit(cov_type='HC1'); print('day-order change, night vs other users', round(m.params['converted'],3), m.conf_int().loc['converted'].round(3).tolist(), 'p', round(m.pvalues['converted'],3))

# ---- Bonus 2: 4-week forecast. Control is flat; the free arm's lift decays towards it
def fc(n, h):   # fit on the first n weeks, forecast the next h
    r = lambda k, a, b: 1+a*np.exp(-b*k); base = w[0].iloc[:n].mean()/len(K); p, _ = curve_fit(r, np.arange(n), w[1].iloc[:n]/len(T)/base, p0=[.35,.2])
    return base*(len(K)+len(T)*r(np.arange(n,n+h), *p)), base
bt, _ = fc(6, 2); act = (w[0]+w[1]).iloc[6:]; print('\nbacktest on last 2 weeks: forecast', bt.round().tolist(), 'actual', act.tolist(), f'MAPE {100*np.mean(abs(bt-act)/act):.1f}%')
f, base = fc(8, 4); print('forecast wk 17-20', f.round().tolist(), 'total', round(f.sum()), '| fee for all', round(4*base*len(u)))

# ---- Saved for the dashboard and the report. tests/check.py compares experiment.json with tests/locked.json
save = lambda n, x: json.dump(json.loads(json.dumps(x, default=float)), open(f'outputs/{n}.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
R = lambda xs, d: [round(float(x), d) for x in xs]; E = {'users_free': len(T), 'users_control': len(K)}
def pair(c, d=4, k=1): a, b = T[c]*k, K[c]*k; s = (a.var()/len(a)+b.var()/len(b))**.5; x = a.mean()-b.mean(); return R((a.mean(), b.mean(), x, x-1.96*s, x+1.96*s), d)
def pct(c): a, b = T[c], K[c]; x = a.mean()/b.mean(); s = (a.var()/len(a)/b.mean()**2+a.mean()**2*b.var()/len(b)/b.mean()**4)**.5; return R((100*(x-1), 100*(x-1-1.96*s), 100*(x-1+1.96*s)), 1)
u['converted'] = u.converted*1.; T, K = u[u.t==1], u[u.t==0]
E |= dict(conversion_pct=pair('converted', 2, 100), night_orders_per_user=pair('night_orders'), night_orders_lift_pct=pct('night_orders'), night_margin_per_user=pair('night_cm', 2), night_margin_change_pct=pct('night_cm'), day_orders_per_user=pair('day_orders'), day_orders_change_pct=pct('day_orders'), conversion_change_pct=pct('converted'))
aov = [(x := d.night_gmv.sum()/d.night_orders.sum(), ((d.night_gmv-x*d.night_orders)**2).sum()/d.night_orders.sum()**2) for d in (T, K)]; s = (aov[0][1]+aov[1][1])**.5; x = aov[0][0]-aov[1][0]; E['night_aov'] = R((aov[0][0], aov[1][0], x, x-1.96*s, x+1.96*s), 2)
E['balance_smd'] = {c: round((T[c].mean()-K[c].mean())/((T[c].var()+K[c].var())/2)**.5, 3) for c in ('pre', 'tenure', 'no_pre')}
m1 = smf.ols('night_orders ~ t + pre + no_pre + tenure + C(city)', u).fit(cov_type='HC1'); E['adjusted_night_orders_effect'] = R((m1.params['t'], *m1.conf_int().loc['t']), 4)
E |= dict(weekly_lift_pct=[x+0. for x in R(w.lift_pct, 1)], weekly_lift_lo=R(w.lo, 1), weekly_lift_hi=R(w.hi, 1), breakeven_lift_pct=round(100*(cmo(K)/cmo(T)-1), 1))
E['weekly_retention_pct'] = df("with f as (select customer_id from orders where is_night and wk=9 group by 1) select wk, round(100.0*count(distinct customer_id)/(select count(*) from f),1) pct from orders join f using(customer_id) where is_night and wk>9 group by 1 order by 1").pct.tolist()
E['day_order_change_night_vs_others'] = R((m.params['converted'], *m.conf_int().loc['converted'], m.pvalues['converted']), 3); E['day_orders_before_after'] = {n: R(d[['pre', 'day_orders']].mean(), 2) for n, d in (('night customers', u[u.converted == 1]), ('everyone else', u[u.converted == 0]))}
E |= dict(forecast_weeks_17_20=[round(x) for x in f], forecast_total=round(f.sum()), forecast_total_fee_for_all=round(4*base*len(u)), backtest_error_pct=round(100*float(np.mean(abs(bt-act)/act)), 1))

# 80% forecast ranges: redraw the fitted fade and the control average, then add order-to-order noise
tot = (w[0]+w[1]).astype(float); rng = np.random.default_rng(5); n8 = np.arange(8); fade = lambda k, a, b: 1+a*np.exp(-b*k); c8 = w[0].mean()
p, cov = curve_fit(fade, n8, w[1]/len(T)/(c8/len(K)), p0=[.35, .2], sigma=np.sqrt(w[1])/len(T)/(c8/len(K)), absolute_sigma=True); cs = rng.normal(c8, (c8/8)**.5, 20000)[:, None]; ps = np.clip(rng.multivariate_normal(p, cov, 20000), 0, None)
sim = rng.poisson(cs+cs/len(K)*len(T)*(1+ps[:, [0]]*np.exp(-ps[:, [1]]*np.arange(8, 12)))); pay = rng.poisson(cs*len(u)/len(K)*np.ones((1, 4)))
# The 6 stores: each city's paying customers, scaled up to everyone, times the share of orders the stores left open would keep
share = {c: kept(KEEP[c], MOVE) for c in CITIES}; six = [(share[c]*(u.city==c).sum(), u[(u.city==c) & (u.t==0)]) for c in CITIES if KEEP[c]]; mean2 = sum(n*d.night_orders.mean() for n, d in six)/8; cm6 = sum(n*d.night_cm.mean() for n, d in six)/8/mean2; se6 = sum(n*n*d.night_orders.var()/len(d) for n, d in six)**.5/8
plan = rng.poisson(rng.normal(mean2, se6, 20000)[:, None]*np.ones((1, 4))); q80 = lambda s: R(np.percentile(s, 10, axis=0), 0)+R(np.percentile(s, 90, axis=0), 0)
line = lambda v, s: dict(weeks=R(v, 0), low=q80(s)[:4], high=q80(s)[4:], total=round(sum(v)), total_low=round(np.percentile(s.sum(1), 10)), total_high=round(np.percentile(s.sum(1), 90)))
# The same 4 weeks in rupees: orders times margin before store cost, minus ₹2,300 a store a night. The ranges cover order counts only
rs = lambda x, stores: x-2300*28*stores; paid = 4*base*len(K); money = lambda v, s: dict(zip(('result_lakh', 'result_low', 'result_high'), R(np.array([v, np.percentile(s, 10), np.percentile(s, 90)])/1e5, 2)))
last, trend = np.repeat(tot.iloc[5], 2), np.polyval(np.polyfit(n8[:6], tot.iloc[:6], 1), [6, 7]); err = lambda x: round(100*float(np.mean(abs(x-act)/act)), 1)
save('forecast', dict(actual=tot.tolist(), last_4_weeks_lakh=round(rs(one("select sum(cm_var) from orders where is_night and wk>12")[0], 16)/1e5, 2), lines={
    'Nothing changes': line(f, sim) | money(rs(paid*cmo(K)+(sum(f)-paid)*cmo(T), 16), rs(4*cs[:, 0]*cmo(K)+(sim.sum(1)-4*cs[:, 0])*cmo(T), 16)),
    '₹25 for everyone': line([base*len(u)]*4, pay) | money(rs(4*base*len(u)*cmo(K), 16), rs(pay.sum(1)*cmo(K), 16)),
    'The 6 stores': line([mean2]*4, plan) | money(rs(4*mean2*cm6, 6), rs(plan.sum(1)*cm6, 6))}, backtest_error_pct={'This model': err(bt), 'Same as last week': err(last), 'Straight line': err(trend)}))
save('experiment', E); save('answers', saved); print('saved outputs/answers.json, experiment.json and forecast.json')
