# Is this dataset an asset? NHANES oral health exams

An assessment of a federal health survey dataset as something an organization could build on: the CDC's NHANES oral health dentition exam, 2017 to March 2020.

## What is in here

`asset_assessment_nhanes_oral_health.pdf` and the editable `.docx`.

## What I did and found

- Downloaded the raw exam file (13,772 rows, 170 variables) and counted the exam status: 13,271 complete, 7 partial, 494 not done.
- Checked all 12 survey cycles. 11 have an oral health exam file, the 2021 to 2023 cycle has none, and periodontal exams stop after 2013 to 2014. The file names follow four different conventions across cycles.
- Recomputed untreated tooth decay rates from the raw file with survey weights and compared them with what CDC publishes. Children and teens matched. Adults came out 1.2 to 2.4 points lower than CDC, and I could not fully explain the gap.
- Untreated decay among adults 20 to 64 falls from 35.0% at the lowest income level to 8.5% at the highest, but income is missing for 816 of 6,085 adults.

## What was hard, and what I would change

Getting the weighted numbers to line up with CDC's took several tries; counting one particular code the obvious way pushed the rate far too high. I learned to open the actual record instead of trusting a summary, because the discrepancy only showed up that way. I would still like to find out why my adult numbers sit below CDC's.
