# AI judgment (M7): where AI helped, how I checked it, where it was wrong

## 1. How AI was used

I used Claude (an AI assistant) as a working partner for this analysis. It was involved in:

| Stage | What the AI did | What I still had to decide |
|---|---|---|
| Data profiling | Loaded the CSVs, summarised columns, spotted the mixed timestamp formats, the city variants, the `-R` refund rows and the test orders | Which of those were real data problems and which were normal |
| Cleaning | Wrote the DuckDB SQL (`sql/01_clean.sql`) for timestamp conversion, city mapping, de-duplication, test removal and the refunds table | The order of operations (de-duplicate before removing tests), and which duplicate copy to keep |
| Unit economics | Wrote the margin model (`sql/02_margin.sql`) from the cost sheet | How to treat the fixed night store cost, and whether to deduct refunds |
| The 12 questions | Wrote one query per question (`sql/03_questions.sql`) | The exact definitions: night window, "since launch", on-time, refund rate |
| Experiment | Wrote the randomisation checks, effect estimates, confidence intervals, novelty test and covariate adjustment | Which outcomes mattered, and how to word the uncertainty |
| Dashboard | Wrote the Streamlit app and tested it with automated checks | Which KPIs and filters to include |
| Report | Drafted the PDF and the CFO memo from the result files | The decision and how strongly to state it |

The AI did the typing and the first draft of the logic. The judgment calls (definitions, assumptions, the recommendation) are mine to defend, and I list them in section 4.

## 2. How I checked the AI's work

I did not accept any number because the AI produced it. Checks used:

1. **Reconciliation across independent paths.** Key figures were computed three ways: the SQL answers, the experiment script and the dashboard. For example, night margin (-21.5), night orders (29,343), night repeat rate (85.7%) and night on-time (80.3%) agree in all three.
2. **Hand arithmetic on the margin build.** Night: 113.7 net revenue - 58 rider - 7 packaging - 70.2 store = -21.5. Store cost: 16 stores x 56 nights x Rs 2,300 = Rs 20.6 lakh, spread over 29,343 night orders.
3. **Checks that data matches the story.** After fixing timestamps, every duplicate pair had identical times (0 mismatches), which confirms the duplicates are true duplicates. After the city mapping, there were 0 unmapped cities. All 10,005 refund rows linked back to a delivered order.
4. **Impossible-value checks.** The data has no orders at 04:00 to 06:00, so a week 17 or an hour 4 order would signal a bug.
5. **Sensitivity tests.** The tenure imbalance between experiment groups (p about 0.009) was re-tested with covariate adjustment; the adjusted and raw estimates agree. Margin was recomputed with refunds deducted at 22% and at 100%; the conclusion does not change.
6. **Running the code, not reading it.** The dashboard was run through automated tests with filters applied, and the whole pipeline was re-run from scratch after the fixes.

## 3. Where the AI was wrong

**Error 1: duplicates assumed to be cross-system.** After looking at the first few duplicate pairs, the AI described the duplicates as the same order logged by both the app and the legacy POS. Checking all 3,702 showed only 1,547 are cross-system; 2,155 repeat within the same system. The count and the fix (keep one row per order) were right, but the explanation was wrong. The report now states the correct split.

**Error 2: city names with trailing spaces.** The first city mapping used lower-case matching but did not trim spaces, so "bengaluru " and "hyderabad " matched nothing and would have become empty (NULL) cities, about 20,665 rows. A null-city check caught it. Fix: `lower(trim(city))`. Afterwards 0 rows are unmapped.

**Error 3: weekly buckets used float division.** The weekly novelty analysis used `cast(days/7 as int)`. In DuckDB `/` is float division, so this rounds instead of rounding down, shifting rows into the wrong week and producing a week 17 that cannot exist (the data ends at week 16). The impossible week gave it away. Fix: integer division `//`. The novelty curve in the report uses the corrected weeks.

**Smaller slips, caught by running or reading the output:** a string-format error in the dashboard caption (caught by an automated app test), a Python operator-precedence bug when building the report, a missing argument in a report sentence, and a stray double percent sign in the memo text (caught by reading the PDF). None changed a number.

**The pattern:** each error was a plausible-looking default that gave no warning. The AI's code ran without crashing in all three main cases; only a sanity check on the output exposed it.

## 4. Judgment calls that I own (not the AI)

- **Night window:** hour below 4 in IST, after converting legacy timestamps from UTC.
- **De-duplicate before removing test orders:** gives a duplicate count of 3,702. Doing it the other way gives 3,685, because 17 duplicates were test orders.
- **Store cost:** treated as fixed, all 56 nights, across all 16 night-enabled stores, including nights with no orders. This is what turns a positive per-order margin into a loss.
- **Refunds:** attributed to the original order's time and city, and not deducted from the headline margin (the question's definition). Sensitivities are in the report.
- **Experiment outcome definitions:** conversion = share of assigned users with one or more night order; frequency = night orders per assigned user; margin per user excludes the fixed store cost because it is identical in both groups.
- **The recommendation itself:** end free delivery, pause Hyderabad and Gurugram, put Bengaluru and Mumbai on a 4-week gate. The AI computed the scenarios; the choice of a pause over a full exit is mine, because a pause is reversible.

## 5. What I would not trust AI for here

- **Deciding if the result is credible.** A result that looks clean is not proof; I decide how uncertain to sound.
- **Business context.** The AI cannot know whether the Rs 2,300 store cost really is night-only, or whether closing a city has brand effects. These are listed as risks, not facts.
- **Extrapolation.** The "fee reinstated" scenario assumes every user behaves like the control group. That is a modelling assumption, and I flag it as one.

## 6. Bottom line

AI made the work faster and let me test more cuts of the data than I would alone. It also made three real mistakes that would have damaged the results, each of which looked fine on the surface. What protected the analysis was independent reconciliation, impossible-value checks and sensitivity tests, not the AI's confidence.
