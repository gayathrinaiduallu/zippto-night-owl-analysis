# The 12 questions: answers with queries

Definitions: night = 00:00-04:00 IST; since launch = on/after 28 Sep 2026 IST; cleaned delivered orders (see `sql/01_clean.sql`); costs from `cost_sheet.json` / `cost_rider_by_hour.csv`. Queries run in DuckDB after `sql/01_clean.sql` and `sql/02_margin.sql`.

## q01_delivered_orders_all_16_weeks

```sql
SELECT count(*) AS delivered_orders FROM orders;
```

Result:

```json
[
 {
  "delivered_orders": 316981
 }
]
```

## q02_net_gmv_by_city_since_launch

```sql
SELECT city, round(sum(gmv),2) AS gmv, round(sum(refund_amt),2) AS refunds, round(sum(gmv)-sum(refund_amt),2) AS net_gmv,
       rank() OVER (ORDER BY sum(gmv)-sum(refund_amt) DESC) AS rnk
FROM order_margin WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

Result:

```json
[
 {
  "city": "Bengaluru",
  "gmv": 32768928.7,
  "refunds": 645156.96,
  "net_gmv": 32123771.74,
  "rnk": 1
 },
 {
  "city": "Mumbai",
  "gmv": 29750190.0,
  "refunds": 586162.51,
  "net_gmv": 29164027.49,
  "rnk": 2
 },
 {
  "city": "Gurugram",
  "gmv": 17351666.92,
  "refunds": 334294.26,
  "net_gmv": 17017372.66,
  "rnk": 3
 },
 {
  "city": "Hyderabad",
  "gmv": 17133019.82,
  "refunds": 317167.3,
  "net_gmv": 16815852.52,
  "rnk": 4
 }
]
```

## q03_night_share_of_orders_since_launch

```sql
SELECT round(100.0*avg(is_night::int),2) AS night_share_pct, count(*) AS orders FROM order_margin WHERE since_launch;
```

Result:

```json
[
 {
  "night_share_pct": 16.89,
  "orders": 173726
 }
]
```

## q04_aov_night_vs_day_since_launch

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(gmv),2) AS aov_gmv, count(*) n FROM order_margin WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

Result:

```json
[
 {
  "period": "night",
  "aov_gmv": 475.08,
  "n": 29343
 },
 {
  "period": "day",
  "aov_gmv": 575.3,
  "n": 144383
 }
]
```

## q05_on_time_pct_since_launch

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*avg(on_time::int),2) AS on_time_pct FROM order_margin WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

Result:

```json
[
 {
  "period": "night",
  "on_time_pct": 80.31
 },
 {
  "period": "day",
  "on_time_pct": 66.58
 }
]
```

## q06_cm_per_order_since_launch

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(net_revenue),2) AS net_rev, round(avg(rider_cost),2) AS rider, round(avg(packaging_cost),2) AS packaging,
       round(avg(store_cost_alloc),2) AS night_store, round(avg(cm),2) AS cm_per_order, round(sum(cm),0) AS total_cm
FROM order_margin WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

Result:

```json
[
 {
  "period": "night",
  "net_rev": 113.71,
  "rider": 58.0,
  "packaging": 7.0,
  "night_store": 70.23,
  "cm_per_order": -21.52,
  "total_cm": -631513.0
 },
 {
  "period": "day",
  "net_rev": 138.99,
  "rider": 34.81,
  "packaging": 7.0,
  "night_store": 0.0,
  "cm_per_order": 97.17,
  "total_cm": 14030314.0
 }
]
```

## q07_cm_per_night_order_by_city

```sql
SELECT city, round(avg(cm),2) AS cm_per_night_order, count(*) AS night_orders, round(avg(store_cost_alloc),2) AS store_cost_per_order
FROM order_margin WHERE since_launch AND is_night GROUP BY city ORDER BY cm_per_night_order;
```

Result:

```json
[
 {
  "city": "Hyderabad",
  "cm_per_night_order": -52.14,
  "night_orders": 5061,
  "store_cost_per_order": 101.8
 },
 {
  "city": "Gurugram",
  "cm_per_night_order": -50.65,
  "night_orders": 5239,
  "store_cost_per_order": 98.34
 },
 {
  "city": "Mumbai",
  "cm_per_night_order": -9.41,
  "night_orders": 8973,
  "store_cost_per_order": 57.42
 },
 {
  "city": "Bengaluru",
  "cm_per_night_order": -1.77,
  "night_orders": 10070,
  "store_cost_per_order": 51.16
 }
]
```

## q08_night_repeat_rate

```sql
SELECT count(*) AS night_customers, sum((n>=2)::int) AS repeaters, round(100.0*avg((n>=2)::int),2) AS repeat_rate_pct
FROM (SELECT customer_id, count(*) n FROM orders WHERE is_night AND since_launch GROUP BY 1);
```

Result:

```json
[
 {
  "night_customers": 8968,
  "repeaters": 7687.0,
  "repeat_rate_pct": 85.72
 }
]
```

## q09_refund_rate_pct_of_gmv

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*sum(refund_amt)/sum(gmv),2) AS refund_rate_pct, round(sum(refund_amt),0) AS refunded_gmv, round(sum(gmv),0) AS gmv
FROM order_margin WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

Result:

```json
[
 {
  "period": "night",
  "refund_rate_pct": 2.72,
  "refunded_gmv": 378998.0,
  "gmv": 13940154.0
 },
 {
  "period": "day",
  "refund_rate_pct": 1.81,
  "refunded_gmv": 1503783.0,
  "gmv": 83063651.0
 }
]
```

## q10_duplicate_rows_removed

```sql
SELECT (SELECT count(*) FROM s2) - (SELECT count(*) FROM s3) AS duplicate_rows_removed;
```

Result:

```json
[
 {
  "duplicate_rows_removed": 3702
 }
]
```

## q11_raw_rows_utc

```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```

Result:

```json
[
 {
  "utc_rows": 102224
 }
]
```

## q12_night_orders_per_assigned_user

```sql
SELECT e.experiment_group, count(DISTINCT e.customer_id) AS assigned_users, count(o.order_id) AS night_orders,
       round(count(o.order_id)*1.0/count(DISTINCT e.customer_id),4) AS night_orders_per_user
FROM read_csv('data_raw/experiment_assignment.csv', header=true) e
LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.is_night AND o.since_launch
GROUP BY 1 ORDER BY 1;
```

Result:

```json
[
 {
  "experiment_group": "control",
  "assigned_users": 20902,
  "night_orders": 13589,
  "night_orders_per_user": 0.6501
 },
 {
  "experiment_group": "free_delivery",
  "assigned_users": 21098,
  "night_orders": 15754,
  "night_orders_per_user": 0.7467
 }
]
```
