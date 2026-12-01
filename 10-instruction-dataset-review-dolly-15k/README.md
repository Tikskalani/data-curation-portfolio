# Should we train on this? Reviewing an instruction-tuning dataset

An adoption review of databricks-dolly-15k (15,011 human-written instruction and response pairs, CC BY-SA 3.0) as training data for a small instruction-following model.

## What is in here

| File | What it is |
|---|---|
| `adoption_report.pdf` | The review and the decision (editable `.docx` alongside) |
| `sample_review_80_records.xlsx` | The 80 records read one at a time, with a label and note for each |

## What I found

- Hand sample: 10 per category, 80 total. 51 fine, 16 minor problems, 13 real problems. Summarization was worst at 5 of 10. 17 of 80 were in the wrong category.
- Across the full file: 16 exact duplicates, 248 passages with leftover Wikipedia markup, 7 answers that say "as an AI", 4 answers not in English, and male pronouns outnumbering female 2.7 to 1.
- One record holds what look like real personal contact details and access codes from a rental guide. It is the kind of thing nobody finds without reading.

Decision: adopt with conditions (hold out summarization, drop 47 more records, keep the license credit, legal sign-off before publishing model weights).

## What was hard, and what I would change

The record-by-record read was done with AI assistance, and the report says so; I had not read all 80 myself when it was written. The dataset card warned about one kind of Wikipedia leftover that did not appear at all, while a different kind did, which taught me to check a warning rather than repeat it. I would read the 80 myself and report how often my labels agree with the first pass.
