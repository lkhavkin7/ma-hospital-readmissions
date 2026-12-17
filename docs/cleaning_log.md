# Cleaning log

One row per issue: what was found, what was decided, and why. Raw files are never edited. Every step below runs in `scripts/clean_hrrp.py`.

## HRRP (public file + CMS supplemental file)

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
| 20 | 2026-12-17 | Some scored MA hospital and condition pairs have no payment rows | Shown as "not available", never $0 | Likely below the 11-stay cutoff in 2024, or a hospital closure | 10 of 240 MA pairs: AMI 220052; PN 220017; COPD 220036, 220175; CABG 220031; hip/knee 220052, 220066, 220070, 220083 |
| 21 | 2026-12-17 | Signature Healthcare Brockton Hospital (220052) was likely closed by a fire until August 13, 2024 | Kept, flagged. Its dollars are not ranked against other hospitals without a warning | 2024 totals cover only part of the year. Closure dates are from news sources | All its rows |
| 22 | 2026-12-17 | Carney Hospital (220017) closed August 31, 2024 | Kept, flagged like Brockton | 2024 totals cover about 8 months. Source: mass.gov | All its rows |
| 23 | 2026-12-17 | AdCare Hospital (220062) is in the payment file but was dropped from HRRP (entry 10) | Left out of the analysis | No HRRP results to compare against | Its rows |