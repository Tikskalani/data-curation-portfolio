# Choosing a dental X-ray dataset: three repositories compared

A defined task (finding early tooth decay between teeth on adult bitewing X-rays, as a second read for one US general dental practice, commercial use included) and three candidate datasets from three kinds of source, compared on license, provenance, quality, coverage and maintenance.

## What is in here

`repository_comparison_dental_xray_datasets.pdf` (5 pages) and the editable `.docx`.

## The three candidates and what I found

| Source type | Dataset | Result |
|---|---|---|
| Public dataset hub | Six caries datasets on Roboflow Universe | Rejected. 6 of 6 had no provenance, 6 of 6 carried the platform's default license with no evidence of rights, 3 of 6 were not even bitewings |
| Academic repository | Mendeley Data bitewing set, Charles University and CTU Prague | Recommended with conditions. License could not be determined in 3 attempts, and the paper citing it describes 3,989 images while the record holds 100 |
| Controlled-access research data | HUNT4 Oral Health Study, Norway | Best data of the three (13,887 bitewings, 6 clinician annotators) but rejected on access: the applicant must hold a PhD tied to a Norwegian institution |

The recommendation was to use the Mendeley set only as an outside test set and a reference for how much annotators disagree, and to train on the practice's own archive.

## What was hard, and what I would change

The most useful finding (3,989 images in the paper, 100 in the record) only came from opening the record instead of trusting the citation. Several retrievals failed (an API returned 403, a page errored, a review article was behind a captcha) and I logged them instead of filling the gaps with guesses. I would write to the dataset authors about the license before recommending it to anyone.
