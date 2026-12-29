# Cleaning log

One row per issue: what was found, what was decided, and why. Raw files are never edited. Each section names the script it runs in.

## HRRP (public file + CMS supplemental file)

Every step below runs in `scripts/clean_hrrp.py`.

| # | Date | Issue found | Decision | Why | Rows affected |
|---|---|---|---|---|---|
| 1 | 2026-12-15 | Numeric columns in the public file hold the text "N/A" and "Too Few to Report" | Built a `data_status` label from the readmissions column first, then converted both values to null | Once converted, the two kinds of missing look the same and the reason is lost | 10,293 of 18,330 |
| 2 | 2026-12-15 | Hospital IDs (CCNs) can start with 0 | Read as text in both files, with a check that every CCN has 6 characters | As numbers they lose the leading zero and the join drops rows | All |
| 3 | 2026-12-15 | The two files name conditions differently (for example `READM-30-HIP-KNEE-HRRP` and `THA/TKA`) | Mapped both to one short code (`HIP_KNEE`) | Needed to join on condition | All |
| 4 | 2026-12-15 | Start and end dates are stored as text | Converted to dates | One period for every row: 2021-07-01 to 2024-06-30 | All |
| 5 | 2026-12-15 | Footnote 29: result based on part of the performance period | Kept, flagged as `partial_period` | The ERR is still usable, but discharges and excess readmissions may be understated. In MA this is only Signature Healthcare Brockton Hospital (5 rows), likely due to its closure after a fire from February 2023 to August 2024. CMS's file does not state the reason | 377 in the public file |
| 6 | 2026-12-14 | Supplemental file has a title row, footer notes, extra spaces in column names, and "." for missing | Skipped the title row, dropped the footer, cleaned the names, read "." as null | Needed to read the columns correctly | All |
| 7 | 2026-12-15 | Supplemental file has one row per hospital, with separate columns for each condition | Reshaped to one row per hospital per condition | Matches the public file's grain so the two can be joined | 2,945 hospitals became 17,670 rows |
| 8 | 2026-12-15 | "." in supplemental discharges | Set to 0 | CMS's dictionary: "." means no eligible discharges. ERR stays null, because no score is not a score of 0 | 2,976 after the join |
| 9 | 2026-12-14 | The public file hides the discharge count on rows where the readmission count is small | Took discharges for all rows from the supplemental file | Same program and period, and the two files agree on every row where both have a count | 3,635 scored rows gained a count |
| 10 | 2026-12-15 | 118 hospitals are only in the public file | Dropped | Not in CMS's penalty file (Maryland, closed, or no results), so there is no penalty flag or peer group median | 708 rows, 197 of them scored, 0 scored in MA |
| 11 | 2026-12-15 | 8 hospitals are only in the supplemental file | Dropped | No predicted or expected rates, so excess readmissions cannot be calculated | 48 rows, 0 in MA |
| 12 | 2026-12-15 | Rows with 1 to 24 discharges have an ERR only in the supplemental file | Row kept and labeled "too few cases", ERR not used | Below CMS's 25-discharge minimum: not published in the public file and cannot count toward a penalty | 3,123 |
| 13 | 2026-12-15 | Rows with no eligible discharges | Row kept and labeled "no cases" | Every hospital keeps 6 rows, so a missing condition is explained on the dashboard | 2,976 |

## Result

`data/processed/hrrp_clean.csv`: 17,622 rows, one per hospital per condition (2,937 hospitals x 6 conditions, 53 hospitals in Massachusetts).

| data_status | Discharges | Rows | ERR used |
|---|---|---|---|
| complete | 25 or more | 7,888 | Yes |
| counts hidden (readmission count hidden by CMS) | 25 or more | 3,635 | Yes |
| too few cases | 1 to 24 | 3,123 | No |
| no cases | 0 | 2,976 | No |

## Checks in the script

The script stops if any of these fail:

- The public file has 18,330 rows, and the supplemental file has 2,945 hospitals x 6 conditions
- No duplicate hospital and condition pairs in either file
- Every measure name maps to a condition code
- Every scored row has at least one discharge
- Discharges match between the two files wherever both have a count
- ERRs match between the two files to within 0.0001

## Payment file (Medicare Inpatient, 2024)

Every step below runs in `scripts/clean_payments.py`.

| # | Date | Issue found | Decision | Why | Rows affected |
|---|---|---|---|---|---|
| 14 | 2026-12-17 | Hospital IDs and DRG codes can start with 0 | Read as text, with checks that CCNs have 6 characters and DRGs have 3 | As numbers they lose the leading zero and joins drop rows | All 145,879 |
| 15 | 2026-12-17 | The file only has average Medicare payment per stay | Total payment = average payment x discharges | Adding up averages without weighting by stays gives wrong totals | All |
| 16 | 2026-12-17 | CMS removes any hospital and DRG row with 10 or fewer discharges | Cannot be recovered. Noted as a limitation | Totals undercount, most for small hospitals and rare DRGs. The smallest count in the file is 11 | Unknown |
| 17 | 2026-12-17 | HRRP reports conditions, the payment file reports MS-DRGs | Built `data/reference/drg_condition_map.csv` with a reason for every DRG. Rule: include a DRG only if it mainly holds patients HRRP counts for that condition. Each DRG maps to one condition at most | HRRP defines conditions by diagnosis codes, which this file does not have. The dollars are an estimate, labeled "estimated Medicare payments in related DRGs" | 37 DRGs considered, 22 included |
| 18 | 2026-12-17 | No way to measure how well the mapping fits | Compared each hospital's share of Medicare dollars per condition with CMS's DRG payment ratio from the supplemental file. Rule set before looking: the version closer to CMS wins. Excluded 189, 177 to 179, and 321 and 322 on that basis | MA medians, ours vs CMS: hip/knee 1.7% vs 1.7%, CABG 2.4% vs 2.2%, COPD 1.6% vs 1.3% (3.2% with 189), pneumonia 4.3% vs 5.4% (10.1% with 177 to 179), AMI 2.3% vs 1.1% (3.2% with stents), HF 7.1% vs 4.6% | 7 DRGs moved to exclude |
| 19 | 2026-12-17 | DRGs 232 and 461 have no rows anywhere in the US | Kept in the mapping | Valid codes, most likely under 11 stays at every hospital. They add $0 | 0 |
| 20 | 2026-12-17 | Some scored MA hospital and condition pairs have no payment rows | Shown as "not available", never $0 | Likely below the 11-stay cutoff in 2024, or a hospital closure | 9 of 240 MA pairs: AMI 220052; PN 220017; COPD 220036, 220175; CABG 220031; hip/knee 220052, 220066, 220070, 220083 |
| 21 | 2026-12-17 | Signature Healthcare Brockton Hospital (220052) was likely closed by a fire until August 13, 2024 | Kept, flagged. Its dollars are not ranked against other hospitals without a warning | 2024 totals cover only part of the year. Closure dates are from news sources | All its rows |
| 22 | 2026-12-17 | Carney Hospital (220017) closed August 31, 2024 | Kept, flagged like Brockton | 2024 totals cover about 8 months. Source: mass.gov | All its rows |
| 23 | 2026-12-17 | AdCare Hospital (220062) is in the payment file but was dropped from HRRP (entry 10) | Left out of the analysis | No HRRP results to compare against | Its rows |

## Join (fact table and hospital dimension)

Every step below runs in `scripts/build_fact.py`.

| # | Date | Issue found | Decision | Why | Rows affected |
|---|---|---|---|---|---|
| 24 | 2026-12-19 | Payments are one row per hospital per DRG, HRRP is one row per hospital per condition | Added up payments and stays to hospital x condition before joining | Joining at DRG level would repeat each HRRP row once per DRG and count ERRs more than once | 10,382 hospital and condition pairs. Total dollars unchanged (checked) |
| 25 | 2026-12-19 | Both files have a column called discharges, but they measure different things | Renamed to `eligible_discharges` (HRRP, July 2021 to June 2024, patients HRRP counts) and `inpatient_stays_2024` (payment file, all stays in the mapped DRGs) | Different period and different patients. They must never be divided by each other | All |
| 26 | 2026-12-19 | Not every HRRP row has payment rows | Left join from HRRP. Added `payment_status` (available / not available). Missing dollars stay blank, never $0 | HRRP decides which rows exist. Gaps are mostly the payment file's 10-or-fewer-stays deletion, or a closure | MA: 231 of 240 scored pairs have payments (the 9 gaps in entry 20). US: 85.0% of scored rows |
| 27 | 2026-12-19 | 10 MA hospitals have 2024 AMI payments but are "too few cases" in HRRP | Kept as they are. Not scored, so not compared on ERR | Most likely small hospitals that transfer heart attack patients out. Transferred patients are billed as AMI but do not count for the sending hospital in HRRP | 10 MA rows |
| 28 | 2026-12-19 | Some payment pairs have no HRRP row | Left out of the fact table | Hospitals outside HRRP (mostly Maryland). No score to attach the dollars to | 221 pairs in the US, 0 in MA |
| 29 | 2026-12-19 | Need to confirm the penalty flag means what CMS says | Rebuilt it from CMS's rule (25+ eligible discharges and ERR above the peer group median) and compared on every row. The dashboard uses CMS's `penalty_flag` | Matches on 17,619 of 17,622 rows. The 3 misses (FL, NY, VA) are all within 0.00005 of the median: the public ERR is rounded to 4 decimals, CMS used the full value. No row that CMS penalized was missed | 3 rows, 0 in MA |
| 30 | 2026-12-19 | 34 hospitals in the fact table are not in Hospital General Information | Kept in `dim_hospital` with name and state from HRRP, other details blank, `in_hgi = False` | CMS scored these hospitals in FY 2026 and used those scores for penalties, so they belong in the results. Being missing from the current Hospital General Information list (most likely closed or merged since) does not change that, so they are flagged instead of dropped | 34 hospitals (204 fact rows), 0 in MA |
| 31 | 2026-12-19 | Hospital name and state were in both the fact table and the hospital table | Kept only in `dim_hospital`. The fact table links to it through `ccn` | Star schema: descriptions are stored once, in the dimension | All |
| 32 | 2026-12-26 | Some hospitals' 2024 dollars are misleading next to other hospitals | Added `data_note` and `exclude_from_dollar_rank` to the hospital table. Brockton (220052) and Carney (220017) are left out of per-hospital dollar rankings. Southcoast (220074) gets a note but stays in | Brockton and Carney dollars cover only part of 2024. Southcoast's dollars are real, but likely cover several campuses under one ID | 3 hospitals noted, 2 excluded |
## Power BI model

These steps run in Power Query inside `dashboard/ma_hospital_readmissions.pbix`.

| # | Date | Issue found | Decision | Why | Rows affected |
|---|---|---|---|---|---|
| 33 | 2026-12-26 | Power BI guesses column types and reads hospital IDs as numbers | Removed the automatic type step and set every type by hand. IDs and ZIP codes are text | As numbers they lose the leading zero | All |
| 34 | 2026-12-26 | The fact table only has condition codes | Built `dim_condition` from the fact table, with a readable name for each code. An unknown code would show as `UNKNOWN` | Readers need names, and filters should come from a dimension | 6 conditions |
| 35 | 2026-12-27 | Dollar totals could cover all pairs or only scored pairs | Dollar measures use scored pairs only | They cover the same rows as penalty share and excess readmissions | Leaves out $4.4M in MA heart attack payments at hospitals CMS did not score |
| 36 | 2026-12-27 | Some penalized pairs have no payment data | Left blank, never $0. Exposure is labeled as slightly understated | CMS does not publish the number, and $0 would be false | 3 of 151 MA penalized pairs: Carney (PN), Boston Medical Center-Brighton (COPD), MelroseWakefield (HIP_KNEE) |
| 37 | 2026-12-27 | The dashboard needs a benchmark for ERR | Used the national median, MA included. The notebook's tests compare MA with the rest of the US | Easier for a quality director to read. MA is about 2% of scored pairs, so the two benchmarks are close | All conditions. The gap changes by 0.0025 or less |
| 38 | 2026-12-28 | Some hospital names end in a stray dash, and names alone do not show the city | Added `hospital_label` (name and city) in Power Query for the hospital picker | Easier to find a hospital, and stored once in the hospital table | 4 MA names had a stray dash |
| 39 | 2026-12-28 | CMS marks unscored pairs as N, the same as pairs that were scored and not penalized | Added a penalty status with 3 labels: Penalized, Not penalized, Not scored | N alone would make an unscored condition look like a pass | 78 of 318 MA pairs |
| 40 | 2026-12-28 | The dashboard needs one rule for the recommended focus condition | Picks the penalized condition with the most excess readmissions. Shows "No focus condition" when nothing is penalized | Same measure as the main finding. The 5 hospitals with no penalties are better than expected on every scored condition | 52 MA hospitals, 5 with no focus condition |
| 41 | 2026-12-28 | Some focus conditions rest on less than 1 excess readmission in 3 years | Kept the pick, and the text calls it a weak signal | Showing it like a large problem would mislead | 4 MA hospitals |
| 42 | 2026-12-29 | ERR gap and excess readmissions rank the conditions differently | Excess readmissions is the main overview chart. The ERR gap is the second chart | Excess counts patients. The gap alone would put bypass surgery first, on only 13 hospitals | 6 conditions |
| 43 | 2026-12-29 | MA and national ERR look the same as bars that start at 0 | Charted the gap between them instead | The differences are 0.05 or less | 6 conditions |
| 44 | 2026-12-29 | Brockton and Carney dollars cover only part of 2024 | Top 10 lists rank hospitals by excess readmissions, never by dollars | Partial-year dollars would rank them unfairly | 2 hospitals |

Check: Massachusetts payments ($381.9M) and penalized pairs (151) match pandas for all 6 conditions.

Check: all DAX measures (penalty share, excess readmissions, payments, exposure, median ERR and gap) match pandas for all 6 conditions.

## Result (join)

- `data/processed/fact_readmissions_and_payments.csv`: 17,622 rows x 18 columns, one per hospital per condition
- `data/processed/dim_hospital_info.csv`: 2,937 rows x 11 columns, one per hospital

## Checks in the script (join)

The script stops if any of these fail:

- Totaling payments does not change total dollars
- Every hospital has one state in the payment file
- The join keeps all 17,622 HRRP rows, with no duplicate hospital and condition pairs
- The MA gaps are exactly the 9 pairs in entry 20
- Exactly 3 penalty mismatches, all explained by rounding, none in MA
- Every fact hospital is in `dim_hospital` (referential integrity), 34 of them from HRRP only, none in MA