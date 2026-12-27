-- 03_questions.sql : the 12 business questions (run after 01 + 02). Named blocks, parsed by run_all.py.
-- name: q01_delivered_orders_all_16_weeks
SELECT count(*) AS delivered_orders FROM orders;
-- name: q02_net_gmv_by_city_since_launch
SELECT city, round(sum(gmv),2) AS gmv, round(sum(refund_amt),2) AS refunds, round(sum(gmv)-sum(refund_amt),2) AS net_gmv,
       rank() OVER (ORDER BY sum(gmv)-sum(refund_amt) DESC) AS rnk
FROM order_margin WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- name: q03_night_share_of_orders_since_launch
SELECT round(100.0*avg(is_night::int),2) AS night_share_pct, count(*) AS orders FROM order_margin WHERE since_launch;
-- name: q04_aov_night_vs_day_since_launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(gmv),2) AS aov_gmv, count(*) n FROM order_margin WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- name: q05_on_time_pct_since_launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*avg(on_time::int),2) AS on_time_pct FROM order_margin WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- name: q06_cm_per_order_since_launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(net_revenue),2) AS net_rev, round(avg(rider_cost),2) AS rider, round(avg(packaging_cost),2) AS packaging,
       round(avg(store_cost_alloc),2) AS night_store, round(avg(cm),2) AS cm_per_order, round(sum(cm),0) AS total_cm
FROM order_margin WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- name: q07_cm_per_night_order_by_city
SELECT city, round(avg(cm),2) AS cm_per_night_order, count(*) AS night_orders, round(avg(store_cost_alloc),2) AS store_cost_per_order
FROM order_margin WHERE since_launch AND is_night GROUP BY city ORDER BY cm_per_night_order;
-- name: q08_night_repeat_rate
SELECT count(*) AS night_customers, sum((n>=2)::int) AS repeaters, round(100.0*avg((n>=2)::int),2) AS repeat_rate_pct
FROM (SELECT customer_id, count(*) n FROM orders WHERE is_night AND since_launch GROUP BY 1);
-- name: q09_refund_rate_pct_of_gmv
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*sum(refund_amt)/sum(gmv),2) AS refund_rate_pct, round(sum(refund_amt),0) AS refunded_gmv, round(sum(gmv),0) AS gmv
FROM order_margin WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- name: q10_duplicate_rows_removed
SELECT (SELECT count(*) FROM s2) - (SELECT count(*) FROM s3) AS duplicate_rows_removed;
-- name: q11_raw_rows_utc
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- name: q12_night_orders_per_assigned_user
SELECT e.experiment_group, count(DISTINCT e.customer_id) AS assigned_users, count(o.order_id) AS night_orders,
       round(count(o.order_id)*1.0/count(DISTINCT e.customer_id),4) AS night_orders_per_user
FROM read_csv('data_raw/experiment_assignment.csv', header=true) e
LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.is_night AND o.since_launch
GROUP BY 1 ORDER BY 1;
