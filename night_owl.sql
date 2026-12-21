-- Zippto Night Owl (DuckDB). Run through analysis.py, or replace ${DATA} with your data folder.

-- ========== CLEANING ==========
create or replace table raw as select row_number() over () rn, * from read_csv('${DATA}/orders.csv', all_varchar=true);
create or replace table stores as select * from read_csv('${DATA}/stores.csv');
create or replace table customers as select * from read_csv('${DATA}/customers.csv');
create or replace table assignment as select customer_id, experiment_group grp from read_csv('${DATA}/experiment_assignment.csv');
create or replace table rider_cost as select hour::int hr, rider_cost_per_order::double rider from read_csv('${DATA}/cost_rider_by_hour.csv');
create or replace table cost as select * from read_json('${DATA}/cost_sheet.json');

-- types, city spellings, UTC -> IST (every 'Z' stamp is UTC, +330 min)
create or replace table typed as
select rn, order_id, customer_id, store_id, status, promo_code, is_test='True' is_test, created_at like '%Z' was_utc,
  case lower(trim(city)) when 'bangalore' then 'Bengaluru' when 'blr' then 'Bengaluru' when 'bengaluru' then 'Bengaluru'
    when 'bombay' then 'Mumbai' when 'mumbai' then 'Mumbai' when 'gurgaon' then 'Gurugram' when 'gurugram' then 'Gurugram'
    when 'hyd' then 'Hyderabad' when 'hyderabad' then 'Hyderabad' end city,
  replace(rtrim(created_at,'Z'),'T',' ')::timestamp + case when created_at like '%Z' then interval 330 minute else interval 0 minute end ts,
  gmv::double gmv, discount::double discount, delivery_fee::double fee, promised_minutes::int promised, delivered_minutes::double delivered
from raw;

-- duplicates: one row per order_id (exact-row matching would find only 1,133 of 3,702)
create or replace table dedup as select * from typed qualify row_number() over (partition by order_id order by rn) = 1;

-- fact table: delivered, non-test orders. Refund rows are '<order_id>-R', stamped 6h later, so join on the ID, never on time.
create or replace table orders as
select d.* exclude (rn, status, is_test), hour(d.ts) hr, d.ts::date dt, hour(d.ts) < 4 is_night, d.ts >= timestamp '2026-09-28' post,
  date_diff('day', date '2026-08-03', d.ts::date)//7 + 1 wk, a.grp, coalesce(-r.gmv,0) refund, rc.rider rider_cost, c.packaging_cost_per_order packaging,
  c.gross_margin_on_goods*(d.gmv-d.discount) + d.fee net_rev,
  c.gross_margin_on_goods*(d.gmv-d.discount) + d.fee - rc.rider - c.packaging_cost_per_order cm_var   -- before night store cost
from dedup d cross join cost c join rider_cost rc on rc.hr = hour(d.ts) left join assignment a using (customer_id)
left join dedup r on r.order_id = d.order_id||'-R'
where d.status='DELIVERED' and not d.is_test;

-- every night-enabled store x every night since launch, whether or not it had orders
create or replace table store_nights as
select s.store_id, s.city, t.dt::date dt, c.night_store_cost_per_store_per_night_inr store_cost,
  (select count(*) from orders o where o.is_night and o.store_id=s.store_id and o.dt=t.dt::date) n
from stores s cross join cost c cross join (select unnest(generate_series(date '2026-09-28', date '2026-11-22', interval 1 day)) dt) t
where s.night_enabled;

-- M2: margin build-up per order since launch, by city and hour band (no orders exist 04:00-06:00)
create or replace view unit_econ as
with s as (select city, sum(store_cost) sc from store_nights group by 1)
select city, case when hr<4 then '00-04 night' when hr<12 then '06-12' when hr<18 then '12-18' when hr<22 then '18-22' else '22-24' end band, count(*) orders,
  round(avg(gmv),2) gmv, round(avg(discount),2) discount, round(avg(net_rev),2) net_rev, round(avg(rider_cost),2) rider, round(avg(packaging),2) packaging,
  round(avg(cm_var),2) cm_before_store, round(if(any_value(is_night), any_value(sc)/count(*), 0),2) store, round(avg(cm_var)-if(any_value(is_night), any_value(sc)/count(*), 0),2) cm
from orders join s using (city) where post group by 1,2 order by 2,1;

-- ========== THE 12 QUESTIONS ==========
-- Q1: Delivered orders after cleaning (16 weeks)
select count(*) orders from orders;
-- Q2: Net GMV by city since launch, ranked
select city, round(sum(gmv)-sum(refund)) net_gmv from orders where post group by 1 order by 2 desc;
-- Q3: Night share of orders since launch (%)
select round(100*avg(is_night::int),2) night_share_pct from orders where post;
-- Q4: AOV (GMV), night and day
select if(is_night,'night','day') period, round(avg(gmv),2) aov from orders where post group by 1 order by 1 desc;
-- Q5: On-time %, night and day
select if(is_night,'night','day') period, round(100*avg((delivered<=promised)::int),2) on_time_pct from orders where post group by 1 order by 1 desc;
-- Q6: Contribution margin per order, night and day
select if(is_night,'night','day') period, round((sum(cm_var) - if(is_night,(select sum(store_cost) from store_nights),0))/count(*),2) cm_per_order from orders where post group by is_night order by 1 desc;
-- Q7: City with the most negative margin per night order
select city, round((sum(cm_var) - (select sum(store_cost) from store_nights s where s.city=o.city))/count(*),2) cm_per_order from orders o where post and is_night group by 1 order by 2;
-- Q8: Night repeat rate (%)
select round(100*avg((n>=2)::int),2) repeat_pct, count(*) night_customers from (select customer_id, count(*) n from orders where post and is_night group by 1);
-- Q9: Refund rate (% of GMV), night and day
select if(is_night,'night','day') period, round(100*sum(refund)/sum(gmv),2) refund_pct from orders where post group by 1 order by 1 desc;
-- Q10: Duplicate order rows removed
select count(*) - count(distinct order_id) duplicate_rows from raw;
-- Q11: Raw rows stamped in UTC
select count(*) utc_rows from raw where created_at like '%Z';
-- Q12: Night orders per assigned user and lift
with g as (select grp, count(*) users, (select count(*) from orders o where o.is_night and o.post and o.grp=a.grp) n from assignment a group by 1)
select round(max(n/users) filter (where grp='free_delivery'),4) free_delivery, round(max(n/users) filter (where grp='control'),4) control,
  round(100*(max(n/users) filter (where grp='free_delivery')/max(n/users) filter (where grp='control')-1),2) lift_pct from g;
