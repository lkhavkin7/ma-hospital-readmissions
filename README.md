# Massachusetts Hospital Readmissions and Medicare Dollars

Which conditions push Massachusetts hospitals into Medicare readmission penalties, and how much Medicare inpatient money is tied to them?

> For hospital and Medicare terms (readmissions, ERR, how HRRP penalties work, discharge planning), see [docs/hrrp_background.md](docs/hrrp_background.md).

## Data

| Dataset | Documentation |
|---|---|
| Hospital Readmissions Reduction Program, FY 2026 | [docs/datasets/hrrp.md](docs/datasets/hrrp.md) |
| HRRP Supplemental Data File, FY 2026 | [docs/datasets/hrrp_supplemental.md](docs/datasets/hrrp_supplemental.md) |
| Hospital General Information | [docs/datasets/hgi.md](docs/datasets/hgi.md) |
| Medicare Inpatient Hospitals by Provider and Service, 2024 | [docs/datasets/inp.md](docs/datasets/inp.md) |

Raw data is not stored in this repo. Run `python scripts/download.py` from the repo root to download it. `docs/download_log.csv` records the source URLs and download dates (Dec 7 and Dec 12, 2026).

Then run `python scripts/clean_hrrp.py` to build the cleaned HRRP file. Every cleaning decision is in [docs/cleaning_log.md](docs/cleaning_log.md).