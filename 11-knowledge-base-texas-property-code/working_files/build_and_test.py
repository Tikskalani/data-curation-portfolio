"""Lab 08: build two chunkings of Texas Property Code Ch. 24 + 92, run three retrievers, score
against the locked question set.

Chunking A (fixed): 200-word windows, 40-word overlap, run straight through each chapter,
                    no idea where a section starts or ends.
Chunking B (section): one chunk per statute section; sections over 350 words are split at
                    paragraph (subsection) boundaries into pieces of about 300 words, and every
                    piece gets the "Sec. N TITLE" line pasted at the top so it keeps its label.
Retrievers: BM25 (keyword), dense (all-MiniLM-L6-v2 cosine), hybrid (reciprocal rank fusion).
"""
import json
import re
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

HERE = Path(__file__).parent
CORPUS = HERE / "corpus"
RES = HERE / "results"
RES.mkdir(exist_ok=True)

questions = json.loads((HERE / "eval/eval_questions.json").read_text())
keys = json.loads((HERE / "eval/score_keys.json").read_text())
sections = json.loads((CORPUS / "sections.json").read_text())


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


# ---------- chunking A: fixed windows ----------
def chunk_fixed(size=200, overlap=40):
    chunks = []
    for chap in ("24", "92"):
        words = (CORPUS / f"PR.{chap}.txt").read_text(encoding="utf-8").split()
        step = size - overlap
        for start in range(0, len(words), step):
            piece = words[start:start + size]
            if len(piece) < 20 and start > 0:
                break
            text = " ".join(piece)
            # label = every section number whose heading appears in the window (for the report only)
            secs = re.findall(r"Sec\. (\d+\.\d+[A-Z]?)\.", text)
            chunks.append({"id": f"A-{chap}-{start}", "text": text, "sections_seen": secs})
            if start + size >= len(words):
                break
    return chunks


# ---------- chunking B: section-aware ----------
def chunk_sections(max_words=350, target=300):
    chunks = []
    for s in sections:
        header = f"Sec. {s['section']}. {s['title']}."
        paras = s["text"].split("\n")
        if s["words"] <= max_words:
            chunks.append({"id": f"B-{s['section']}", "text": s["text"], "section": s["section"]})
            continue
        buf, n, part = [], 0, 1
        for p in paras:
            pw = len(p.split())
            if buf and n + pw > target:
                body = "\n".join(buf)
                if not body.startswith("Sec."):
                    body = header + " (continued)\n" + body
                chunks.append({"id": f"B-{s['section']}-p{part}", "text": body, "section": s["section"]})
                buf, n, part = [], 0, part + 1
            buf.append(p)
            n += pw
        if buf:
            body = "\n".join(buf)
            if not body.startswith("Sec."):
                body = header + " (continued)\n" + body
            chunks.append({"id": f"B-{s['section']}-p{part}", "text": body, "section": s["section"]})
    return chunks


TOKEN = re.compile(r"[a-z0-9$]+(?:\.[0-9]+)?")


def tok(s):
    return TOKEN.findall(s.lower())


model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def build_index(chunks):
    bm25 = BM25Okapi([tok(c["text"]) for c in chunks])
    emb = model.encode([c["text"] for c in chunks], normalize_embeddings=True, batch_size=32)
    return bm25, emb


def rank(method, q, chunks, bm25, emb, k=10):
    if method == "bm25":
        sc = bm25.get_scores(tok(q))
        order = np.argsort(-sc)[:k]
        return [(int(i), float(sc[i])) for i in order]
    qv = model.encode([q], normalize_embeddings=True)[0]
    dense = emb @ qv
    if method == "dense":
        order = np.argsort(-dense)[:k]
        return [(int(i), float(dense[i])) for i in order]
    # hybrid: reciprocal rank fusion, k=60
    bsc = bm25.get_scores(tok(q))
    rb = {int(i): r for r, i in enumerate(np.argsort(-bsc))}
    rd = {int(i): r for r, i in enumerate(np.argsort(-dense))}
    fused = {i: 1 / (60 + rb[i]) + 1 / (60 + rd[i]) for i in range(len(chunks))}
    order = sorted(fused, key=fused.get, reverse=True)[:k]
    return [(i, fused[i]) for i in order]


def evidence_coverage(qid, texts):
    """fraction of the question's evidence phrases found in the given chunk texts (joined)."""
    phrases = keys[qid]
    joined = norm(" ".join(texts))
    return sum(norm(p) in joined for p in phrases) / len(phrases)


def first_full_hit_rank(qid, ranked, chunks):
    """rank (1-based) of the first chunk that on its own holds every evidence phrase."""
    for r, (i, _) in enumerate(ranked, 1):
        if evidence_coverage(qid, [chunks[i]["text"]]) == 1.0:
            return r
    return None


chunkings = {"A_fixed": chunk_fixed(), "B_section": chunk_sections()}
summary, detail = [], []
for cname, chunks in chunkings.items():
    lens = [len(c["text"].split()) for c in chunks]
    bm25, emb = build_index(chunks)
    # does ANY single chunk in this chunking hold all evidence for the question? (split check)
    for method in ("bm25", "dense", "hybrid"):
        hit1 = hit3 = hit5 = 0
        rr = []
        cov3 = []
        top_absent, top_present = [], []
        for q in questions:
            ranked = rank(method, q["question"], chunks, bm25, emb)
            row = {"chunking": cname, "method": method, "id": q["id"], "type": q["type"],
                   "top": [{"rank": r, "chunk": chunks[i]["id"], "score": round(s, 4)}
                           for r, (i, s) in enumerate(ranked[:5], 1)]}
            if q["id"] in keys:
                fr = first_full_hit_rank(q["id"], ranked, chunks)
                any_chunk_complete = any(evidence_coverage(q["id"], [c["text"]]) == 1.0 for c in chunks)
                c3 = evidence_coverage(q["id"], [chunks[i]["text"] for i, _ in ranked[:3]])
                row.update(first_full_hit=fr, any_single_chunk_has_all_evidence=any_chunk_complete,
                           evidence_coverage_top3=c3)
                hit1 += fr is not None and fr <= 1
                hit3 += fr is not None and fr <= 3
                hit5 += fr is not None and fr <= 5
                rr.append(1 / fr if fr else 0.0)
                cov3.append(c3)
                top_present.append(ranked[0][1])
            else:
                top_absent.append(ranked[0][1])
            detail.append(row)
        n = len(rr)
        summary.append({
            "chunking": cname, "method": method, "n_chunks": len(chunks),
            "chunk_words_min_med_max": [min(lens), int(np.median(lens)), max(lens)],
            "hit@1": f"{hit1}/{n}", "hit@3": f"{hit3}/{n}", "hit@5": f"{hit5}/{n}",
            "MRR@10": round(float(np.mean(rr)), 3),
            "mean_evidence_coverage_top3": round(float(np.mean(cov3)), 3),
            "top1_score_answerable_min_med": [round(min(top_present), 3), round(float(np.median(top_present)), 3)],
            "top1_score_absent_all": [round(x, 3) for x in top_absent],
        })

(RES / "summary.json").write_text(json.dumps(summary, indent=1))
(RES / "detail.json").write_text(json.dumps(detail, indent=1))
(RES / "chunks_A.json").write_text(json.dumps(chunkings["A_fixed"], indent=1))
(RES / "chunks_B.json").write_text(json.dumps(chunkings["B_section"], indent=1))
for s in summary:
    print(json.dumps(s))
