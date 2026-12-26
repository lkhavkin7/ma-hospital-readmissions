"""
build_fact.py

Builds the fact table: one row per hospital per HRRP condition.
Step 1: total the 2024 Medicare payments by hospital and condition.

Run from the repo root:
    python scripts/build_fact.py
"""

from pathlib import Path

import pandas as pd

PAYMENTS_PATH = Path("data/processed/payments_clean.csv")

HRRP_PATH = Path("data/processed/hrrp_clean.csv")

# The 9 scored MA pairs Phase 6 found with no payment rows
EXPECTED_MA_GAPS = {
    ("220052", "AMI"), ("220017", "PN"), ("220036", "COPD"), ("220175", "COPD"),
    ("220031", "CABG"), ("220052", "HIP_KNEE"), ("220066", "HIP_KNEE"),
    ("220070", "HIP_KNEE"), ("220083", "HIP_KNEE"),
}

HGI_PATH = Path("data/raw/hospital_general_info.csv")

HGI_RENAME = {
    "Facility ID": "ccn",
    "Facility Name": "hospital_name",
    "City/Town": "city",
    "State": "state",
    "ZIP Code": "zip",
    "County/Parish": "county",
    "Hospital Type": "hospital_type",
    "Hospital Ownership": "ownership",
}

FACT_OUT = Path("data/processed/fact_readmissions_and_payments.csv")
DIM_OUT = Path("data/processed/dim_hospital_info.csv")

# ccn: (note shown on the dashboard, leave out of per-hospital dollar rankings?)
HOSPITAL_NOTES = {
    "220052": ("Likely closed by a fire until Aug 13, 2024. 2024 dollars cover part of the year.", True),
    "220017": ("Closed Aug 31, 2024. 2024 dollars cover about 8 months.", True),
    "220074": ("Likely reports several campuses under one ID, so totals look large for one hospital.", False),
}


def aggregate_payments():
    # 1. Load as text first so CCNs keep their leading zeros, then convert the numbers
    df = pd.read_csv(PAYMENTS_PATH, dtype={"ccn": str, "drg": str})

    # 2. Keep only DRGs mapped to an HRRP condition
    mapped = df[df["condition"].notna()]

    # 3. One row per hospital per condition
    agg = (
        mapped.groupby(["ccn", "condition"], as_index=False)
        .agg(
            state=("state", "first"),
            inpatient_stays_2024=("discharges", "sum"),
            medicare_payments_2024=("total_medicare_payment", "sum"),
            drg_count=("drg", "nunique"),
        )
    )

    # 4. Checks
    assert not agg.duplicated(["ccn", "condition"]).any(), "grain broken: duplicate hospital-condition rows"
    assert abs(agg["medicare_payments_2024"].sum() - mapped["total_medicare_payment"].sum()) < 1, \
        "dollars lost or added while totaling"
    assert mapped.groupby("ccn")["state"].nunique().max() == 1, "a hospital has more than one state"

    return agg

def join_payments(pay):
    # 1. Load HRRP. Rename discharges so it can't be confused with 2024 inpatient stays.
    hrrp = pd.read_csv(HRRP_PATH, dtype={"ccn": str})
    hrrp = hrrp.rename(columns={"discharges": "eligible_discharges"})

    # 2. Left join: every HRRP row stays, payments attach where they exist
    pay_cols = ["ccn", "condition", "inpatient_stays_2024", "medicare_payments_2024", "drg_count"]
    df = hrrp.merge(pay[pay_cols], on=["ccn", "condition"], how="left",
                    validate="one_to_one", indicator=True)

    # 3. Label payment availability. Missing stays missing, never 0.
    df["payment_status"] = df["_merge"].map({"both": "available", "left_only": "not available"})
    df = df.drop(columns="_merge")

    # 4. Checks
    assert len(df) == 17622, "join changed the HRRP row count"
    assert not df.duplicated(["ccn", "condition"]).any(), "grain broken"

    scored = df["data_status"].isin(["complete", "counts hidden"])
    ma_gaps = set(map(tuple, df.loc[(df["state"] == "MA") & scored
                                    & (df["payment_status"] == "not available"),
                                    ["ccn", "condition"]].values))
    assert ma_gaps == EXPECTED_MA_GAPS, f"MA gaps differ from Phase 6: {ma_gaps ^ EXPECTED_MA_GAPS}"

    return df

def check_penalties(df):
    # 1. Rebuild the flag from CMS's rule
    rebuilt = (df["eligible_discharges"] >= 25) & (df["err"] > df["peer_median_err"])

    # 2. CMS's own flag, as True/False
    cms = df["penalty_flag"] == "Y"

    # 3. Compare: rows where we and CMS agree go on the diagonal
    print(pd.crosstab(rebuilt.rename("rebuilt_Y"), cms.rename("cms_Y")), "\n")

    mismatch = df[rebuilt != cms]
    print("Mismatches:", len(mismatch))
    print(mismatch[["ccn", "state", "condition", "data_status", "eligible_discharges",
                    "err", "peer_median_err", "penalty_flag"]].to_string())

    # 4. Every mismatch must be explained by 4-decimal rounding, and none may be in MA
    assert len(mismatch) == 3, "number of penalty mismatches changed"
    assert ((mismatch["err"] - mismatch["peer_median_err"]).abs() < 0.00005).all(), \
        "a mismatch is bigger than rounding can explain"
    assert (mismatch["state"] != "MA").all(), "penalty mismatch in MA"

    return mismatch

def check_dim_hospital(fact):
    # 1. Load as text: ZIP codes and CCNs keep their leading zeros
    hgi = pd.read_csv(HGI_PATH, dtype=str, usecols=list(HGI_RENAME), keep_default_na=False)
    hgi = hgi.rename(columns=HGI_RENAME)
    assert not hgi["ccn"].duplicated().any(), "a hospital is listed twice"

    # 2. Keep only hospitals in the fact table
    dim = hgi[hgi["ccn"].isin(fact["ccn"])]

    # 3. Look: fact hospitals missing from the dimension, and state disagreements
    missing = sorted(set(fact["ccn"]) - set(dim["ccn"]))
    print("Fact hospitals:", fact["ccn"].nunique(), "| found in Hospital General Info:", len(dim))
    print("Missing:", len(missing), missing[:20])

    states = (fact[["ccn", "state"]].drop_duplicates()
              .merge(dim[["ccn", "state"]], on="ccn", suffixes=("_hrrp", "_hgi")))
    print("State disagreements:", (states["state_hrrp"] != states["state_hgi"]).sum())

    print(fact.loc[fact["ccn"].isin(missing), ["ccn", "state"]].drop_duplicates()["state"].value_counts())

    return dim

def build_dim_hospital(fact, dim):
    # 1. Hospitals in the fact table but not in Hospital General Info: name and state from HRRP
    extra = (fact.loc[~fact["ccn"].isin(dim["ccn"]), ["ccn", "facility_name", "state"]]
             .drop_duplicates("ccn")
             .rename(columns={"facility_name": "hospital_name"}))

    # 2. Flag where each row came from, then stack the two
    dim = pd.concat([dim.assign(in_hgi=True), extra.assign(in_hgi=False)], ignore_index=True)

    # 3. Checks
    assert not dim["ccn"].duplicated().any(), "a hospital is listed twice"
    assert set(dim["ccn"]) == set(fact["ccn"]), "referential integrity broken"
    assert (~dim["in_hgi"]).sum() == 34, "number of hospitals missing from HGI changed"
    assert dim.loc[dim["state"] == "MA", "in_hgi"].all(), "an MA hospital is missing from HGI"

    return dim

def add_hospital_notes(dim):
    # 1. Look up each hospital. Not in the list = no note, not excluded.
    dim["data_note"] = dim["ccn"].map(lambda c: HOSPITAL_NOTES.get(c, ("", False))[0])
    dim["exclude_from_dollar_rank"] = dim["ccn"].map(lambda c: HOSPITAL_NOTES.get(c, ("", False))[1])

    # 2. Checks
    assert set(HOSPITAL_NOTES) <= set(dim["ccn"]), "a noted hospital is not in the table"
    assert (dim["data_note"] != "").sum() == 3, "expected 3 hospitals with a note"
    assert dim["exclude_from_dollar_rank"].sum() == 2, "expected 2 excluded hospitals"

    return dim


if __name__ == "__main__":
    pay = aggregate_payments()
    print("Payments by hospital x condition:", pay.shape, "\n")

    fact = join_payments(pay)
    print("Fact table:", fact.shape, "\n")

    # Match rate on scored rows, US and MA
    scored = fact[fact["data_status"].isin(["complete", "counts hidden"])]
    print("Scored rows with payments, US:", f"{(scored['payment_status'] == 'available').mean():.1%}")
    ma = fact[fact["state"] == "MA"]
    print(pd.crosstab([ma["condition"], ma["data_status"]], ma["payment_status"]), "\n")

    # Right anti-join: payment pairs that found no HRRP row
    keys = fact[["ccn", "condition"]]
    orphans = pay.merge(keys, on=["ccn", "condition"], how="left", indicator=True)
    orphans = orphans[orphans["_merge"] == "left_only"]
    print("Payment pairs with no HRRP row:", len(orphans), "| in MA:", orphans.loc[orphans["state"] == "MA", "ccn"].unique())

    check_penalties(fact)

    dim = check_dim_hospital(fact)

    dim = build_dim_hospital(fact, dim)

    dim = add_hospital_notes(dim)

    # Name and state live in dim_hospital only; Power BI connects them through ccn
    fact_out = fact.drop(columns=["facility_name", "state"])

    FACT_OUT.parent.mkdir(parents=True, exist_ok=True)
    fact_out.to_csv(FACT_OUT, index=False)
    dim.to_csv(DIM_OUT, index=False)
    print("Saved", FACT_OUT, fact_out.shape)
    print("Saved", DIM_OUT, dim.shape)

    