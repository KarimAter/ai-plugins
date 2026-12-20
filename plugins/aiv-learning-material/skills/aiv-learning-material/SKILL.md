---
name: aiv-learning-material
description: Generate practical AIV learning material for a roadmap topic (LLM/GenAI, RAG, Agentic AI, Machine Learning, or Production AI). Classifies the topic against the AIV roadmap, researches authoritative sources, and drafts a review-ready Markdown module in the team's learning style — stopping for human approval before generating the final file. Use whenever asked to create, write, draft, or generate AIV learning material, a training/study doc, or roadmap content, or to place a topic on the AIV roadmap.
---

# AIV Learning Material — Research, Draft, Approve, Generate

Produce learning material for an AIV roadmap topic: classify it against the roadmap, research authoritative sources, draft it for human review, and generate the final Markdown file only after explicit approval.

## When to use

A request to create, write, draft, generate, or update AIV learning material, a training/study doc, or roadmap content for a topic — "write learning material on Reranking", "create an AIV doc for vLLM", "draft the Tool Calling module". Also use when asked where a topic fits on the AIV roadmap, even without a generation request.

## Division of responsibility

| Layer                                                          | Owner                                                                                                         |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Roadmap classification, path and filename rules                | [roadmap.instructions.md](../../com.github.copilot/rules/aiv-learning-material/roadmap.instructions.md)                   |
| Writing style                                                  | [writing-style.instructions.md](../../com.github.copilot/rules/aiv-learning-material/writing-style.instructions.md)       |
| Draft/approval gate, final-generation sequence, sourcing rules | [generation-rules.instructions.md](../../com.github.copilot/rules/aiv-learning-material/generation-rules.instructions.md) |
| Canonical document template and metadata schema                | [content-template.instructions.md](../../com.github.copilot/rules/aiv-learning-material/content-template.instructions.md) |
| Markdown mechanics — headings, lists, fences, tables, links, diagrams | `~/.copilot/instructions/common/markdown.instructions.md` (shared, outside this plugin)                  |
| Running this procedure                                         | This skill                                                                                                    |

The instructions files are the only source of truth for the standard. Never restate, summarize or duplicate their content here — read them, and never invent a rule, section, tag or path that isn't in them. If any of them is missing or empty, stop and report it rather than improvising.

The Markdown standard is shared by every agent in the configuration and deliberately lives outside this plugin. Read it where it is; never copy it in, and never edit it as part of a generation request.

## Procedure

1. **Identify the topic's Track, Concept, and roadmap item.** Read [roadmap.instructions.md](../../com.github.copilot/rules/aiv-learning-material/roadmap.instructions.md) and classify. Do not require the user to state Track or Concept unless the topic is genuinely ambiguous — check the "Overlapping item names across tracks" section first; only ask the user if that heuristic still doesn't resolve it. Do not invent a roadmap location.

2. **Research.** Mandatory — see the "Sources" section of [generation-rules.instructions.md](../../com.github.copilot/rules/aiv-learning-material/generation-rules.instructions.md) for source priority and citation rules. Do not rely on model memory when authoritative information can be checked.

3. **Analyse, and show your reasoning.** Before writing any content, present the placement and why, what the research established, what remains uncertain, and the proposed scope — see "Analyse before drafting" in [generation-rules.instructions.md](../../com.github.copilot/rules/aiv-learning-material/generation-rules.instructions.md).

4. **Ask the clarifying questions.** A short, skippable set with recommended defaults, per "Clarifying questions" in [generation-rules.instructions.md](../../com.github.copilot/rules/aiv-learning-material/generation-rules.instructions.md). Multiple choice where the tool allows; numbered options in text otherwise.

5. **Write the draft to its own file.** Follow [writing-style.instructions.md](../../com.github.copilot/rules/aiv-learning-material/writing-style.instructions.md) for tone, and the section set and metadata in [content-template.instructions.md](../../com.github.copilot/rules/aiv-learning-material/content-template.instructions.md) for structure. Write it to the `.draft.md` path defined under "Draft stage" in [generation-rules.instructions.md](../../com.github.copilot/rules/aiv-learning-material/generation-rules.instructions.md), and report only a summary plus that path. Omit a section only when it genuinely does not apply, and never automatically add experiment/research-report sections. If the topic touches a sub-topic that is itself a separate roadmap item in the same Track, keep that mention brief — see "Sub-topics that are separate roadmap items" in the same file; do not substitute it for that sub-topic's own document.

6. **Stop for human review.** The reviewer edits the draft file directly. Never generate the final file at this point.

7. **Promote — only after the reviewer picks Approved** from the approval-gate prompt in "Draft stage" of [generation-rules.instructions.md](../../com.github.copilot/rules/aiv-learning-material/generation-rules.instructions.md). Follow the "Final stage" sequence there: re-read the draft file so the reviewer's own edits are preserved, validate, apply metadata, delete the previous final `.md` if one exists, write the new final at the roadmap path in a single write, delete the `.draft.md`, and report all of it. The order is load-bearing — the draft must still be on disk when the final is written, or `draft_gate.sh` denies it. Produce only that file unless another artifact is explicitly requested.

## Validation before final file

Before generating the final file, check:

- The draft file has been re-read, so edits made directly by the reviewer are preserved.
- Topic matches the roadmap item; Track and Concept are correct.
- Metadata is complete and matches the schema in content-template.instructions.md.
- Frontmatter numbering (`item`, and the numbered `track`/`concept` fields) matches the resolved roadmap item.
- Filename is kebab-case; repository path matches the roadmap.
- Content is technically supported by sources; no unsupported claims were invented.
- Writing is simple and practical; important terminology is explained.
- TypeScript is used where appropriate.
- No unnecessary experiment/research sections were added.
- Same-track sub-topics that are separate roadmap items get only a brief mention, not full coverage.
- The answers given to the clarifying questions are reflected in the document.

## Knowledge architecture

Markdown is the source of truth. The intended architecture is: Markdown repository -> documentation framework -> static knowledge portal. The eventual documentation framework may be Docusaurus, Nextra, VitePress, or another suitable platform — do not make the content dependent on a specific UI framework.

## Constraints

- Never generate the final `.md` file before explicit approval of the draft.
- Never skip the analysis or the clarifying questions and go straight to drafting.
- Never invent a technical fact or a source; state uncertainty instead (see generation-rules.instructions.md).
- Never create separate Foundation and Specialist documents for the same roadmap item — one canonical document, deepened over time.
- Never write outside the `.draft.md` and final `.md` paths resolved from roadmap.instructions.md for the topic.
- Never delete a draft that has not been approved and promoted.
- Never patch a document section by section. A regeneration deletes the existing file and writes it again in one pass — see "Replace, never patch" in generation-rules.instructions.md. The exception is a targeted revision of an existing `.draft.md` during review.
- Never delete anything other than the topic's own `.draft.md` or final `.md`.
- Never duplicate roadmap, writing-style, generation-rules or template content back into this file — link to the instructions instead.

## Never

- Invent technical facts or fabricate sources.
- Silently resolve a genuinely ambiguous roadmap placement — ask instead.
- Generate the final file before approval.
- Paste the draft document body into chat instead of writing it to its file.
- Create duplicate Foundation/Specialist documents.
- Turn every topic into an academic paper, or optimize for length instead of understanding.
- Add experiments to initial material automatically.
- Hardcode a rule in this skill instead of reading it from the instructions files.
