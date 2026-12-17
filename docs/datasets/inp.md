## Data: Medicare Inpatient Hospitals by Provider and Service, data year 2024

**What it is.** How many Medicare patients each hospital treated in 2024 for each type of hospital stay, and how much was charged and paid for them. One row per hospital per MS-DRG (the stay type, explained below).

**File:** `MUP_INP_RY26_P03_V10_DY24_PrvSvc.CSV` from data.cms.gov, saved as `data/raw/inpatient_dy2024.csv`.
**Size:** 145,879 rows, 15 columns. 2,906 hospitals, 540 MS-DRGs, no duplicate hospital-DRG rows.
**Period:** calendar year 2024 (January to December).
**Patients:** Medicare fee-for-service only, at hospitals paid under Medicare's inpatient payment system (short-term acute care).
**Join key:** `Rndrng_Prvdr_CCN` (the CCN, same ID as `Facility ID` in the other two files, different column name).

### What an MS-DRG is

MS-DRG stands for Medicare Severity Diagnosis Related Group. Every Medicare hospital stay is assigned to one MS-DRG based on the main diagnosis, any procedures, and how complicated the case was. Medicare pays the hospital a set amount per stay for each MS-DRG (adjusted for things like local wages and teaching status).

Many MS-DRGs come in families that differ only by complexity. For example, heart failure stays are split into three codes:

- **with MCC:** with a major complication or comorbidity (most complex, paid the most)
- **with CC:** with a complication or comorbidity
- **without CC/MCC:** neither (simplest, paid the least)

This matters for the project because HRRP reports **conditions** (heart failure, pneumonia, and so on) while this file reports **MS-DRGs**. A condition-to-DRG mapping table connects the two. Each condition maps to one or more DRG codes.

### Columns

`Rndrng_Prvdr` means "rendering provider": the hospital that provided the care.

| Column | What it means | Used? |
|---|---|---|
| Rndrng_Prvdr_CCN | The hospital's CCN | Yes, join key. Read as text. |
| Rndrng_Prvdr_Org_Name | Hospital name | No. Names come from Hospital General Information so they match across the project (this file uses Title Case, the others use CAPITALS). |
| Rndrng_Prvdr_City | City | No (from Hospital General Information) |
| Rndrng_Prvdr_St | **Street address**, not state | No. Easy to misread: "St" means street. |
| Rndrng_Prvdr_State_FIPS | Numeric state code | No |
| Rndrng_Prvdr_Zip5 | ZIP code | No. Read as text if ever used. |
| Rndrng_Prvdr_State_Abrvtn | Two-letter state code (this is the state column) | Yes, for filtering to MA and for checks |
| Rndrng_Prvdr_RUCA, Rndrng_Prvdr_RUCA_Desc | Rural-urban classification of the hospital's area | No, outside the question |
| DRG_Cd | MS-DRG code, 3 digits | Yes. Read as text so leading zeros survive (003, not 3). |
| DRG_Desc | MS-DRG description | For reading only. Cut off at 88 characters, so some sibling codes share the same text. Always map by code. |
| Tot_Dschrgs | Number of Medicare discharges (stays) for this hospital and DRG in 2024 | Yes |
| Avg_Submtd_Cvrd_Chrg | Average amount the hospital **billed** per stay (its list price) | No. Nobody actually pays this amount. |
| Avg_Tot_Pymt_Amt | Average **total** payment per stay: Medicare's share plus the patient's deductible and coinsurance and any other payer | No |
| Avg_Mdcr_Pymt_Amt | Average amount **Medicare** paid per stay. Includes the DRG amount and add-ons (teaching, low-income patient share, capital, unusually expensive cases). Excludes the patient's deductible and copays. | Yes, this is the project's "Medicare payments" |

### The three money columns, with a real row

Southeast Health Medical Center (010001), DRG 003 (a long, complex ICU stay), 11 discharges:

| Column | Value per stay | Meaning |
|---|---|---|
| Avg_Submtd_Cvrd_Chrg | $738,479 | What the hospital billed |
| Avg_Tot_Pymt_Amt | $103,236 | What was actually paid in total |
| Avg_Mdcr_Pymt_Amt | $91,218 | Medicare's part of that |

Billed charges were about 7 times what was actually paid, which is normal for hospital list prices. The gap between total and Medicare payment ($12,018 per stay) is mostly what the patient and other payers covered.

**All money columns are averages per stay.** To get total Medicare dollars:

**Total Medicare payments = Avg_Mdcr_Pymt_Amt x Tot_Dschrgs**

For this row: $91,218 x 11 = about $1.0 million. Summing averages without multiplying by discharges would be wrong.

### What is missing, and why you cannot see it

This file has **no empty cells**, but it is still missing data. CMS **removes whole rows** instead of blanking values: any hospital-DRG combination with 10 or fewer discharges in the year is excluded to protect patient privacy.

Evidence in the data: the smallest discharge count in the file is exactly **11**. The median is 20, and a quarter of rows are at 14 or fewer, so many combinations sit just above the cutoff and an unknown number sit below it and are gone.

| Statistic | Tot_Dschrgs |
|---|---|
| Minimum | 11 |
| 25th percentile | 14 |
| Median | 20 |
| Mean | 34 |
| 75th percentile | 35 |
| Maximum | 3,400 |

Consequences:

- Totals from this file **undercount** discharges and dollars, most of all for small hospitals and rare DRGs.
- A null count will never flag the problem. Missing rows only show up when comparing against another source.
- The mean (34) is far above the median (20) because a few very large hospital-DRG combinations pull it up. Use the median for "typical" volume.

### How it connects to HRRP

| | HRRP | This file |
|---|---|---|
| Grain | Hospital x condition | Hospital x MS-DRG |
| Period | July 2021 to June 2024 (3 years) | January to December 2024 (1 year) |
| Hospitals | 3,055 | 2,906 |
| Patients | Medicare fee-for-service | Medicare fee-for-service |

- The periods overlap only from January to June 2024. Dollars from this file describe 2024; HRRP ratios describe the 3 years before mid-2024. This is a stated limitation.
- About 150 HRRP hospitals have no rows here. The reason is checked at the join step.
- This file provides what HRRP cannot: **how much Medicare money flows through each condition**, and the **average Medicare payment per stay** used in the project's Priority Score.

### What this file is used for

1. **Medicare dollars per condition**, through the condition-to-DRG mapping.
2. **Average Medicare payment per stay** for each condition, used to turn estimated excess readmissions into a dollar figure (Priority Score).
3. In the data model it becomes `Fact_InpatientPayments`, with `Dim_DRG` holding each code's description and its mapped condition.

### Condition mapping (Phase 6)

Done in `data/reference/drg_condition_map.csv` and `scripts/clean_payments.py`. Output: `data/processed/payments_clean.csv`, one row per hospital per DRG, with a `condition` column (blank for unmapped DRGs). Massachusetts totals, 2024: heart failure $127.4M, pneumonia $65.1M, hip/knee $58.8M, CABG $54.0M, AMI $48.6M, COPD $28.0M. See cleaning log entries 14 to 23.

### Open question

Calendar 2024 spans two MS-DRG versions (CMS updates them every October 1). CMS's documentation does not say which version this file uses. Assumption: each stay keeps the DRG it was billed under. During mapping, every mapped code is checked against the codes present in the file.

### How this file was profiled (`notebooks/profile.ipynb`)

| Step | Question it answers |
|---|---|
| `profile()` summary | Type, missing count, unique count and sample values per column |
| Duplicate check on CCN + DRG_Cd | Is it one row per hospital per DRG? (Yes, 0 duplicates) |
| `describe()` on Tot_Dschrgs | Where is the cutoff? (Minimum is 11) |
| Descriptions shared by more than one code, and the longest description length | Are descriptions safe to map on? (No: cut off at 88 characters) |

### Sources

- CMS, Medicare Inpatient Hospitals by Provider and Service (data.cms.gov)
- CMS, Inpatient Public Use File methodology (May 2024): https://data.cms.gov/sites/default/files/2024-06/MUP_INP_RY24_20240523_Methodology_508.pdf
- CMS, Medicare Inpatient Hospital by Provider and Service data dictionary: https://data.cms.gov/sites/default/files/2022-07/MUP_INP_RY22_20220722_DD_PrvSrvc.pdf
