# Massachusetts Hospital Readmissions and Medicare Dollars

Which conditions push Massachusetts hospitals into Medicare readmission penalties, and how much Medicare inpatient money is tied to them?

## Data

| Dataset | Documentation |
|---|---|
| Hospital Readmissions Reduction Program, FY 2026 | [docs/datasets/hrrp.md](docs/datasets/hrrp.md) |
| Hospital General Information | [docs/datasets/hgi.md](docs/datasets/hgi.md) |
| Medicare Inpatient Hospitals by Provider and Service, 2024 | [docs/datasets/inp.md](docs/datasets/inp.md) |

Raw data is not stored in this repo. Run `python scripts/download.py` from the repo root to download it. `docs/download_log.csv` records the source URLs and the download date (Dec 7, 2026).