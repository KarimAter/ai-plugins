#!/usr/bin/env python3
"""
Plain-English check for documents and stories.

    python3 plain_check.py <file.md>

Reports sentences over 22 words, the average sentence length, words with
4+ syllables, and known "hard" words that have a plain alternative. It skips
frontmatter, code blocks, tables, headings and link targets.

It is a net, not a judge: a flagged sentence may be fine, but each one must
be read and either fixed or kept on purpose.
"""
import re
import sys
from pathlib import Path

MAX_WORDS = 22

PLAIN = {
    "utilise": "use", "utilize": "use", "utilisation": "use", "utilization": "use",
    "facilitate": "help", "leverage": "use", "demonstrate": "show",
    "initiate": "start", "commence": "start", "terminate": "end",
    "subsequently": "then", "approximately": "about", "numerous": "many",
    "sufficient": "enough", "additional": "more", "prior to": "before",
    "in order to": "to", "a number of": "some", "with respect to": "about",
    "methodology": "method", "functionality": "feature", "paradigm": "model",
    "robust": "strong", "seamless": "smooth", "comprehensive": "full",
    "consequently": "so", "nevertheless": "but", "furthermore": "also",
    "endeavour": "try", "ascertain": "find out", "requisite": "needed",
}


def syllables(word: str) -> int:
    w = word.lower()
    w = re.sub(r"[^a-z]", "", w)
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


def prose(text: str) -> str:
    text = re.sub(r"^---.*?---\s*", "", text, flags=re.S)          # frontmatter
    text = re.sub(r"```.*?```", "", text, flags=re.S)                # code
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith(("#", "|", ">", "<")) or re.match(r"^[-*_]{3,}$", s):
            continue
        s = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", s)                  # list markers
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)               # links
        s = re.sub(r"`[^`]+`", "X", s)                                 # inline code
        s = re.sub(r"\*\*?([^*]+)\*\*?", r"\1", s)                     # bold/italic
        lines.append(s)
    return " ".join(lines)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    text = prose(Path(sys.argv[1]).read_text(encoding="utf-8"))
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'“(])", text) if s.strip()]
    lengths = [len(s.split()) for s in sentences]
    long_ones = [(n, s) for n, s in zip(lengths, sentences) if n > MAX_WORDS]
    words = re.findall(r"[A-Za-z][A-Za-z'-]+", text)
    hard = sorted({w for w in words if syllables(w) >= 4 and not w[0].isupper()})
    low = text.lower()
    swaps = sorted({k for k in PLAIN if re.search(rf"\b{re.escape(k)}\b", low)})

    avg = sum(lengths) / len(lengths) if lengths else 0
    print(f"sentences      : {len(sentences)}")
    print(f"average length : {avg:.1f} words (aim 15, never over {MAX_WORDS})")
    print(f"too long       : {len(long_ones)}")
    for n, s in long_ones:
        print(f"   [{n} words] {s[:160]}{'…' if len(s) > 160 else ''}")
    print(f"plain swaps    : {len(swaps)}")
    for k in swaps:
        print(f"   '{k}' -> '{PLAIN[k]}'")
    print(f"long words     : {len(hard)} (check each is needed or explained)")
    if hard:
        print("   " + ", ".join(hard[:40]) + (" …" if len(hard) > 40 else ""))
    verdict = "PASS" if not long_ones and not swaps else "FIX"
    print(f"\nverdict        : {verdict}")


if __name__ == "__main__":
    main()
