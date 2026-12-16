## Data: Hospital Readmissions Reduction Program (HRRP), FY 2026

**What it is.** HRRP is a Medicare program that cuts payments to hospitals whose patients return to the hospital within 30 days more often than expected, for 6 conditions. CMS publishes one row per hospital per condition.

**File:** `FY_2026_Hospital_Readmissions_Reduction_Program_Hospital.csv` from the CMS Provider Data Catalog (dataset `9n3s-kdb3`), saved as `data/raw/hrrp_fy2026.csv`.
**Size:** 18,330 rows, 12 columns. 3,055 hospitals x 6 conditions, no duplicate hospital-condition rows.
**Period:** discharges from 07/01/2021 to 06/30/2024 (same for every row).
**Patients:** Medicare fee-for-service only.

### Columns

| Column | What it means | Notes |
|---|---|---|
| Facility Name | Hospital name | Not unique: 2,995 names for 3,055 hospitals. Never join on it. |
| Facility ID | CMS Certification Number (CCN), the hospital's 6-character Medicare ID. First 2 characters are the state (22 = Massachusetts). | Read as text so leading zeros survive. This is the join key to the other files. |
| State | Two-letter state code | 51 values |
| Measure Name | Which condition the row is about, as a code: `READM-30-<condition>-HRRP` = 30-day readmission measure for that condition, used in HRRP | See the condition table below |
| Number of Discharges | Medicare patients sent home after a stay for this condition during the period (treated as eligible discharges, the patients the ratio is based on) | Missing in 10,088 rows. Assumption: CMS hospital reports call this column eligible discharges; the public dictionary does not define it. |
| Footnote | CMS's reason code for a missing or unusual value. Look up the number in CMS's Footnote Crosswalk. | Numeric code, but a category, not a quantity |
| Excess Readmission Ratio (ERR) | Predicted rate / Expected rate. Above 1.0 = more readmissions than an average hospital would have with the same patients. Below 1.0 = fewer. | Missing in 6,610 rows |
| Predicted Readmission Rate | CMS's model estimate of this hospital's 30-day readmission rate for its own patients, including the hospital's own effect | Percent (13.2998 = 13.3%) |
| Expected Readmission Rate | CMS's model estimate of the rate an average hospital would have with the same patients | Percent |
| Number of Readmissions | How many of those patients actually came back within 30 days | Text column: holds "Too Few to Report" and "N/A" as well as numbers |
| Start Date / End Date | Performance period | Stored as text, one value each |

### The 6 conditions

| Code in Measure Name | Condition |
|---|---|
| AMI | Acute myocardial infarction (heart attack) |
| HF | Heart failure |
| PN | Pneumonia |
| COPD | Chronic obstructive pulmonary disease |
| CABG | Coronary artery bypass graft (heart bypass surgery) |
| HIP-KNEE | Elective total hip or knee replacement |

### Where the ratios come from

CMS calculates the rates and the ratio itself. This file only publishes the results. The steps, for each condition:

1. **Patients.** CMS takes every eligible Medicare fee-for-service patient discharged after a stay for the condition during the 3-year period. This group is the "Number of Discharges."
2. **Outcome.** For each patient, CMS checks Medicare claims for an unplanned readmission within 30 days of discharge, for any cause, to the same hospital or another acute care hospital. Planned readmissions (for example, a scheduled surgery) do not count. The total is the "Number of Readmissions."
3. **Risk factors.** For each patient, CMS takes factors that affect readmission risk from Medicare claims, such as age and the patient's other illnesses.
4. **Model.** CMS fits one national statistical model per condition (hierarchical logistic regression). It gives every patient a probability of readmission made of two parts: the patient's own risk factors, and a hospital effect for the hospital that treated them. Hospitals with few patients have their effect pulled toward the average, so a small hospital cannot look extreme from a few unlucky cases.
5. **Predicted rate.** The average of the patients' probabilities using **this hospital's** effect: how often these patients would be readmitted here.
6. **Expected rate.** The average of the same patients' probabilities using the **average hospital's** effect: how often these same patients would be readmitted at an average hospital.

Both rates are about the same patients, so differences in how sick patients are cancel out. The only difference between them is the hospital effect.

### How the Excess Readmission Ratio is calculated

**ERR = Predicted rate / Expected rate**

Example (Southeast Health Medical Center, heart attack): 13.2998 / 14.1948 = 0.937. This hospital had about 6% fewer readmissions than an average hospital would have with the same patients.

- ERR above 1.0: more readmissions than expected (worse)
- ERR = 1.0: same as an average hospital
- ERR below 1.0: fewer than expected (better)

Note: "Number of Readmissions" divided by "Number of Discharges" gives the observed rate. That rate is **not** risk adjusted, so it is not used to compare hospitals.

### Project metric: estimated excess readmissions

ERR shows how far off a hospital is. To show how many patients that represents, this project converts the ratio into a count:

**Estimated excess readmissions = (Predicted rate - Expected rate) / 100 x Number of Discharges**

The rates are percentages, so the difference is divided by 100. The same formula can be written as Expected rate / 100 x (ERR - 1) x Number of Discharges.

Example (same row, 273 discharges): (13.2998 - 14.1948) / 100 x 273 = -2.4. About 2.4 fewer heart attack readmissions over the 3 years than an average hospital would have had with the same patients. Negative is good.

This is an estimate from CMS's model, not a count of specific patients. It needs discharges, which this file hides on some rows (pattern B below). The project takes discharges from the [supplemental file](hrrp_supplemental.md) instead, so it can be calculated for every scored row.

ERR above 1.0 means "worse than expected." It does **not** by itself mean the hospital was penalized: CMS penalizes a condition only when the ERR is above the median ERR of the hospital's peer group and the hospital has at least 25 eligible discharges for it. Peer groups are not in this file. They come from the [supplemental file](hrrp_supplemental.md).

### Why so many values are missing

Every row falls into one of three patterns (checked with a cross-tab of the raw file):

| Pattern | Rows | What is present | Why |
|---|---|---|---|
| A. Full data | 8,037 (44%) | Everything | |
| B. Counts hidden | 3,683 (20%) | ERR and both rates. Readmissions = "Too Few to Report", discharges = N/A in every one of these rows | CMS's cell size suppression policy: no published count may be between 1 and 10. The readmission count was small, so it is hidden. CMS does not say why discharges are hidden too; the likely reason is that discharges plus the rates would let someone estimate the hidden count. |
| C. No ratio | 6,610 (36%) | Nothing scored (205 of these still show discharges) | No ERR was published for this hospital and condition. The Footnote column gives CMS's reason (for example too few cases, results not available, or no cases met the criteria). Many are hospitals that do not treat the condition, such as hospitals that do not do bypass surgery. |

**The readmissions column tells you the pattern:** a number means complete (A), "Too Few to Report" means scored but counts hidden (B), and N/A means not scored (C). A cross-tab of all three columns confirmed this holds for every row.

Rows with discharges, in detail:

| ERR / Readmissions | Discharges = N/A | Discharges = a number | Total |
|---|---|---|---|
| N/A / N/A | 6,405 | 205 | 6,610 |
| present / Too Few to Report | 3,683 | 0 | 3,683 |
| present / a number | 0 | 8,037 | 8,037 |
| Total | 10,088 | 8,242 | 18,330 |

The 205 rows with discharges but no ratio all have 0 discharges and footnote 7 (no cases met the criteria).

The raw file writes missing values as the text `N/A`. pandas silently converts `N/A` to empty unless you read the file with `keep_default_na=False`, which is how the patterns above were found.

### Footnote codes in this file

| Code | Meaning |
|---|---|
| 1 | The number of cases or patients is too few to report |
| 5 | Results are not available for this reporting period (the hospital did not submit data, had no claims for the measure, or chose to suppress it) |
| 7 | No cases met the criteria |
| 29 | Calculated using partial performance period data due to a CMS-approved exception (exact wording to be confirmed in the CMS Footnote Crosswalk) |

Footnotes 1, 5 and 7 appear only on rows with no ratio, and every row with no ratio has one of them. Footnote 29 (377 rows) appears only on rows that do have a ratio. Those rows are kept and flagged as `partial_period`.

### How to use this data

| Question | Rows that can answer it | Count |
|---|---|---|
| Is a hospital worse or better than expected? (ERR) | Patterns A and B | 11,720 |
| How many excess readmissions, and how many dollars? (needs discharges) | Pattern A only, using this file alone. Patterns A and B once discharges come from the supplemental file | 8,037 alone, 11,720 possible |

After joining the supplemental file, 11,523 scored rows remain (see the [cleaning log](../cleaning_log.md)).

**Massachusetts (55 hospitals) by condition:**

| Condition | Complete (A) | Counts hidden (B) | Not scored (C) |
|---|---|---|---|
| Pneumonia | 51 | 0 | 4 |
| Heart failure | 50 | 1 | 4 |
| COPD | 48 | 1 | 6 |
| Heart attack (AMI) | 24 | 9 | 22 |
| Hip/knee replacement | 18 | 25 | 12 |
| Bypass surgery (CABG) | 9 | 4 | 42 |

Two consequences for the analysis:

- **Hip/knee:** in this file alone, only 18 of 55 hospitals have the discharges needed for excess readmissions. Ranking conditions by that metric would make hip/knee look smaller because of missing data, not because of good performance. The supplemental file fixes this: all 43 scored hospitals have a count.
- **Bypass surgery:** most hospitals are not scored because they do not perform the surgery. For those hospitals, the condition is not a candidate for a program.

**Cleaning rule that follows:** missing values are not all blanked the same way. A `data_status` column is built from the readmissions column, so every empty value keeps its reason. After the supplemental file is joined, "not scored" is split in two, giving four labels: "complete", "counts hidden", "too few cases" (1 to 24 discharges) and "no cases" (0 discharges).

**Limitation:** about 20% of hospital-condition results have a hidden readmission count because of CMS's privacy rule on values from 1 to 10. Discharges for those rows come from the supplemental file, but the actual number of readmissions stays unknown.

### How this file was profiled (`notebooks/profile.ipynb`)

| Step | Question it answers |
|---|---|
| `.head()` | What do the rows actually look like? |
| `.info()` | What type is each column, and how much is missing? |
| Raw read with `keep_default_na=False` | What did CMS literally write in the empty cells? |
| Cross-tab of ERR, readmissions and discharges status | Do the missing values follow a pattern, or are they random? |
| Same cross-tab for Massachusetts by condition | Which conditions are affected in the state this project is about? |
| `profile()` summary, date counts, duplicate check | Unique values per column, one period for all rows, one row per hospital per condition |

### Sources

- CMS Provider Data Catalog, Hospital data dictionary: https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/hospital/HOSPITAL_Data_Dictionary.pdf
- CMS cell size suppression policy: https://www.hhs.gov/guidance/document/cms-cell-suppression-policy
- HRRP payment reduction methodology (FY 2027 infographic): https://www.cms.gov/files/document/fy-2027-hrrp-infographic-pdf.pdf
- AHRQ explanation of predicted and expected readmissions: https://www.ahrq.gov/patient-safety/settings/hospital/red/toolkit/redtool-30day.html
