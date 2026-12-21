"""python -m pipeline.dq  (run pipeline.build first)  -> outputs/dq.json: each data issue with the rows it affects, the fix and the proof, plus what was checked and found clean.
Every count is read from the data by the same cleaning SQL the answers use. Nothing is typed in."""
import json, sys, duckdb
sys.stdout.reconfigure(encoding='utf-8'); con = duckdb.connect()
con.execute(open('sql/night_owl.sql', encoding='utf8').read().replace('${DATA}', 'data/raw').split('-- ========== THE 12')[0])
con.execute("create table riders as select * from read_csv('data/raw/riders.csv')")
one = lambda s: con.execute(s).fetchone()
n = lambda v: f'{v:,}'
span = lambda lo, hi: f'exactly {lo:g}' if lo == hi else f'{lo:g} to {hi:g}'

# funnel: raw rows -> delivered orders
raw, dedup, no_test, refunds, cancelled, delivered = one("""select (select count(*) from raw), (select count(*) from dedup), (select count(*) from dedup where not is_test),
  (select count(*) from dedup where not is_test and status='REFUNDED'), (select count(*) from dedup where not is_test and status='CANCELLED'), (select count(*) from orders)""")
assert no_test - refunds - cancelled == delivered, 'funnel does not add up'
funnel = [('Raw rows', raw), ('One row per order_id', dedup), ('Test orders removed', no_test), ('Refund rows moved onto their orders', no_test-refunds), ('Cancelled orders left out', delivered)]

# 1. duplicates: copies of the same order_id. Only some match on every column.
dups, exact = one("select count(*) - count(distinct order_id), count(*) - (select count(*) from (select distinct * exclude (rn) from raw)) from raw")
disagree = one("""select count(*) from (select t.order_id from typed t join raw r using (rn) group by 1 having count(*) > 1 and
  count(distinct (t.customer_id, t.store_id, r.rider_id, t.city, t.ts, t.status, t.gmv, t.discount, t.fee, t.promo_code, t.promised, t.delivered, t.is_test)) > 1)""")[0]
dups_tests_first = one("select count(*) - count(distinct order_id) from raw where is_test = 'False'")[0]

# 2. city spellings
city_rows, variants, unmapped = one("select count(*) filter (where r.city <> t.city), count(distinct r.city) filter (where r.city <> t.city), count(*) filter (where t.city is null) from raw r join typed t using (rn)")
spellings = con.execute("select r.city, t.city, count(*) from raw r join typed t using (rn) where r.city <> t.city group by all order by 3 desc").fetchall()
city_vs_store = one("select count(*) from typed t join stores s using (store_id) where t.city <> s.city")[0]

# 3. UTC stamps: orders logged by both systems show the exact gap; after the fix no order sits in hours when nothing was open
utc, utc_legacy, app_utc = one("select count(*) filter (where created_at like '%Z'), count(*) filter (where created_at like '%Z' and source_system = 'legacy_pos'), count(*) filter (where created_at like '%Z' and source_system = 'app') from raw")
pairs, gap_lo, gap_hi = one("""select count(*), min(m), max(m) from (select date_diff('minute', min(ts) filter (where was_utc) - interval 330 minute, min(ts) filter (where not was_utc)) m
  from typed group by order_id having count(distinct was_utc) = 2)""")
shut = """select count(*) filter (where hour({0}) between 4 and 5), count(*) filter (where hour({0}) < 4 and {0} < timestamp '2026-09-28')
  from (select t.ts, replace(rtrim(r.created_at, 'Z'), 'T', ' ')::timestamp raw_ts from dedup t join raw r using (rn) where t.status = 'DELIVERED' and not t.is_test)"""
(early_fixed, pre_night_fixed), (early_raw, pre_night_raw) = one(shut.format('ts')), one(shut.format('raw_ts'))

# 4. refund rows '<order_id>-R'
ref_raw, ref_unique = one("select count(*), count(distinct order_id) from raw where status = 'REFUNDED'")
linked, lag_lo, lag_hi, bigger, parent_not_delivered = one("""select count(o.order_id), min(epoch(r.ts - o.ts))/3600, max(epoch(r.ts - o.ts))/3600, count(*) filter (where -r.gmv > o.gmv),
  count(*) filter (where o.status <> 'DELIVERED') from dedup r left join dedup o on r.order_id = o.order_id || '-R' where r.status = 'REFUNDED'""")

# 5. test orders
tests, test_ids, test_id, gmv_lo, gmv_hi = one("select count(*), count(distinct customer_id), any_value(customer_id), min(gmv::double), max(gmv::double) from raw where is_test = 'True'")
untagged = one(f"select count(*) from raw where customer_id = '{test_id}' and is_test <> 'True'")[0]; real_min_gmv = one("select min(gmv) from dedup where not is_test and status <> 'REFUNDED'")[0]

# 6. cancelled orders
cancelled_raw, cancelled_timed = one("select count(*), count(delivered_minutes) filter (where delivered_minutes <> '') from raw where status = 'CANCELLED'")

issues = [
  dict(issue='Duplicates', rows=dups, detail=f'{n(exact)} exact, {n(dups-exact)} near', fix='Keep one row per order_id',
       proof=f'Once city and time are fixed, the copies agree: {disagree} of {n(dups)} differ. Matching on every column would find only {n(exact)}.',
       note=f'Removed before test orders. Removing test orders first gives {n(dups_tests_first)}.'),
  dict(issue='City spellings', rows=city_rows, detail=f'{variants} variants', fix='Map to 4 names',
       proof=f"After mapping, each order's city is checked against its store's city: {city_vs_store} mismatches, {unmapped} left unmapped.", spellings=[dict(raw=a, clean=b, rows=c) for a, b, c in spellings]),
  dict(issue='UTC timestamps', rows=utc, detail=f'{n(utc_legacy)} from legacy_pos, {app_utc} from the app', fix='Add 330 minutes',
       proof=f'{n(pairs)} orders were logged by both systems. Every pair is {span(gap_lo, gap_hi)} minutes apart. '
             f'After the fix, {early_fixed} orders fall between 04:00 and 06:00, when stores are shut, and {pre_night_fixed} night orders come before launch. Without it, {n(early_raw)} and {n(pre_night_raw)}.'),
  dict(issue='Refund rows', rows=ref_raw, detail=f'{n(ref_unique)} unique', fix='Join to the order on its ID',
       proof=f'{n(linked)} of {n(ref_unique)} link to an order ({parent_not_delivered} of them not delivered). Each is {span(lag_lo, lag_hi)} hours after its order. Larger than their order: {bigger}.'),
  dict(issue='Test orders', rows=tests, detail=f'{test_ids} customer', fix='Remove',
       proof=f'All from customer {test_id}, GMV ₹{gmv_lo:g}{"" if gmv_lo == gmv_hi else f" to ₹{gmv_hi:g}"}. Untagged orders from that customer: {untagged}. Smallest real order: ₹{real_min_gmv:,.2f}.'),
  dict(issue='Cancelled orders', rows=cancelled_raw, detail=f'{n(cancelled)} after duplicates and tests', fix='Leave out',
       proof=f'The questions ask for delivered orders. Cancelled rows with a delivery time: {cancelled_timed} of {n(cancelled_raw)}.')]

cols = [c for c in con.execute("select * exclude (rn) from raw limit 0").df().columns]
blanks = dict(zip(cols, one('select ' + ', '.join(f"count(*) filter (where coalesce(trim({c}), '') = '')" for c in cols) + ' from raw')))
sn_total, sn_empty = one("select count(*), count(*) filter (where n = 0) from store_nights")
checks = [   # (what was checked, rows found, note)
  ('Missing values in delivered orders', one("select count(*) from raw where status = 'DELIVERED' and (" + ' or '.join(f"coalesce(trim({c}), '') = ''" for c in cols if c != 'promo_code') + ")")[0],
   'Blank cells in all raw rows: ' + ', '.join(f'{c} {n(v)}' for c, v in blanks.items() if v) + '. A blank promo_code means no promo was used.'),
  ('Unknown stores', one("select count(*) from raw where store_id not in (select store_id from stores)")[0], None),
  ('Unknown riders', one("select count(*) from raw where rider_id not in (select rider_id from riders)")[0], None),
  ('Unknown customers', one(f"select count(*) from raw where customer_id not in (select customer_id from customers) and customer_id <> '{test_id}'")[0], f'Not counting {test_id}, the test customer.'),
  ('Orders before the customer signed up', one("select count(*) from dedup d join customers c using (customer_id) where d.ts::date < c.signup_date::date")[0], None),
  ('Discounts above 15% of GMV or ₹75', one("select count(*) from dedup where not is_test and status <> 'REFUNDED' and discount > least(75, 0.15*gmv) + 0.01")[0], 'Allowing one paisa for rounding. Real orders only.'),
  ('Night orders at stores not open at night', one("select count(*) from orders o join stores s using (store_id) where o.is_night and not s.night_enabled")[0], None),
  ('Store-nights with no orders', sn_empty, f'Out of {n(sn_total)} (16 stores × 56 nights).'),
  ('Customers in both experiment groups', one("select count(*) from (select customer_id from assignment group by 1 having count(distinct grp) > 1)")[0], None)]

out = dict(funnel=[dict(step=s, rows=r) for s, r in funnel], removed=dict(duplicates=raw-dedup, tests=dedup-no_test, refund_rows=refunds, cancelled=cancelled),
           issues=issues, clean=[dict(check=c, rows=r, note=t) for c, r, t in checks])
json.dump(out, open('outputs/dq.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)
print(' -> '.join(f'{s} {n(r)}' for s, r in funnel))
for i in issues: print(f"{i['issue']:17s} {n(i['rows']):>8s}  ({i['detail']})  {i['proof']}")
for c, r, t in checks: print(f'clean: {c}: {r}')
