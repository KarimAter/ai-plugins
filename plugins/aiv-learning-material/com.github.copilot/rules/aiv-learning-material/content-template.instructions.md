---
applyTo: '**/docs/**/*.md'
description: 'Canonical Markdown template and required section set for AIV learning-material documents, including the frontmatter metadata schema.'
---

# AIV Learning Material Template

There is one canonical document per roadmap item — this is the only shape it may take.

```markdown
---
title: <Topic>
item: <track>.<concept>.<item>
track: <track-number> — <Track Name>
concept: <track-number>.<concept-number> — <Concept Name>
level: foundation
status: draft
---

# <Topic>

## Overview

Explain the topic simply.

## Why It Matters

Explain the practical problem and value.

## How It Works

Explain the process step by step.

## Flowchart

Include a Mermaid diagram when it clarifies the process better than prose.

## Key Concepts

Introduce and explain the terminology, as a term/definition table.

| Term | Meaning |
| ---- | ------- |

## Techniques & Approaches

Explain the important approaches.

## When to Use

Explain appropriate and inappropriate use cases.

## Alternatives & Trade-offs

Compare meaningful alternatives without artificial rankings.

## Practical Example

Show a realistic engineering scenario.

## TypeScript Example

Include when technically applicable.

## Common Pitfalls

Explain common mistakes.

## Key Takeaways

Summarize the main points.
```

`item` is the roadmap item's full `<track>.<concept>.<item>` number resolved from [roadmap.instructions.md](./roadmap.instructions.md) (e.g. `1.1.1`) — it is the stable key the document is sorted and cross-linked on, and it makes sub-topic pointers ("this is item 2.1.7") machine-checkable. `track` and `concept` carry their resolved numbers alongside their names (e.g. `track: 1 — LLM & GenAI`, `concept: 1.1 — LLM & GenAI Fundamentals`), so the document is traceable back to the roadmap without a manual lookup.

`level` is derived from the Track: `foundation` for a Track 1 item (`1.1`–`1.5`), `specialization` for a Track 2–5 item — see [roadmap.instructions.md](./roadmap.instructions.md).

`status` is `draft` while the document lives at its `.draft.md` path, and `active` once promoted to the final `.md` file — see "Draft stage" and "Final stage" in [generation-rules.instructions.md](./generation-rules.instructions.md).

`Key Concepts` is a term/definition block. Its form is defined by "Term and definition pairs" under Tables in [markdown.instructions.md](../common/markdown.instructions.md); follow it there rather than any shape inferred from an existing document. A short lead-in sentence before the table is fine where it helps, but the terminology itself belongs in the table. Where a concept needs more room than an entry allows, give it a brief entry here and its full treatment under `How It Works` or `Techniques & Approaches` — those sections carry the depth, `Key Concepts` carries the vocabulary.

`TypeScript Example` is optional — omit it when the topic has no applicable code example. `Flowchart` is optional too — include it only when the concept has a multi-step process, decision flow, or architecture that a diagram would clarify better than prose (e.g. a pipeline, a decision tree, a request/response sequence); write it as a Mermaid fenced code block (```` ```mermaid ````), since that renders natively in the documentation frameworks named in the skill's "Knowledge architecture" section. Omit any other section only when it genuinely does not apply; do not add experiment or research-report sections automatically (see [generation-rules.instructions.md](./generation-rules.instructions.md)).
