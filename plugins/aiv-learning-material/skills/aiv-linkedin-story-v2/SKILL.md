---
name: aiv-linkedin-story-v2
description: 'Turn one approved AIV study document into the same concept told three times at three lengths — Short (one image), Medium (two images) and Long (three images) — each scored out of 10, with a recommendation of which length best explains the concept. Written in British English, grounded only in the study document, with no source-anchor evidence in the file. Use when asked for LinkedIn story options, for a short and a long version of the same idea, for help choosing how long a post should be, or for version 2 by name. Prepares material only — it never publishes, and never edits the study document.'
---

# AIV LinkedIn Story v2 — One Concept, Three Lengths

Read one approved AIV study document and write the same concept three times: Short, Medium and Long. Score each, then recommend which length best serves explaining the concept. The reviewer picks one, and a publishing system elsewhere turns it into design and caption.

## When to use

A request for length options on a single idea — "give me a short and a long version of Context", "how long should the Reranking post be", "story options for 1.1.4", "version 2". Also use when someone has an idea they want posted and is undecided how much room it needs.

This skill takes **one idea** and writes it at three lengths. It is the only story skill in this plugin.

Do not use it to write or edit study material — that is `aiv-learning-material`, and this skill never modifies a study document. Do not use it to publish; it has no route to LinkedIn.

## Division of responsibility

| Layer                                                                | Owner                                                                                        |
| ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Roadmap classification, item numbering, domain paths, filename rules | [roadmap.instructions.md](../../com.github.copilot/rules/aiv-learning-material/roadmap.instructions.md) |
| The study document's section set and frontmatter schema              | [content-template.instructions.md](../../com.github.copilot/rules/aiv-learning-material/content-template.instructions.md) |
| Markdown mechanics of the stories file                               | `~/.copilot/instructions/common/markdown.instructions.md` (shared, outside this plugin)       |
| Choosing the concept, the three lengths, the prose, the scores, the recommendation | This skill                                                                      |
| Which length is actually used, layouts, field sizing, diagram content, caption shape, hashtags, rendering, publishing | The LinkedIn publishing system in Claude Cowork — a different system, unreachable from here |

Never restate the roadmap: never copy an item list or a domain path out of it, and never invent a roadmap location — read [roadmap.instructions.md](../../com.github.copilot/rules/aiv-learning-material/roadmap.instructions.md) directly. If it is missing or empty, stop and report it rather than improvising.

## Output location

Write the stories to:

```text
<PROJECT_ROOT>/linkedin-stories/<item>.<kebab-name>.stories-v2.md
```

`<PROJECT_ROOT>` is the project root declared in [roadmap.instructions.md](../../com.github.copilot/rules/aiv-learning-material/roadmap.instructions.md). Create `linkedin-stories/` if it does not exist.

That file is the only thing this skill writes. The study document is opened read-only — never edit, rewrite or re-save it, in draft or final form. This skill consumes approved material; it does not author it.

The output also sits **outside** `docs/` deliberately, and must not be moved into it. A `.md` file written under `docs/` is matched by `draft_gate.sh`, which denies any `docs/*/*.md` write with no sibling `.draft.md`, and by `validate_doc.sh`, which requires the study-document frontmatter schema and section set. A stories file is neither a study document nor a draft of one.

## Procedure

1. **Resolve the source document.** Accept a topic name, an item number, or a path. Given a topic, classify it against [roadmap.instructions.md](../../com.github.copilot/rules/aiv-learning-material/roadmap.instructions.md) exactly as `aiv-learning-material` does — check the "Overlapping item names across tracks" heuristic before asking anything, and only ask the user if that heuristic still does not resolve it. Resolve the domain path and the `<item>.<kebab-name>.md` filename from the same file.

2. **Refuse a draft.** If the resolved file is a `.draft.md`, or its frontmatter `status` is anything other than `active`, stop and say which it was. A story built from unapproved material is worse than no story.

3. **Read the whole document, and only read it.** All of it, before choosing anything. Never write to it.

4. **Choose the one concept.** The three stories are three treatments of a single idea, not three ideas. If the document holds several ideas worth posting, pick the one the request is about, or the one the document is built around, and say in your report which you chose.

5. **Write the concept three times** — Short, Medium and Long — to the word bands below. Each is complete at its own length, not a truncation of the next one up.

6. **Score each story** out of 10, with a one-line reason.

7. **Recommend one length**, with its reason.

8. **Verify your grounding, and fix the prose when it fails.** For every claim, hold the section it came from and a verbatim quote, and check that quote is a literal substring of the source document, ignoring differences in whitespace. If one is not there, the prose has drifted: revise that passage so the claim matches the document, re-anchor it, and check again. A quote that cannot be made to match means the claim is not in the document — then the claim goes, not the quote.

9. **Write the file in one pass.** If it already exists, delete it first, then write the new one whole — never patch the previous run into shape. The file carries the concept line and the three stories, nothing else.

10. **Report, do not persist.** Print the anchors, the three scores, the recommendation and the deferred material in chat, in the shape given under "What the report prints". None of it is written into the file, and never paste a story body into chat.

## The three lengths

| Size   | Images | Words   |
| ------ | ------ | ------- |
| Short  | 1      | 110-140 |
| Medium | 2      | 220-280 |
| Long   | 3      | 330-420 |

One image holds 110 to 140 words. That figure comes from the publishing system's render templates, and it is the only thing this skill knows about the canvas — it is here because "fits in two images" is otherwise not a checkable claim.

Each length stands on its own. Short is not the Long story with sentences deleted; it is the same concept told at the depth 130 words allows. A reader who only ever sees the Short version should still come away understanding something true and useful.

Across all three, a complete story gets the reader from not knowing to knowing: what the thing is, what goes wrong without it, how it actually works, and what to do about it. That is a description of completeness, not a required structure — do not turn it into four labelled parts, and do not emit headed subsections inside a story. The shorter the length, the more of that has to be carried by implication rather than stated outright.

## Scoring and recommendation

Score each story out of 10 on one blended judgement: how well it describes the concept, balanced against how tightly it is written. The two pull against each other, which is the point — a story that says everything at twice the necessary length is not a 9, and neither is one that is beautifully tight but leaves the reader unable to use the idea. Give a one-line reason naming which side of the balance decided the score.

Then recommend one length, with a reason. The recommendation answers a different question from the scores: which of these best serves **explaining this concept to someone who does not know it**. That is not automatically the highest-scoring story. A dense concept may score well at Short and still be better served by Long; a simple one may be padded at Long and best served by Short.

## Grounding rules

- Every claim comes from the study document. Never add a fact, number, figure or example the document does not contain — not from general knowledge, not from training data, not from what is obviously true about the topic. Where the document does not cover something, leave it out.
- This matters more here than in a skill that shows its evidence. There is no anchors table in this file, so nothing visible marks the boundary between what the document said and what a model knows. Hold that line while writing rather than checking it afterwards.
- Never write evidence into the file. No source-anchor table, no quotes, no citations, no URLs, no section references. The grounding is verified against the source document itself, not against anything copied into the story.
- Moving the worked example into an ops or ITSM setting is allowed, but must be declared in the Deferred material table.

## British English

Write all three stories in British English: organise, optimise, behaviour, colour, analyse, recognise, prioritise, centre, defence, catalogue, summarise, and licence as the noun. This applies to the prose, the score reasons and the recommendation.

The study document may be written either way. Convert as you condense — that is a spelling convention, not a change to what the document claims, so it does not count as adding anything.

## Story file format

Frontmatter, then one section per length:

```markdown
---
source_doc: <absolute path to the .md>
item: 1.1.6
title: Prompt Engineering
generated: <date>
---

# Post stories v2 — Prompt Engineering (1.1.6)

**Concept:** <the single idea all three stories tell>

## Short — one image

<110-140 words of plain prose>

## Medium — two images

<220-280 words of plain prose>

## Long — three images

<330-420 words of plain prose>
```

The concept line and the three stories. No scores, no recommendation, no anchors, no deferred material, no tables, and no frontmatter beyond those four keys. Everything else this run produces goes to the report.

## What the report prints

The file is the artifact and carries prose. The scores and the recommendation exist so a human can choose a length, so they are printed where that human is looking:

```text
Wrote <PROJECT_ROOT>/linkedin-stories/1.1.6.prompt-engineering.stories-v2.md

Concept: <the single idea all three stories tell>

  Short   1 image    128 words   7/10 — <what decided it>
  Medium  2 images   251 words   9/10 — <what decided it>
  Long    3 images   366 words   6/10 — <what decided it>

Recommended: Medium — <why this length best explains the concept>

Source anchors

| Claim | Section | Quote |
| --- | --- | --- |
| ... | Common Pitfalls | "verbatim text" |

Deferred material

| Section | Why not used |
| --- | --- |
| ... | ... |
```

Report every anchor, not a sample. It is the evidence the prose is grounded, and it is the only place that evidence now exists.

## Validation

[validate_story_versions.sh](../../com.github.copilot/hooks/aiv-linkedin-story-versions/validate_story_versions.sh) runs on every write of a `.stories-v2.md` file.

It fails on anything left in the file that belongs in the report — a `Source anchors` or `Deferred material` section, a `**Score:**` line, a `Recommendation` section, or any table with a Quote column. It also fails on a number that does not appear in the source document, on a missing or duplicated size, and on a story outside the word band for its size, since "fits in one image" is a factual claim rather than a preference.

It cannot check the anchors, because they never reach disk. Verifying them is step 8 above and it is yours to do.

It warns on American spellings, and on an acronym or proper noun that does not appear in the source document.

The hook fails open on anything it cannot confidently parse, so it never blocks unrelated work, and it skips the grounding cross-checks alone — not the whole run — when `source_doc` cannot be opened.

Treat a hook denial or block as a required fix, not a suggestion.

## Never

- Publish, schedule or post anything.
- Patch an existing stories file section by section — delete it and write it again in one pass.
- Edit, rewrite or re-save the source study document, in draft or final form.
- Write inside `docs/`.
- Invent a fact, a number or an example, or fill a gap in the document from your own knowledge of the topic.
- Write a source-anchor table, a quote, a citation or a URL into the file.
- Write the scores, the recommendation or the deferred material into the file — all of it is reported in chat.
- Write the file while a quote still fails to verify against the source document.
- Tell three different ideas — all three stories are one concept at three lengths.
- Produce a Short that is only the Long with sentences removed.
- Presume a layout, a field size or any other design decision beyond the image counts above.
- Restate the roadmap in this file — read [roadmap.instructions.md](../../com.github.copilot/rules/aiv-learning-material/roadmap.instructions.md).
