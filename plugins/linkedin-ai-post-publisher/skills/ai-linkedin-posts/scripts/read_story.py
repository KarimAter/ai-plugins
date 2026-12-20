#!/usr/bin/env python3
"""Parse a Short/Medium/Long story file and report what is in it.

Usage:
    python3 read_story.py <story file>

The file must hold the SAME idea told at three lengths:

    ## Short — one image
    ## Medium — two images
    ## Long — three images

Each length maps to a fixed slide count: Short 1, Medium 2, Long 3. Any other
file shape is rejected — there is nothing sensible to score or to size.

Detection is structural, not by filename, so a renamed file still parses.

Also reports, per length, the word count and the slide ceiling it supports.
One slide carries 110-140 words of canvas text, so a length of W words
supports at most W//110 slides. Building past that ceiling means expanding
rather than condensing, and expansion is invention wearing a different hat.
"""
import re
import sys
from pathlib import Path

WORDS_PER_SLIDE_MIN = 110
WORDS_PER_SLIDE_MAX = 140

SLIDES = {"short": 1, "medium": 2, "long": 3}


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    out = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def body(text):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4 :]
    return text


def sections(text):
    """Every H2 and the prose under it, excluding tables and bold-label lines."""
    out = []
    parts = re.split(r"^## ", body(text), flags=re.MULTILINE)[1:]
    for part in parts:
        lines = part.splitlines()
        heading = lines[0].strip()
        prose = []
        for ln in lines[1:]:
            s = ln.strip()
            if not s or s.startswith("|") or s.startswith("###") or s.startswith("**"):
                continue
            prose.append(s)
        out.append((heading, " ".join(prose)))
    return out


def length_key(heading):
    key = heading.split()[0].lower().strip("—-")
    return key if key in SLIDES else None


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    text = Path(sys.argv[1]).read_text(encoding="utf-8")

    fm = frontmatter(text)
    secs = [(h, p) for h, p in sections(text)
            if not h.lower().startswith(("deferred", "recommendation"))]

    lengths = [(h, p, length_key(h)) for h, p in secs]
    found = {k for _, _, k in lengths if k}
    missing = [k for k in SLIDES if k not in found]
    if missing:
        raise SystemExit(
            "not a Short/Medium/Long story file — missing: "
            + ", ".join(missing)
            + "\nheadings found: "
            + (", ".join(h for h, _ in secs) or "none")
            + "\nThis skill only accepts one idea told at three lengths."
        )

    concept = None
    m = re.search(r"^\*\*Concept:\*\*\s*(.+)$", text, flags=re.MULTILINE)
    if m:
        concept = m.group(1).strip()

    scores = dict(re.findall(r"^## (\w+)[^\n]*\n(?:.|\n)*?^\*\*Score:\*\*\s*(\d+)/10",
                             text, flags=re.MULTILINE))

    print(f"item        : {fm.get('item', '?')}   title: {fm.get('title', '?')}")
    print(f"source_doc  : {fm.get('source_doc', '—')}")
    if concept:
        print(f"concept     : {concept}")
    print()
    print("One idea at three lengths. Score each on how well it explains the")
    print("concept on its own, then let the user pick one.\n")

    for heading, prose, key in lengths:
        if not key:
            continue
        n = len(prose.split())
        slides = SLIDES[key]
        ceiling = n // WORDS_PER_SLIDE_MIN
        verdict = "fits" if n >= slides * WORDS_PER_SLIDE_MIN else \
                  f"SHORT by {slides * WORDS_PER_SLIDE_MIN - n} words"
        print(f"  {heading}")
        print(f"      words        : {n}")
        print(f"      slides       : {slides} — {verdict}")
        print(f"      supports     : up to {ceiling} slide(s) "
              f"({WORDS_PER_SLIDE_MIN}-{WORDS_PER_SLIDE_MAX} words each)")
        if key in scores:
            print(f"      file score   : {scores[key]}/10")
        if ceiling == 0:
            print("      WARNING      : under 110 words — not enough for one full slide")
        print()


if __name__ == "__main__":
    main()
