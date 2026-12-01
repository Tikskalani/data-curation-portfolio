# Pulling structured data out of messy files: job postings

A rule-based pipeline that reads 23 job posting files in seven formats (saved web pages, PDFs, a scanned PDF, screenshots, Word, plain text in two encodings, JSON) and turns them into one table of title, employer, location, work mode, pay and skills.

## What is in here

| File | What it is |
|---|---|
| `transformation_record.pdf` | What went in, what came out, what was thrown away, what failed, and measured accuracy (editable `.docx` alongside) |
| `extraction_pipeline.ipynb` | The pipeline |
| `extracted_postings_DRAFT.csv` | The output, 21 records, every row marked DRAFT |
| `inputs/` | The source files, the held-out test files, the hand-written correct answers and the source list |

## How well it worked

| Field | Main 21 files | 8 held-out files, run once |
|---|---|---|
| Job title | 18 of 21 | 7 of 8 |
| Employer | 19 of 21 | 4 of 8 |
| Location | 20 of 21 | 3 of 8 |
| Work mode | 21 of 21 | 4 of 8 |
| Pay | 21 of 21 | 7 of 8 |
| All five | 99 of 105 (94%) | 25 of 40 (62%) |

The 94% is optimistic, because I tuned the rules while looking at those same files. The 62% on files I saved after freezing the code is the honest number.

## What was hard, and what I would change

The gap between 94% and 62% was the lesson: a pipeline looks great on the data you built it on. The confidence score was too cautious (38 of 44 low-confidence values were right) and flagged 18 of 21 rows for review, which is too many to be useful. Some messy files (the scan, the UTF-16 text, the Word files) were conversions I made myself, so their mess is simulated. I would fit the confidence weights on labelled data instead of setting them by hand, and get held-out files from more kinds of employer.

## Note on the saved web pages

The saved job board pages in `inputs/` contained the job board's own embedded Google Picker browser key (it belongs to the job board, not to me). It has been replaced with `REDACTED_THIRD_PARTY_GOOGLE_API_KEY`. The extraction only reads the visible page text, so the results are unchanged.
