"""Turn the two Property Code chapter HTML files into plain text plus a section index."""
import hashlib
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

RAW = Path(__file__).parent / "raw"
OUT = Path(__file__).parent / "corpus"
OUT.mkdir(exist_ok=True)

SEC_RE = re.compile(r"^Sec\.\s+(\d+\.\d+[A-Z]?)\.\s+(.*)$")

manifest = []
sections = []
for chap in ("24", "92"):
    path = RAW / f"PR.{chap}.htm"
    raw_bytes = path.read_bytes()
    soup = BeautifulSoup(raw_bytes, "html.parser")
    # each <p> in these files is one paragraph of statute text
    paras = [re.sub(r"\s+", " ", p.get_text(" ")).strip() for p in soup.find_all("p")]
    paras = [p for p in paras if p]
    text = "\n".join(paras)
    (OUT / f"PR.{chap}.txt").write_text(text, encoding="utf-8")
    manifest.append({
        "file": path.name,
        "url": f"https://tcss.legis.texas.gov/resources/PR/htm/PR.{chap}.htm",
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "paragraphs": len(paras),
        "words": len(text.split()),
    })

    current = None
    subchapter = ""
    for p in paras:
        if p.upper().startswith("SUBCHAPTER"):
            subchapter = p
            continue
        m = SEC_RE.match(p)
        if m:
            current = {"chapter": chap, "section": m.group(1), "title": m.group(2).split(".")[0],
                       "subchapter": subchapter, "paras": [p]}
            sections.append(current)
        elif current is not None:
            current["paras"].append(p)

for s in sections:
    s["text"] = "\n".join(s["paras"])
    s["words"] = len(s["text"].split())
    del s["paras"]

(OUT / "sections.json").write_text(json.dumps(sections, indent=1), encoding="utf-8")
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
print(json.dumps(manifest, indent=1))
print("sections:", len(sections))
w = sorted(s["words"] for s in sections)
print("section words min/median/max:", w[0], w[len(w) // 2], w[-1])
for s in sections[:3]:
    print(s["section"], s["title"], s["words"])
