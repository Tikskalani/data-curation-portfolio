"""ITAI 3375 Lab 10: synthetic HMDA rows for thin race groups, Fort Bend County TX.

Generator: sequential CART synthesis (the method behind the R package synthpop, Reiter 2005, Nowok et al. 2016),
written here with scikit-learn so every step is visible. Trained on the real 2023 curated subset from the midterm
pilot. Compared against the same 2023 rows and a real 2024 file the generator never saw.

Run: python synth_lab10.py   (needs pandas, numpy, scikit-learn; pilot folder and raw 2024 csv paths below)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

HERE = Path(__file__).parent
PILOT = HERE / "src" / "ITAI3375_Midterm_Pilot_HMDA_FortBend"
RAW_2024 = HERE / "raw" / "fb_2024.csv"
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)

SEED = 3375
MIN_LEAF = 5          # smallest leaf a tree may make; donors are drawn from the leaf
N_PER_GROUP = 300     # target decided applications per thin group
THIN = ["American Indian or Alaska Native", "Native Hawaiian or Other Pacific Islander", "2 or more minority races"]
CONTROL = ["White", "Black or African American"]  # big groups: real answer is well measured, so they test the generator

sys.path.insert(0, str(PILOT))
import hmda_pilot as hp  # noqa: E402  (reuse the exact midterm filter and cleaning)

CAT = ["derived_race", "derived_ethnicity", "derived_sex", "age_group", "loan_type", "dti_band", "preapproval", "denied"]
NUM = ["income_k", "loan_amount", "property_value", "ltv_clean", "interest_rate"]
# order matters: each column is predicted from everything before it
ORDER = ["derived_race", "derived_ethnicity", "derived_sex", "age_group", "loan_type", "income_k", "loan_amount",
         "property_value", "ltv_clean", "dti_band", "preapproval", "denied", "interest_rate"]


def dti_band(df: pd.DataFrame) -> pd.Series:
    """HMDA reports DTI as exact 36-49 and as buckets elsewhere. Collapse to one band column."""
    ex = df["dti_exact"]
    band = df["dti_bucket"].map({"<20%": "<36", "20%-<30%": "<36", "30%-<36%": "<36",
                                 "50%-60%": "50-60", ">60%": ">60"})
    band = band.where(ex.isna(), np.where(ex <= 43, "36-43", "44-49"))
    return band.fillna("missing")


def prep(cur: pd.DataFrame) -> pd.DataFrame:
    d = cur.copy()
    d["dti_band"] = dti_band(d)
    d["loan_type"] = d["loan_type"].astype(str)
    d["preapproval"] = d["preapproval"].astype(str)
    d["denied"] = d["denied"].astype(int)
    for c in NUM:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d[ORDER].reset_index(drop=True)


def design(df: pd.DataFrame, cols: list[str], ref_cols: dict[str, list] | None = None):
    """One-hot categoricals, numerics with -1 for missing. ref_cols keeps the same dummy columns for new rows."""
    parts, levels = [], {} if ref_cols is None else ref_cols
    for c in cols:
        if c in NUM:
            parts.append(df[[c]].fillna(-1.0).rename(columns={c: c}))
        else:
            lv = levels.setdefault(c, sorted(df[c].astype(str).unique())) if ref_cols is None else levels[c]
            parts.append(pd.DataFrame({f"{c}={v}": (df[c].astype(str) == v).astype(float) for v in lv}, index=df.index))
    return pd.concat(parts, axis=1), levels


def synthesize(real: pd.DataFrame, race_counts: dict[str, int], rng: np.random.Generator) -> pd.DataFrame:
    syn = pd.DataFrame({"derived_race": np.repeat(list(race_counts), list(race_counts.values()))})
    for j, col in enumerate(ORDER[1:], start=1):
        prev = ORDER[:j]
        X, levels = design(real, prev)
        Xs, _ = design(syn, prev, ref_cols=levels)
        Xs = Xs.reindex(columns=X.columns, fill_value=0.0)
        if col in NUM:
            y = real[col].fillna(-1.0)   # missing is its own value, so missingness is carried over too
            tree = DecisionTreeRegressor(min_samples_leaf=MIN_LEAF, random_state=SEED)
        else:
            y = real[col].astype(str)
            tree = DecisionTreeClassifier(min_samples_leaf=MIN_LEAF, random_state=SEED)
        tree.fit(X, y)
        leaf_real = tree.apply(X)
        leaf_syn = tree.apply(Xs)
        donors = pd.Series(real[col].values).groupby(leaf_real).apply(lambda s: s.values)
        syn[col] = [rng.choice(donors[leaf]) for leaf in leaf_syn]  # draw an observed value from the same leaf
    syn["denied"] = syn["denied"].astype(int)
    return syn[ORDER]


def wilson(k, n):
    lo, hi = hp.wilson(int(k), int(n))
    return round(100 * lo, 1), round(100 * hi, 1)


def group_profile(df: pd.DataFrame, label: str) -> pd.DataFrame:
    rows = []
    for g, x in df.groupby("derived_race"):
        n, k = len(x), int(x["denied"].sum())
        lo, hi = wilson(k, n)
        rows.append({"source": label, "group": g, "n": n, "denial_rate_pct": round(100 * k / n, 1),
                     "ci_low": lo, "ci_high": hi,
                     "median_income_k": x["income_k"].median(), "median_loan_k": x["loan_amount"].median() / 1000,
                     "median_ltv": x["ltv_clean"].median(),
                     "pct_fha_va_usda": round(100 * x["loan_type"].isin(["2", "3", "4"]).mean(), 1),
                     "pct_hispanic": round(100 * x["derived_ethnicity"].eq("Hispanic or Latino").mean(), 1),
                     "pct_female": round(100 * x["derived_sex"].eq("Female").mean(), 1),
                     "pct_age_under35": round(100 * x["age_group"].isin(["<25", "25-34"]).mean(), 1),
                     "pct_dti_over50": round(100 * x["dti_band"].isin(["50-60", ">60"]).mean(), 1),
                     "pct_income_missing": round(100 * x["income_k"].isna().mean(), 1)})
    return pd.DataFrame(rows)


def tvd(a: pd.Series, b: pd.Series) -> float:
    pa, pb = a.astype(object).fillna("NA").astype(str).value_counts(normalize=True), b.astype(object).fillna("NA").astype(str).value_counts(normalize=True)
    return round(0.5 * pa.subtract(pb, fill_value=0).abs().sum(), 3)


def coverage(real: pd.DataFrame, syn: pd.DataFrame, groups: list[str]) -> pd.DataFrame:
    rows = []
    for g in groups:
        r, s = real[real.derived_race == g], syn[syn.derived_race == g]
        for c in ["derived_ethnicity", "derived_sex", "age_group", "loan_type", "dti_band"]:
            rv, sv = set(r[c].astype(str)), set(s[c].astype(str))
            rows.append({"group": g, "column": c, "tvd_vs_real": tvd(r[c], s[c]),
                         "real_levels_missing_in_syn": "; ".join(sorted(rv - sv)) or "-",
                         "syn_levels_not_in_real_group": "; ".join(sorted(sv - rv)) or "-"})
    return pd.DataFrame(rows)


def quality_rules(df: pd.DataFrame) -> dict:
    implied = 100 * df["loan_amount"] / df["property_value"]
    return {
        "rows": len(df),
        "ltv_off_by_more_than_10pts_from_loan_over_value": int(((implied - df["ltv_clean"]).abs() > 10).sum()),
        "loan_amount_above_property_value_x1.25": int((df["loan_amount"] > 1.25 * df["property_value"]).sum()),
        "denied_but_has_interest_rate": int((df["denied"].eq(1) & df["interest_rate"].notna()).sum()),
        "approved_but_no_interest_rate": int((df["denied"].eq(0) & df["interest_rate"].isna()).sum()),
        "va_loan_with_ltv_under_50": int((df["loan_type"].eq("3") & (df["ltv_clean"] < 50)).sum()),
        "exact_duplicate_rows": int(df.duplicated().sum()),
    }


def privacy(real: pd.DataFrame, syn: pd.DataFrame) -> pd.DataFrame:
    """How many synthetic rows are a copy of a real row on the quasi-identifiers an attacker could know."""
    qi = ["derived_race", "derived_ethnicity", "derived_sex", "age_group", "income_k", "loan_amount", "property_value"]
    r = real[qi].astype(object).fillna("NA").astype(str).agg("|".join, axis=1)
    counts = r.value_counts()
    s = syn[qi].astype(object).fillna("NA").astype(str).agg("|".join, axis=1)
    rows = []
    for g, idx in syn.groupby("derived_race").groups.items():
        keys = s.loc[idx]
        hit = keys.isin(counts.index)
        unique_hit = keys.map(counts).eq(1)
        rows.append({"group": g, "syn_rows": len(idx), "exact_qi_match_to_a_real_row": int(hit.sum()),
                     "match_to_a_real_row_that_is_unique": int(unique_hit.sum()),
                     "pct_unique_matches": round(100 * unique_hit.mean(), 1),
                     "distinct_real_rows_copied": int(keys[unique_hit].nunique()),
                     "real_rows_in_group": int((real.derived_race == g).sum())})
    return pd.DataFrame(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    cur23 = pd.read_csv(PILOT / "outputs" / "curated_subset_fort_bend_2023.csv", low_memory=False)
    real23 = prep(cur23)
    raw24 = hp.load(RAW_2024)
    sub24, _ = hp.pilot_population(raw24)
    cur24, _ = hp.curate(sub24)
    real24 = prep(cur24)

    syn = synthesize(real23, {g: N_PER_GROUP for g in THIN + CONTROL}, rng)
    syn.insert(0, "synthetic_id", [f"SYN-{i:04d}" for i in range(1, len(syn) + 1)])
    syn.insert(1, "is_synthetic", True)
    syn.to_csv(OUT / "synthetic_full.csv", index=False)

    groups = THIN + CONTROL
    prof = pd.concat([group_profile(real23[real23.derived_race.isin(groups)], "real 2023 (training)"),
                      group_profile(real24[real24.derived_race.isin(groups)], "real 2024 (holdout)"),
                      group_profile(syn.drop(columns=["synthetic_id", "is_synthetic"]), "synthetic")])
    prof["group"] = pd.Categorical(prof["group"], groups)
    prof = prof.sort_values(["group", "source"])
    prof.to_csv(OUT / "group_profile.csv", index=False)
    cov = coverage(real23, syn, groups)
    cov.to_csv(OUT / "coverage.csv", index=False)
    priv = privacy(real23, syn)
    priv.to_csv(OUT / "privacy.csv", index=False)
    q = {"real_2023_all": quality_rules(real23), "real_2023_thin": quality_rules(real23[real23.derived_race.isin(THIN)]),
         "synthetic_all": quality_rules(syn[ORDER]), "synthetic_thin": quality_rules(syn[syn.derived_race.isin(THIN)][ORDER])}
    # what the tree actually saw: did any split use a thin-group race column?
    X, _ = design(real23, ["derived_race"])
    used = {}
    for col in ORDER[1:]:
        Xp, _ = design(real23, ORDER[:ORDER.index(col)])
        y = real23[col].fillna(-1.0) if col in NUM else real23[col].astype(str)
        t = (DecisionTreeRegressor if col in NUM else DecisionTreeClassifier)(min_samples_leaf=MIN_LEAF, random_state=SEED).fit(Xp, y)
        feats = {Xp.columns[f] for f in t.tree_.feature if f >= 0}
        used[col] = sorted(f.split("=", 1)[1] for f in feats if f.startswith("derived_race="))
    meta = {"seed": SEED, "min_leaf": MIN_LEAF, "n_per_group": N_PER_GROUP, "training_rows": len(real23),
            "holdout_rows_2024": len(real24), "python": sys.version.split()[0], "pandas": pd.__version__,
            "numpy": np.__version__, "sklearn": __import__("sklearn").__version__,
            "race_levels_used_in_any_split_by_column": used, "quality": q,
            "real_counts_2023": real23.derived_race.value_counts().to_dict(),
            "real_counts_2024": real24.derived_race.value_counts().to_dict()}
    (OUT / "run_meta.json").write_text(json.dumps(meta, indent=2, default=str))
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(prof.to_string(index=False)); print(cov.to_string(index=False)); print(priv.to_string(index=False))
    print(json.dumps({k: v for k, v in meta.items() if k not in ("real_counts_2023",)}, indent=1, default=str))


if __name__ == "__main__":
    main()
