# Document rules

How the learning document is drafted, reviewed and saved. The steps are in SKILL.md, Stage 1. This file holds the rules behind them.

## Before drafting

Work out, and tell Reem in a few lines:

- **Placement** — the Track, Concept and numbered item from [roadmap.md](./roadmap.md), and why. If the "Overlapping item names across tracks" section applied, say which way it went. If the topic does not fit any item, stop and ask. Never invent a place.
- **Scope** — what the document covers, and what it leaves to other roadmap items.

Use these defaults without asking: foundation level; a TypeScript example only when the topic has real code; a practical example from IT operations or customer support when one fits naturally.

## Two drafts, written apart

Claude and ChatGPT each write a full draft **on their own**, from authoritative sources.

- ChatGPT gets the same brief: topic, placement, scope, [content-template.md](./content-template.md), [writing-style.md](./writing-style.md) and the source rules below. It must search the web and cite the pages it used.
- Claude writes its draft without reading ChatGPT's, and ChatGPT never sees Claude's draft before writing its own. Two independent drafts catch more mistakes than one draft checked twice.

## Merging

Compare the two drafts section by section.

- Keep the explanation that is simpler and clearer, whoever wrote it.
- Keep a claim only if Claude has opened its source and the source supports it.
- Where the drafts disagree, the primary source decides. If no source settles it, write the uncertainty plainly. Do not guess.
- Then review the merged draft with ChatGPT until it answers AGREED — see [../chatgpt-loop.md](../chatgpt-loop.md).

## Sources

- Use, in this order: official documentation, official guides and specifications, official project repositories, trusted standards. Use other good technical references only when those are not enough.
- Every important technical claim gets a link to a source someone actually opened.
- Never make up a source, a quote, a number or a link.
- Do not rely on memory when a source can be checked.
- Check each source's date and the product or specification version it covers. Prefer current sources. If something may be out of date, say so in the document.

## Scope

- First documents are foundation level and practical (Track 1, items `1.1` to `1.5`).
- Deeper material is added later to the **same** document. Never make a separate file for the same item.
- No experiment or research-report sections in a first document.

## Sub-topics that have their own item

If the document touches something that is its own roadmap item (for example, Tokens inside Transformer Architecture), mention it in one or two plain sentences and point to its item number. Do not explain it in depth here.

## Draft, approval, final

- Save the merged, agreed draft as `<item>.<kebab-name>.draft.md` in the item's folder, with `status: draft`.
- Show Reem a short summary and the file. She approves, or asks for edits.
- After approval: re-read the draft file (she may have edited it), set `status: active`, write `<item>.<kebab-name>.md` in one write, then delete the `.draft.md`. Exactly one document per item remains.
- If a final document already exists, replace it whole. Never patch a final document section by section.
- Never delete a draft that has not been approved.

## Worked examples with numbers

Some topics have a step that is hard to picture, like query, key and value in attention. For these, add a short subsection to How It Works called "A worked example with numbers".

- Use tiny, made-up numbers, and say clearly that they are made up.
- Work out every number with a script. Never do the maths in your head.
- If you give the numbers names ("device", "problem"), say that real models do not have named numbers.
- Every technical step must be supported by a source. The numbers only illustrate it, and the script must reproduce every calculation. Never suggest the numbers came from a real model.

## Accuracy

When sources disagree, or a fact cannot be checked, say so in the document instead of guessing.
