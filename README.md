# Data Curation Portfolio

Trilok Kalani. Work from ITAI 3375, Curating Data for AI Optimization, at Houston Community College, Fall 2026.

This repository holds the work I did while learning how to take responsibility for a dataset: finding it, checking where it came from and whether it may be used, auditing its quality, cleaning it without hiding anything, documenting it for a stranger, and writing down the rules for using it. Each folder is one piece of work with its own README that says what it is, what I found, and what I would do differently.

## If you only have five minutes

1. **[Final project: curated Fort Bend mortgage dataset, 2023 to 2025](17-final-project-fort-bend-hmda-2023-2025/)** The end-to-end piece: a curated dataset of 38,508 mortgage decisions with a data sheet, a validation record with counts, a governance plan and a two page plain-language write-up.
2. **[Pulling structured data out of messy files](08-extracting-job-postings-from-messy-files/)** A pipeline that scored 94% on the files it was built on and 62% on files it had never seen, and why the second number is the one to quote.
3. **[Can synthetic rows fill in small groups?](13-synthetic-data-evaluation-hmda/)** A test that failed, written up as a failure.
4. **[Reflection](REFLECTION.md)** What was hard across the term and what I would change.

## Everything, in the order I did it

The number in front of each folder is just the order. Each README explains the piece without needing the course.

| Folder | What it is | Kind of work |
|---|---|---|
| [01](01-data-curation-jobs-and-my-industry/) | What data curation jobs ask for, and curation in dental AI | Job market research |
| [02](02-fair-is-not-open-memo/) | Memo: FAIR data does not have to be open | Memo to a non-technical manager |
| [03](03-asset-assessment-nhanes-oral-health/) | Is the CDC's oral health survey data an asset? | Dataset assessment |
| [04](04-choosing-a-dental-xray-dataset/) | Choosing a dental X-ray dataset from three kinds of repository | Source evaluation |
| [05](05-tracing-a-dataset-license/) | Tracing a "public domain" license back to where it fails | License investigation |
| [06](06-data-sheet-dental-caries-images/) | Data sheet for a dental image dataset | Documentation |
| [07](07-quality-audit-hmda-fort-bend-2023/) | Quality audit of 33,071 public mortgage records | Quality audit, notebook |
| [08](08-extracting-job-postings-from-messy-files/) | Extracting job postings from seven file formats | Extraction pipeline, notebook |
| [09](09-midterm-hmda-curation-plan-and-pilot/) | Curation plan and pilot for the mortgage data | Plan, Python pilot, slides |
| [10](10-instruction-dataset-review-dolly-15k/) | Should we train on Dolly-15k? | Training data review |
| [11](11-knowledge-base-texas-property-code/) | Searchable knowledge base over Texas landlord-tenant law | Retrieval build and evaluation |
| [12](12-labeling-pipeline-design/) | Keep, fix or drop labeling pipeline | Labeling design and cost |
| [13](13-synthetic-data-evaluation-hmda/) | Synthetic data for small groups | Synthetic data evaluation |
| [14](14-ai-governance-plan-mortgage-triage/) | Governance plan for a mortgage triage model | Governance |
| [15](15-curation-program-cost-model/) | Three year cost of a curation program | Cost model and brief |
| [16](16-accepting-risk-qa-budget-memo/) | Memo: halving the quality check budget | Risk memo |
| [17](17-final-project-fort-bend-hmda-2023-2025/) | Final project: curated mortgage dataset, 2023 to 2025 | End-to-end curation |

## How to read the files

- Reports are in PDF so they open in the browser. The `.docx` next to each is the editable version.
- Notebooks (`.ipynb`) open in GitHub with their saved outputs and run in a free Colab session.
- Data that is generated rather than real is labelled in its file name.

## Not included

- **The vendor due diligence question set** from the course is not here. I do not have a final copy of it to share, and I would rather leave it out than post a reconstruction.
- **Raw government data files** for the final project are not stored, because the notebook downloads them and checks their hashes. The other datasets are linked from their write-ups.

## A note on the data

All data here is public (US federal mortgage and health survey data, public job postings, Texas statutes, an openly licensed instruction dataset). The people and organizations in the governance and cost pieces are fictional. Nothing here names or ranks a real lender, and the mortgage findings are raw patterns, not conclusions about anyone's conduct.
