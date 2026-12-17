"""
clean_payments.py

Cleans the 2024 Medicare inpatient payment file and labels each MS-DRG with its HRRP condition.
Result: one row per hospital per MS-DRG, saved to data/processed/payments_clean.csv

Run from the repo root:
    python scripts/clean_payments.py
"""

from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/inpatient_dy2024.csv")
MAP_PATH = Path("data/reference/drg_condition_map.csv")
OUT_PATH = Path("data/processed/payments_clean.csv")

# Raw column name -> clean column name. Columns not listed here are not loaded.
RENAME = {
    "Rndrng_Prvdr_CCN": "ccn",
    "Rndrng_Prvdr_State_Abrvtn": "state",
    "DRG_Cd": "drg",
    "DRG_Desc": "drg_description",
    "Tot_Dschrgs": "discharges",
    "Avg_Mdcr_Pymt_Amt": "avg_medicare_payment",
}

CONDITIONS = {"AMI", "HF", "PN", "COPD", "CABG", "HIP_KNEE"}


def load_mapping():
    # 1. Load every DRG we considered, included or not
    mapping = pd.read_csv(MAP_PATH, dtype=str)

    # 2. Checks
    assert not mapping["drg"].duplicated().any(), "a DRG is listed twice, dollars would be double counted"
    assert mapping["drg"].str.len().eq(3).all(), "DRG code is not 3 digits"
    assert mapping["decision"].isin(["include", "exclude"]).all(), "unexpected decision"
    assert set(mapping["condition"]) == CONDITIONS, "condition codes do not match the HRRP file"

    # 3. Keep only the DRGs we decided to count
    return mapping.loc[mapping["decision"] == "include", ["drg", "condition"]]


def clean_payments(mapping):
    # 1. Load as text so CCNs and DRG codes keep their leading zeros
    df = pd.read_csv(RAW_PATH, dtype=str, encoding="latin-1", usecols=list(RENAME))
    df = df.rename(columns=RENAME)

    # 2. Convert the two number columns
    df["discharges"] = pd.to_numeric(df["discharges"])
    df["avg_medicare_payment"] = pd.to_numeric(df["avg_medicare_payment"])

    # 3. The file only has averages per stay, so multiply to get total dollars
    df["total_medicare_payment"] = df["avg_medicare_payment"] * df["discharges"]

    # 4. Add the condition. DRGs outside the mapping stay in the file with a blank condition.
    rows_before = len(df)
    df = df.merge(mapping, on="drg", how="left", validate="many_to_one")

    # 5. Checks: stop if anything differs from what profiling found
    assert len(df) == rows_before, "the merge changed the row count"
    assert len(df) == 145879, "row count changed"
    assert not df.duplicated(["ccn", "drg"]).any(), "duplicate hospital-DRG rows"
    assert df["ccn"].str.len().eq(6).all(), "CCN lost a leading zero"
    assert df["drg"].str.len().eq(3).all(), "DRG lost a leading zero"
    assert df["discharges"].min() == 11, "smallest discharge count is no longer 11"
    assert df["total_medicare_payment"].notna().all(), "missing payment"

    return df


if __name__ == "__main__":
    mapping = load_mapping()
    payments = clean_payments(mapping)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payments.to_csv(OUT_PATH, index=False)
    print("Saved", OUT_PATH, payments.shape, "\n")

    missing = sorted(set(mapping["drg"]) - set(payments["drg"]))
    print("Included DRGs with no rows anywhere in the US:", missing, "\n")

    ma = payments[(payments["state"] == "MA") & payments["condition"].notna()]
    summary = ma.groupby("condition").agg(
        hospitals=("ccn", "nunique"),
        discharges=("discharges", "sum"),
        payments=("total_medicare_payment", "sum"),
    )
    summary["avg_payment"] = (summary["payments"] / summary["discharges"]).round(0)
    summary["payments_millions"] = (summary["payments"] / 1e6).round(1)
    print(summary.drop(columns="payments").sort_values("payments_millions", ascending=False))