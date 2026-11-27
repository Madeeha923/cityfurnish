# Cityfurnish Analytics Intern Assignment

**Dialect:** SQLite  
**Data:** Synthetic CSV-formatted files in `data/` (500 customers, 660 rentals, 2,155 payments).  
**Period observed:** rental starts January-October 2026; payment dates January-November 2026.

## Part A - SQL analysis

The full runnable SQL is in `output/assignment.sql`.

### A1. New rentals and successful-payment revenue by month

| Month | New rentals | Successful revenue |
|---|---:|---:|
| 2026-01 | 51 | 41,457 |
| 2026-02 | 77 | 103,500 |
| 2026-03 | 87 | 165,028 |
| 2026-04 | 50 | 181,018 |
| 2026-05 | 107 | 254,458 |
| 2026-06 | 74 | 275,840 |
| 2026-07 | 61 | 264,048 |
| 2026-08 | 71 | 242,066 |
| 2026-09 | 71 | 216,489 |
| 2026-10 | 11 | 182,129 |
| 2026-11 | 0 | 63,240 |

Revenue is the sum of successful payment transactions recorded in the month, not a rental-start cohort measure. November appears because payments continue after the final month of rental starts.

### A2. Signup cohorts closing all rentals within three months

The denominator is every customer who signed up in the cohort month, including customers without rentals. A customer qualifies only if they have at least one rental and every rental is closed, has an end date, and ends on or before the exact three-calendar-month anniversary of signup.

| Cohort | Customers | Qualifying | Percentage |
|---|---:|---:|---:|
| 2026-01 | 62 | 9 | 14.52% |
| 2026-02 | 60 | 8 | 13.33% |
| 2026-03 | 47 | 9 | 19.15% |
| 2026-04 | 51 | 4 | 7.84% |
| 2026-05 | 71 | 14 | 19.72% |
| 2026-06 | 52 | 9 | 17.31% |
| 2026-07 | 55 | 12 | 21.82% |
| 2026-08 | 61 | 18 | 29.51% |
| 2026-09 | 41 | 6 | 14.63% |

Cohorts are shown only through September because those are the signup months present in the data; recent customers may not yet have a full three-month observation window. Interpret those cohort rates as provisional unless the snapshot is known to be mature.

### A3. Channel performance

Success rate is successful payment rows divided by all payment rows. Average rental duration is calculated over closed rentals with both dates; active rentals are excluded because their completed duration is not observed.

| Channel | Payments | Successful | Success rate | Avg. completed duration (days) |
|---|---:|---:|---:|---:|
| Meta Ads | 416 | 379 | 91.11% | 138.89 |
| Google Ads | 444 | 401 | 90.32% | 108.88 |
| Partner | 412 | 368 | 89.32% | 112.70 |
| Organic | 414 | 367 | 88.65% | 108.00 |
| Referral | 469 | 412 | 87.85% | 105.76 |

Meta Ads ranks highest on both payment success rate and mean completed duration in this sample. This is descriptive, not causal; channel mix, product mix, and rental maturity could affect the comparison.

## Part B - Python reproduction and payment checks

Run `python output/assignment_analysis.py` from the repository root. It produces `output/monthly_results.csv`, `output/cohort_results.csv`, `output/channel_results.csv`, and `output/payment_quality.csv`, and prints the issue examples. The monthly Python result matches the SQL result in A1 for all 11 months and both measures.

| Check | Affected payment rows | Examples |
|---|---:|---|
| Duplicate payment IDs | 0 | None |
| Amount differs from linked rental monthly rent | 0 | None |
| Payment rental ID missing from rentals | 0 | None |

There are no flagged rows in these three checks, so example tables are empty. Zero detected issues does not establish that all payments are correct; it only confirms the requested rules against these files.

**Production priority (3 lines):** I would first investigate payment IDs that appear more than once, because a duplicate transaction can overstate collected revenue. Next I would investigate unknown rental links, which break reconciliation, then amount differences, which may reflect a real billing issue or an allowed adjustment. I would quarantine or annotate suspect rows and verify payment/refund semantics before changing source records.

## Part C - Business diagnosis

**Flag: May’s rental starts spike sharply, followed by the largest successful-revenue month in June.** Starts rise from 50 in April to 107 in May, the highest month in the observed series, then fall to 74 in June. Successful revenue increases from 181,018 in April to 254,458 in May and peaks at 275,840 in June. The revenue peak lagging the start peak by one month is consistent with recurring rental payments, but these aggregates alone do not link the new May rentals to June receipts. Starts in October (11) are much lower, while revenue is still 182,129 in October and 63,240 in November, so the last rental-start month is likely incomplete relative to the revenue window.

Plausible explanations include a May acquisition campaign or channel budget increase; a seasonal or promotion-driven demand change; or a data/loading boundary issue that makes May and/or October unusually represented. Revenue lag may reflect existing rentals paying in later months rather than monetization of the May cohort.

I would next check daily starts and payments against ingestion timestamps and the reporting cutoff; compare campaign spend, channel, city, product category, and promo exposure for April-June; and trace payment rows back to rental IDs to calculate revenue specifically from rentals started in May. I would also confirm whether amounts are full monthly charges, prorations, refunds, or retries before attributing revenue changes to demand.

## Part D - AI-native working

**Task:** Drafting and checking the monthly aggregation and its interpretation.

**Prompt used:** “complete this assignment” (the request that initiated this work). I used the AI assistant to inspect the supplied assignment and project data, draft the SQLite and pandas analysis, and organize the results into a submission.

**What needed verification or correction:** The assignment does not fully spell out how to treat customers with no rentals in the cohort denominator or how to handle active rentals in average duration. I made those definitions explicit: all signups remain in the denominator, no-rental customers do not qualify, and duration uses completed rentals only. I then checked the Python outputs against SQLite-style results and compared aggregate counts with the source files. The AI’s first pass can also easily omit payment-only months; I retained November by taking the union of rental-start and payment month keys. The data has no rows in the three requested quality-check categories, so I report zero counts rather than inventing examples.

**Next automation:** Schedule the script to run on each weekly data drop, save dated result files, and alert when monthly totals or any data-quality count changes beyond a defined threshold.

## Files and time

- `output/assignment.sql` - SQL queries for Part A.
- `output/assignment_analysis.py` - reproducible Python analysis for Part B and supporting metrics for Part C.
- `output/` CSV files - computed result tables.

**Time spent:** Approximately 15 minutes (AI-assisted).


