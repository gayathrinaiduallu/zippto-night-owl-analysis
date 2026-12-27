-- 02_margin.sql : order-level contribution margin (run after 01_clean.sql)
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv('data_raw/cost_rider_by_hour.csv', header=true);
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('data_raw/stores.csv', header=true);

-- Night store cost pool: every night-enabled store x every night since launch (even with zero orders)
CREATE OR REPLACE TABLE night_span AS
SELECT min(d) AS first_d, max(d) AS last_d, count(DISTINCT d) AS n_nights
FROM orders WHERE is_night AND since_launch;

CREATE OR REPLACE TABLE store_night_cost AS
SELECT s.city, count(*) AS n_stores, count(*) * n.n_nights * 2300.0 AS city_night_cost
FROM stores s, night_span n WHERE s.night_enabled GROUP BY s.city, n.n_nights;

CREATE OR REPLACE TABLE order_margin AS
SELECT o.*,
  CASE WHEN hr < 4 THEN 'Night 00-04' WHEN hr < 12 THEN 'Morning 06-12'
       WHEN hr < 17 THEN 'Afternoon 12-17' WHEN hr < 21 THEN 'Evening 17-21' ELSE 'Late 21-24' END AS hour_band,
  coalesce(r.refund_amt, 0) AS refund_amt,
  0.22 * (gmv - discount) + delivery_fee AS net_revenue,
  rc.rider_cost_per_order AS rider_cost,
  7.0 AS packaging_cost,
  CASE WHEN o.is_night AND o.since_launch
       THEN snc.city_night_cost / count(*) OVER (PARTITION BY o.city, o.is_night, o.since_launch)
       ELSE 0 END AS store_cost_alloc
FROM orders o
LEFT JOIN refunds r USING (order_id)
JOIN rider_cost rc ON rc.hour = o.hr
LEFT JOIN store_night_cost snc ON snc.city = o.city;

ALTER TABLE order_margin ADD COLUMN cm DOUBLE;
UPDATE order_margin SET cm = net_revenue - rider_cost - packaging_cost - store_cost_alloc;
