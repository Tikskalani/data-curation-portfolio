# ITAI 3375 midterm pilot: 2023 Fort Bend County HMDA public loan application register

Trilok Kalani, working alone. Run on 6 October 2026.

## What this pilot tests

The plan assumes that group level denial rates from the public HMDA file are reliable enough for a first look at fair lending patterns, even though race is "Race Not Available" on 29.4 percent of rows. This pilot tests that assumption on a deliberate subset (decided, first lien, owner occupied, one unit, site built home purchase applications, 12,568 rows). It does not test whether any lender discriminated. Nothing here is a legal conclusion.

## How to run it (about two minutes, no GPU, no API key)

```
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install pandas pytest
python fetch_data.py --years 2023 2024 2025            # downloads the raw files and writes a manifest with SHA-256
python hmda_pilot.py all                               # audit + curate + pilot, writes outputs/
python hmda_pilot.py replicate                         # same test on 2023, 2024, 2025
pytest -q                                              # 9 tests on synthetic rows
```

Python 3.12 or later. The same code runs in a free Colab session (paste the files, or upload the folder). The 2023 download I used has SHA-256 `2c3a04e4dea9655199a72bb5d9700b3c2f7405fc7af581a67b2d51dccd94e4fa` (12,672,862 bytes, 33,071 rows, 99 columns). If your hash differs, the CFPB has revised the file and your counts will move slightly.

## Files

| File | What it is |
|---|---|
| `fetch_data.py` | Downloads the county file(s) with retry and a manifest. Raw files are never edited. |
| `hmda_pilot.py` | Audit rules, four equity checks, curation, the pilot, the replication. Stages: `audit`, `pilot`, `replicate`, `all`. |
| `tests/test_pilot.py` | Tests for the interval, the bounds, the validation rules, the filter funnel and the curation step. |
| `outputs/validation_report.csv` | 16 validation rules with counts. |
| `outputs/who_is_in_the_data.csv`, `quality_by_group.csv`, `filter_composition_by_race.csv`, `missing_race_by_action.csv` | The four equity checks. |
| `outputs/filter_funnel.csv` | What each filter step removed. |
| `outputs/denial_rates_by_race.csv`, `denial_rates_by_ethnicity.csv` | Pilot result with Wilson 95 percent intervals. Groups under 100 decisions are flagged. |
| `outputs/na_sensitivity.json` | The actual test: the Black vs White gap under four ways of handling missing race. |
| `outputs/replication_by_year.csv` | The same test on 2024 and 2025. |
| `outputs/curated_subset_fort_bend_2023.csv`, `cleaning_log.csv` | Typed, flagged subset and a count of every value blanked. |
| `outputs/hand_review_completed.csv` | 50 records read one at a time, with the problem found on each. |
| `outputs/extra_checks.json`, `profile.json`, `run_log.txt` | Supporting counts and the console output of the last run. |

## Result in one paragraph

On the 12,568 row subset, 16.4 percent of Black applicants with a known race were denied against 8.3 percent of White applicants, a gap of 8.1 percentage points. The gap stays between 5.1 and 9.2 points when the five lenders that leave race blank most often are dropped and when loan type is held fixed, and it is 8.1, 9.3 and 8.0 points on the 2023, 2024 and 2025 files. With no assumption at all about the missing race values the gap could be anywhere from minus 3.3 to plus 17.8 points, so the missing race data prevents a proof, but no reasonable handling of it makes the gap go away. The gap is raw: public HMDA data has no credit score, so it is not adjusted for the main thing lenders look at.

## What failed or could not be done

- The first version of `fetch_data.py` set its own User-Agent and the CFPB server answered HTTP 403, while curl and the library default got 200. The script now sends no custom header and treats a 4xx as final instead of retrying four times.
- The Census API refused a request without a key ("Missing Key"). The benchmark in the audit is the Vintage 2023 county estimate I used in Lab 05, not a fresh pull.
- The Data Browser web page needs JavaScript, so its terms of use could not be read by my fetch tool. No terms page for the API was found.
- I could not tell from the file whether the 57 duplicate rows are resubmissions or repeat applications. There is no loan key in the public file.
- No numeric pass mark was written down before the run. The test was designed first (the four treatments were in the code before the first result), but "stable" was judged afterwards.

## Deliberately left out

Multivariate model with income, DTI and LTV controls. Lender level or tract level rates. Full audits of 2024 and 2025 (only the headline test was repeated). Comparison of the one-year file with the first snapshot release. Any linking to outside data. Any legal reading of the results.
