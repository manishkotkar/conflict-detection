"""Download each paper's open PDF and extract its abstract into data/texts/<id>.txt.

The same text files are used by every prompting strategy, so the strategies are
compared on identical input. If a file already exists it is kept, which lets you
fix an extraction by hand (paste the abstract into the .txt file).
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from io import BytesIO
from pathlib import Path

import requests
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "pdfs"
TEXT_DIR = ROOT / "data" / "texts"


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)  # PDF ligatures such as "ﬁ" -> "fi"
    text = re.sub(r"-\n(?=[a-z])", "", text)  # re-join hyphenated line breaks
    return re.sub(r"\s+", " ", text).strip()


def pdf_text(url: str, pid: str) -> str:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    path = PDF_DIR / f"{pid}.pdf"
    if not path.exists():
        r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0 (course assignment)"})
        r.raise_for_status()
        path.write_bytes(r.content)
    reader = PdfReader(BytesIO(path.read_bytes()))
    # the abstract is always on the first pages (Kochhar's PDF has a cover sheet)
    return normalize("\n".join(p.extract_text() or "" for p in reader.pages[:4]))


def extract_abstract(text: str, start: str, ends: list[str]) -> str | None:
    s = text.lower().find(start.lower())
    if s < 0:
        return None
    rest = text[s:]
    cut = min((i for e in ends if (i := rest.find(e, len(start))) > 0), default=-1)
    if cut < 0 or cut > 4000:
        return None
    return rest[:cut].strip()


def main() -> int:
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    papers = json.loads((ROOT / "data" / "papers.json").read_text())
    failed = []
    for pair_id, pair in papers.items():
        for side in ("a", "b"):
            p = pair[side]
            out = TEXT_DIR / f"{p['id']}.txt"
            if out.exists() and out.read_text().strip():
                print(f"[keep] {out.name}")
                continue
            try:
                abstract = extract_abstract(pdf_text(p["pdf"], p["id"]), p["start"], p["end"])
            except Exception as exc:  # network or PDF parsing problem
                print(f"[fail] {p['id']}: {exc}")
                abstract = None
            if abstract:
                out.write_text(abstract + "\n")
                print(f"[ok]   {out.name} ({len(abstract.split())} words)")
            else:
                failed.append(p)
    for p in failed:
        print(f"\nCould not extract the abstract of {p['id']}. Paste it into data/texts/{p['id']}.txt\n  PDF: {p['pdf']}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
