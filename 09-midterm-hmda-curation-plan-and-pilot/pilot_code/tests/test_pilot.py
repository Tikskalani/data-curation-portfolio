"""Small tests on synthetic rows so they run without the real file."""
import math

import pandas as pd
import pytest

import hmda_pilot as hp

COLS = [
    "lei", "census_tract", "action_taken", "loan_purpose", "occupancy_type", "lien_status", "total_units",
    "construction_method", "reverse_mortgage", "open-end_line_of_credit", "business_or_commercial_purpose",
    "loan_type", "derived_race", "derived_ethnicity", "derived_sex", "applicant_age", "income",
    "loan_to_value_ratio", "debt_to_income_ratio", "interest_rate", "loan_amount", "property_value",
    "applicant_race_observed", "submission_of_application",
]


def row(**kw):
    base = dict(
        lei="L1", census_tract="48157670101", action_taken="1", loan_purpose="1", occupancy_type="1",
        lien_status="1", total_units="1", construction_method="1", reverse_mortgage="2",
        **{"open-end_line_of_credit": "2"}, business_or_commercial_purpose="2", loan_type="1",
        derived_race="White", derived_ethnicity="Not Hispanic or Latino", derived_sex="Male",
        applicant_age="35-44", income="100", loan_to_value_ratio="80", debt_to_income_ratio="40",
        interest_rate="6.5", loan_amount="305000", property_value="385000",
        applicant_race_observed="2", submission_of_application="1",
    )
    base.update(kw)
    return base


def frame(*rows):
    return pd.DataFrame(list(rows), columns=COLS)


def test_wilson_matches_hand_calculation():
    lo, hi = hp.wilson(10, 100)
    assert lo == pytest.approx(0.0552, abs=1e-3)
    assert hi == pytest.approx(0.1744, abs=1e-3)
    assert all(math.isnan(x) for x in hp.wilson(0, 0))


def test_manski_bounds_collapse_without_missing_values():
    lo, hi = hp.manski_bounds(10, 100, 0, 0)
    assert lo == hi == pytest.approx(0.10)


def test_manski_bounds_contain_complete_case_rate_and_widen():
    point = 10 / 100
    lo, hi = hp.manski_bounds(10, 100, 5, 50)
    assert lo < point < hi
    lo2, hi2 = hp.manski_bounds(10, 100, 5, 100)
    assert (hi2 - lo2) > (hi - lo)


def test_validation_flags_sentinels_and_duplicates():
    a = row(applicant_age="8888", income="-5")
    df = frame(a, a, row(derived_race="Race Not Available", loan_amount="300000"))
    rep = hp.validation_report(df).set_index("rule")["n_fail"]
    assert rep["R01"] == 1  # second copy of identical row
    assert rep["R02"] == 2
    assert rep["R04"] == 2
    assert rep["R10"] == 1
    assert rep["R13"] == 1  # 300000 is not a $5,000 midpoint


def test_ltv_rule_allows_rounding_but_flags_real_gaps():
    ok = row(loan_amount="305000", property_value="385000", loan_to_value_ratio="79.5")
    bad = row(loan_amount="345000", property_value="375000", loan_to_value_ratio="85")
    second_lien = row(loan_amount="75000", property_value="385000", loan_to_value_ratio="79.8", lien_status="2")
    rep = hp.validation_report(frame(ok, bad, second_lien)).set_index("rule")["n_fail"]
    assert rep["R16"] == 1


def test_pilot_population_funnel_is_monotonic_and_removes_expected_rows():
    df = frame(
        row(),
        row(action_taken="6"),                 # purchased: no credit decision
        row(loan_purpose="31"),                # refinance
        row(occupancy_type="3"),               # investment
        row(action_taken="3"),                 # denied: stays
    )
    sub, funnel = hp.pilot_population(df)
    assert len(sub) == 2
    assert funnel["rows_remaining"].is_monotonic_decreasing
    assert sub["denied"].sum() == 1


def test_denial_table_flags_thin_groups():
    df = frame(*[row(derived_race="Asian") for _ in range(3)])
    df["denied"] = [1, 0, 0]
    t = hp.denial_table(df)
    assert bool(t.loc[0, "thin_group_flag"]) is True
    assert t.loc[0, "denial_rate_pct"] == pytest.approx(33.3, abs=0.1)


def test_load_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        hp.load(tmp_path / "nope.csv")


def test_curate_blanks_and_flags_without_dropping_rows():
    df = frame(
        row(income="-5", loan_to_value_ratio="Exempt", debt_to_income_ratio="50%-60%"),
        row(income="0", loan_to_value_ratio="4126", debt_to_income_ratio="43"),
        row(income="6000", lien_status="2", derived_race="Joint"),
    )
    for c in hp.KEEP_COLUMNS:
        if c not in df:
            df[c] = None
    sub, _ = hp.pilot_population(df.assign(lien_status=df["lien_status"].replace("2", "1")))
    sub = sub.assign(lien_status=["1", "1", "2"])
    curated, log = hp.curate(sub)
    assert len(curated) == len(sub)
    assert list(curated["income_flag"]) == ["negative", "zero_placeholder", "over_5000_thousands"]
    assert curated["income_k"].isna().all()
    assert list(curated["ltv_flag"]) == ["exempt", "over_150", "ok"]
    assert curated["dti_exact"].tolist()[1] == 43 and curated["dti_bucket"].tolist()[0] == "50%-60%"
    assert bool(curated["ltv_is_combined"].iloc[2]) and bool(curated["race_is_household_type"].iloc[2])
    assert "income negative" in set(log["rule"])
