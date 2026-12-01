# Can synthetic rows fill in small groups? Evaluating synthetic mortgage data

In the Fort Bend mortgage data three groups were too small to say anything about (75 American Indian, 24 Pacific Islander and 63 two or more minority race applicants in 2023). This tests whether synthetic records can fill that gap.

## What is in here

| File | What it is |
|---|---|
| `synthetic_data_evaluation.pdf` | The evaluation and the decision (editable `.docx` alongside) |
| `synthetic_sample_LABELLED_SYNTHETIC.csv` | 1,500 generated records. **These are synthetic, not real applicants** |
| `working_files/` | Generator script, seed check, outputs, figure and run log |

## What I did

Generated 300 rows for each thin group plus 300 White and 300 Black rows as controls, using sequential decision trees trained on the 12,568 real 2023 rows, then compared against the real 2024 file.

## What I found

- The controls came out within 1 point of the real data, so the generator works where data is plentiful.
- For Pacific Islander applicants it fails: synthetic denial rate 21.0% against 29.2% and 26.1% in the real years, pulled toward the overall average. Changing only the random seed moved it from 15.3% to 27.0%.
- It reported a confidence interval of about 9 points where the real one is about 34, so it looks far more certain than it is.
- It copied 2 of the 24 real Pacific Islander applicants exactly on 7 identifying fields.

Decision: do not use synthetic rows for rates or fairness checks. Use them only as clearly labelled test fixtures. Pooling real years is the better fix.

## What was hard, and what I would change

My first choice of tool would not install in time, so I built the generator another way. The result was the opposite of what I hoped, and writing it up as a failure was the right call. The privacy finding (exact copies) surprised me most. I would measure how many real records are unique on those fields before anyone shares synthetic data built from them.
