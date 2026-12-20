# Caption spec

**The caption is not written. It is copied.**

It is the prose of the chosen story length — Short, Medium or Long —
reproduced word for word, paragraph for paragraph, followed by hashtags.
Nothing else.

Build it with the script, never by hand:

```bash
python3 scripts/build_caption.py <story.md> <Short|Medium|Long> \
    -o caption.txt --tags "<the chosen hashtags>"
```

The script re-extracts and compares before writing, and refuses to produce a
caption whose body differs from the story section by a single byte.

## What is removed, and why

Only file scaffolding, which was never part of the post:

| Removed | Why |
|---|---|
| YAML frontmatter (`source_doc`, `item`, `title`, `generated`) | metadata about the file, not content |
| The document H1 and the `## Short — one image` heading | structure of the story file |
| **Every** heading inside a section — `##`, `###`, `####` | same |
| The `**Concept:**` line | an editorial summary written for this pipeline |
| Any `**Score:**` line | a judgement about the story, not part of it |
| Any `## Recommendation` section, at any heading level | same |
| `Rationale:`, `Reasoning:`, `Recommended:` labels | same |
| Horizontal rules (`---`, `***`, `___`) | separators between stripped blocks |

Labels are matched **bolded or bare** (`**Score:** 8/10`, `**Score**: 8/10`,
`Score: 8/10`) and **only at the start of a line**. A sentence that happens
to contain the word "recommendation" is prose and is kept.

A `## Recommendation` section is excluded twice over: it is its own section,
so the extractor stops before it, and the heading filter would drop it
anyway.

After extraction the script re-scans the result and **refuses to write** if
any label, heading, rule or frontmatter key survived. The filter is not
trusted on its own.

## What is added

Hashtags, and only hashtags, after one blank line. Follow
`reference/hashtags.md`. The story carries none by design, so this is the
single place the caption gains anything.

## What is never added

No opening question. No framing sentence. No "most people assume", no "the
nuance most people miss", no call to action, no closing line, no emoji, no
section headers, no labels.

Do not condense the story to hit a word count. Do not expand it either.
There is no target length: the caption is exactly as long as the section the
user chose, which is why choosing the length is a real decision.

Do not reorder paragraphs. Do not merge or split them. Do not swap a word
for a better one. If a sentence reads awkwardly, that is a note for the
story stage (Stage 2), not something to fix in the caption.

## Relationship to the slides

The slides condense this same text onto canvases; the caption carries it in
full. Overlap between them is expected and correct — the slides are the
summary, the caption is the source.

## If the story is wrong

Say so and stop. Offer to have the story regenerated upstream. Never
improve it in passing.
