## Data: Hospital General Information

**What it is.** CMS's directory of hospitals that report to Medicare's Care Compare: one row per hospital with its name, location, type, ownership and overall star rating. In this project it becomes the hospital dimension table (`Dim_Hospital`), the table every chart uses to show a hospital's name, city and type.

**File:** `Hospital_General_Information.csv` from the CMS Provider Data Catalog (dataset `xubh-q36u`), saved as `data/raw/hospital_general_info.csv`.
**Size:** 5,435 rows, 38 columns. One row per hospital, no duplicate IDs.
**Join key:** `Facility ID` (the CCN), same name and format as in the HRRP file.

### Why it has more hospitals than HRRP

This file lists every hospital type (5,435). HRRP only scores acute care hospitals paid under Medicare's inpatient payment system (3,055). The extra hospitals are out of scope by design.

| Hospital Type | Nationally | Massachusetts | In HRRP? |
|---|---|---|---|
| Acute Care Hospitals | 3,094 | 55 | Yes, this is the group HRRP scores |
| Critical Access Hospitals | 1,386 | 4 | No: small rural hospitals paid under a different Medicare system |
| Psychiatric | 632 | 19 | No |
| Acute Care - Veterans Administration | 132 | 3 | No: federal care, not Medicare billing |
| Childrens | 94 | 3 | No |
| Rural Emergency Hospital | 49 | 0 | No: no inpatient stays |
| Acute Care - Department of Defense | 32 | 0 | No |
| Dedicated Cancer Care | 11 | 1 | No |
| Long-term | 5 | 0 | No |

Massachusetts has 55 acute care hospitals here and 55 hospitals in HRRP. The counts match, but whether they are the **same 55 IDs** is checked when the files are joined.

### Columns used in this project

| Column | What it means | Notes |
|---|---|---|
| Facility ID | CMS Certification Number (CCN), the hospital's 6-character Medicare ID | Read as text. Join key. |
| Facility Name | Hospital name | Not unique: 5,301 names for 5,435 hospitals. Show with city in dropdowns. |
| City/Town | City | |
| State | Two-letter code | 56 values, including territories |
| ZIP Code | 5-digit ZIP | Must be read as text: Massachusetts ZIPs start with 0 (02115), and reading as a number drops it (2115) |
| County/Parish | County | |
| Hospital Type | Category of hospital (table above) | Used to confirm the stakeholder group: acute care |
| Hospital Ownership | Who owns it (for example government, voluntary non-profit, proprietary) | 12 categories. Context only. |
| Hospital overall rating | CMS overall star rating, 1 to 5 | Text column because it includes "Not Available" (2,269 hospitals nationally). Optional context, only if time allows. |

### Columns not used, and why

| Columns | What they are | Why dropped |
|---|---|---|
| Address, Telephone Number | Contact details | Not needed for the question |
| Emergency Services | Yes / No | Not needed for the question |
| Meets criteria for birthing friendly designation | "Y" or blank (blank = not designated) | Maternity care, outside the 6 conditions |
| Hospital overall rating footnote | CMS reason code when the rating is missing or unusual | Only relevant if the star rating is used |
| MORT, Safety, READM, Pt Exp, TE group columns (24 columns) | The building blocks of the star rating. For each group of measures (mortality, safety, readmission, patient experience, timely and effective care): how many measures exist, how many the hospital reported, and how many were better, no different or worse than the national rate, plus a footnote | Star rating components, outside the question |

These columns use "Not Available" as their missing-value label. Across the project's files CMS uses at least three labels: `N/A`, `Too Few to Report` and `Not Available`.

### What this file is used for

1. **Names and locations** for every hospital on the dashboard (from here, not from the payment file, so names are consistent).
2. **Filtering** to acute care hospitals in Massachusetts.
3. **Match check:** confirming that all HRRP hospitals exist here, and listing any that do not.

### How this file was profiled (`notebooks/profile.ipynb`)

| Step | Question it answers |
|---|---|
| `profile()` summary | Type, missing count, unique count and sample values for every column |
| Duplicate check on Facility ID | Is it really one row per hospital? (Yes, 0 duplicates) |
| `value_counts()` on Hospital Type, nationally and for MA | Which hospital types exist, and which ones HRRP covers |
| `value_counts()` on overall rating | How much of the star rating is missing |

### Sources

- CMS Provider Data Catalog, Hospital General Information (dataset `xubh-q36u`)
- CMS Provider Data Catalog, Hospital data dictionary: https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/hospital/HOSPITAL_Data_Dictionary.pdf
