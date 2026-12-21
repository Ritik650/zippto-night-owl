# Answer table

## Q1. Delivered orders after cleaning (16 weeks)

|orders|
|---|
|316,981|

```sql
select count(*) orders from orders;
```

## Q2. Net GMV by city since launch, ranked

|city|net_gmv|
|---|---|
|Bengaluru|32,123,772|
|Mumbai|29,164,027|
|Gurugram|17,017,373|
|Hyderabad|16,815,853|

```sql
select city, round(sum(gmv)-sum(refund)) net_gmv from orders where post group by 1 order by 2 desc;
```

## Q3. Night share of orders since launch (%)

|night_share_pct|
|---|
|16.89|

```sql
select round(100*avg(is_night::int),2) night_share_pct from orders where post;
```

## Q4. AOV (GMV), night and day

|period|aov|
|---|---|
|night|475.08|
|day|575.3|

```sql
select if(is_night,'night','day') period, round(avg(gmv),2) aov from orders where post group by 1 order by 1 desc;
```

## Q5. On-time %, night and day

|period|on_time_pct|
|---|---|
|night|80.31|
|day|66.58|

```sql
select if(is_night,'night','day') period, round(100*avg((delivered<=promised)::int),2) on_time_pct from orders where post group by 1 order by 1 desc;
```

## Q6. Contribution margin per order, night and day

|period|cm_per_order|
|---|---|
|night|-21.52|
|day|97.17|

```sql
select if(is_night,'night','day') period, round((sum(cm_var) - if(is_night,(select sum(store_cost) from store_nights),0))/count(*),2) cm_per_order from orders where post group by is_night order by 1 desc;
```

## Q7. City with the most negative margin per night order

|city|cm_per_order|
|---|---|
|Hyderabad|-52.14|
|Gurugram|-50.65|
|Mumbai|-9.41|
|Bengaluru|-1.77|

```sql
select city, round((sum(cm_var) - (select sum(store_cost) from store_nights s where s.city=o.city))/count(*),2) cm_per_order from orders o where post and is_night group by 1 order by 2;
```

## Q8. Night repeat rate (%)

|repeat_pct|night_customers|
|---|---|
|85.72|8,968|

```sql
select round(100*avg((n>=2)::int),2) repeat_pct, count(*) night_customers from (select customer_id, count(*) n from orders where post and is_night group by 1);
```

## Q9. Refund rate (% of GMV), night and day

|period|refund_pct|
|---|---|
|night|2.72|
|day|1.81|

```sql
select if(is_night,'night','day') period, round(100*sum(refund)/sum(gmv),2) refund_pct from orders where post group by 1 order by 1 desc;
```

## Q10. Duplicate order rows removed

|duplicate_rows|
|---|
|3,702|

```sql
select count(*) - count(distinct order_id) duplicate_rows from raw;
```

## Q11. Raw rows stamped in UTC

|utc_rows|
|---|
|102,224|

```sql
select count(*) utc_rows from raw where created_at like '%Z';
```

## Q12. Night orders per assigned user and lift

|free_delivery|control|lift_pct|
|---|---|---|
|0.7467|0.6501|14.85|

```sql
with g as (select grp, count(*) users, (select count(*) from orders o where o.is_night and o.post and o.grp=a.grp) n from assignment a group by 1)
select round(max(n/users) filter (where grp='free_delivery'),4) free_delivery, round(max(n/users) filter (where grp='control'),4) control,
  round(100*(max(n/users) filter (where grp='free_delivery')/max(n/users) filter (where grp='control')-1),2) lift_pct from g;
```

## M2. Margin build-up per order, by hour band and city (view `unit_econ`)

|city|band|orders|gmv|discount|net_rev|rider|packaging|cm_before_store|store|cm|
|---|---|---|---|---|---|---|---|---|---|---|
|Bengaluru|00-04 night|10,070|477.32|10.74|114.39|58.0|7.0|49.39|51.16|-1.77|
|Gurugram|00-04 night|5,239|471.39|10.92|112.68|58.0|7.0|47.68|98.34|-50.65|
|Hyderabad|00-04 night|5,061|478.21|11.08|114.65|58.0|7.0|49.65|101.8|-52.14|
|Mumbai|00-04 night|8,973|472.94|10.77|113.01|58.0|7.0|48.01|57.42|-9.41|
|Bengaluru|06-12|10,267|573.55|11.27|138.7|34.0|7.0|97.7|0.0|97.7|
|Gurugram|06-12|5,413|575.99|11.79|139.12|34.0|7.0|98.12|0.0|98.12|
|Hyderabad|06-12|5,523|570.68|11.85|137.94|34.0|7.0|96.94|0.0|96.94|
|Mumbai|06-12|9,342|573.71|11.81|138.62|34.0|7.0|97.62|0.0|97.62|
|Bengaluru|12-18|16,608|579.72|11.86|139.93|34.0|7.0|98.93|0.0|98.93|
|Gurugram|12-18|8,958|579.61|12.07|139.86|34.0|7.0|98.86|0.0|98.86|
|Hyderabad|12-18|8,818|574.43|11.5|138.84|34.0|7.0|97.84|0.0|97.84|
|Mumbai|12-18|15,250|574.81|11.49|138.93|34.0|7.0|97.93|0.0|97.93|
|Bengaluru|18-22|16,847|570.9|11.71|138.02|34.0|7.0|97.02|0.0|97.02|
|Gurugram|18-22|8,788|576.74|11.98|139.25|34.0|7.0|98.25|0.0|98.25|
|Hyderabad|18-22|8,684|576.82|12.1|139.24|34.0|7.0|98.24|0.0|98.24|
|Mumbai|18-22|15,229|575.53|11.58|139.07|34.0|7.0|98.07|0.0|98.07|
|Bengaluru|22-24|4,957|570.44|12.02|137.85|42.0|7.0|88.85|0.0|88.85|
|Gurugram|22-24|2,611|575.9|11.07|139.26|42.0|7.0|90.26|0.0|90.26|
|Hyderabad|22-24|2,556|581.59|11.73|140.37|42.0|7.0|91.37|0.0|91.37|
|Mumbai|22-24|4,532|577.3|11.82|139.41|42.0|7.0|90.41|0.0|90.41|
