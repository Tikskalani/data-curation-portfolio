# Reflection on the term

I came into this course knowing how to load a dataset and run a model on it. I did not really know how to stand behind a dataset: say where it came from, whether I was allowed to use it, what was wrong with it, and who could get hurt if someone used it the wrong way. This is what I think I learned, what was hard, and what I would do differently.

## What changed in how I work

**I open the actual record now.** Several of my best findings came from opening the real thing instead of trusting a description. A paper said its dataset had 3,989 X-rays and the record held 100. A dental "X-ray" dataset turned out to be colour photos. A "public domain" license sat on top of scraped data. A government download that looked fine was a redirect page. None of these were visible from the summary.

**A missing answer is a finding.** Early on I wanted to fill gaps with a reasonable guess. By the end, "I could not determine this, here is where I looked" was a section in almost everything I wrote, and it was often the most useful one.

**My own checks can lie to me.** In the quality audit my numeric scan quietly skipped the worst columns because one word turned them into text. In the extraction pipeline I scored 94% on the files I built the rules on and 62% on new ones. Both times the problem was my process, not the data. I now freeze the test before I build, and treat the first good number with suspicion.

**Filtering is a decision about people.** In the mortgage work, every filter I applied removed some groups more than others. Removing purchased loans was right, but it also removed 80% of the records with no race and changed what the data seemed to say. I learned to report what each step removed, by group, as part of the result.

## What was hard

- **Small groups.** I spent a lot of the term on 24 Pacific Islander mortgage applicants. Synthetic data failed (it pulled their rate toward the average and copied two real people). Pooling three years got them to 62, still too few. The honest answer was to report them and refuse to compare them, which felt unsatisfying but was right.
- **Legal and policy questions.** I can read a regulation, but I cannot be sure I read it correctly. In both governance plans I listed what I had not checked against the full text. That was uncomfortable to write but better than sounding certain.
- **Writing for different readers.** A one page memo to a CFO, a data sheet for a stranger, and a two page summary for a non-technical reader all needed the same facts said in very different ways. My first drafts were always too long and too technical.
- **Getting the data at all.** Pages that load as empty JavaScript shells, APIs that refuse a custom browser name, files that need an account, a download address that changed in the middle of the final project. Access problems ate more time than any analysis.

## What I would do differently

- **Write the pass mark before the test.** In the midterm and the final I decided what "stable" or "holds" meant after seeing the numbers. Next time it goes in writing first.
- **Use more than one reader.** Several hand reviews were read by one reviewer, or with AI assistance, and I said so. A second human reader with an agreement score would make those counts much stronger.
- **Start documentation on day one.** The data sheet and the cleaning log were easiest when I wrote them while doing the work and hardest when I reconstructed them at the end.
- **Check the delivery as hard as the data.** Release versions, redirects and hashes turned out to matter as much as missing values.

## What I am proudest of

The final project, because every number in it traces back to a row in a government file, and because it says clearly what the data cannot show. And the synthetic data lab, because it did not work and I wrote it up as not working.
