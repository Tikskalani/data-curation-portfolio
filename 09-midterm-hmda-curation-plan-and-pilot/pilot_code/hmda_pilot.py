"""ITAI 3375 midterm pilot: audit the 2023 Fort Bend County HMDA public LAR and test one assumption.

Riskiest assumption in the plan (see planning document, Section 3):
    "Group level denial rates from the public modified LAR are reliable enough to support a
     fair-lending style screen, even though race is 'Not Available' on about 3 in 10 records."

What this script does, in order:
    1. audit   : validation rules, profile counts, four equity checks, a seeded sample for hand review
    2. pilot   : defines a deliberate subset (home purchase, first lien, owner occupied, site built),
                 computes denial rates by race with Wilson intervals, then stress tests the result
                 against how the missing race values are handled.

Usage:
    python fetch_data.py              # once, downloads data/fort_bend_2023.csv
    python hmda_pilot.py all          # audit + pilot, writes outputs/
    python hmda_pilot.py audit
    python hmda_pilot.py pilot
    python hmda_pilot.py replicate    # needs data/fort_bend_2024.csv etc. from fetch_data.py --years 2024 2025

This is a screening exercise on public data. It does not establish or rule out discrimination.
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
DATA = HERE / "data" / "fort_bend_2023.csv"
OUT = HERE / "outputs"
LAB05_SEED = 3375      # seed of the 25 records already read by hand in Lab 05
REVIEW_SEED = 20261006  # seed of the fresh 50 records read for this midterm

log = logging.getLogger("hmda_pilot")

# action_taken codes (HMDA LAR field dictionary)
ORIGINATED, APPROVED_NOT_ACCEPTED, DENIED = "1", "2", "3"
WITHDRAWN, INCOMPLETE, PURCHASED, PREAPPROVAL_DENIED, PREAPPROVAL_APPROVED = "4", "5", "6", "7", "8"
DECIDED = {ORIGINATED, APPROVED_NOT_ACCEPTED, DENIED}  # applications that reached a credit decision

# Census Bureau county population estimates, Vintage 2023 (July 1 2023, file cc-est2023-alldata-48), race alone,
# any ethnicity, percent of ALL residents of Fort Bend County. Same benchmark and values I used in Lab 05 so the two
# documents agree. This is a population baseline only: applicants are adults who reached a mortgage application,
# which is a different population, so it is context for "who is in the data" and not a target to match.
# The QuickFacts page now shows later estimates (ACS 2020-2024: White 48.4, Black 22.5, Asian 23.9), which is why
# the vintage matters. Categories without a comparable census row are left out.
CENSUS_V2023 = {
    "White": 51.4,
    "Black or African American": 22.7,
    "Asian": 22.7,
    "American Indian or Alaska Native": 0.6,
    "Native Hawaiian or Other Pacific Islander": 0.1,
}


# --------------------------------------------------------------------------- loading
def load(path: Path = DATA) -> pd.DataFrame:
    """Read the LAR as strings. Everything stays text until a rule needs a number,
    because the file mixes numbers with sentinels ('Exempt', '8888', '1111') in the same column."""
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run `python fetch_data.py` first.")
    df = pd.read_csv(path, dtype=str, low_memory=False)
    if df.empty:
        raise ValueError("input file has no rows")
    required = {"action_taken", "derived_race", "loan_purpose", "occupancy_type", "lei"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"expected columns missing from input: {sorted(missing)}")
    log.info("loaded %s rows x %s columns", f"{len(df):,}", df.shape[1])
    return df


def num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


# --------------------------------------------------------------------------- validation rules
def validation_report(df: pd.DataFrame) -> pd.DataFrame:
    """Each rule returns a boolean mask of records that fail it. Counts are over all rows."""
    income = num(df["income"])
    ltv = num(df["loan_to_value_ratio"])
    amount = num(df["loan_amount"])
    value = num(df["property_value"])
    # Loan amount and property value are each rounded to a $10,000 interval midpoint, so the stated LTV on a
    # FIRST lien home purchase can legitimately differ from amount/value by the rounding. Outside that band it is inconsistent.
    lo = (amount - 5000) / (value + 5000) * 100 - 0.5
    hi = (amount + 5000) / (value - 5000) * 100 + 0.5
    first_lien_purchase = df["lien_status"].eq("1") & df["loan_purpose"].eq("1") & ltv.notna() & value.notna()
    ltv_inconsistent = first_lien_purchase & (ltv.lt(lo) | ltv.gt(hi))
    rules: list[tuple[str, str, pd.Series]] = [
        ("R01", "Exact duplicate row (extra copies after the first)", df.duplicated(keep="first")),
        ("R02", "applicant_age = 8888 (age not available)", df["applicant_age"].eq("8888")),
        ("R03", "income missing", df["income"].isna()),
        ("R04", "income negative", income.lt(0)),
        ("R05", "income exactly zero", income.eq(0)),
        ("R06", "income above 5,000 (thousands, i.e. over $5 million)", income.gt(5000)),
        ("R07", "loan_to_value_ratio above 150", ltv.gt(150)),
        ("R08", "census_tract missing", df["census_tract"].isna()),
        ("R09", "interest_rate reported as 'Exempt'", df["interest_rate"].eq("Exempt")),
        ("R10", "derived_race = Race Not Available", df["derived_race"].eq("Race Not Available")),
        ("R11", "derived_ethnicity = Ethnicity Not Available", df["derived_ethnicity"].eq("Ethnicity Not Available")),
        ("R12", "derived_sex = Sex Not Available", df["derived_sex"].eq("Sex Not Available")),
        ("R13", "loan_amount not on a $5,000 midpoint (documented rounding rule broken)", amount.mod(10000).ne(5000)),
        ("R14", "loan_to_value_ratio missing (blank)", df["loan_to_value_ratio"].isna()),
        ("R15", "debt_to_income_ratio missing (blank)", df["debt_to_income_ratio"].isna()),
        ("R16", "first lien home purchase: LTV outside what loan_amount / property_value allow after rounding", ltv_inconsistent),
    ]
    rows = [
        {"rule": rid, "description": desc, "n_fail": int(mask.sum()), "pct_of_rows": round(100 * mask.mean(), 2)}
        for rid, desc, mask in rules
    ]
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- statistics helpers
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval. Preferred over the normal interval for small n or rates near 0 or 1."""
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (centre - half, centre + half)


# --------------------------------------------------------------------------- audit
def profile(df: pd.DataFrame) -> dict:
    return {
        "rows": len(df),
        "columns": int(df.shape[1]),
        "distinct_lenders_lei": int(df["lei"].nunique()),
        "distinct_census_tracts": int(df["census_tract"].nunique()),
        "action_taken_counts": df["action_taken"].value_counts().sort_index().to_dict(),
    }


def who_is_in_the_data(df: pd.DataFrame) -> pd.DataFrame:
    """Equity check 1. Share of all rows and of decided applications, by derived_race."""
    dec = df[df["action_taken"].isin(DECIDED)]
    out = pd.DataFrame(
        {
            "n_all_rows": df["derived_race"].value_counts(),
            "n_decided_applications": dec["derived_race"].value_counts(),
        }
    ).fillna(0).astype(int)
    out["pct_all_rows"] = (100 * out["n_all_rows"] / out["n_all_rows"].sum()).round(1)
    out["pct_decided"] = (100 * out["n_decided_applications"] / out["n_decided_applications"].sum()).round(1)
    known_total = out.drop(index="Race Not Available", errors="ignore")["n_decided_applications"].sum()
    out["pct_decided_of_known_race"] = (100 * out["n_decided_applications"] / known_total).round(1)
    out.loc["Race Not Available", "pct_decided_of_known_race"] = np.nan
    out["census_v2023_pct_all_residents"] = pd.Series(CENSUS_V2023)
    return out.sort_values("n_all_rows", ascending=False)


def quality_by_group(df: pd.DataFrame) -> pd.DataFrame:
    """Equity checks 2 and 3. Among decided applications, how often are key underwriting fields
    missing, by race. Uneven missingness means any model or screen is built on uneven evidence."""
    dec = df[df["action_taken"].isin(DECIDED)].copy()
    dec["income_missing"] = dec["income"].isna()
    dec["ltv_missing"] = dec["loan_to_value_ratio"].isna()
    dec["dti_missing"] = dec["debt_to_income_ratio"].isna()
    dec["age_8888"] = dec["applicant_age"].eq("8888")
    cols = ["income_missing", "ltv_missing", "dti_missing", "age_8888"]
    g = dec.groupby("derived_race")[cols].mean().mul(100).round(1)
    g.insert(0, "n_decided", dec.groupby("derived_race").size())
    # interest_rate is deliberately left out: it is blank for denials by design (no loan was made),
    # so its missingness would just echo the denial rate and mislead.
    return g.sort_values("n_decided", ascending=False)


def hand_review_sample(df: pd.DataFrame, n: int = 50) -> pd.DataFrame:
    """Seeded random sample of whole records for reading by eye, excluding the 25 read in Lab 05.
    The blank review columns are filled in by the person who reads the records."""
    cols = [
        "lei", "census_tract", "action_taken", "loan_purpose", "loan_type", "occupancy_type",
        "loan_amount", "income", "loan_to_value_ratio", "debt_to_income_ratio", "interest_rate",
        "property_value", "applicant_age", "derived_race", "derived_ethnicity", "derived_sex",
        "applicant_race_observed", "denial_reason-1", "purchaser_type",
    ]
    already_read = df.sample(n=25, random_state=LAB05_SEED).index  # Lab 05 sample: do not count the same records twice
    s = df.drop(index=already_read).sample(n=n, random_state=REVIEW_SEED)[cols].copy()
    s.insert(0, "row_in_file", s.index + 2)  # +2 = header line + 1-based, matches the csv line number
    s["problem"] = ""
    s["note"] = ""
    return s.sort_values("row_in_file")



def extra_checks(df: pd.DataFrame) -> dict:
    """Numbers used in the planning document that do not fit the other tables."""
    dup = df.duplicated(keep="first")
    lender_counts = df["lei"].value_counts()
    exempt = df["interest_rate"].eq("Exempt")
    return {
        "duplicate_rows_extra_copies": int(dup.sum()),
        "duplicate_rows_by_action": df[dup]["action_taken"].value_counts().to_dict(),
        "exempt_rows": int(exempt.sum()),
        "exempt_distinct_lenders": int(df[exempt]["lei"].nunique()),
        "age_8888_by_action": df[df["applicant_age"].eq("8888")]["action_taken"].value_counts().to_dict(),
        "income_missing_by_action": df[df["income"].isna()]["action_taken"].value_counts().to_dict(),
        "tract_missing_by_action": df[df["census_tract"].isna()]["action_taken"].value_counts().to_dict(),
        "top10_lenders_share_pct": round(100 * lender_counts.head(10).sum() / len(df), 1),
        "top1_lender_share_pct": round(100 * lender_counts.iloc[0] / len(df), 1),
        "lenders_with_fewer_than_10_rows": int((lender_counts < 10).sum()),
        "na_race_top10_lenders_share_pct": round(
            100 * df[df["derived_race"].eq("Race Not Available")]["lei"].value_counts().head(10).sum()
            / int(df["derived_race"].eq("Race Not Available").sum()), 1),
        "purchased_loans_share_of_na_race_pct": round(
            100 * int((df["action_taken"].eq(PURCHASED) & df["derived_race"].eq("Race Not Available")).sum())
            / int(df["derived_race"].eq("Race Not Available").sum()), 1),
        "purchased_loans_na_race_n": int((df["action_taken"].eq(PURCHASED) & df["derived_race"].eq("Race Not Available")).sum()),
        "race_not_available_decided_applications_n": int((df["action_taken"].isin(DECIDED) & df["derived_race"].eq("Race Not Available")).sum()),
        "race_observed_by_visual_or_surname_n": int(df["applicant_race_observed"].eq("1").sum()),
        "loan_type_counts": df["loan_type"].value_counts().to_dict(),
        "negative_income_values": sorted(num(df["income"])[num(df["income"]).lt(0)].astype(int).tolist()),
        "ltv_above_150_values": sorted(num(df["loan_to_value_ratio"])[num(df["loan_to_value_ratio"]).gt(150)].round(0).astype(int).tolist()),
        "dti_exact_number_rows": int(num(df["debt_to_income_ratio"]).notna().sum()),
        "dti_bucket_rows": int(df["debt_to_income_ratio"].str.contains("%", na=False).sum()),
        "dti_exempt_rows": int(df["debt_to_income_ratio"].eq("Exempt").sum()),
        "dti_blank_rows": int(df["debt_to_income_ratio"].isna().sum()),
        "second_lien_rows": int(df["lien_status"].eq("2").sum()),
        "income_max_thousands": float(num(df["income"]).max()),
        "loan_amount_max": float(num(df["loan_amount"]).max()),
    }

# --------------------------------------------------------------------------- pilot
def pilot_population(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Deliberate subset: conventional screening population used in most fair-lending first looks.
    Returns (subset, funnel). Every step records what it removed so the filter is itself auditable."""
    steps: list[tuple[str, pd.Series]] = [
        ("start: all rows", pd.Series(True, index=df.index)),
        ("credit decision reached (action 1, 2 or 3)", df["action_taken"].isin(DECIDED)),
        ("home purchase (loan_purpose 1)", df["loan_purpose"].eq("1")),
        ("owner occupied principal residence (occupancy 1)", df["occupancy_type"].eq("1")),
        ("first lien (lien_status 1)", df["lien_status"].eq("1")),
        ("1 unit, site built", df["total_units"].eq("1") & df["construction_method"].eq("1")),
        ("not reverse mortgage / open-end / business purpose",
         df["reverse_mortgage"].eq("2") & df["open-end_line_of_credit"].eq("2") & df["business_or_commercial_purpose"].eq("2")),
    ]
    keep = pd.Series(True, index=df.index)
    rows = []
    prev = len(df)
    for name, cond in steps:
        keep &= cond
        n = int(keep.sum())
        rows.append({"step": name, "rows_remaining": n, "removed_by_step": prev - n if name != steps[0][0] else 0})
        prev = n
    funnel = pd.DataFrame(rows)
    sub = df[keep].copy()
    sub["denied"] = sub["action_taken"].eq(DENIED).astype(int)
    log.info("pilot subset: %s of %s rows", f"{len(sub):,}", f"{len(df):,}")
    return sub, funnel


def funnel_composition(df: pd.DataFrame, sub: pd.DataFrame) -> pd.DataFrame:
    """Equity check 4. Race mix of what the filters removed vs what they kept (as % of each group)."""
    removed = df.drop(index=sub.index)
    out = pd.DataFrame({"kept_n": sub["derived_race"].value_counts(), "removed_n": removed["derived_race"].value_counts()}).fillna(0).astype(int)
    out["kept_pct"] = (100 * out["kept_n"] / out["kept_n"].sum()).round(1)
    out["removed_pct"] = (100 * out["removed_n"] / out["removed_n"].sum()).round(1)
    out["pct_of_group_removed"] = (100 * out["removed_n"] / (out["kept_n"] + out["removed_n"])).round(1)
    return out.sort_values("kept_n", ascending=False)


KEEP_COLUMNS = [
    "activity_year", "lei", "derived_loan_product_type", "derived_dwelling_category", "derived_ethnicity",
    "derived_race", "derived_sex", "action_taken", "purchaser_type", "preapproval", "loan_type", "loan_purpose",
    "lien_status", "occupancy_type", "loan_amount", "loan_to_value_ratio", "interest_rate", "rate_spread",
    "loan_term", "property_value", "income", "debt_to_income_ratio", "applicant_age",
    "applicant_credit_score_type", "applicant_race_observed", "submission_of_application", "denial_reason-1",
]
# Deliberately NOT kept (see planning document, Section 3): census_tract (re-identification risk, not needed for the
# pilot question), the -2..-5 race/ethnicity/AUS/denial_reason columns (empty by design, derived_* cover them),
# co-applicant detail, and columns that are 98 to 100 percent empty.


def curate(sub: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Turn the pilot subset into a typed, flagged file. Nothing is silently changed: every value that is blanked
    is counted in the returned log, and the original text of the raw file is never touched."""
    out = sub[KEEP_COLUMNS + ["denied"]].copy()
    log: list[dict] = []

    def blank(mask: pd.Series, col: str, rule: str) -> None:
        log.append({"rule": rule, "column": col, "values_blanked": int(mask.sum())})

    income = num(out["income"])
    out["income_flag"] = "ok"
    for flag, mask in [("missing", income.isna()), ("negative", income.lt(0)),
                       ("zero_placeholder", income.eq(0)), ("over_5000_thousands", income.gt(5000))]:
        out.loc[mask & out["income_flag"].eq("ok"), "income_flag"] = flag
        blank(mask, "income", f"income {flag}")
    out["income_k"] = income.where(out["income_flag"].eq("ok"))

    ltv = num(out["loan_to_value_ratio"])
    out["ltv_flag"] = "ok"
    out.loc[out["loan_to_value_ratio"].eq("Exempt"), "ltv_flag"] = "exempt"
    out.loc[out["loan_to_value_ratio"].isna(), "ltv_flag"] = "missing"
    out.loc[ltv.gt(150), "ltv_flag"] = "over_150"
    blank(ltv.gt(150), "loan_to_value_ratio", "ltv above 150")
    blank(out["loan_to_value_ratio"].eq("Exempt"), "loan_to_value_ratio", "ltv Exempt")
    out["ltv_clean"] = ltv.where(out["ltv_flag"].eq("ok"))
    out["ltv_is_combined"] = out["lien_status"].eq("2")  # second lien: LTV is combined LTV, not loan / value

    dti_text = out["debt_to_income_ratio"]
    out["dti_exact"] = num(dti_text)
    out["dti_bucket"] = dti_text.where(dti_text.str.contains("%", na=False))
    blank(dti_text.eq("Exempt"), "debt_to_income_ratio", "dti Exempt")

    out["exempt_any"] = out.drop(columns=["denied"]).eq("Exempt").any(axis=1)
    out["race_known"] = ~out["derived_race"].eq("Race Not Available")
    out["race_is_household_type"] = out["derived_race"].eq("Joint")  # not a race: applicant and co-applicant differ
    out["age_group"] = out["applicant_age"].where(~out["applicant_age"].eq("8888"), "not available")
    out["duplicate_flag"] = sub.duplicated(keep=False).reindex(out.index)  # flagged, never dropped (no key to confirm)
    log.append({"rule": "exact duplicate rows flagged, not dropped", "column": "(row)",
                "values_blanked": int(out["duplicate_flag"].sum())})
    return out, pd.DataFrame(log)



def denial_table(sub: pd.DataFrame, by: str = "derived_race") -> pd.DataFrame:
    rows = []
    for grp, g in sub.groupby(by):
        n, k = len(g), int(g["denied"].sum())
        lo, hi = wilson(k, n)
        rows.append({by: grp, "n": n, "denied": k, "denial_rate_pct": round(100 * k / n, 1),
                     "ci95_low": round(100 * lo, 1), "ci95_high": round(100 * hi, 1),
                     "thin_group_flag": n < 100})
    return pd.DataFrame(rows).sort_values("n", ascending=False).reset_index(drop=True)


def manski_bounds(k_g: int, n_g: int, k_na: int, n_na: int) -> tuple[float, float]:
    """Worst case bounds on a group's true denial rate if the n_na 'Race Not Available' applicants
    could belong to this group in any number m (0..n_na) with any feasible number of denials.
    No assumption about why race is missing, which is the point: it shows how much the missing
    values alone can move the answer."""
    lo, hi = 1.0, 0.0
    for m in range(n_na + 1):
        x_min = max(0, m - (n_na - k_na))
        x_max = min(m, k_na)
        lo = min(lo, (k_g + x_min) / (n_g + m))
        hi = max(hi, (k_g + x_max) / (n_g + m))
    return lo, hi


def na_sensitivity(sub: pd.DataFrame) -> dict:
    """The pilot's actual test. Does the Black vs White denial gap depend on how 'Race Not Available' is treated?"""
    known = sub[sub["derived_race"] != "Race Not Available"]
    na = sub[sub["derived_race"] == "Race Not Available"]
    res: dict = {"n_subset": len(sub), "n_na": len(na), "pct_na": round(100 * len(na) / len(sub), 1)}

    def rate(frame: pd.DataFrame, race: str) -> tuple[int, int]:
        g = frame[frame["derived_race"] == race]
        return int(g["denied"].sum()), len(g)

    kb, nb = rate(known, "Black or African American")
    kw, nw = rate(known, "White")
    ka, na_n = rate(known, "Asian")
    res["T1_complete_case"] = {
        "black_rate": round(100 * kb / nb, 2), "white_rate": round(100 * kw / nw, 2),
        "asian_rate": round(100 * ka / na_n, 2), "black_minus_white_pts": round(100 * (kb / nb - kw / nw), 2),
    }
    res["denial_rate_na_pct"] = round(100 * na["denied"].mean(), 2)
    res["denial_rate_known_pct"] = round(100 * known["denied"].mean(), 2)

    # T2: drop the five lenders contributing the most NA records inside the subset
    top = na["lei"].value_counts().head(5)
    res["top5_na_lenders_share_of_na_pct"] = round(100 * top.sum() / len(na), 1)
    trimmed = known[~known["lei"].isin(top.index)]
    kb2, nb2 = rate(trimmed, "Black or African American")
    kw2, nw2 = rate(trimmed, "White")
    res["T2_drop_top5_na_lenders"] = {
        "n_remaining_known": len(trimmed),
        "black_rate": round(100 * kb2 / nb2, 2), "white_rate": round(100 * kw2 / nw2, 2),
        "black_minus_white_pts": round(100 * (kb2 / nb2 - kw2 / nw2), 2),
    }

    # T3: worst case bounds with no assumption about the missing race values
    k_na, n_na = int(na["denied"].sum()), len(na)
    bl, bh = manski_bounds(kb, nb, k_na, n_na)
    wl, wh = manski_bounds(kw, nw, k_na, n_na)
    res["T3_worst_case_bounds"] = {
        "black_rate_range": [round(100 * bl, 2), round(100 * bh, 2)],
        "white_rate_range": [round(100 * wl, 2), round(100 * wh, 2)],
        "gap_range_pts": [round(100 * (bl - wh), 2), round(100 * (bh - wl), 2)],
        "note": "conservative: treats Black and White bounds as if the NA pool could be fully assigned to each",
    }

    # T4: stratify by loan type so FHA/VA vs conventional mix cannot create the gap
    strata = {}
    for code, name in {"1": "conventional", "2": "FHA", "3": "VA"}.items():
        s = known[known["loan_type"] == code]
        kb3, nb3 = rate(s, "Black or African American")
        kw3, nw3 = rate(s, "White")
        if nb3 and nw3:
            strata[name] = {"n_black": nb3, "n_white": nw3,
                            "black_rate": round(100 * kb3 / nb3, 2), "white_rate": round(100 * kw3 / nw3, 2),
                            "gap_pts": round(100 * (kb3 / nb3 - kw3 / nw3), 2)}
    res["T4_by_loan_type"] = strata

    # T5: how much of the NA pool is lender-concentrated, and what share is 'observed' flag
    res["na_applicant_race_observed_codes"] = na["applicant_race_observed"].value_counts().to_dict()
    res["na_by_submission_of_application"] = na["submission_of_application"].value_counts().to_dict()
    return res


def missing_race_by_action(df: pd.DataFrame) -> pd.DataFrame:
    """Where does 'Race Not Available' come from? Cross-tab on action_taken."""
    t = pd.crosstab(df["action_taken"], df["derived_race"].eq("Race Not Available"))
    t.columns = ["race_known", "race_not_available"]
    t["pct_not_available"] = (100 * t["race_not_available"] / t.sum(axis=1)).round(1)
    return t



def replicate(paths: list[Path]) -> pd.DataFrame:
    """Run the same subset and the same missing-race tests on other years. If the 2023 result were an accident
    of one year's reporting, it would not repeat."""
    rows = []
    for path in paths:
        df = load(path)
        sub, _ = pilot_population(df)
        s = na_sensitivity(sub)
        rows.append({
            "file": path.name,
            "activity_year": df["activity_year"].iloc[0],
            "rows": len(df),
            "subset_rows": len(sub),
            "pct_race_na_all_rows": round(100 * df["derived_race"].eq("Race Not Available").mean(), 1),
            "pct_race_na_in_subset": s["pct_na"],
            "black_rate_pct": s["T1_complete_case"]["black_rate"],
            "white_rate_pct": s["T1_complete_case"]["white_rate"],
            "gap_complete_case_pts": s["T1_complete_case"]["black_minus_white_pts"],
            "gap_drop_top5_na_lenders_pts": s["T2_drop_top5_na_lenders"]["black_minus_white_pts"],
            "gap_worst_case_low_pts": s["T3_worst_case_bounds"]["gap_range_pts"][0],
            "gap_worst_case_high_pts": s["T3_worst_case_bounds"]["gap_range_pts"][1],
        })
    return pd.DataFrame(rows)

# --------------------------------------------------------------------------- orchestration
def run_audit(df: pd.DataFrame) -> dict:
    OUT.mkdir(exist_ok=True)
    prof = profile(df)
    vr = validation_report(df)
    vr.to_csv(OUT / "validation_report.csv", index=False)
    wi = who_is_in_the_data(df)
    wi.to_csv(OUT / "who_is_in_the_data.csv")
    q = quality_by_group(df)
    q.to_csv(OUT / "quality_by_group.csv")
    mr = missing_race_by_action(df)
    mr.to_csv(OUT / "missing_race_by_action.csv")
    hand_review_sample(df).to_csv(OUT / "hand_review_sample.csv", index=False)
    (OUT / "profile.json").write_text(json.dumps(prof, indent=2, default=str))
    (OUT / "extra_checks.json").write_text(json.dumps(extra_checks(df), indent=2, default=str))
    log.info("audit outputs written to %s", OUT)
    return {"profile": prof, "validation": vr, "who": wi, "quality": q, "missing_by_action": mr}


def run_pilot(df: pd.DataFrame) -> dict:
    OUT.mkdir(exist_ok=True)
    sub, funnel = pilot_population(df)
    curated, clog = curate(sub)
    curated.to_csv(OUT / "curated_subset_fort_bend_2023.csv", index=False)
    clog.to_csv(OUT / "cleaning_log.csv", index=False)
    funnel.to_csv(OUT / "filter_funnel.csv", index=False)
    comp = funnel_composition(df, sub)
    comp.to_csv(OUT / "filter_composition_by_race.csv")
    dt = denial_table(sub)
    dt.to_csv(OUT / "denial_rates_by_race.csv", index=False)
    de = denial_table(sub, "derived_ethnicity")
    de.to_csv(OUT / "denial_rates_by_ethnicity.csv", index=False)
    sens = na_sensitivity(sub)
    (OUT / "na_sensitivity.json").write_text(json.dumps(sens, indent=2))
    log.info("pilot outputs written to %s", OUT)
    return {"subset": sub, "curated": curated, "cleaning_log": clog, "funnel": funnel, "composition": comp, "denials": dt, "ethnicity": de, "sensitivity": sens}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=["audit", "pilot", "replicate", "all"])
    p.add_argument("--data", type=Path, default=DATA)
    p.add_argument("--years", nargs="*", default=["2023", "2024", "2025"], help="for `replicate`: which data/fort_bend_<year>.csv files")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.stage == "replicate":
        paths = [HERE / "data" / f"fort_bend_{y}.csv" for y in args.years]
        missing = [str(x) for x in paths if not x.exists()]
        if missing:
            log.error("missing files %s. Run `python fetch_data.py --years %s` first.", missing, " ".join(args.years))
            return 1
        OUT.mkdir(exist_ok=True)
        table = replicate(paths)
        table.to_csv(OUT / "replication_by_year.csv", index=False)
        print("\n== REPLICATION ACROSS YEARS ==\n", table.T.to_string())
        return 0
    try:
        df = load(args.data)
    except (FileNotFoundError, ValueError) as exc:
        log.error("%s", exc)
        return 1
    pd.set_option("display.width", 200, "display.max_columns", 30)
    if args.stage in ("audit", "all"):
        a = run_audit(df)
        print("\n== PROFILE ==\n", json.dumps(a["profile"], indent=2, default=str))
        print("\n== VALIDATION RULES ==\n", a["validation"].to_string(index=False))
        print("\n== WHO IS IN THE DATA ==\n", a["who"])
        print("\n== QUALITY BY GROUP (decided applications) ==\n", a["quality"])
        print("\n== RACE NOT AVAILABLE BY ACTION TAKEN ==\n", a["missing_by_action"])
    if args.stage in ("pilot", "all"):
        r = run_pilot(df)
        print("\n== CLEANING LOG (curated subset) ==\n", r["cleaning_log"].to_string(index=False))
        print("\n== FILTER FUNNEL ==\n", r["funnel"].to_string(index=False))
        print("\n== WHAT THE FILTERS REMOVED, BY RACE ==\n", r["composition"])
        print("\n== DENIAL RATES BY RACE (subset) ==\n", r["denials"].to_string(index=False))
        print("\n== DENIAL RATES BY ETHNICITY (subset) ==\n", r["ethnicity"].to_string(index=False))
        print("\n== NA SENSITIVITY ==\n", json.dumps(r["sensitivity"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
