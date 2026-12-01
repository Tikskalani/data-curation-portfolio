# Quality audit of public mortgage data: Fort Bend County, Texas, 2023

A full quality audit of the 2023 Home Mortgage Disclosure Act (HMDA) loan application register for Fort Bend County: 33,071 applications from 643 lenders, 99 columns. This is the dataset I kept working with for the rest of the course.

## What is in here

| File | What it is |
|---|---|
| `quality_audit_report.pdf` | The written audit (editable `.docx` alongside) |
| `quality_audit_notebook.ipynb` | The code, run top to bottom in Colab |

## What I found

- Race is missing on 29.4% of rows, and not at random: 93.8% of purchased loans have no race, and denied applications are missing it more often (20.3%) than approved ones (16.5%).
- The automatic numeric check skipped the worst columns, because the word "Exempt" made pandas read them as text. Hidden behind that were an income of about $4 billion and a loan to value of 57,884%.
- Among applications that reached a decision, Black applicants were denied 33.6% of the time and White applicants 24.0%. That is a finding about what the data shows, not evidence of discrimination, since there is no credit score in the file.
- I read 25 records by hand: 4 had a record-level problem and 21 had a field stored in two different formats.

## What was hard, and what I would change

The scariest thing was that my own check silently skipped the columns that mattered most. I only noticed because the counts did not add up. I now read every column as text first. Colab also treats dollar signs as math, which garbled my notes until I escaped them. I would add the equity checks before the general profile next time, because they changed what "fit for purpose" meant.
