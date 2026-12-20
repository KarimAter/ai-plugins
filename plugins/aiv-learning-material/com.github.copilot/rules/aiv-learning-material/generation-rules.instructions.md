---
applyTo: '**/docs/**/*.md'
description: 'AIV learning-material generation rules: the analyse-then-ask gate, the clarifying-question set, the draft-file convention and approval gate, the final-file generation sequence (metadata, filename, path resolution), sourcing requirements, the foundation/specialist scope rule, and how to handle sub-topics that are separate roadmap items.'
---

# AIV Generation Rules

## Analyse before drafting

Reason about the topic before writing any content. Present that reasoning to the reviewer first — it is what makes the questions in the next stage meaningful, and it surfaces a wrong roadmap placement before effort is spent on a document.

State:

- **Placement and why** — the Track, Concept and numbered roadmap item, and the reasoning that resolved it. Where the "Overlapping item names across tracks" heuristic in [roadmap.instructions.md](./roadmap.instructions.md) applied, say which way it resolved and why.
- **What the research established** — the authoritative sources used and the key facts taken from each.
- **What is still uncertain** — conflicting sources, facts that could not be verified, or anything version-specific enough to age badly.
- **Proposed scope** — what this document will cover, and what it will deliberately leave to other roadmap items (see "Sub-topics that are separate roadmap items" below).

Do not write the document during this stage. If the analysis shows the topic doesn't map to a roadmap item, stop and ask rather than inventing a location.

## Clarifying questions

Ask the reviewer a short set of questions after the analysis and before drafting. The answers shape the document, so asking afterwards wastes the draft.

Use the interactive multi-choice tool for this step, so the reviewer picks an answer directly instead of retyping one: `ask_user` in the terminal Copilot CLI, or `vscode/askQuestions` in VS Code's Copilot Chat — this agent runs on both, so use whichever one is actually present in the current environment. It is only unavailable if the terminal session was started with `--no-ask-user`, `--deny-tool ask_user`, or `--excluded-tools ask_user`, in which case fall back to the same questions as numbered options in plain text. Either way, offer a recommended default per question so the reviewer can accept quickly.

Cover only what genuinely changes the document:

- **Depth** — foundation only, or foundation plus some specialist depth.
- **Code example** — TypeScript, another language, or none if the topic has no applicable example.
- **Practical example domain** — the scenario the worked example should use.
- **Cross-references** — which sibling roadmap items to point at, where more than one is plausible.
- **Section emphasis** — any canonical section to expand, or any that genuinely does not apply.

Keep the set short and skippable. This is a quick interview, not an interrogation — never block on questions the analysis already answered.

## Draft stage

The draft is the human-editable stage.

Write the draft **to its own file**, so the reviewer can edit it directly in the editor rather than transcribing changes through chat:

- Path: the destination resolved from [roadmap.instructions.md](./roadmap.instructions.md), with the `<item>.<kebab-case-name>` filename (per the Path rule there) plus a `.draft.md` suffix — for example `<PROJECT_ROOT>/docs/llm-genai/1.1.1.llm-fundamentals.draft.md` (`<PROJECT_ROOT>` is defined once in roadmap.instructions.md). The roadmap's paths are absolute for exactly this reason: a relative `docs/...` path resolves against whatever folder the current session's working directory happens to be, not against the project the documentation actually lives in.
- The draft file contains the complete document exactly as it would be written finally, frontmatter included, with one exception: its `status` field is `draft`. It is not a different format from the final file, only a different filename and that one field.
- If a `.draft.md` already exists at that path, delete it and write the new one whole. A fresh generation run replaces the draft; it does not patch the previous attempt into shape. Revising an existing draft in response to review feedback is the separate, targeted case — see "Replace, never patch" below.
- In chat, report a short summary and the draft's path. Never paste the document body into the response — the file is the artifact, and a document containing fenced code blocks cannot be reproduced reliably inside another fenced block anyway. In VS Code's Copilot Chat the reviewer can open that path directly in the editor; in the terminal Copilot CLI there is no in-chat file-preview or click-to-open feature, so tell the reviewer to open the path in their own editor, or connect one with `/ide`.

Then use the interactive multi-choice tool (`ask_user` in the terminal CLI, `vscode/askQuestions` in VS Code) to ask the reviewer what to do next, with choices `Approved`, `Decline`, and `Edit`:

- **Approved** — proceed to the Final stage below.
- **Decline** — stop. Leave the `.draft.md` file on disk untouched (never delete a draft that hasn't been approved and promoted); the reviewer can revisit it, ask for a rewrite, or delete it themselves.
- **Edit** — ask a short freeform follow-up for what to change, revise the draft file in place, report the change, then ask this same Approved/Decline/Edit question again. Repeat until the reviewer picks Approved or Decline.

If neither interactive tool is available (e.g. the terminal session was started with `--no-ask-user`, `--deny-tool ask_user`, or `--excluded-tools ask_user`), raise the same three options as a plain-text question instead. Do not create the final file before the reviewer picks Approved.

## Final stage

Only after approval:

1. **Re-read the draft file.** The reviewer may have edited it directly; that file, not your earlier draft in memory, is the source of truth.
2. Validate the content against [content-template.instructions.md](./content-template.instructions.md) and this file.
3. Preserve the reviewer's edits.
4. Apply the metadata schema from [content-template.instructions.md](./content-template.instructions.md), setting `status: active` (flipping it from the draft's `status: draft`).
5. Convert the title to kebab-case and prefix it with the resolved `<track>.<concept>.<item>` number for the filename (e.g. `1.1.1.llm-fundamentals.md`, `1.1.4.context.md`, `1.1.23.structured-outputs.md`, `1.2.1.rag-architecture.md`, `2.2.3.advanced-chunking.md`).
6. Resolve the destination from [roadmap.instructions.md](./roadmap.instructions.md).
7. **If a final `.md` already exists at that destination, delete it.** A regeneration replaces the document; it does not patch it.
8. **Write the final Markdown file in a single write.** See "Replace, never patch" below.
9. Delete the `.draft.md` file, so exactly one canonical document per roadmap item remains.
10. Report the file written, the previous file replaced if there was one, and the draft removed.

Never delete a draft that has not been approved and promoted.

The order of steps 7 to 9 is load-bearing, not stylistic. `draft_gate.sh` denies writing a final `docs/**/*.md` when no sibling `.draft.md` exists, and `validate_doc.sh` check 10 repeats that check on create. The draft is still on disk when the final is written, so both pass. It also means the content survives a crash between the delete and the write: at that moment the draft still holds the whole document.

This is why a published document is regenerated through the draft stage rather than edited in place. Once step 9 has removed the draft, recreating the final would be denied — correctly, because that is the approval gate doing its job.

## Replace, never patch

A file this plugin generates is replaced whole. Delete it, then write it again in one pass. Never build it up with successive edits, and never patch a section of an already-written document.

This is enforced: `no_patch_gate.sh` denies an edit-family tool call against an existing final `docs/**/*.md` or a `.stories-v2.md` story file. There are three reasons behind it.

- It is far faster. Patching a 2500-word document is dozens of tool calls where one would do.
- Every one of those calls re-runs every hook registered for `create|edit`, so the cost multiplies.
- A patch that misses a section leaves it stale, and the document silently ends up half old and half new.

The `.draft.md` is the exception, and only the *targeted* case. During review, the **Edit** choice revises the draft in place — that is one small change to a file a human is working in, and it stays allowed. A fresh generation run is different: delete the existing draft and write the new one whole, exactly as for a final document.

Deleting is limited to the two paths resolved for the topic — its `.draft.md` and its final `.md`. Never delete anything else.

## Sources

Use authoritative sources first: official documentation, official technical guides and specifications, official project repositories, trusted technical standards, and high-quality technical references only when authoritative sources are insufficient.

Cite important technical claims and provide useful source references. Do not fabricate citations. Do not rely on model memory when authoritative information can be checked.

Every draft and final document must contain at least one real link to a source actually consulted — `validate_doc.sh` blocks a document with none. That check only proves a citation exists, not that research happened; it cannot substitute for actually doing the research above.

## Scope

Initial documents are foundation-level and practical (Track 1's `1.1`–`1.5`).

Specialist depth (deeper implementation, technology comparison, configuration, evaluation, experiments, research findings, recommendations) is added later to the same canonical document, when the same-named item is picked up again as its domain's Track 2–5 specialization concept (see the Path rule in [roadmap.instructions.md](./roadmap.instructions.md)).

Do not create separate Foundation/Specialist files for the same item name.

## Sub-topics that are separate roadmap items

A topic's Key Concepts or Techniques & Approaches often touch on something that is itself a separate roadmap item in the same Track (see [roadmap.instructions.md](./roadmap.instructions.md)) — for example, drafting "RAG Architecture" will naturally mention Embeddings, Chunking or Vector Databases.

When that happens, do not explain the sub-topic in depth here — it has, or will have, its own canonical document. Give it only a quick, simple mention: what it is, in a sentence or two, then move on. Do not cover its how-it-works, techniques, trade-offs or examples in this document; that depth belongs solely in the sub-topic's own document.

## No automatic experiments

Do not add formal experiment or research-report sections to initial material.

## Accuracy

When authoritative information is unavailable or conflicting, state the uncertainty instead of guessing.
