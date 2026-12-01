# Final project: a curated three-year dataset of Fort Bend County home purchase decisions

The course's final project and the piece I would show first. A curated, documented dataset of the 38,508 home purchase mortgage applications in Fort Bend County, Texas, that reached a decision in 2023, 2024 or 2025, built from the public HMDA file, with a data sheet, a validation record, a governance plan and a short plain-language write-up.

## Where to start

- Not technical: `docs/ITAI3375_Final_Write_Up_HMDA_FortBend_Trilok_Kalani.pdf` (2 pages)
- Going to use the data: `docs/ITAI3375_Final_Data_Sheet_HMDA_FortBend_2023_2025_Trilok_Kalani.pdf`, then `release/data_dictionary.csv`
- Want the evidence: `docs/ITAI3375_Final_Validation_Record_HMDA_FortBend_Trilok_Kalani.pdf`
- Want the rules for use: `docs/ITAI3375_Final_Governance_Plan_HMDA_FortBend_Trilok_Kalani.pdf`
- Want to re-run it: `ITAI3375_Final_Curation_Notebook_HMDA_FortBend_Trilok_Kalani.ipynb`
- The plan I submitted before building: `docs/project_blueprint.pdf`

`PACKAGE_README.md` describes every file. The three raw government files (about 40 MB) are not stored here; the notebook downloads them and checks each one against the SHA-256 recorded in `data/source_manifest.json`.

## What it found

- Every one of the 38,508 records traces back to its raw row: 0 mismatches.
- Pooling three years made two small groups large enough to compare. Pacific Islander applicants stay too few (62) and are marked so.
- Black applicants were denied 17.4% of the time against 8.9% for White applicants, a gap of 8.5 points (95% interval 7.5 to 9.5). It holds every year and inside every loan type and income band with enough applicants. It is a raw gap: there is no credit score in public data, and with race missing on 15.6% of records the gap could in theory be anywhere from -3.4 to +18.6 points.
- A hand review of 60 records (AI-assisted, and labelled as such) found 15 with a problem and led to a new flag for impossible loan to value figures, which marks 1,893 records.

## What was hard, and what I would change

The biggest surprise was in delivery, not data: during the project the download address started redirecting, and following that redirect is how I learned the 2025 file is an early "snapshot" release that will be replaced. A careless download would have saved a broken file with no error. I could not explain why 1 in 20 records has an impossible loan to value, or why zero and blank incomes rose from 2023 to 2025. With more time I would re-run on the final 2025 release, chase those two questions, and have a lawyer check the governance plan.
