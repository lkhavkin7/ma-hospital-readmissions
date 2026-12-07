"""
01_download.py

Downloads the three raw CMS files into data/raw/ and records where each one
came from in docs/download_log.csv.

Run from the repo root:
    python scripts/01_download.py
"""

import csv
from datetime import datetime, timezone
from pathlib import Path

import requests

# Folders, relative to the repo root
RAW_DIR = Path("data/raw")
LOG_PATH = Path("docs/download_log.csv")

# Provider Data Catalog API: give it a dataset ID, it returns the dataset's details
PDC_API = "https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/{dataset_id}"

# The three sources.
# Catalog files are looked up by dataset ID. "must_contain" is a safety check:
# if CMS swaps in a different year, the script stops instead of silently
# downloading the wrong data.
SOURCES = [
    {
        "name": "HRRP FY 2026",
        "dataset_id": "9n3s-kdb3",
        "must_contain": "FY_2026",
        "save_as": "hrrp_fy2026.csv",
    },
    {
        "name": "Hospital General Information",
        "dataset_id": "xubh-q36u",
        "must_contain": "Hospital_General_Information",
        "save_as": "hospital_general_info.csv",
    },
    {
        "name": "Medicare Inpatient by Provider and Service, DY 2024",
        "url": "https://data.cms.gov/sites/default/files/2026-04/828defb5-c9e6-4442-8c1b-f27bc0799daf/MUP_INP_RY26_P03_V10_DY24_PrvSvc.CSV",
        "save_as": "inpatient_dy2024.csv",
    },
]


def resolve_catalog_url(dataset_id, must_contain):
    """Ask the catalog API for the current CSV link of a dataset."""
    response = requests.get(PDC_API.format(dataset_id=dataset_id), timeout=30)
    response.raise_for_status()
    metadata = response.json()

    for dist in metadata["distribution"]:
        # Some API versions nest the fields under "data"
        dist = dist.get("data", dist)
        if dist.get("mediaType") == "text/csv":
            url = dist["downloadURL"]
            if must_contain not in url:
                raise ValueError(
                    f"Dataset {dataset_id} now points to {url}, "
                    f"which does not contain '{must_contain}'. Check before using it."
                )
            return url

    raise ValueError(f"No CSV found for dataset {dataset_id}")


def download(url, dest):
    """Stream a file to disk in chunks so large files don't fill memory."""
    with requests.get(url, stream=True, timeout=120) as response:
        response.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                f.write(chunk)
    return dest.stat().st_size


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    log_rows = []
    for source in SOURCES:
        if "dataset_id" in source:
            url = resolve_catalog_url(source["dataset_id"], source["must_contain"])
        else:
            url = source["url"]

        dest = RAW_DIR / source["save_as"]
        print(f"Downloading {source['name']} ...")
        size = download(url, dest)
        print(f"  saved {dest} ({size / 1_000_000:.1f} MB)")

        log_rows.append({
            "name": source["name"],
            "file": str(dest),
            "url": url,
            "downloaded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "size_bytes": size,
        })

    with open(LOG_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=log_rows[0].keys())
        writer.writeheader()
        writer.writerows(log_rows)
    print(f"Log written to {LOG_PATH}")


if __name__ == "__main__":
    main()