# Zippto Night Owl: are late-night orders making or losing money?

A data analysis of Zippto's midnight-to-4 AM delivery launch and its free-delivery experiment. Zippto is a 10-minute grocery app that launched night delivery in 4 cities 8 weeks ago and waived the delivery fee for a random half of its users. The CFO believes nights burn cash; Growth believes they build a habit. This repository settles the question using about 340,000 raw orders over 16 weeks, a cost sheet, and an experiment assignment file.

---

## Contents

1. [What is in this repository](#1-what-is-in-this-repository)
2. [Headline result and recommendation](#2-headline-result-and-recommendation)
3. [Data, files and definitions](#3-data-files-and-definitions)
4. [Data quality (M1)](#4-data-quality-m1)
5. [Unit economics (M2)](#5-unit-economics-m2)
6. [The 12 business questions (M3)](#6-the-12-business-questions-m3)
7. [Experiment readout (M4)](#7-experiment-readout-m4)
8. [Store-level economics and scenarios](#8-store-level-economics-and-scenarios)
9. [Dashboard (M5)](#9-dashboard-m5)
10. [Bonus analyses](#10-bonus-analyses)
11. [Repository structure](#11-repository-structure)
12. [How to reproduce](#12-how-to-reproduce)
13. [Assumptions and limitations](#13-assumptions-and-limitations)

---

## 1. What is in this repository

| Requirement | Where to find it |
|---|---|
| M1 Data quality (issues, rows affected, fixes, before and after) | Section 4, `sql/01_clean.sql`, `run_cleaning_log.py`, `outputs/data_quality_log.json` |
| M2 Unit economics by hour band and city | Section 5, `sql/02_margin.sql` |
| M3 The 12 questions with queries | Section 6, `sql/03_questions.sql`, `ANSWERS.md` |
| M4 Experiment readout | Section 7, `experiment.py`, `outputs/experiment.json` |
| M5 Dashboard | Section 9, `dashboard/app.py` |
| M6 CFO memo (1 page) | `report/Zippto_Night_Owl_Report.pdf`, page 1 |
| M7 AI judgment | `report/Zippto_Night_Owl_Report.pdf`, section 7 |
| Bonus: day-order halo, 4-week forecast | Section 10, `bonus.py` |

---

## 2. Headline result and recommendation

**Decision: do not scale nights as they stand.**

1. End the free-delivery waiver now.
2. Pause night service in Hyderabad and Gurugram.
3. Keep Bengaluru and Mumbai on a 4-week probation. A city stays only if its night margin after store cost is at or above zero.

| Finding | Number |
|---|---|
| Night margin per order (after store cost) | **-Rs 21.5** (day orders: **+Rs 97.2**) |
| Night margin per order before store cost | +Rs 48.7 (net revenue 113.7, minus rider 58 and packaging 7) |
| Fixed night store cost since launch | Rs 20.6 lakh (Rs 2,300 x 16 stores x 56 nights) |
| Total night margin after store cost | **-Rs 6.3 lakh** over 8 weeks |
| Free delivery: night orders per user | **+14.9%** (95% CI 10.2% to 20.0%) |
| Free delivery: conversion | +0.4 pp (CI -0.4 to +1.1), not significant |
| Free delivery: night AOV | +1 Rs (CI -4 to +6), not significant |
| Free delivery: margin per assigned user | **-12.5 Rs** (CI -14.2 to -10.8) |
| Novelty effect | Lift fades from about +37% (week 9) to about 0% (week 16) |
| Do night users order more by day? | No (difference-in-differences -0.008 orders a week, CI -0.019 to +0.002) |

**Why.** Every night order earns money, but the 16 night stores are too quiet to cover their fixed cost. A store needs about 47 orders a night to break even; Bengaluru stores do 44 to 46, Mumbai 39 to 41, and Hyderabad and Gurugram only 22 to 24. Free delivery lifts order frequency among existing night users for a few weeks, then the effect disappears while the fee revenue stays lost. Night customers show no extra daytime habit, so there is no evidence that nights build loyalty that pays for itself.

**What the decision is worth.** If the fee returns and only Bengaluru and Mumbai stay open, night margin after store cost moves from about -Rs 6.3 lakh to about +Rs 0.7 lakh per 8 weeks. This assumes every user behaves like the control group (see section 8).

---

## 3. Data, files and definitions

### Source files

These are not stored in the repository. To rerun the analysis, place them in a folder named `data_raw/`.

| File | Contents |
|---|---|
| `orders.csv` | About 340,000 rows: order_id, customer_id, store_id, rider_id, city, created_at, source_system (`app` or `legacy_pos`), status, gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test |
| `customers.csv` | Customer attributes including city and signup date |
| `stores.csv` | Store list with city and whether night service is enabled (16 night stores, 4 per city) |
| `riders.csv` | Rider list |
| `experiment_assignment.csv` | 42,000 customers assigned to `free_delivery` or `control` at launch |
| `cost_rider_by_hour.csv` | Rider cost per order by hour of day |
| `cost_sheet.json` | Net revenue rate (22%), packaging (Rs 7), night store cost (Rs 2,300 per store per night) |
| `questions.md` | The 12 business questions |

### Definitions used throughout

| Term | Definition |
|---|---|
| Night | 00:00 to 04:00 IST (hour below 4) |
| Since launch | On or after 28 Sep 2026 IST (week 9 of the data) |
| Night span | 56 nights, 28 Sep to 22 Nov |
| Delivered order | `status = DELIVERED` after cleaning |
| Net revenue | 22% x (GMV - discount) + delivery fee |
| Contribution margin (CM) | Net revenue - rider cost (by hour) - packaging (Rs 7) - night store cost |
| Night store cost | Rs 2,300 per night-enabled store per night, for all 56 nights, spread across that city's night orders. Store-nights with no orders still count |
| Refund | Negative row whose order_id ends in `-R`, attributed to the original order's time and city |
| On-time | `delivered_minutes <= promised_minutes` |
| Repeat rate (night) | Share of night customers with 2 or more night orders since launch |
| Hour bands | Night 00-04, Morning 06-12, Afternoon 12-17, Evening 17-21, Late 21-24 |

---

## 4. Data quality (M1)

### Issues found, rows affected and fixes

| Issue | Rows affected | Fix | Before to after |
|---|---|---|---|
| Duplicate `order_id` rows | 3,702 (1,547 logged by both app and legacy_pos, 2,155 repeated within one system) | Keep one row per order, prefer the app copy. The pairs match exactly once timestamps are in IST | 340,249 to 336,547 |
| Test orders (`C_TEST_QA` customer, T-prefixed ids) | 917 raw; 900 remain after de-duplication | Removed | 336,547 to 335,647 |
| City spellings (13 variants such as Bombay, BLR, Hyd, Gurgaon, and names with trailing spaces) | 102,359 rows | Lower-case and trim, map to 4 canonical cities. 0 left unmapped | 13 to 4 distinct cities |
| UTC and IST mixed | 102,224 legacy_pos rows (timestamps end in "Z"); 17,710 of them cross the 04:00 night boundary | Add 5 hours 30 minutes to legacy_pos rows | All timestamps in IST |
| Refunds as negative rows | 10,128 raw; 10,005 after de-duplication, all linked to a delivered original | Moved to a separate `refunds` table | Not counted as orders |
| Cancelled orders | 8,661 | Excluded from delivered orders | 316,981 delivered orders |

### Order of operations

The order matters for the counts:

1. Convert timestamps to IST (legacy_pos rows were in UTC).
2. Map city spellings to 4 cities (lower-case and trimmed first).
3. Remove duplicate order_ids (3,702 rows).
4. Remove test orders (900 rows left after step 3).
5. Split status: delivered orders, cancelled orders, and refund rows.

Removing test orders first would give 3,685 duplicates and 917 tests instead. The totals after cleaning are the same.

### Why the UTC fix matters

The night window is only 4 hours, so a 5.5-hour shift moves orders across its edge. Without the fix, 17,710 orders (about 5.6% of delivered orders) would land in the wrong night or day bucket and every night metric would be wrong.

### Checks run after cleaning

- 0 orders with an unmapped city
- 0 duplicate pairs with mismatched timestamps once converted to IST
- Every refund row links to a delivered original order
- No orders recorded between 04:00 and 06:00
- The cleaned data feeds every later number, so all outputs share one definition of an order

The log is produced by `run_cleaning_log.py` into `outputs/data_quality_log.json`.

---

## 5. Unit economics (M2)

### Formula

```
Net revenue  = 0.22 x (GMV - discount) + delivery fee
Margin       = Net revenue - rider cost - packaging (Rs 7) - night store cost
Night store cost per order = (stores in city x 56 nights x Rs 2,300) / night orders in that city
```

### Margin per order since launch

| | Net revenue | Rider | Packaging | Night store | **Margin** |
|---|---|---|---|---|---|
| Night orders | 113.71 | 58.00 | 7.00 | 70.23 | **-21.52** |
| Day orders | 138.99 | 34.81 | 7.00 | 0.00 | **+97.17** |

Rider cost is Rs 58 per night order, Rs 34 for most daytime hours and Rs 42 for 22:00 to 24:00. Night net revenue is lower than day because night AOV is lower (Rs 475 vs Rs 575) and 53.7% of night orders (the free-delivery group) pay no delivery fee.

### Margin per order by hour band (since launch)

| Hour band | Orders | Margin per order (Rs) |
|---|---|---|
| Night 00-04 | 29,343 | -21.5 |
| Morning 06-12 | 30,545 | 97.6 |
| Afternoon 12-17 | 39,435 | 98.9 |
| Evening 17-21 | 48,034 | 97.4 |
| Late 21-24 | 26,369 | 93.8 |

### Margin per night order by city

| City | Night orders | Margin before store cost (Rs) | Store cost (Rs) | Margin after store cost (Rs) | Margin per order before store cost (Rs) |
|---|---|---|---|---|---|
| Bengaluru | 10,070 | 497,384 | 515,200 | -17,816 | 49.4 |
| Gurugram | 5,239 | 249,820 | 515,200 | -265,380 | 47.7 |
| Hyderabad | 5,061 | 251,304 | 515,200 | -263,896 | 49.7 |
| Mumbai | 8,973 | 430,778 | 515,200 | -84,422 | 48.0 |

### Are night orders margin-positive?

Before the fixed store cost, yes: about Rs 48 to 50 per order in every city. After the store cost, no. The loss comes from the Rs 20.6 lakh fixed cost being spread over only 29,343 orders, not from any single order losing money. Night volume by hour: midnight to 1 AM carries 12,281 orders, 1 to 2 AM 8,796, 2 to 3 AM 5,303 and 3 to 4 AM 2,963, while margin before store cost is similar in every night hour (Rs 48 to 49).

### Refund sensitivity

The headline margin follows the question's definition and does not deduct refunds. Night refunds are higher (2.72% of GMV vs 1.81% by day).

| Treatment | Night margin per order | Day margin per order |
|---|---|---|
| Headline (no refund deduction) | -21.5 | +97.2 |
| Deduct 22% of refunded GMV | -24.4 | +94.9 |
| Deduct the full refund | -34.4 | +86.8 |

The conclusion does not change under any treatment.

---

## 6. The 12 business questions (M3)

All answers use cleaned data. Queries are in `sql/03_questions.sql` and printed next to the results in `ANSWERS.md`.

| # | Question | Answer | Query |
|---|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | 316,981 | q01 |
| 2 | Net GMV by city since launch (GMV minus refunds) | Bengaluru Rs 3.21 cr, Mumbai Rs 2.92 cr, Gurugram Rs 1.70 cr, Hyderabad Rs 1.68 cr | q02 |
| 3 | Night share of orders since launch | 16.89% (29,343 of 173,726) | q03 |
| 4 | AOV night / day | Rs 475.08 / Rs 575.30 | q04 |
| 5 | On-time % night / day | 80.31% / 66.58% | q05 |
| 6 | Contribution margin per order night / day | -Rs 21.52 / +Rs 97.17 | q06 |
| 7 | City with the most negative night margin per order | Hyderabad (-Rs 52.14); Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77 | q07 |
| 8 | Night repeat rate | 85.72% (7,687 of 8,968 night customers) | q08 |
| 9 | Refund rate (refunded GMV / GMV) night / day | 2.72% / 1.81% | q09 |
| 10 | Duplicate rows removed | 3,702 | q10 |
| 11 | Raw rows stamped in UTC | 102,224 | q11 |
| 12 | Night orders per assigned user, free vs control | 0.7467 vs 0.6501 (+14.85%) | q12 |

Night orders are on time more often than day orders (80% vs 67%), so service quality is not the problem.

---

## 7. Experiment readout (M4)

### Design

42,000 customers were assigned at launch to **free delivery** (21,098) or **control** (20,902). Free-delivery users pay no delivery fee on night orders; control users pay Rs 25. All outcomes are measured on night orders since launch, per assigned user (not per ordering user), so a user who never orders counts as zero.

### Randomisation checks

| Check | Result | Verdict |
|---|---|---|
| Group sizes (sample-ratio test) | 21,098 vs 20,902, p = 0.34 | Pass |
| City mix | p = 0.49 | Balanced |
| Pre-launch day orders per user | 3.41 vs 3.41, p = 0.83 | Balanced |
| Signup tenure (days) | 253.6 vs 256.6, p = 0.009 | Small imbalance, flagged |
| Fee compliance | Every free-group night order Rs 0 fee; every control night order Rs 25 | Pass |

Because tenure differs slightly, every outcome was also re-estimated with covariate adjustment (tenure, pre-launch orders, city). Results did not change (night orders per user +0.0968, CI 0.067 to 0.126).

### Results

| Metric (night, since launch) | Free delivery | Control | Difference (95% CI) |
|---|---|---|---|
| Conversion (users with 1+ night order) | 21.53% | 21.18% | +0.35 pp (-0.43 to +1.14); p = 0.38 |
| Night orders per assigned user | 0.7467 | 0.6501 | +0.0966 (0.067 to 0.126); lift +14.9% (10.2% to 20.0%) |
| Orders per converting user | 3.47 | 3.07 | +0.40; p < 0.001 |
| Night AOV (Rs, clustered by customer) | 475.5 | 474.5 | +1.0 (-4.2 to +6.2); p = 0.71 |
| Margin per assigned user before store cost (Rs) | 27.82 | 40.30 | -12.48 (-14.16 to -10.80); p < 0.001 |

**Reading.** Free delivery makes existing night users order more often, but it does not bring in a measurable number of new night users and does not change basket size. Every night order in the free group gives up the Rs 25 fee, so margin per user falls by about Rs 12.5, roughly Rs 2.6 lakh across the free group in 8 weeks. The experiment could detect a conversion change of about 1.1 percentage points; the observed +0.4 pp is well below that.

### Novelty effect

Weekly night orders per assigned user:

| Week | Free-delivery group | Control | Lift |
|---|---|---|---|
| 9 | 0.1084 | 0.0794 | +36.6% |
| 10 | 0.1003 | 0.0789 | +27.2% |
| 11 | 0.0954 | 0.0851 | +12.0% |
| 12 | 0.0904 | 0.0790 | +14.4% |
| 13 | 0.0883 | 0.0801 | +10.2% |
| 14 | 0.0917 | 0.0815 | +12.5% |
| 15 | 0.0880 | 0.0819 | +7.5% |
| 16 | 0.0842 | 0.0843 | -0.0% |

The lift averages 22.4% in weeks 9 to 12 and 7.5% in weeks 13 to 16. A group x week interaction confirms the decay (-0.0034 orders per user per week, CI -0.0043 to -0.0025, p < 0.001). The first weeks overstate any long-run effect.

### By city

| City | Users | Free (night orders/user) | Control | Lift | p-value | Margin change per user (Rs) |
|---|---|---|---|---|---|---|
| Bengaluru | 14,374 | 0.7359 | 0.6646 | +10.7% | 0.006 | -12.9 |
| Gurugram | 7,527 | 0.7654 | 0.6280 | +21.9% | <0.001 | -10.4 |
| Hyderabad | 7,458 | 0.7124 | 0.6449 | +10.5% | 0.056 | -14.2 |
| Mumbai | 12,641 | 0.7681 | 0.6503 | +18.1% | <0.001 | -12.3 |

All four cities show the same pattern: more orders, lower margin. Hyderabad's lift is the least certain (p = 0.056). Single-city results should not be over-read because many cuts were examined.

### Could the result be wrong?

- The fade may still be going, so even the 8-week average could overstate the long-run effect.
- Only assigned users were measured; any shift of orders from day to night would appear in day orders per user, and none was seen.
- Many subgroup cuts (city, week) were examined, so individual p-values are not corrected for multiple comparisons.
- A hidden imbalance cannot be fully excluded, although adjusted and unadjusted estimates agree.
- Eight weeks is a short window.

---

## 8. Store-level economics and scenarios

### Why stores matter

Night store cost is fixed at Rs 2,300 per store per night, Rs 128,800 per store over 56 nights. At about Rs 48.7 margin per order before store cost, a store needs about 2,640 orders (47 a night) to break even.

### By city (current state)

| City | Night orders | Margin before store cost (Rs) | Store cost (Rs) | Margin after store cost (Rs) | Margin per order before store cost (Rs) |
|---|---|---|---|---|---|
| Bengaluru | 10,070 | 497,384 | 515,200 | -17,816 | 49.4 |
| Gurugram | 5,239 | 249,820 | 515,200 | -265,380 | 47.7 |
| Hyderabad | 5,061 | 251,304 | 515,200 | -263,896 | 49.7 |
| Mumbai | 8,973 | 430,778 | 515,200 | -84,422 | 48.0 |

### By store

| City | Store | Night orders | Orders per night | Margin after store cost (Rs) |
|---|---|---|---|---|
| Bengaluru | SBEN00 | 2,517 | 44.9 | -5,952 |
| Bengaluru | SBEN01 | 2,588 | 46.2 | 636 |
| Bengaluru | SBEN02 | 2,494 | 44.5 | -6,855 |
| Bengaluru | SBEN03 | 2,471 | 44.1 | -5,644 |
| Gurugram | SGUR00 | 1,269 | 22.7 | -67,416 |
| Gurugram | SGUR01 | 1,340 | 23.9 | -67,436 |
| Gurugram | SGUR02 | 1,308 | 23.4 | -64,234 |
| Gurugram | SGUR03 | 1,322 | 23.6 | -66,291 |
| Hyderabad | SHYD00 | 1,260 | 22.5 | -67,813 |
| Hyderabad | SHYD01 | 1,263 | 22.6 | -66,070 |
| Hyderabad | SHYD02 | 1,240 | 22.1 | -67,020 |
| Hyderabad | SHYD03 | 1,298 | 23.2 | -62,992 |
| Mumbai | SMUM00 | 2,169 | 38.7 | -21,832 |
| Mumbai | SMUM01 | 2,248 | 40.1 | -21,989 |
| Mumbai | SMUM02 | 2,311 | 41.3 | -14,538 |
| Mumbai | SMUM03 | 2,245 | 40.1 | -26,060 |

Only one store out of 16 (SBEN01) breaks even. Bengaluru stores are within Rs 7,000 of break-even; Hyderabad and Gurugram stores lose about Rs 63,000 to 68,000 each.

### Scenario: fee reinstated for everyone

If everyone behaved like the control group (fee Rs 25), scaled to the city's full user base:

| City | Night orders (8 weeks) | Margin before store cost (Rs) | Store cost (Rs) | Net (Rs) | Margin per order (Rs) | Orders per store-night |
|---|---|---|---|---|---|---|
| Bengaluru | 9,552 | 590,630 | 515,200 | 75,430 | 7.9 | 42.6 |
| Gurugram | 4,727 | 288,698 | 515,200 | -226,502 | -47.9 | 21.1 |
| Hyderabad | 4,809 | 304,329 | 515,200 | -210,871 | -43.9 | 21.5 |
| Mumbai | 8,220 | 509,114 | 515,200 | -6,086 | -0.7 | 36.7 |

- Bengaluru turns positive (+Rs 75,430) and Mumbai is roughly break-even (-Rs 6,086).
- Hyderabad and Gurugram stay deeply negative even with the fee restored, losing Rs 4.4 lakh together.
- Keeping only Bengaluru and Mumbai with the fee restored gives about +Rs 0.7 lakh per 8 weeks, against -Rs 6.3 lakh now.

This is an extrapolation from the control group and Mumbai is a coin flip, which is why the recommendation is a 4-week probation with a hard gate.

---

## 9. Dashboard (M5)

A Streamlit app in `dashboard/app.py`, running on cleaned order-level data in `dashboard/orders_dash.parquet` (316,981 delivered orders).

### KPIs (top row)

Orders, GMV, AOV, margin per order, repeat rate, on-time %.

### Filters (sidebar)

| Filter | Options |
|---|---|
| City | Bengaluru, Gurugram, Hyderabad, Mumbai (multi-select) |
| Hour band | Night 00-04, Morning, Afternoon, Evening, Late (multi-select) |
| Week | Slider, week 1 (3 Aug) to week 16; night launch is week 9 |
| Experiment group | free_delivery, control (applies to customers assigned at launch, so meaningful from week 9) |

### Tabs and drill-down

1. **Trend:** weekly orders, margin per order, GMV and on-time %, night vs day.
2. **Night vs day by city:** margin per order and a summary table.
3. **Drill-down:** every store's orders and margin, orders by hour, and a store picker that shows that store's weekly trend (city to store to week).
4. **Raw slice:** the first 1,000 filtered orders and a CSV download of the filtered data.

### Checking the numbers

With only the Night band selected, the dashboard shows 29,343 orders, margin -Rs 21.5, repeat rate 85.7% and on-time 80.3%, which match the SQL answers.

### Run locally

```bash
streamlit run dashboard/app.py
```

### Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (public).
2. Go to share.streamlit.io and sign in with GitHub.
3. Click **New app**, select the repository and branch `main`.
4. Set **Main file path** to `dashboard/app.py`.
5. Click **Deploy** and wait a few minutes.
6. Open the link in a private browser window to confirm it loads without a login.

---

## 10. Bonus analyses

### Do night users order more during the day?

No. Among control-group users, daytime orders per week for night users went from 0.432 to 0.427 after launch; for non-night users, from 0.425 to 0.428. The difference-in-differences is -0.008 orders per week (95% CI -0.019 to +0.002). Night users did not become heavier daytime customers, which weakens the "habit" argument. Script: `bonus.py`.

### 4-week night demand forecast

Damped-trend exponential smoothing on the 8 weekly night order totals:

| Week | Forecast night orders | 80% range |
|---|---|---|
| 17 | 3,495 | 3,405 to 3,584 |
| 18 | 3,478 | 3,352 to 3,604 |
| 19 | 3,465 | 3,310 to 3,620 |
| 20 | 3,454 | 3,276 to 3,633 |

Scenarios (assigned-user base of 42,000):

| Scenario | Night orders per week |
|---|---|
| Status quo forecast | 3,495 falling to 3,454 |
| Free delivery ended for everyone (control rate) | about 3,441 |
| Free delivery for everyone (recent free-group rate) | about 3,698 |

Ending free delivery costs only about 1% of night volume against the status-quo forecast.

---

## 11. Repository structure

```
README.md                   this file
requirements.txt            Python packages
ANSWERS.md                  the 12 answers with the queries that produced them
sql/
  01_clean.sql              cleaning: IST conversion, cities, de-duplication, tests, refunds
  02_margin.sql             order-level contribution margin
  03_questions.sql          the 12 business questions
run_cleaning_log.py         before and after counts for every data issue
run_all.py                  runs the SQL and writes outputs/answers.json
experiment.py               experiment readout
bonus.py                    day-order halo and forecast
decision.py                 store break-even and scenarios
build_report.py             builds the PDF report
outputs/                    result files (JSON, CSV)
report/                     PDF report (CFO memo on page 1) and chart images
dashboard/                  Streamlit app, data file, requirements
```

---

## 12. How to reproduce

### Setup

1. Install Python 3.10 or newer.
2. `pip install -r requirements.txt`
3. Create a `data_raw/` folder and place the source files in it (section 3).

### Run in this order

```bash
python run_cleaning_log.py     # data quality counts
python run_all.py              # margin and the 12 answers
python experiment.py           # experiment readout
python bonus.py                # day halo and forecast
python decision.py             # store break-even and scenarios
python build_report.py         # rebuild the PDF (optional)
streamlit run dashboard/app.py # dashboard
```

The order matters: `run_all.py` creates the `zippto.duckdb` database that the later scripts read, and `experiment.py` creates the user-level file that `bonus.py` and `decision.py` read.

### What you should see

| Script | Check |
|---|---|
| `run_cleaning_log.py` | 340,249 raw rows; 3,702 duplicates; 102,224 UTC rows; 316,981 delivered |
| `run_all.py` | Night margin -21.52, day +97.17; Hyderabad worst at -52.14 |
| `experiment.py` | Night orders per user lift about +14.9%; weekly lift fading to about 0 |
| `bonus.py` | Difference-in-differences about -0.008 orders per week |
| `decision.py` | Total night margin after store cost about -Rs 631,513 |
| Dashboard | Night filter: 29,343 orders, margin -21.5, repeat 85.7%, on-time 80.3% |

### Troubleshooting

| Problem | Fix |
|---|---|
| "file not found" for `data_raw/orders.csv` | Create `data_raw/` and place the dataset files there |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| `experiment.py` fails with "no such table" | Run `run_all.py` first |
| Dashboard cannot find the data | Keep `orders_dash.parquet` in the same folder as `app.py` |

---

## 13. Assumptions and limitations

- Night store cost is treated as fixed and fully night-specific, as in the cost sheet. Cutting hours or stores per city was not modelled.
- Refunds are attributed to the original order, and the headline margin does not deduct them (sensitivity in section 5).
- Only 8 post-launch weeks are available, and the free-delivery lift was still declining.
- The duplicate count (3,702) is taken before test-order removal. Removing tests first gives 3,685.
- The "fee reinstated" scenario extrapolates control-group behaviour to all users.
- Net revenue uses the 22% rate in the cost sheet for all orders, day and night.
- The data covers 3 Aug to 22 Nov 2026; no night orders exist before 28 Sep.

