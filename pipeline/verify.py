"""python -m pipeline.verify  (run pipeline.build first)  -> rebuilds the answers in pandas (no SQL) and shows what each answer becomes if one cleaning step is skipped. Saves the table to outputs/skip_fix.json."""
import sys, json, numpy as np, pandas as pd
sys.stdout.reconfigure(encoding='utf-8'); R = 'data/raw'; raw = pd.read_csv(f'{R}/orders.csv', dtype=str, keep_default_na=False); cost = json.load(open(f'{R}/cost_sheet.json'))
rider = pd.read_csv(f'{R}/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order; stores = pd.read_csv(f'{R}/stores.csv'); ab = pd.read_csv(f'{R}/experiment_assignment.csv')
launch = pd.Timestamp('2026-09-28'); store_cost = stores.night_enabled.sum()*56*cost['night_store_cost_per_store_per_night_inr']
alias = {'bangalore':'bengaluru','blr':'bengaluru','bombay':'mumbai','gurgaon':'gurugram','hyd':'hyderabad'}

def answers(fix_utc=True, dedup='order_id', drop_tests=True, link_refunds=True, drop_cancelled=True):
    d = raw.copy(); utc = d.created_at.str.endswith('Z')
    d['ts'] = pd.to_datetime(d.created_at.str.replace('T',' ').str.rstrip('Z')) + pd.to_timedelta(np.where(utc & fix_utc, 330, 0), unit='m')
    d['city'] = d.city.str.strip().str.lower().replace(alias)
    if dedup == 'order_id': d = d.drop_duplicates('order_id')
    if dedup == 'exact row': d = d.loc[raw.drop_duplicates().index]
    dups = len(raw)-len(d); d = d[d.is_test != 'True'] if drop_tests else d
    for c in ['gmv','discount','delivery_fee','promised_minutes','delivered_minutes']: d[c] = pd.to_numeric(d[c], errors='coerce')
    ref, o = d[d.status == 'REFUNDED'], d[d.status.isin(['DELIVERED'] if drop_cancelled else ['DELIVERED','CANCELLED'])]
    p = o[o.ts >= launch].copy(); p['night'] = p.ts.dt.hour < 4
    p['cm'] = cost['gross_margin_on_goods']*(p.gmv-p.discount) + p.delivery_fee - p.ts.dt.hour.map(rider) - cost['packaging_cost_per_order']
    if link_refunds: p['ref'] = p.order_id.map(-ref.assign(k=ref.order_id.str[:-2]).groupby('k').gmv.sum()).fillna(0); r = p.groupby('night').ref.sum()
    else: x = ref[ref.ts >= launch]; r = (-x.gmv).groupby(x.ts.dt.hour < 4).sum()
    r = 100*r/p.groupby('night').gmv.sum(); n, day = p[p.night], p[~p.night]; reps = n.groupby('customer_id').size()
    g = n.merge(ab, on='customer_id').experiment_group.value_counts()/ab.experiment_group.value_counts()
    c = n.groupby('city').cm.agg(['sum','size']); ot = lambda z: 100*(z.delivered_minutes <= z.promised_minutes).mean()
    return {'Q1 delivered':len(o), 'Q3 night share %':100*len(n)/len(p), 'Q4 AOV night':n.gmv.mean(), 'Q4 AOV day':day.gmv.mean(), 'Q5 on-time night %':ot(n), 'Q5 on-time day %':ot(day),
      'Q6 CM night':(n.cm.sum()-store_cost)/len(n), 'Q6 CM day':day.cm.mean(), 'Q7 worst city':((c['sum']-store_cost/4)/c['size']).idxmin(), 'Q8 repeat %':100*(reps >= 2).mean(),
      'Q9 refund night %':r[True], 'Q9 refund day %':r[False], 'Q10 duplicates':dups, 'Q11 UTC rows':int(utc.sum()), 'Q12 free':g['free_delivery'], 'Q12 control':g['control'], 'Q12 lift %':100*(g['free_delivery']/g['control']-1)}

if __name__ == '__main__':
    t = pd.DataFrame({'correct':answers(), 'UTC not fixed':answers(fix_utc=False), 'exact-row dedup':answers(dedup='exact row'), 'tests kept':answers(drop_tests=False), 'refund by own time':answers(link_refunds=False), 'cancelled kept':answers(drop_cancelled=False)})
    t.to_json('outputs/skip_fix.json', indent=1, force_ascii=False)   # the dashboard's "skip this fix" switch reads this
    print(t.map(lambda v: v if isinstance(v,str) else f'{v:,.4f}' if abs(v) < 1 else f'{v:,.2f}'.removesuffix('.00')).to_string())
