# Massachusetts Hospital Readmissions and Medicare Dollars

**Question:** Which conditions push Massachusetts hospitals into Medicare readmission penalties, and how much 2024 Medicare inpatient spending flows through the conditions where hospitals are penalized?

**Stakeholder and decision:** a Director of Quality at a Massachusetts acute care hospital, choosing which of the six HRRP conditions gets the next discharge-planning program.

> For hospital and Medicare terms (readmissions, ERR, how HRRP penalties work, discharge planning), see [docs/hrrp_background.md](docs/hrrp_background.md).

## Key findings so far

From the exploratory analysis in [notebooks/eda.ipynb](notebooks/eda.ipynb):

- **MA hospitals have more readmissions than expected on three conditions.** Compared with the rest of the US, MA's median excess readmission ratio is higher for heart failure (+0.047), COPD (+0.051) and pneumonia (+0.037). All three pass a permutation test with a Bonferroni-corrected cutoff (p = 0.0001, 0.0001 and 0.001).
- **MA hospitals are penalized more often.** 63% of scored MA hospital-condition pairs (25 or more eligible discharges) are penalized, against about 50% in the rest of the US (p = 0.002, testing whole hospitals because each hospital contributes up to six rows).
- **Pneumonia has the most excess readmissions.** About 249 more patients came back than CMS expected from July 2021 to June 2024 (about 83 a year), ahead of heart failure (150).
- **Heart failure has the most Medicare spending at penalized conditions** in 2024 ($75.5M vs $41.9M for pneumonia). Counting DRGs 177 to 179 (respiratory infections) raises pneumonia to $105.8M and puts it first on both measures.
- **Recommendation: pneumonia**, with heart failure as the runner-up. Pneumonia is first on excess readmissions under every DRG mapping tested.
- **Hip and knee looks fine statewide but is not:** MA's median is better than the rest of the US, yet five MA hospitals have hip and knee ratios of 1.38 to 1.57, far above the rest, so the problem is concentrated rather than statewide.

## Data

| Dataset | Documentation |
|---|---|
| Hospital Readmissions Reduction Program, FY 2026 | [docs/datasets/hrrp.md](docs/datasets/hrrp.md) |
| HRRP Supplemental Data File, FY 2026 | [docs/datasets/hrrp_supplemental.md](docs/datasets/hrrp_supplemental.md) |
| Hospital General Information | [docs/datasets/hgi.md](docs/datasets/hgi.md) |
| Medicare Inpatient Hospitals by Provider and Service, 2024 | [docs/datasets/inp.md](docs/datasets/inp.md) |

Readmission data covers July 2021 to June 2024. Payment data covers calendar 2024. Raw data is not stored in this repo; `docs/download_log.csv` records the source URLs and download dates (Dec 7 and Dec 12, 2026).

## How to reproduce

Run everything from the repo root.

1. Install the packages: `pip install -r requirements.txt`
2. Get the raw data: `python scripts/download.py` downloads the three public CMS catalog files. The HRRP Supplemental Data File was downloaded by hand from CMS (URL in `docs/download_log.csv`); adding it to `download.py` is still to do.
3. Clean and build:
   ```
   python scripts/clean_hrrp.py
   python scripts/clean_payments.py
   python scripts/build_fact.py
   ```
   This creates `data/processed/fact_readmissions_and_payments.csv` (one row per hospital and condition) and `data/processed/dim_hospital_info.csv` (one row per hospital).
4. Open `notebooks/eda.ipynb` and run all cells. The notebook only reads processed data; all cleaning lives in the scripts.

Every cleaning decision is recorded in [docs/cleaning_log.md](docs/cleaning_log.md).

## Repo layout

| Path | Contents |
|---|---|
| `scripts/` | Download, cleaning and build scripts |
| `data/reference/drg_condition_map.csv` | Which MS-DRGs count toward each HRRP condition, with a reason for each |
| `notebooks/profile.ipynb` | First look at each raw file |
| `notebooks/drg_mapping.ipynb` | How the DRG mapping was chosen and checked against CMS |
| `notebooks/eda.ipynb` | Exploratory analysis, statistical tests and the recommendation |
| `docs/` | Dataset notes, cleaning log, download log and the hospital background doc |

## Status

Exploratory analysis, the data model, the DAX measures and the Hospital View page are complete. Next: the overview and condition pages.