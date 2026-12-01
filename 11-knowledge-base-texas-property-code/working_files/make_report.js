const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType,
  HeadingLevel, AlignmentType, ShadingType, LevelFormat, BorderStyle,
} = require("docx");

const FONT = "Calibri";
const W = 9360; // 6.5in text width

const p = (text, opts = {}) =>
  new Paragraph({ spacing: { after: 120 }, ...opts, children: [new TextRun({ text, font: FONT, size: 22 })] });
const runs = (parts, opts = {}) =>
  new Paragraph({
    spacing: { after: 120 }, ...opts,
    children: parts.map((x) => (typeof x === "string"
      ? new TextRun({ text: x, font: FONT, size: 22 })
      : new TextRun({ font: FONT, size: 22, ...x }))),
  });
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 240, after: 120 }, children: [new TextRun({ text: t, font: FONT })] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 180, after: 80 }, children: [new TextRun({ text: t, font: FONT })] });
const bullet = (t) => new Paragraph({ numbering: { reference: "b", level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: t, font: FONT, size: 22 })] });

function table(widths, rows, headerRows = 1) {
  const total = widths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: total, type: WidthType.DXA },
    columnWidths: widths,
    rows: rows.map((r, ri) => new TableRow({
      tableHeader: ri < headerRows,
      children: r.map((c, ci) => new TableCell({
        width: { size: widths[ci], type: WidthType.DXA },
        shading: ri < headerRows ? { type: ShadingType.CLEAR, fill: "E7E6E6", color: "auto" } : undefined,
        margins: { top: 40, bottom: 40, left: 80, right: 80 },
        children: [new Paragraph({ children: [new TextRun({ text: String(c), font: FONT, size: 18, bold: ri < headerRows })] })],
      })),
    })),
  });
}
const gap = () => new Paragraph({ spacing: { after: 60 }, children: [] });

// ---------- data ----------
const qs = JSON.parse(fs.readFileSync("eval/eval_questions.json"));
const detail = JSON.parse(fs.readFileSync("results/detail.json"));
const summary = JSON.parse(fs.readFileSync("results/summary.json"));
const reader = JSON.parse(fs.readFileSync("results/reader_B_dense_top3.json")).results;
const configs = [["A_fixed", "bm25"], ["A_fixed", "dense"], ["A_fixed", "hybrid"], ["B_section", "bm25"], ["B_section", "dense"], ["B_section", "hybrid"]];
const lab = { A_fixed: "A fixed", B_section: "B section", bm25: "BM25", dense: "dense", hybrid: "hybrid" };
const rankOf = (c, m, id) => {
  const r = detail.find((x) => x.chunking === c && x.method === m && x.id === id);
  return r.first_full_hit == null ? ">10" : String(r.first_full_hit);
};

const children = [];
children.push(new Paragraph({ alignment: AlignmentType.LEFT, spacing: { after: 60 }, children: [new TextRun({ text: "Lab 08: Build and Evaluate a Small Knowledge Base", font: FONT, size: 32, bold: true })] }));
children.push(p("Trilok Kalani, ITAI 3375, 17 October 2026"));
children.push(p("Domain: Texas residential landlord-tenant law (Texas Property Code Chapter 24 and Chapter 92)"));

// 1
children.push(h1("1. What I built and why this domain"));
children.push(p("I built a small retrieval knowledge base over two chapters of the Texas Property Code: Chapter 92 (Residential Tenancies) and Chapter 24 (Forcible Entry and Detainer, the eviction chapter). I picked these because I work around Houston-area apartment management and these are the two chapters people actually ask about: deposits, late fees, lockouts, repairs, eviction notices. It is also a good test case for retrieval because statutes are full of cross references (\"as provided by Section 92.107\"), some sections are very short and some are very long, and the wording is legal while the questions people ask are not."));
children.push(p("Documents collected, both downloaded 17 October 2026 from the Texas Legislature statutes service:"));
children.push(table([1100, 4560, 1300, 1000, 1400], [
  ["Chapter", "Source URL", "Sections", "Words", "SHA-256 (first 12)"],
  ["24", "https://tcss.legis.texas.gov/resources/PR/htm/PR.24.htm", "26", "9,156", "ea334f441d75"],
  ["92", "https://tcss.legis.texas.gov/resources/PR/htm/PR.92.htm", "118", "34,512", "e4269dac3944"],
]));
children.push(gap());
children.push(p("Total corpus: 144 sections, about 43,700 words. Chapter 24 already includes the S.B. 38 eviction changes that took effect 1 January 2026, so this is the current text, not an old copy. One collection note: the normal statutes.capitol.texas.gov page links now return an empty JavaScript shell (the same 250 KB page for both chapters), so the first download attempt got nothing useful. I had to find the underlying file host the site loads from. If I had not checked file contents I would have indexed two copies of a web app's HTML."));
children.push(p("Tools: Python, rank_bm25 for keyword search, sentence-transformers all-MiniLM-L6-v2 for embeddings (cosine similarity), and reciprocal rank fusion to combine the two. No LLM was used to generate answers inside the pipeline; the answer step is described in section 5."));

// 2
children.push(h1("2. Evaluation questions, written before building"));
children.push(p("I read through both chapters and wrote 23 questions before any chunking or index code existed: 18 that the corpus answers, each with a known source section and expected answer, and 5 whose answer is not in these two chapters. The file was hashed and timestamped so the order can be checked: locked 2026-10-18 01:05 UTC (17 Oct, 8:05 pm Central), SHA-256 7d49520d61c3. The chunking and retrieval script was written after that."));
children.push(p("I tried to write the questions the way a tenant or a leasing agent would ask them, not in statute wording, because that mismatch is the real problem in this domain. Question types: 12 single fact, 3 multi-part, 2 deliberate vocabulary mismatch (\"getting back at me\" for retaliation, \"who actually owns my building\" for holder of record title), 5 answer absent. One limitation: because I read the chapters first, some questions still borrow statute words (\"forwarding address\", \"writ of possession\"), which makes keyword search look better than it would with real users."));
const qrows = [["ID", "Question", "Type", "Source"]];
qs.forEach((q) => qrows.push([q.id, q.question, q.type, q.gold_sections.length ? q.gold_sections.join(", ") : "not in corpus"]));
children.push(table([700, 5860, 1500, 1300], qrows));
children.push(gap());
children.push(p("Two things changed after the lock, and I recorded them in a separate errata file instead of editing the locked file. First, my note for A03 named the wrong \"near miss\" sections for filing fees (I wrote it from memory; a text search shows the fee mentions are in 24.0052, 92.009 and 92.0091). It does not affect scoring because A03 has no correct section. Second, to score automatically I added short evidence phrases copied from each correct section (for Q01: \"on or before the 30th day after the date the tenant surrenders the premises\"). A retrieved chunk only counts as a hit if it contains the whole evidence phrase, not just the right section number. That stricter rule matters for chunking, as section 4 shows."));

// 3
children.push(h1("3. The two chunking approaches"));
children.push(runs([{ text: "Approach A, fixed windows. ", bold: true }, "200-word windows with a 40-word overlap, run straight through each chapter. It ignores section boundaries completely, so one window can hold the end of one section and the start of the next, and a section heading may or may not land in the window. Result: 273 chunks, 112 to 200 words. 131 of the 273 (48%) contain no \"Sec.\" heading at all, so nearly half the chunks cannot tell a reader which section they came from."]));
children.push(runs([{ text: "Approach B, section-aware. ", bold: true }, "One chunk per statute section. Sections over 350 words are split at subsection boundaries into pieces of about 300 words, and each continuation piece gets the section number and title pasted at the top (\"Sec. 92.0081. REMOVAL OF PROPERTY... (continued)\") so it keeps its label. Result: 225 chunks, 22 to 319 words, median 206."]));
children.push(p("The idea behind B is that in a statute the section is the natural unit of meaning and the thing you cite. The risk with B is that long sections still have to be cut somewhere, and 92.008 (utilities, 1,728 words) and 92.0081 (lockouts, 1,063 words) both ended up in 3 to 6 pieces."));
children.push(p("Each chunking was searched three ways: BM25 keyword, dense embeddings, and a hybrid of the two. That makes six configurations. For each answerable question I recorded the rank of the first chunk that contains all of the evidence, then hit@1, hit@3, hit@5 and mean reciprocal rank (MRR) over the top 10."));

// 4
children.push(h1("4. Results and the difference chunking made"));
const srows = [["Chunking", "Retriever", "hit@1", "hit@3", "hit@5", "MRR@10", "Evidence in top 3 (avg)"]];
summary.forEach((s) => srows.push([lab[s.chunking], lab[s.method], s["hit@1"], s["hit@3"], s["hit@5"], s["MRR@10"].toFixed(3), s.mean_evidence_coverage_top3.toFixed(2)]));
children.push(table([1400, 1300, 1000, 1000, 1000, 1300, 2360], srows));
children.push(gap());
children.push(p("Holding the retriever fixed, section-aware chunking was better in every pairing. With dense retrieval it went from 13/18 to 16/18 in the top 3 and MRR from 0.665 to 0.749. With hybrid it went from 14/18 to 16/18. With BM25 the top-3 count did not move (11/18 both), but MRR rose from 0.401 to 0.503 because correct chunks moved up. The retriever choice mattered about as much as chunking: BM25 was clearly the weakest on these plain-language questions, and dense and hybrid were close on approach B."));
children.push(p("The clearest single example of what chunking did is Q01 (deadline to return a deposit). Under approach A, all three retrievers missed it in the top 10. When I looked at what was retrieved, the top dense chunk began \"the date the tenant surrenders the premises. (b) A requirement that a tenant give advance notice...\" The window boundary had cut the sentence in half, so the retrieved chunk had the topic but not the number 30. The full sentence sat at the end of the previous window, which was mostly about Section 92.102 and ranked 14th. Approach B keeps 92.103 whole and dense retrieval found it at rank 2."));
children.push(p("It was not one-sided, though. Approach B created its own split problem on long sections. For Q11 (lockouts) the 24-hour key rule is in 92.0081(c), which landed in part 1 of that section, while the dense retriever picked part 3, which has the \"key regardless of payment\" rule from 92.0081(f). Approach A actually did better on Q11 (rank 2 with dense) because a 200-word window happened to cover both subsections. So the section-aware approach fixes boundary cuts in normal sections but does not fix very long sections. Q16 with BM25 shows the same pattern: rank 1 was 92.017 part 2, the right section but the wrong piece."));
children.push(p("One honest caveat about my own scoring: under B with hybrid search, Q01 is marked a miss because the top chunk was 92.109 instead of 92.103. But 92.109(d) says a landlord who does not refund \"on or before the 30th day after the date the tenant surrenders possession\" is presumed to act in bad faith, so a person reading it would get the right number. My evidence-phrase rule is stricter than a human reader. That is 1 of the 2 hybrid misses under B."));

// 5
children.push(h1("5. Looking at what was retrieved, not just the answers"));
children.push(p("For the best configuration (B section-aware, dense retrieval) I did an answer step: for each of the 23 questions, an answer was written using only the top 3 retrieved chunks, citing the section, or \"not in retrieved text\" if those chunks did not answer it. Then I compared each answer against both the expected answer and the chunks that produced it."));
children.push(table([3000, 1500, 4860], [
  ["Outcome (23 questions)", "Count", "Which"],
  ["Answerable, correct", "16 of 18", "Q01 to Q10, Q12 to Q17"],
  ["Answerable, partial", "1 of 18", "Q11 (got the 'no payment needed' part, missed how to get the key)"],
  ["Answerable, no answer", "1 of 18", "Q18 (utilities)"],
  ["Absent, correctly said not found", "5 of 5", "A01 to A05, but see section 6"],
]));
children.push(gap());
children.push(p("Reading the retrieved chunks showed problems that the answer grades alone hide. In three of the questions graded correct, the rank 1 chunk was a misleading neighbor and the right chunk was at rank 2 or 3:"));
children.push(bullet("Q10: rank 1 was 24.0054, which says a writ issues \"immediately\" if a tenant misses rent payments during an appeal. The real answer (not before the sixth day after judgment, 24.0061) was rank 2. A model that trusts rank 1 would answer \"immediately\"."));
children.push(bullet("Q17: rank 1 was 92.202, which talks about \"before the eighth day\" after a second written notice. The answer (seventh day after the request, 92.201) was rank 2. Easy to give the wrong number."));
children.push(bullet("Q12: ranks 1 and 2 were lockout sections that mention changing locks; the rekey rule (92.156, seventh day after turnover) was rank 3."));
children.push(p("If I had only checked the final answers I would have reported 16/18 and called it working. Looking at the chunks shows that at least 3 of those 16 depended on the reader skipping a plausible wrong chunk."));

// 6
children.push(h1("6. Questions whose answer is absent"));
children.push(p("All 5 absent-answer questions got \"not found\" in the answer step, which looks good, but the retriever never says \"nothing here\". It always returns its top matches, and some of them were dangerous:"));
children.push(bullet("A05 (landlord's lien): all three chunks were 24.0062, the warehouseman's lien on property removed after an eviction. Different lien, different law (the landlord's lien is in Chapter 54, which I did not collect). Its similarity score, 0.617, was higher than 4 of the 18 answerable questions' top scores."));
children.push(bullet("A02 (pet deposit cap): rank 1 was 92.354, the penalty for keeping an \"application fee or deposit\" in bad faith. A model could easily turn that into a made-up pet deposit rule."));
children.push(bullet("A04 (CARES Act notice): correctly not found, but the one clause that is related, 24.005(c-1) about federal notice rules delaying a writ, was not retrieved at all."));
children.push(p("I tested whether a similarity cutoff could separate answerable from absent questions. It cannot on this data. With approach B and dense retrieval, the absent questions' top scores ranged 0.478 to 0.649, and 6 of the 18 answerable questions had a top score at or below 0.649. A cutoff of 0.55 rejects 3 of 5 absent questions but also throws away 2 answerable ones (Q17 and Q14, the two vocabulary-mismatch questions). A cutoff of 0.60 rejects the same 3 absent questions and loses 3 answerable ones. Approach A was no better (7 of 18 answerable at or below the highest absent score). So \"not in the documents\" has to come from the answer step reading the chunks, not from a score."));

// 7
children.push(h1("7. Failure analysis"));
children.push(p("I used four causes. These are my own labels because I did not have the module's exact wording when writing this: (1) answer not in the corpus, (2) answer split across chunks by the chunking, (3) right chunk exists but the retriever ranked it too low, often because of vocabulary mismatch, (4) right chunk retrieved but the answer step misread it or picked the wrong chunk. A failure below means the full evidence was not in the top 3."));
children.push(table([1700, 1300, 2000, 4360], [
  ["Config", "Failed", "Cause", "What happened"],
  ["A fixed, all 3", "Q01", "2 split", "Window boundary cut the 30th-day sentence; chunk with the number ranked 14 (dense)."],
  ["A fixed, all 3", "Q18", "3 ranking", "Dense top hits were fire extinguisher and utility-bill deduction text; 92.008(a) ranked 82 with dense."],
  ["A fixed, all 3", "Q17", "3 ranking", "\"Who owns\" vs \"holder of record title\". Best rank 7."],
  ["A fixed, BM25 + dense", "Q12", "3 ranking", "BM25 matched \"moves out\" in 92.055/92.056; dense ranked lockout text (92.0081) first. 92.156 at 8 and 4."],
  ["A fixed, BM25 + hybrid", "Q15", "3 ranking", "Neighboring smoke alarm windows (definitions, exemptions, alternative compliance) ranked above the 92.255 window."],
  ["A fixed, BM25", "Q14", "3 ranking", "\"Getting back at me\" vs \"retaliate\"."],
  ["A fixed, BM25", "Q16", "2 split", "Rank 1 was a later window of 92.017 (subsections e-f, no heading); the 90-day rule was in the earlier window at rank 7."],
  ["A fixed, dense", "Q07", "3 ranking", "Right window at rank 4, below other notice text."],
  ["B section, BM25", "Q01", "3 ranking", "\"Moves out\" matched 92.055 (closing premises), not \"surrenders\" in 92.103."],
  ["B section, BM25", "Q14, Q17", "3 ranking", "Same vocabulary mismatch as above."],
  ["B section, BM25", "Q16", "2 split", "Right section, wrong piece (92.017 part 2 at rank 1, part 1 at rank 4)."],
  ["B section, BM25", "Q09", "3 ranking", "24.00512 (contesting appeal bonds) repeats \"appeal\" and \"justice court\" more often than 24.005107."],
  ["B section, BM25", "Q11", "2 split", "Ranks 1 and 2 were parts 3 and 2 of 92.0081; part 1 with the 24-hour key rule at rank 4."],
  ["B section, BM25", "Q12", "3 ranking", "\"Moves out\" again matched 92.055; 92.156 at rank 7."],
  ["B section, dense", "Q11", "2 split + 4", "92.0081 split into 3 parts; part 3 retrieved, part 1 (24-hour key rule) at rank 7. Answer only partial."],
  ["B section, dense", "Q18", "3 ranking", "92.301 \"utility cutoff\" (landlord-paid bills) is a near-synonym trap; 92.008 part 1 ranked 11."],
  ["B section, hybrid", "Q01", "scorer", "Top chunk 92.109(d) has the 30th-day rule in different words; a human would get it right."],
  ["B section, hybrid", "Q17", "3 ranking", "BM25 side pulled in 24.005 and 92.055; 92.201 dropped out of top 10."],
  ["All configs", "A01 to A05", "1 not in corpus", "Retriever always returned something; no score cutoff separates them (section 6)."],
]));
children.push(gap());
children.push(p("Tally across the 6 configurations: 27 answerable-question failures in total (7, 5, 4, 7, 2, 2). Of these, 6 were cause 2 (chunk splits: Q01 three times under A, Q16 under A BM25, Q16 and Q11 under B BM25), 19 were cause 3 (ranking), 1 combined causes 2 and 4 (Q11 under B dense), and 1 was my scorer being too strict. Cause 1 applied to all 5 absent questions in every configuration. Cause 4 did not produce an outright wrong answer in the answer step, but it nearly did on Q10 and Q17, and the answer step was done by the same assistant that wrote the questions, so it was easier on itself than a real model would be. I would not claim cause 4 is rare based on this."));

// 8
children.push(h1("8. What worked, what did not, what I would change"));
children.push(h2("Worked"));
children.push(bullet("Chunking on section boundaries with the section label repeated on every piece. It fixed the boundary-cut failure (Q01) and every retrieved chunk carried a citable section number, which matters a lot for legal text."));
children.push(bullet("Dense retrieval for plain-language questions. It handled \"soldier\" and \"getting back at me\" where BM25 did not."));
children.push(bullet("Writing the questions and evidence phrases first. The evidence-phrase rule is what exposed the Q01 split; a section-number match would have counted the half-sentence chunk as a hit."));
children.push(h2("Did not work"));
children.push(bullet("Very long sections (92.008, 92.0081) are still a problem in approach B. Q11 and Q18 both fail inside them."));
children.push(bullet("BM25 alone. 11/18 in the top 3 with either chunking."));
children.push(bullet("Hybrid did not beat dense on approach B (16/18 both, MRR 0.739 vs 0.749). BM25's mistakes sometimes pulled the hybrid ranking down (Q17)."));
children.push(bullet("A similarity cutoff for \"not in the documents\". No cutoff worked without losing answerable questions."));
children.push(h2("What I would change"));
children.push(bullet("Split long sections at subsection level but retrieve the whole parent section for the answer step (small chunks to search, full section to read). That targets Q11 and Q18 directly."));
children.push(bullet("Add a short plain-English header to each section chunk (for 92.201: \"who owns the property, owner name and address disclosure\") to close the vocabulary gap."));
children.push(bullet("Add Chapter 54 (landlord's lien) and Chapter 91 (notice to end a tenancy), since 24.005 points to 91.001 and two questions fell right outside the corpus."));
children.push(bullet("Require the answer step to check ranks 2 and 3 before trusting rank 1 for numbers and deadlines, and rerun with a real LLM reader and more questions (30 to 50) written by someone other than me."));

// 9
children.push(h1("9. Limits of this evaluation"));
children.push(bullet("23 questions is small. One question changes hit@3 by about 6 points, so a 2-question gap between configurations is not strong evidence."));
children.push(bullet("The questions were written after reading the chapters, which favors the keyword retriever and makes the questions easier than real user questions."));
children.push(bullet("The answer step was done for one configuration only (B dense), 23 questions, and by a reader that knew the expected answers."));
children.push(bullet("One embedding model and one chunk size per approach. I did not test other window sizes or overlaps."));
children.push(bullet("This is a study of retrieval quality, not legal advice. The statute text is current as of 17 October 2026."));

// 10
children.push(h1("10. How AI was used"));
children.push(p("I used Claude (Anthropic) throughout this lab: to download and parse the statutes, write the evaluation questions and evidence phrases, write and run the Python chunking, retrieval and scoring code, do the answer step in section 5, and draft this report. I checked the results against the output files. The course does not require disclosure, but I am including it because the answer step and the question writing were done by the same tool, which is a bias in the evaluation (section 9)."));

// appendix
children.push(h1("Appendix: rank of the first chunk holding the full evidence, all configurations"));
const arows = [["ID", ...configs.map(([c, m]) => `${lab[c]} / ${lab[m]}`)]];
qs.filter((q) => q.id.startsWith("Q")).forEach((q) => arows.push([q.id, ...configs.map(([c, m]) => rankOf(c, m, q.id))]));
children.push(table([900, 1410, 1410, 1410, 1410, 1410, 1410], arows));
children.push(gap());
children.push(p("\">10\" means not found in the top 10. Files kept with this lab: eval_questions.json (locked), ERRATA_after_lock.md, score_keys.json, build_and_test.py, results/summary.json, results/detail.json, results/reader_B_dense_top3.json."));

const doc = new Document({
  numbering: { config: [{ reference: "b", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  styles: { default: { document: { run: { font: FONT, size: 22 } } } },
  sections: [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } }, children }],
});
Packer.toBuffer(doc).then((b) => {
  fs.writeFileSync("ITAI3375_Lab08_Knowledge_Base_TX_Property_Code_Trilok_Kalani_2026-10-17.docx", b);
  console.log("ok");
});
