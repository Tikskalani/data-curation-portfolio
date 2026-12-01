# Designing a labeling pipeline: keep, fix or drop

A labeling design for the Dolly-15k records from the earlier review: each record gets KEEP, FIX or DROP before it can be used for training. Covers the guideline, the tool choice, the team, the quality checks and the cost.

## What is in here

| File | What it is |
|---|---|
| `labeling_pipeline_design.pdf` | The design, the guideline and the pilot results (editable `.docx` alongside) |
| `labeling_cost_sheet.xlsx` | The course cost sheet with my numbers and an assumption for every input |

## What I found

- The guideline was tested on 40 new records with two independent labelers. They agreed on 34 of 40 (85%), Cohen's kappa 0.74, with a 95% interval of 0.54 to 0.91.
- The pilot showed three kinds of failure, and each became a quality checkpoint: disagreements nobody flagged as unsure, rules both labelers applied the same way but which gave the wrong answer, and plain fact questions.
- Base cost $25,330, or $1.84 per record, over about 10 weeks, plus about $2,570 the sheet had no line for. Plausible range $13,000 to $55,000.

## What was hard, and what I would change

The two pilot labelers were AI models, not people, so the agreement figure is a first check, not proof; the report says this plainly. The interval on kappa is wide with only 40 records. I would run the pilot with two real people on 100 records before trusting the guideline.
