# Documenting accepted risk: halving the quality check budget

A one page memo to a CFO who has cut the quality assurance budget for the curation program in half ($6,100 to $3,050 a year). It sets out what is lost, proposes the best use of the smaller budget, and asks for a decision by a set date.

## What is in here

`qa_budget_cut_memo.pdf` (1 page) and the editable `.docx`.

## The core numbers (computed, not guessed)

- If 5% of records had a problem, a 60 record quarterly check catches 3 or more problems 58.3% of the time. A 30 record check catches them 18.8% of the time.
- Thin groups are 162 of 12,568 records, so a random 60 record sample would contain less than one of them on average.

The proposal: 30 records a quarter split into thin-group, corrected and random records, a smaller outside check focused on re-identification, and a trigger that restores the full budget if 3 or more problems turn up.

## What was hard, and what I would change

Every error rate in the memo is an assumption, since there is no real program to sample from. Fitting the tradeoff and the ask onto one page meant cutting a lot. I would show the CFO a small chart of detection rate against sample size, since that one picture carries the argument.
