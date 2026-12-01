# A small searchable knowledge base: Texas landlord-tenant law

A retrieval system over Texas Property Code Chapter 92 (residential tenancies) and Chapter 24 (eviction), 144 sections and about 43,700 words, tested with questions written the way a tenant or leasing agent would ask them.

## What is in here

| File | What it is |
|---|---|
| `knowledge_base_report.pdf` | Design, evaluation and results (editable `.docx` alongside) |
| `working_files/` | Parsing and build scripts, the raw statute pages, the chunked corpus, the locked question set and the results |

## How I tested it

I wrote 23 questions before writing any search code (18 the law answers, 5 it does not) and locked them with a timestamp and hash, so I could not tune the questions to the system. I compared two ways of splitting the text (fixed size and by statute section) and three search methods (keyword, embeddings, and a mix).

## Results

| Splitting | Search | Right section in top 3 | MRR |
|---|---|---|---|
| Fixed size | Keyword | 11 of 18 | 0.401 |
| Fixed size | Embeddings | 13 of 18 | 0.665 |
| By section | Keyword | 11 of 18 | 0.503 |
| By section | Embeddings | 16 of 18 | 0.749 |
| By section | Mixed | 16 of 18 | 0.739 |

Splitting by section helped every search method. Keyword search was the weakest on plain-language questions.

## What was hard, and what I would change

The official statute pages now load as an empty JavaScript shell, so my first download was two copies of a web app, not the law. I only caught it by checking file contents. Very long sections still fail, the mixed search did not beat embeddings alone, and no similarity cutoff could reliably say "this is not in the law". I would search small pieces but hand the whole section to the answer step, add plain-English headers to each section, and get 30 to 50 questions written by someone else.
