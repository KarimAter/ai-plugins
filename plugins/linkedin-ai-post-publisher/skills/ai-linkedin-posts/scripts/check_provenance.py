#!/usr/bin/env python3
"""Flag words on the canvas that do not appear in the approved story.

Usage:
    python3 check_provenance.py story.txt content-1.json [content-2.json ...] [--caption caption.txt]

Every field value that reaches an image, and the caption, must be a
condensation of the story the reviewer approved. This script cannot prove
that. What it catches is the specific failure that keeps happening: a
concrete term on the canvas that exists nowhere in the story, because a
layout slot needed filling and something got invented to fill it.

Findings come in two severities, because the two cases are genuinely
different:

  INVENTED   Diagram labels, artifact text, myth/reality cards, column
             headings. These are short, concrete and read as fact. A word
             here that is not in the story is almost always fabricated.
             Treat every one as a defect until you have checked it.

  REWORDED   Paragraphs, headlines, subheads, the caption. Rephrasing is the
             job here, so new connective vocabulary is expected. Scan for
             concrete nouns and numbers; ignore the rest.

Matching is deliberately loose — crude suffix stripping, so "prompts"
matches "prompt". Exit code is always 0: this is advisory, not a gate.
"""
import json
import re
import sys
from pathlib import Path

STOPWORDS = {
    "a", "about", "actually", "after", "again", "against", "all", "already",
    "also", "always", "an", "and", "another", "any", "anything", "are",
    "around", "as", "at", "back", "be", "because", "been", "before", "being",
    "below", "best", "better", "between", "both", "but", "by", "came", "can",
    "cannot", "come", "could", "did", "differ", "different", "do", "does",
    "doing", "done", "down", "each", "either", "else", "enough", "even",
    "ever", "every", "few", "first", "fit", "fits", "for", "from", "get",
    "gets", "give", "gives", "go", "goes", "good", "got", "had", "has",
    "have", "having", "he", "her", "here", "hers", "him", "his", "how",
    "however", "i", "if", "in", "instead", "into", "is", "it", "its", "just",
    "keep", "keeps", "kind", "know", "known", "last", "later", "least",
    "leave", "leaves", "less", "let", "lets", "like", "little", "long",
    "look", "looks", "made", "make", "makes", "many", "may", "mean", "means",
    "meant", "might", "more", "most", "much", "must", "my", "need", "needs",
    "never", "new", "next", "no", "nobody", "none", "nor", "not", "nothing",
    "now", "of", "off", "often", "on", "once", "one", "only", "or", "other",
    "others", "our", "out", "over", "own", "part", "per", "put", "rather",
    "really", "right", "said", "same", "say", "says", "see", "seem", "seems",
    "set", "sets", "several", "shall", "she", "should", "show", "shows",
    "simply", "since", "so", "some", "someone", "something", "sometimes",
    "soon", "state", "states", "still", "such", "take", "takes", "tell",
    "tells", "than", "that", "the", "their", "theirs", "them", "then",
    "there", "these", "they", "thing", "things", "think", "this", "those",
    "three", "through", "time", "times", "to", "together", "too", "toward",
    "turn", "turns", "two", "under", "until", "up", "upon", "us", "use",
    "used", "uses", "using", "usually", "very", "want", "wants", "was",
    "way", "ways", "we", "well", "were", "what", "when", "whenever", "where",
    "whether", "which", "while", "who", "whoever", "whom", "whose", "why",
    "will", "with", "within", "without", "work", "works", "would", "yet",
    "you", "your", "yours",
}

# Short, concrete, read as fact once rendered. Invention here is fabrication.
HARD_FIELDS = [
    "diagram", "myth", "reality",
    "label_a", "diagram_a", "note_a", "label_b", "diagram_b", "note_b",
    "label_bad", "artifact_bad", "label_good", "artifact_good",
]

# Prose. Rephrasing is expected; scan for concrete nouns and numbers only.
SOFT_FIELDS = ["headline", "subhead", "para1", "para2", "catch", "takeaway"]


def strip_markup(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&[a-z]+;", " ", text)
    return text


def strip_hashtags(text: str) -> str:
    return re.sub(r"#\w+", " ", text)


def variants(word: str) -> set:
    """Every plausible root of a word.

    Returns a set rather than one stem because a single suffix rule gets the
    common cases wrong. Stripping "es" from "decides" gives "decid", which
    never matches "decide" — so both candidates are kept and a match on any
    of them counts. Same for "uses"/"use", "includes"/"include".

    Irregular forms ("chosen" from "choose") are beyond this and will still
    be flagged. That is the intended failure direction: a false alarm you
    dismiss costs a glance, a missed invention ships.
    """
    forms = {word}
    for suffix in ("'s", "ing", "ies", "ied", "es", "ed", "s"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            base = word[: -len(suffix)]
            forms.add(base)
            if suffix == "ies":
                forms.add(base + "y")
            if suffix in ("ing", "ed", "es"):
                forms.add(base + "e")
    return forms


def tokens(text: str) -> list:
    cleaned = strip_hashtags(strip_markup(text)).lower()
    # A number at the end of a sentence ("turn 276.") must match "276":
    # strip a trailing full stop or comma, keep decimals like "0.05".
    return [t.rstrip(".,") if t[0].isdigit() else t
            for t in re.findall(r"[a-z][a-z'’-]*|\d[\d.,]*", cleaned)]


def vocabulary(text: str) -> set:
    """Every form of every word in the story.

    Stopwords are kept here even though they are skipped when scanning the
    canvas. A word can be a stopword in one form and meaningful in another —
    "own" is filler, "owns the truth" is the point — and dropping it from the
    story side makes the canvas side flag its own source.
    """
    vocab = set()
    for t in tokens(text):
        if len(t) > 1:
            vocab |= variants(t)
    return vocab


def unsourced(value: str, story_vocab: set) -> list:
    found = []
    for raw in tokens(value):
        if raw in STOPWORDS or len(raw) <= 1:
            continue
        if not (variants(raw) & story_vocab) and raw not in found:
            found.append(raw)
    return found


def main() -> None:
    args = list(sys.argv[1:])
    caption_path = None
    if "--caption" in args:
        i = args.index("--caption")
        caption_path = args[i + 1]
        del args[i : i + 2]

    if len(args) < 2:
        raise SystemExit(__doc__)

    story_vocab = vocabulary(Path(args[0]).read_text(encoding="utf-8"))

    hard, soft = [], []

    for path in args[1:]:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        name = Path(path).name
        for field in HARD_FIELDS:
            value = data.get(field)
            if isinstance(value, str) and value.strip():
                missing = unsourced(value, story_vocab)
                if missing:
                    hard.append(f"  {name}  {field}: {', '.join(missing)}")
        for field in SOFT_FIELDS:
            value = data.get(field)
            if isinstance(value, str) and value.strip():
                missing = unsourced(value, story_vocab)
                if missing:
                    soft.append(f"  {name}  {field}: {', '.join(missing)}")

    if caption_path:
        missing = unsourced(Path(caption_path).read_text(encoding="utf-8"), story_vocab)
        if missing:
            soft.append(f"  caption: {', '.join(missing)}")

    if hard:
        print("INVENTED — concrete terms not in the story. Check every one.")
        print("\n".join(hard))
        print()
    if soft:
        print("REWORDED — prose using words not in the story. Expected; scan")
        print("for concrete nouns and numbers, ignore connectives.")
        print("\n".join(soft))
        print()

    if hard:
        print(f"{len(hard)} hard finding(s). Do not render until each is "
              f"traced to the story or removed.")
    elif soft:
        print("No hard findings.")
    else:
        print("No unsourced content words found.")


if __name__ == "__main__":
    main()
