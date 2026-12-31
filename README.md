# Massachusetts Hospital Readmissions and Medicare Dollars

**Which condition should a Massachusetts hospital target next to reduce Medicare readmission penalties? The data points to pneumonia.**

![Massachusetts overview page: penalty cards, excess readmissions by condition, and the gap to the national median](docs/images/ma_overview.png)

**Question:** Which conditions push Massachusetts hospitals into Medicare readmission penalties, and how much 2024 Medicare inpatient spending flows through the conditions where hospitals are penalized?

**Stakeholder and decision:** a Director of Quality at a Massachusetts acute care hospital, choosing which of six conditions gets the next discharge-planning program. The six are the ones Medicare scores in its Hospital Readmissions Reduction Program (HRRP): heart attack (AMI), bypass surgery (CABG), COPD, heart failure, hip and knee replacement, and pneumonia.

> New to hospital data? [docs/hrrp_background.md](docs/hrrp_background.md) explains readmissions, the excess readmission ratio (ERR), how penalties work, and discharge planning.

## Key findings

- **Pneumonia has the most excess readmissions.** About 249 more patients came back than CMS expected from July 2021 to June 2024 (about 83 a year), ahead of heart failure (150).
- **Heart failure has the most Medicare spending where hospitals are penalized:** $75.5M in 2024, vs $41.9M for pneumonia. Counting DRGs 177 to 179 (respiratory infections) raises pneumonia to $105.8M and puts it first on both measures.
- **Penalties are common.** 47 of the 52 scored MA hospitals are penalized on at least one condition. 63% of scored hospital-condition pairs (25 or more eligible discharges) are penalized, against about 50% in the rest of the US (p = 0.002).
- **Three conditions are clearly worse in MA.** The median ERR is higher than in the rest of the US for COPD (+0.051), heart failure (+0.047) and pneumonia (+0.037). All three pass a permutation test with a Bonferroni-corrected cutoff.
- **Hip and knee looks fine statewide, but not everywhere.** MA's median is better than the rest of the US, yet five hospitals have ERRs of 1.38 to 1.57.

**Recommendation: pneumonia**, with heart failure as the runner-up. Pneumonia is first on excess readmissions under every DRG mapping tested. A single hospital may have a different priority, which is what the Hospital View page is for.

*The dashboard compares MA with the national median (MA included). The findings above and the statistical tests compare MA with the rest of the US. That is why the dashboard gaps are slightly smaller (+0.050, +0.046 and +0.036).*

## Dashboard

Download the [Power BI file](dashboard/ma_hospital_readmissions.pbix) (opens in Power BI Desktop, free, Windows only) or view the [PDF version](dashboard/ma_hospital_readmissions.pdf).

**Condition Deep Dive:** pick a condition to see which hospitals drive it.

![Condition deep dive page for pneumonia: patient volume against ERR, and the top 10 hospitals by excess readmissions](docs/images/condition_deep_dive.png)

**Hospital View:** pick a hospital to see all six conditions and a recommended focus condition.

![Hospital view page for one hospital: six conditions with penalty status and a recommended focus condition](docs/images/hospital_view.png)

The data model is a star schema: one fact table (one row per hospital and condition) and two dimension tables (hospital and condition). Every measure was checked against pandas.

## Limitations

1. **The link between conditions and dollars is an estimate.** CMS defines these conditions by diagnosis codes, but the payment file uses DRGs (billing groups). The [mapping](data/reference/drg_condition_map.csv) was built for this project. It affects the dollar ranking, not the excess readmission ranking.
2. **Public data has gaps.** The files cover traditional Medicare patients only, not Medicare Advantage. CMS also leaves out small counts, so dollar totals are undercounts.
3. **The dollars shown are not penalty dollars.** They are 2024 payments where hospitals are penalized. The real penalty is one percentage applied across a hospital's Medicare stays. The periods also differ: readmissions cover July 2021 to June 2024, payments cover calendar 2024.
4. **One period, so no trend.** From FY 2027, CMS adds Medicare Advantage patients and shortens the period to two years.
5. **Descriptive, not causal.** The data shows where readmissions are high, not why.

## How this was built

I used an agent-assisted workflow with Claude and Claude Code.

- **The AI** explained concepts, drafted most of the Python, DAX and documentation, and checked results independently against the committed files.
- **I** chose the question and the data, made the analysis decisions, built the dashboard in Power BI, ran the code, and reviewed the output before keeping it.

Decisions I made, and why:

- **Pneumonia over heart failure.** A discharge program is judged by the readmissions it prevents, and pneumonia has the most excess readmissions. Heart failure leads on spending as mapped, so it is the runner-up.
- **Patients who died in the hospital are left out of the heart attack dollars** (DRGs 283 to 285). The measure counts patients who come back within 30 days of going home, and these patients could not.
- **No yellow "warning" status on the dashboard.** CMS penalizes a hospital for being above its peer group's median, not for being above 1.0. A yellow label at 1.0 would suggest a rule that does not exist.

All 44 cleaning and modeling decisions are in [docs/cleaning_log.md](docs/cleaning_log.md).

## Data

| Dataset | Documentation |
|---|---|
| Hospital Readmissions Reduction Program, FY 2026 | [docs/datasets/hrrp.md](docs/datasets/hrrp.md) |
| HRRP Supplemental Data File, FY 2026 | [docs/datasets/hrrp_supplemental.md](docs/datasets/hrrp_supplemental.md) |
| Hospital General Information | [docs/datasets/hgi.md](docs/datasets/hgi.md) |
| Medicare Inpatient Hospitals by Provider and Service, 2024 | [docs/datasets/inp.md](docs/datasets/inp.md) |

All four files are public CMS data. They are not stored in this repo. [docs/download_log.csv](docs/download_log.csv) records the source URLs, sizes and download dates (Dec 7 and Dec 12, 2026).

## How to reproduce

Built with Python 3.11. Run everything from the repo root.

1. Install the packages: `pip install -r requirements.txt`
2. Get the raw data: `python scripts/download.py` downloads all four files and skips any you already have.
3. Clean and build:
   ```
   python scripts/clean_hrrp.py
   python scripts/clean_payments.py
   python scripts/build_fact.py
   ```
4. Open `notebooks/eda.ipynb` and run all cells.

CMS updates some of these files during the year. If a file has changed, the scripts may stop at a check instead of quietly giving different numbers.

## Repo layout

| Path | Contents |
|---|---|
| `dashboard/` | Power BI file, PDF export, and the focus condition check |
| `scripts/` | Download, cleaning and build scripts |
| `data/reference/drg_condition_map.csv` | Which DRGs count toward each condition, with a reason for each |
| `notebooks/eda.ipynb` | Exploratory analysis, statistical tests and the recommendation |
| `notebooks/drg_mapping.ipynb` | How the DRG mapping was chosen and checked against CMS |
| `notebooks/profile.ipynb` | First look at each raw file |
| `docs/` | Dataset notes, cleaning log, download log and hospital background |