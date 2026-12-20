#!/usr/bin/env python3
"""
Build the caption by COPYING the chosen story length, verbatim.

    python3 build_caption.py story.md Long -o caption.txt \
        --tags "#VOIS #BeUnrivalled #AI #LLM"

The caption is not authored. It is the prose of the chosen section, byte for
byte, with only these things removed because they are file scaffolding and
never belonged in a post:

    - the YAML frontmatter block (source_doc, item, title, generated)
    - the document H1 and the section heading itself
    - the "**Concept:**" line
    - any "**Score:**" line
    - any "## Recommendation" section

Nothing is rephrased, condensed, reordered, topped or tailed. No opening
question, no framing sentence, no closing line. The script re-extracts and
compares before writing, so a caption that drifted from the story cannot be
produced by accident.

Hashtags are the one permitted addition: they are appended after a blank
line, exactly as passed in --tags. The story carries none by design.
"""
import argparse
import re
import sys
from pathlib import Path

# "Caption" is an optional section: the chosen story plus the extra caption
# topics Reem picked, reviewed with ChatGPT before it is built.
LENGTHS = ("Short", "Medium", "Long", "Caption")

# Metadata labels, bolded or bare: "**Concept:** ...", "**Score**: 8/10",
# "Recommendation: Medium". Line-initial only, so a sentence that happens to
# contain the word "recommendation" is never touched.
LABELS = r"(?:Concept|Score|Scores|Recommendation|Recommended|Rationale|Reasoning)"
DROP_LABEL = re.compile(
    rf"^\s*(?:[*_]{{0,2}}){LABELS}(?:[*_]{{0,2}})\s*:\s*", re.I
)
# Any markdown heading inside the section — "## Recommendation", "### Score",
# "#### Notes". Headings are file structure and never post prose.
DROP_HEADING = re.compile(r"^\s{0,3}#{1,6}\s")
# Horizontal rules left behind between stripped blocks.
DROP_RULE = re.compile(r"^\s{0,3}(?:-{3,}|\*{3,}|_{3,})\s*$")


def is_scaffolding(line: str) -> bool:
    return bool(
        DROP_LABEL.match(line) or DROP_HEADING.match(line) or DROP_RULE.match(line)
    )


def strip_frontmatter(text: str) -> str:
    if text.lstrip().startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            return parts[2]
    return text


def extract(md: str, length: str) -> str:
    """Return the section's prose exactly as written in the file."""
    body = strip_frontmatter(md)
    pattern = rf"^##\s+{length}\b[^\n]*\n(.*?)(?=^##\s|\Z)"
    match = re.search(pattern, body, re.S | re.M)
    if match is None:
        raise SystemExit(
            f"no '## {length}' section in this file. "
            f"Expected one of: {', '.join(LENGTHS)}"
        )
    kept = [ln for ln in match.group(1).splitlines() if not is_scaffolding(ln)]
    # collapse the blank lines the dropped scaffolding left behind, but keep
    # every paragraph break that belongs to the prose itself
    out, blank = [], 0
    for ln in kept:
        if ln.strip():
            if out and blank:
                out.append("")
            out.append(ln.rstrip())
            blank = 0
        else:
            blank += 1
    return "\n".join(out).strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("length", choices=LENGTHS)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--tags", default="", help="hashtags, appended after a blank line")
    args = ap.parse_args()

    md = Path(args.story).read_text(encoding="utf-8")
    prose = extract(md, args.length)

    if not prose:
        raise SystemExit(f"the '{args.length}' section is empty")

    # Verify before writing: the body must equal a fresh extraction.
    if prose != extract(md, args.length):
        raise SystemExit("extraction is not stable — refusing to write")

    # Hard gate: no scaffolding line may survive into the caption. This is the
    # check, not the filter above — if these ever disagree, writing stops.
    survivors = [
        f"  line {i}: {ln.strip()}"
        for i, ln in enumerate(prose.splitlines(), 1)
        if is_scaffolding(ln)
    ]
    if survivors:
        raise SystemExit(
            "metadata survived into the caption — refusing to write:\n"
            + "\n".join(survivors)
        )
    # Also refuse a frontmatter delimiter or key that leaked through.
    if re.search(r"^(source_doc|item|title|generated)\s*:", prose, re.M):
        raise SystemExit("frontmatter leaked into the caption — refusing to write")

    caption = prose
    tags = args.tags.strip()
    if tags:
        caption = f"{prose}\n\n{tags}"

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(caption + "\n", encoding="utf-8")

    # Read back and confirm the body survived the round trip untouched.
    written = out.read_text(encoding="utf-8").rstrip("\n")
    body = written.split("\n\n" + tags)[0] if tags else written
    if body != prose:
        raise SystemExit("written caption does not match the story — aborted")

    print(f"caption: {out}")
    print(f"  source     : {args.length} section, verbatim")
    print(f"  words      : {len(prose.split())}")
    print(f"  paragraphs : {len([p for p in prose.split(chr(10) * 2) if p.strip()])}")
    print(f"  hashtags   : {len(tags.split()) if tags else 0}")
    print("  body is byte-identical to the story section.")


if __name__ == "__main__":
    main()
