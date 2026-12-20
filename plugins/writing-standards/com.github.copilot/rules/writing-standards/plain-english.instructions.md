---
applyTo: '**'
description: 'Canonical plain-English writing standard for every agent and skill in this configuration. Defines how natural-language prose is written wherever any capability here produces it — documentation, comments, commit messages, PR descriptions, chat replies, generated reports and any other file containing natural-language content. Requires simple, everyday, meaningful words over fancy, rare or jargon-heavy ones, without losing technical accuracy. Does not define section structure, Markdown mechanics, frontmatter schemas or code identifiers.'
---

# Plain English Standard

This file defines **how words are chosen** for natural-language prose across every capability in this configuration. It is the single source of truth for plain, simple writing.

## Scope and authority

This standard governs word choice and sentence simplicity for every natural-language file any agent or skill here writes or reviews — documentation, code comments, commit messages, PR descriptions, chat replies, generated reports and any other prose.

It is authoritative. Where a capability's own writing-style instructions conflict with this file on a word-choice or plain-language rule, this file wins.

It deliberately does **not** govern:

| Concern | Owned by |
| --- | --- |
| Document structure and section order | The producing capability's own instructions |
| Markdown mechanics (headings, lists, tables, fences) | [markdown.instructions.md](./markdown.instructions.md) |
| Frontmatter field schemas and their values | The producing capability's own instructions |
| Technical correctness of the content | The producing capability's own instructions |

A capability must reference this file rather than restate it. Restating a rule here creates a second copy that drifts.

If this file is missing or empty, stop and report it rather than improvising a house style.

When reporting a violation of this standard, name the rule that was broken and quote the offending line. A finding without a line is not actionable.

## Core rule

Write so a reader with no special training in the topic understands it on the first read. When two words mean the same thing, use the one more people know, not the one that sounds more impressive.

Plain words never outrank correct meaning. If a technical term is the only accurate word for something, keep it and explain it in plain words the first time it appears, rather than replacing it with a vaguer word.

## How to write plain English

- Use short, common words instead of long or rare ones with the same meaning. See the table below for examples.
- Keep sentences short. Cover one idea per sentence rather than joining several with commas and clauses.
- Prefer active voice: "The script deletes the file", not "The file is deleted by the script."
- Spell out and explain any acronym or technical term the first time it appears, in plain words.
- Avoid business and marketing filler, such as "leverage", "utilize", "synergy", "robust solution", or "seamless experience." Say what the thing actually does instead.
- Cut words that add no meaning, such as "in order to", "at this point in time", or "due to the fact that." Say "to", "now", and "because."
- Do not simplify a sentence in a way that changes or loses its technical meaning. Accuracy always comes first; simplicity is how you express it, not a reason to leave something out.
- This standard governs explanatory prose. It does not apply to code identifiers, proper nouns, exact quotes, or required technical terms such as API, protocol or product names — those stay exact.

## Examples: fancy word, plain word

| Fancy or complicated | Plain |
| --- | --- |
| utilize | use |
| commence | start |
| terminate | end, stop |
| leverage | use |
| facilitate | help, make easier |
| prior to | before |
| subsequent to | after |
| in the event that | if |
| ascertain | find out |
| endeavor | try |
| in order to | to |
| due to the fact that | because |
| a number of | some |
| at this point in time | now |
