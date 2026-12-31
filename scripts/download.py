"""
download.py

Downloads the four raw CMS files into data/raw/ and records where each one
came from in docs/download_log.csv.

Files that are already in data/raw/ are skipped, never overwritten, and keep
their original row in the log.

Run from the repo root:
    python scripts/download.py
"""

import csv
import io
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

# Folders, relative to the repo root
RAW_DIR = Path("data/raw")
LOG_PATH = Path("docs/download_log.csv")
LOG_COLUMNS = ["name", "file", "url", "downloaded_at_utc", "size_bytes"]

# Provider Data Catalog API: give it a dataset ID, it returns the dataset's details
PDC_API = "https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/{dataset_id}"

# The four sources.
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
    {
        "name": "HRRP Supplemental FY 2026",
        "url": "https://www.cms.gov/files/zip/fy2026-hospital-readmissions-reduction-program-supplemental-data-file.zip",
        "save_as": "FY2026_HRRP_Supplemental_File.xlsx",
        "zipped": True,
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
    """Stream a file to disk in chunks so large files don't fill memory.

    The data goes to a temporary .part file first and is renamed at the end.
    If the connection drops halfway, no half-finished file is left under the
    real name, where the next run would skip it as "already downloaded".
    """
    part = dest.with_name(dest.name + ".part")
    with requests.get(url, stream=True, timeout=120) as response:
        response.raise_for_status()
        with open(part, "wb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                f.write(chunk)
    part.replace(dest)
    return dest.stat().st_size


def download_from_zip(url, dest):
    """Download a zip into memory and save the one Excel file inside it."""
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as z:
        excel_files = [name for name in z.namelist() if name.lower().endswith(".xlsx")]
        if len(excel_files) != 1:
            raise ValueError(f"Expected 1 Excel file in {url}, found {excel_files}")
        dest.write_bytes(z.read(excel_files[0]))
    return dest.stat().st_size


def read_log():
    """Return the existing log rows, keyed by file name."""
    if not LOG_PATH.exists():
        return {}
    with open(LOG_PATH, newline="") as f:
        # The log was written on Windows, so paths may use backslashes
        return {row["file"].replace("\\", "/").split("/")[-1]: row for row in csv.DictReader(f)}


def write_log(log):
    with open(LOG_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
        writer.writeheader()
        writer.writerows(log.values())


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    log = read_log()

    for source in SOURCES:
        file_name = source["save_as"]
        dest = RAW_DIR / file_name

        # Already downloaded: leave the file and its log row alone
        if dest.exists():
            print(f"Already have {file_name}, skipping")
            continue

        print(f"Downloading {source['name']} ...")
        if "dataset_id" in source:
            url = resolve_catalog_url(source["dataset_id"], source["must_contain"])
        else:
            url = source["url"]

        if source.get("zipped"):
            size = download_from_zip(url, dest)
        else:
            size = download(url, dest)
        print(f"  saved {dest} ({size:,} bytes)")

        # A different size means CMS changed the file since this project used it
        old_row = log.get(file_name)
        if old_row and int(old_row["size_bytes"]) != size:
            print(f"  note: the project used a version with {int(old_row['size_bytes']):,} bytes")

        # Save the log after every download, so a later failure does not lose this row
        log[file_name] = {
            "name": source["name"],
            "file": dest.as_posix(),
            "url": url,
            "downloaded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "size_bytes": size,
        }
        write_log(log)

    print("Done")


if __name__ == "__main__":
    main()