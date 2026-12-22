"""python -m pipeline.build  -> unpacks data/*night_owl*.zip into data/raw, then writes data/orders.parquet, data/store_nights.parquet and outputs/arm_city.json (everything the dashboard reads)."""
import json, zipfile, duckdb
from pathlib import Path
RAW = Path('data/raw'); Path('outputs').mkdir(exist_ok=True)
if not (RAW/'orders.csv').exists():
    z = sorted(Path('data').glob('*night_owl*.zip')); assert z, 'Put the dataset zip in data/ first'
    zipfile.ZipFile(z[-1]).extractall(RAW)
con = duckdb.connect()
con.execute(open('sql/night_owl.sql', encoding='utf8').read().replace('${DATA}', RAW.as_posix()).split('-- ========== THE 12')[0])
con.execute("""copy (select *, case when hr<4 then 'Night 00-04' when hr<12 then 'Morning 06-12' when hr<18 then 'Afternoon 12-18' when hr<22 then 'Evening 18-22' else 'Late 22-24' end band,
  if(is_night and post, 2300.0/count(*) over (partition by store_id, dt, is_night), 0) store_alloc   -- each store-night's 2,300 spread over its own orders, so any filter still adds up
  from orders order by ts, order_id) to 'data/orders.parquet' (format parquet, compression zstd)""")
con.execute("copy (select * from store_nights order by store_id, dt) to 'data/store_nights.parquet' (format parquet, compression zstd)")
arms = con.execute("""with u as (select a.customer_id, a.grp, c.city, count(o.order_id) n, coalesce(sum(o.cm_var),0) cm, coalesce(sum(o.cm_var-o.refund),0) cm_ref
  from assignment a join customers c using (customer_id) left join (select * from orders where is_night and post) o using (customer_id) group by all)
  select city, grp, count(*) users, sum(count(*)) over (partition by city) city_users, avg(n) orders_pu, avg(cm) cm_pu, stddev(cm)/sqrt(count(*)) cm_se, avg(cm_ref) cm_ref_pu, stddev(cm_ref)/sqrt(count(*)) cm_ref_se
  from u group by city, grp order by 1, 2""").df()
json.dump(json.loads(arms.to_json(orient='records')), open('outputs/arm_city.json', 'w'), indent=1)
print('built', con.execute("select count(*) from 'data/orders.parquet'").fetchone()[0], 'orders')
