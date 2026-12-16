## Data: HRRP Supplemental Data File, FY 2026

**What it is.** The file CMS publishes with its yearly hospital payment rule (the FY 2026 IPPS/LTCH PPS Final Rule) to show how each hospital's readmission penalty was worked out. It adds what the public HRRP file leaves out: peer groups, penalty flags, and discharge counts that the public file hides.

**File:** `FY2026_HRRP_Supplemental_File.xlsx`, from a zip on cms.gov, saved in `data/raw/`. The source URL is in `docs/download_log.csv`.
**Sheet used:** `FR FY 2026`. Column definitions are in the `Variable Description` sheet.
**Size:** 2,945 hospitals, 36 columns, one row per hospital.
**Period:** discharges from 07/01/2021 to 06/30/2024, the same as the public HRRP file.
**Patients:** Medicare fee-for-service.
**Join key:** `Hospital CCN` (same ID as `Facility ID` in the public file), plus condition after reshaping.
**Who is in it:** open hospitals in the program with a result for at least one condition. Maryland hospitals and closed hospitals are excluded.

### Columns

One per hospital:

| Column | What it means | Used? |
|---|---|---|
| Hospital CCN | The hospital's 6-character Medicare ID | Yes, join key. Read as text. |
| Payment adjustment factor | What the hospital's payments are multiplied by. 1.0 = no penalty, 0.97 = the maximum 3% cut | Not yet |
| Payment reduction percentage | The penalty itself, from 0% to 3% | Not yet |
| Dual proportion | Share of the hospital's Medicare stays where the patient also had full Medicaid benefits | No |
| Peer group assignment | 1 to 5, based on dual proportion. 1 = lowest share | Not yet |
| Neutrality modifier | A scaling number CMS uses to keep total savings the same | No |

Repeated for each of the 6 conditions:

| Column | What it means | Used? |
|---|---|---|
| Number of eligible discharges | Patients counted for the condition. "." = none | Yes, `discharges` |
| ERR | Excess Readmission Ratio, same as the public file but not rounded | Only to check against the public file |
| Peer group median ERR | The middle ERR in the hospital's peer group. This is the cutoff CMS uses | Yes, `peer_median_err` |
| Penalty indicator | Y if the hospital has 25 or more eligible discharges **and** an ERR above its peer group median. Otherwise N | Yes, `penalty_flag` |
| DRG payment ratio | Share of the hospital's base payments that come from the condition | No |

The conditions are named AMI, COPD, HF, pneumonia, CABG and THA/TKA. In this project, pneumonia is `PN` and THA/TKA is `HIP_KNEE`.

### How to read the penalty flag

- **Y** means the condition counts toward the hospital's penalty.
- **N does not mean the hospital did well.** It covers hospitals at or below the median, hospitals with fewer than 25 patients, and hospitals with no patients. To compare conditions, divide the flagged hospitals by the hospitals with 25 or more discharges, not by all hospitals.
- The cutoff is the peer group median, not 1.0. A hospital can be flagged with an ERR slightly below 1.0.

### Quirks when loading it

| Quirk | What the script does |
|---|---|
| A title sits above the column names | Reads the second row as the header |
| Column names contain extra spaces | Trims them and collapses repeats |
| Notes sit below the data | Keeps only rows with a payment adjustment factor |
| Missing values are written as "." | Reads them as null. For discharges, null then becomes 0, because CMS defines "." as no eligible discharges. ERR stays null |
| One row per hospital, with a set of columns per condition | Reshapes to one row per hospital per condition (17,670 rows) |

### Does it agree with the public file?

Yes, on every row where both files have a value:

- **Discharges:** identical on all 6 conditions.
- **ERR:** equal to within 0.0001. The public file rounds to 4 decimals.

`scripts/clean_hrrp.py` repeats both checks every time it runs.

### What it adds

In the joined data, the public file publishes a ratio exactly when a hospital has 25 or more eligible discharges. The supplemental file also gives ratios for 1 to 24 discharges (3,123 rows). Those are **not used** in this project: they are below CMS's minimum for a penalty and too unstable to rank.

Massachusetts hospitals with both a ratio and a discharge count:

| Condition | Public file alone | With the supplemental file |
|---|---|---|
| Pneumonia | 51 | 51 |
| Heart failure | 50 | 51 |
| COPD | 48 | 49 |
| Hip/knee replacement | 18 | 43 |
| Heart attack (AMI) | 24 | 33 |
| Bypass surgery (CABG) | 9 | 13 |

### Hospitals that do not match

118 hospitals are only in the public file and 8 are only in this one. Both groups are dropped. Reasons and row counts are in the [cleaning log](../cleaning_log.md).

### Note on partial periods

CMS's dictionary says it left out claims from hospitals with an approved extraordinary circumstance exception during the period. Those hospitals' counts cover less than three years. In this project they are the rows with footnote 29 in the public file, flagged as `partial_period` (this link is our reading, not stated by CMS).
