# Fort Bend County HMDA home purchase decisions, 2023 to 2025

ITAI 3375 final project. Trilok Kalani, working alone. 27 November 2026.

A curated dataset of the 38,508 home purchase mortgage applications in Fort Bend County, Texas, that reached a credit decision in 2023, 2024 or 2025, built from the CFPB's public HMDA loan application register. It is meant for a first look at denial patterns by race and ethnicity, with the limits of the public data written next to every number.

Start with `docs/` (write-up first if you are not technical, the data sheet if you are going to use the file).

## What is in this package

| Path | What it is |
|---|---|
| `release/fort_bend_home_purchase_decisions_2023_2025.csv` | The curated dataset. One row per decided application, 29 columns |
| `release/data_dictionary.csv` | Every column, its type, how many values are missing, what it means |
| `release/summary_*.csv` | Answers to the five questions: denial rates by race and ethnicity, the Black and White gap, the gap by loan type and income band, quality by year |
| `release/source_manifest.json`, `release_manifest.json` | SHA-256 of every raw file and every release file |
| `ITAI3375_Final_Curation_Notebook_HMDA_FortBend_Trilok_Kalani.ipynb` | The pipeline, runnable top to bottom. Saved with the outputs of its last full run |
| `hand_review_notes.csv` | Notes on the 60 hand reviewed records, merged by the notebook |
| `data/` | The three raw county files, unchanged, plus the manifest written when they were downloaded |
| `outputs/` | Working tables: validation rules by year, the four equity checks, the filter funnel, the cleaning log, the hand review sheet |
| `docs/` | Data sheet, validation record, governance plan, write-up (Word and PDF) |

## How to re-run it

Open the notebook in Colab or Jupyter with this folder as the working directory and run all cells (about two minutes, pandas and numpy only, no key). If `data/` is present it reuses those files; delete `data/*.csv` to download fresh. The notebook checks every file's SHA-256 against the ones recorded on 6 October 2026 and logs any difference instead of failing silently.

## Rules for use

Show the missing race share and the no-assumption range next to any group rate. Do not compare groups marked "too few to compare". Do not name or rank lenders. Do not link this file to any other records about people. Do not use it to train a credit or pricing model. 2025 is a snapshot release and will be replaced.
