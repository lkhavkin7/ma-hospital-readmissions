"""
clean_hrrp.py

Cleans the public HRRP file and the CMS supplemental file, then joins them.
Result: one row per hospital per condition, saved to data/processed/hrrp_clean.csv

Run from the repo root:
    python scripts/clean_hrrp.py
"""

from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
OUT_PATH = Path("data/processed/hrrp_clean.csv")

# Public measure name -> short condition code used everywhere in this project
CONDITIONS = {
    "READM-30-AMI-HRRP": "AMI",
    "READM-30-HF-HRRP": "HF",
    "READM-30-PN-HRRP": "PN",
    "READM-30-COPD-HRRP": "COPD",
    "READM-30-CABG-HRRP": "CABG",
    "READM-30-HIP-KNEE-HRRP": "HIP_KNEE",
}

# Raw column name -> clean column name
RENAME = {
    "Facility ID": "ccn",
    "Facility Name": "facility_name",
    "State": "state",
    "Measure Name": "measure_name",
    "Number of Discharges": "discharges_public",
    "Footnote": "footnote",
    "Excess Readmission Ratio": "err",
    "Predicted Readmission Rate": "predicted_rate",
    "Expected Readmission Rate": "expected_rate",
    "Number of Readmissions": "readmissions",
    "Start Date": "start_date",
    "End Date": "end_date",
}

NUMERIC_COLS = ["discharges_public", "err", "predicted_rate", "expected_rate", "readmissions"]

# Condition code -> the name the supplemental file uses in its column headers
SUPP_NAMES = {
    "AMI": "AMI",
    "HF": "HF",
    "PN": "pneumonia",
    "COPD": "COPD",
    "CABG": "CABG",
    "HIP_KNEE": "THA/TKA",
}


def clean_public():
    # 1. Load everything as text, exactly as CMS wrote it
    df = pd.read_csv(RAW_DIR / "hrrp_fy2026.csv", dtype=str, keep_default_na=False)
    df = df.rename(columns=RENAME)

    # 2. Label each row BEFORE converting, while the text still says why it is empty
    df["data_status"] = "complete"
    df.loc[df["readmissions"] == "Too Few to Report", "data_status"] = "counts hidden"
    df.loc[df["readmissions"] == "N/A", "data_status"] = "not scored"

    # 3. Turn the two known text values into nulls, then convert to numbers
    for col in NUMERIC_COLS:
        df[col] = pd.to_numeric(df[col].replace({"N/A": None, "Too Few to Report": None}))

    # 4. Condition codes, dates, footnote
    df["condition"] = df["measure_name"].map(CONDITIONS)
    df["start_date"] = pd.to_datetime(df["start_date"], format="%m/%d/%Y")
    df["end_date"] = pd.to_datetime(df["end_date"], format="%m/%d/%Y")
    df["footnote"] = df["footnote"].replace("", None)
    df["partial_period"] = df["footnote"] == "29"

    # 5. Checks: stop if anything differs from what profiling found
    assert len(df) == 18330, "row count changed"
    assert not df.duplicated(["ccn", "condition"]).any(), "duplicate hospital-condition rows"
    assert df["condition"].notna().all(), "unmapped measure name"
    assert df["ccn"].str.len().eq(6).all(), "CCN lost a leading zero"
    assert (df["err"].isna() == (df["data_status"] == "not scored")).all(), "ERR and data_status disagree"

    return df.drop(columns="measure_name")


def clean_supplemental():
    # 1. Load as text, with "." read as null
    wide = pd.read_excel(RAW_DIR / "FY2026_HRRP_Supplemental_File.xlsx",
                         sheet_name="FR FY 2026", header=1, dtype=str, na_values=".")
    wide.columns = wide.columns.str.strip().str.replace(r"\s+", " ", regex=True)
    wide = wide[wide["Payment adjustment factor"].notna()]

    # 2. Build one small table per condition, all with the same column names
    pieces = []
    for code, name in SUPP_NAMES.items():
        piece = pd.DataFrame({
            "ccn": wide["Hospital CCN"],
            "condition": code,
            "discharges": pd.to_numeric(wide[f"Number of eligible discharges for {name}"]),
            "err_supp": pd.to_numeric(wide[f"ERR for {name}"]),
            "peer_median_err": pd.to_numeric(wide[f"Peer group median ERR for {name}"]),
            "penalty_flag": wide[f"Penalty indicator for {name}"],
        })
        pieces.append(piece)

    # 3. Stack the six tables on top of each other
    long = pd.concat(pieces, ignore_index=True)

    # 4. CMS's dictionary: "." in discharges means no eligible discharges, so 0
    long["discharges"] = long["discharges"].fillna(0).astype(int)

    # 5. Checks
    assert len(long) == 2945 * 6, "expected 6 rows per hospital"
    assert not long.duplicated(["ccn", "condition"]).any(), "duplicate hospital-condition rows"
    assert long["ccn"].str.len().eq(6).all(), "CCN lost a leading zero"
    assert long["penalty_flag"].isin(["Y", "N"]).all(), "unexpected penalty flag"

    return long


def join_files(public, supp):
    # 1. Keep only hospitals that are in both files
    df = public.merge(supp, on=["ccn", "condition"], how="inner", validate="one_to_one")

    # 2. Checks
    assert len(df) == 2937 * 6, "expected 2,937 matched hospitals x 6 conditions"

    scored = df["data_status"] != "not scored"
    assert (df.loc[scored, "discharges"] > 0).all(), "scored row with no discharges"

    has_count = df["discharges_public"].notna()
    assert (df.loc[has_count, "discharges_public"] == df.loc[has_count, "discharges"]).all(), "discharges disagree"

    assert ((df.loc[scored, "err"] - df.loc[scored, "err_supp"]).abs() < 0.0001).all(), "ERRs disagree"

    # 3. Split "not scored" into its two reasons
    df.loc[~scored & (df["discharges"] > 0), "data_status"] = "too few cases"
    df.loc[~scored & (df["discharges"] == 0), "data_status"] = "no cases"

    # 4. Drop the columns we only needed for the checks.
    #    err_supp also holds ERRs based on 1 to 24 discharges, which this project does not use.
    return df.drop(columns=["err_supp", "discharges_public"])


if __name__ == "__main__":
    public = clean_public()
    supp = clean_supplemental()
    hrrp = join_files(public, supp)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    hrrp.to_csv(OUT_PATH, index=False)
    print("Saved", OUT_PATH, hrrp.shape, "\n")

    print(hrrp["data_status"].value_counts(), "\n")

    ma = hrrp[hrrp["state"] == "MA"]
    print(pd.crosstab(ma["condition"], ma["data_status"]), "\n")
    print(pd.crosstab(ma["condition"], ma["penalty_flag"]))