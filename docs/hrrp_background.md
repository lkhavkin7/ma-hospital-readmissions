# Background: Medicare readmissions, penalties and discharge planning

This document explains the healthcare terms and rules behind this project, for readers who know data but not hospital finance. The analysis itself is in `notebooks/eda.ipynb`; the data sources are described in `docs/datasets/`.

## 1. Medicare basics

| Term | Meaning |
|---|---|
| **Medicare** | Federal health insurance, mainly for people 65 and older. |
| **Fee-for-service (FFS)** | Traditional Medicare: Medicare pays the hospital directly for each stay. The FY 2026 readmission data covers FFS patients only. |
| **Medicare Advantage (MA)** | Medicare run through private insurance plans. Not included in the FY 2026 readmission measures (see section 3 for FY 2027). |
| **Dual-eligible** | A patient covered by both Medicare and Medicaid, usually a sign of lower income. Used by CMS to group hospitals (section 4). |
| **CMS** | Centers for Medicare & Medicaid Services, the federal agency that runs Medicare and publishes all the data in this project. |
| **Inpatient stay / discharge** | An admission to the hospital; the discharge is when the patient leaves. One stay = one discharge. |
| **CCN** | CMS Certification Number, the hospital's Medicare ID. It is a billing ID, so one CCN can cover several campuses (for example, Southcoast Hospitals Group). This project joins all files on CCN. |
| **MS-DRG (DRG)** | Medicare Severity Diagnosis Related Group. Every inpatient stay is billed under one DRG code, which sets the payment. Example: DRGs 291 to 293 are heart failure. |
| **Medicare payment** | What Medicare paid the hospital for a stay, excluding the patient's own copays and deductibles. In this project: average Medicare payment x number of stays, per hospital and DRG, for calendar 2024. |

## 2. Readmissions

| Term | Meaning |
|---|---|
| **Index admission** | The original hospital stay being measured. |
| **Readmission** | An unplanned return to an acute care hospital, for any cause, within 30 days of discharge from the index admission. Planned returns (such as a scheduled procedure) do not count. |
| **Why readmissions matter** | Some readmissions are unavoidable, but many come from problems after discharge: medication mix-ups, missed follow-up visits, or patients not knowing the warning signs. They are bad for patients and expensive for Medicare. |

## 3. The Hospital Readmissions Reduction Program (HRRP)

- **What it is:** a Medicare program, created by the Affordable Care Act, that reduces payments to hospitals with more readmissions than expected. It started on October 1, 2012 (fiscal year 2013).
- **The six conditions:** heart attack (AMI), chronic obstructive pulmonary disease (COPD), heart failure (HF), pneumonia (PN), coronary artery bypass surgery (CABG), and elective hip and knee replacement (THA/TKA, called HIP_KNEE in this project).
- **Who is included:** acute care hospitals paid under Medicare's inpatient prospective payment system. Maryland hospitals are exempt because of a separate agreement between CMS and the state.
- **Fiscal year (FY):** Medicare's year runs October 1 to September 30. The FY 2026 penalty applies to stays from October 1, 2025 to September 30, 2026.
- **Performance period:** penalties are based on past performance. FY 2026 uses discharges from July 1, 2021 to June 30, 2024 (three years).
- **What changes in FY 2027:** the measures add Medicare Advantage patients and the performance period shortens from three years to two. This project uses FY 2026 because it was the latest release on the CMS data catalog when the data was downloaded.

## 4. How a hospital's results are measured

| Term | Meaning |
|---|---|
| **Eligible discharges** | The index stays CMS counts for a condition, after its measure rules (for example, the patient survived the stay and was not transferred out). |
| **Expected readmission rate** | The rate an average hospital would have with this hospital's patients, after adjusting for age and other illnesses (risk adjustment). |
| **Predicted readmission rate** | The rate CMS's model gives this hospital for the same patients, including the hospital's own effect. |
| **Excess readmission ratio (ERR)** | Predicted rate / expected rate. Above 1 means more readmissions than expected; below 1 means fewer. Because every hospital is compared with the average hospital, ERRs across the country center near 1 by design. |
| **Shrinkage** | CMS's model pulls the results of small hospitals toward the average, because their data is thin. Small hospitals therefore tend to have ERRs closer to 1. |
| **Hospital-condition pair** | One hospital's result for one condition, for example Cape Cod Hospital and pneumonia. Each hospital has up to six. This is one row in the project's fact table. |
| **Scored pair** | A pair with 25 or more eligible discharges, so its ERR counts toward the penalty decision. Scored does not mean penalized: a scored pair is penalized only if its ERR is also above its peer group's median. Pairs with 0 to 24 discharges are "not scored" and are left out of every measure in this project, even where CMS publishes an ERR for them. In Massachusetts, 240 of 318 pairs are scored and 151 of those are penalized. In the data, scored means `data_status` is "complete" or "counts hidden". |
| **Counts hidden** | For privacy, CMS does not publish readmission counts between 1 and 10. The hospital is still scored and can still be penalized; only the count is withheld from the public file. |
| **25-discharge minimum** | A condition counts toward the penalty only if the hospital has 25 or more eligible discharges for it. |

## 5. How the penalty is decided

**Step 1: peer groups.** CMS ranks hospitals by their share of dual-eligible patients and splits them into five equal-sized peer groups. This came from the 21st Century Cures Act, so hospitals serving many low-income patients are compared with similar hospitals rather than with everyone.

**Step 2: peer group median.** For each condition, CMS finds the median ERR within each peer group.

**Step 3: which conditions count.** A condition contributes to a hospital's penalty when both are true:
1. the hospital has 25 or more eligible discharges for it, and
2. its ERR is above its peer group's median ERR.

This is the `penalty_flag` (Y/N) in the data. Because the cutoff is a median, about half of hospitals land above it for each condition.

**Step 4: the size of the penalty.** For each contributing condition, CMS multiplies:
- the **DRG payment ratio** (the condition's share of the hospital's Medicare payments),
- by **(ERR minus the peer group median ERR)**,
- by the **neutrality modifier** (a factor that keeps total penalties the same as under the method used before peer grouping).

These are added up into one **payment reduction percentage** for the hospital, capped at **3%** (a payment adjustment factor of 0.97).

**Step 5: applying it.** The percentage is cut from the hospital's Medicare FFS base operating DRG payments for **every** inpatient stay during the fiscal year, not just stays for the six conditions.

**A hypothetical example:** a hospital is above its peer median on heart failure (ERR 1.06 vs median 1.00, DRG payment ratio 0.05) and pneumonia (ERR 1.04 vs median 1.00, ratio 0.04). With a neutrality modifier of 1, its reduction is 0.05 x 0.06 + 0.04 x 0.04 = 0.0046, or 0.46%. If its base Medicare payments for the year are $200M, it loses about $0.9M, spread across all its Medicare stays.

## 6. What this means for hospitals

- **One penalty, felt everywhere.** A penalty earned on heart failure reduces payments for every Medicare stay, so readmission problems in one condition cost the whole hospital.
- **Conditions with more Medicare dollars weigh more.** The DRG payment ratio is a weight in the formula, so the same ERR gap costs more in a condition that makes up a larger share of the hospital's Medicare payments.
- **Penalties lag.** The FY 2026 penalty reflects patients from 2021 to 2024, so improvements take years to show up in payments.
- **Hidden counts are not a safe harbor.** A hospital whose readmission count is hidden from the public file is still scored and can still be penalized.

## 7. Discharge-planning programs

Hospitals reduce readmissions mainly through discharge planning: what happens around the moment a patient goes home. Typical pieces:

- a medication review before discharge, so the patient knows which medicines to take, stop and why
- teaching the patient and family the care plan, often with "teach-back" (the patient explains the plan in their own words)
- booking a follow-up visit before the patient leaves
- a follow-up phone call a few days after discharge
- coordinating with home health, rehab facilities or the primary care doctor
- for high-risk patients, sometimes a transitional care nurse for the first few weeks

Programs are built condition by condition, because the reasons patients come back differ. Heart failure patients need daily weight checks and fluid limits; pneumonia patients need to finish their antibiotics and get follow-up to confirm the infection cleared; COPD patients need inhaler technique and a flare-up plan. A quality team has limited staff, so it builds one program at a time. Choosing which condition comes next is the decision this project supports.

## 8. How this project uses these ideas

| Project measure | Built from | What it shows | What it does not show |
|---|---|---|---|
| ERR comparison, MA vs rest of US | ERR, scored rows | Whether MA hospitals have more readmissions than expected compared with the rest of the country | Why |
| Penalty share | `penalty_flag` | How often MA hospitals are penalized compared with the rest of the US | How large each penalty is |
| Excess readmissions | (predicted - expected) / 100 x eligible discharges | How many more patients came back than expected; the main measure for a discharge program | Readmissions at hospitals not scored |
| Exposure | 2024 Medicare payments at penalized hospital-condition pairs | How much Medicare spending flows through conditions where hospitals are penalized, a rough stand-in for each condition's weight in the penalty | The penalty dollars themselves, which need fields not kept in this project (future work) |

**DRG mapping caveat:** payments are linked to conditions through a DRG-to-condition mapping built for this project (`data/reference/drg_condition_map.csv`). It is not an official CMS crosswalk, and some patients are billed under DRGs that were excluded (for example, heart attack patients who receive a stent), so some condition dollars are undercounted. See the cleaning log and the notebook's sensitivity check.

## Sources

- [CMS: Hospital Readmissions Reduction Program](https://www.cms.gov/medicare/quality/value-based-programs/hospital-readmissions)
- [CMS: HRRP payment adjustment and data](https://www.cms.gov/medicare/payment/prospective-payment-systems/acute-inpatient-pps/hospital-readmissions-reduction-program-hrrp)
- [42 CFR 412.154: payment adjustment rules](https://www.law.cornell.edu/cfr/text/42/412.154)
- [CMS: FY 2027 HRRP infographic (peer groups and contribution steps)](https://www.cms.gov/files/document/fy-2027-hrrp-infographic-pdf.pdf)
