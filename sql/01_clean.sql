-- 01_clean.sql : raw -> clean orders (DuckDB dialect)
-- Order of operations matters for the before/after counts in the DQ log.

CREATE OR REPLACE TABLE raw AS
SELECT *, row_number() OVER () AS raw_row FROM read_csv('data_raw/orders.csv', header=true, types={'created_at':'VARCHAR','promo_code':'VARCHAR'});

-- Step 1: timestamps. legacy_pos rows are stamped in UTC (suffix 'Z'); app rows are IST.
CREATE OR REPLACE TABLE s1 AS
SELECT *,
  source_system = 'legacy_pos' AS was_utc,
  CASE WHEN source_system = 'legacy_pos'
       THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
       ELSE CAST(created_at AS TIMESTAMP) END AS ts_ist
FROM raw;

-- Step 2: city spellings -> 4 canonical cities
CREATE OR REPLACE TABLE s2 AS
SELECT *,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city_clean
FROM s1;

-- Step 3: duplicates. Same order_id logged by both app and legacy_pos (identical after tz fix).
-- Keep the app copy (IST native, canonical). Done BEFORE test removal so the count is the raw-row duplicate count.
CREATE OR REPLACE TABLE s3 AS
SELECT * EXCLUDE (rn) FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY (source_system='app') DESC, raw_row) AS rn FROM s2
) WHERE rn = 1;

-- Step 4: test orders (is_test flag, customer C_TEST_QA, T-prefixed ids)
CREATE OR REPLACE TABLE s4 AS SELECT * FROM s3 WHERE NOT is_test;

-- Final tables
CREATE OR REPLACE TABLE orders_all AS
SELECT order_id, customer_id, store_id, rider_id, city_clean AS city, ts_ist,
       CAST(ts_ist AS DATE) AS d, hour(ts_ist) AS hr,
       hour(ts_ist) < 4 AS is_night,
       ts_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
       status, gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes,
       delivered_minutes <= promised_minutes AS on_time
FROM s4;

-- delivered orders only (order grain)
CREATE OR REPLACE TABLE orders AS SELECT * FROM orders_all WHERE status = 'DELIVERED';

-- refunds: negative rows, order_id = '<orig>-R'. Attribute to the ORIGINAL order's time/city.
CREATE OR REPLACE TABLE refunds AS
SELECT replace(order_id,'-R','') AS order_id, -gmv AS refund_amt
FROM orders_all WHERE status = 'REFUNDED';
