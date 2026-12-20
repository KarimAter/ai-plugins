---
applyTo: '**/*.md'
description: 'Canonical Markdown standard for every agent and skill in this configuration. Defines the mechanics of Markdown authoring — flavour and portability, document skeleton, headings, lists, code fences, tables, links, diagrams, emphasis, whitespace, inapplicable content and line length. Applies to every .md file any capability here produces. Does not define section sets, frontmatter schemas, tone or report structure.'
---

# Markdown Standard

This file defines **how** Markdown is written across every capability in this configuration. It is the single source of truth for Markdown mechanics.

## Scope and authority

This standard governs the *mechanics* of every `.md` file any agent or skill here produces or reviews — generated READMEs, learning material, validation reports and any other Markdown artifact.

It is authoritative. Where a capability's own instructions conflict with this file on a mechanical rule, this file wins.

It deliberately does **not** govern:

| Concern | Owned by |
| --- | --- |
| Which sections a document has, and in what order | The producing capability's own instructions |
| Frontmatter field schemas and their values | The producing capability's own instructions |
| Tone, voice and reading level | The producing capability's writing-style instructions |
| Report structure rendered by a deterministic script | That script's documented output contract |

A capability must reference this file rather than restate it. Restating a rule here creates a second copy that drifts.

If this file is missing or empty, stop and report it rather than improvising a house style.

When reporting a violation of this standard, name the rule that was broken and quote the offending line. A finding without a line is not actionable.

## Flavour and portability

Target the portable subset that renders identically everywhere: **CommonMark, plus tables and strikethrough**. This is the intersection supported by GitHub, GitLab, VS Code, Docusaurus, MkDocs and most static site generators.

- Do not use emoji shortcodes such as `:rocket:` or `:white_check_mark:`. They are a GitHub-specific extension, not part of GitHub Flavored Markdown, and render as literal text nearly everywhere else. A literal Unicode character (`✅`, `❌`, `→`) is fine where a documented output contract calls for one.
- Do not use footnote syntax, definition lists, task lists outside GitHub, or any other renderer-specific extension.
- Strongly prefer Markdown to raw HTML. Two HTML exceptions are already established in this configuration and remain allowed:
    - `<!-- EDITABLE: ... -->` / `<!-- END EDITABLE -->` comment fences, which mark tunable configuration blocks.
    - The generated-file banner comment that `readme-writer` places above the title.

## Document skeleton

In order:

1. Frontmatter, where the producing capability defines one — a YAML block delimited by `---`, at the very top with nothing above it.
2. Exactly one H1, the document title.
3. A short introduction, one to three sentences, saying what the document is.
4. H2 and deeper section headings.

Never more than one H1 in a document. The title is the H1; everything else is H2 or deeper.

## Headings

- Use ATX headings (`#`, `##`, `###`). Never use setext underlines (`===`, `---`), which are ambiguous to read and awkward to maintain.
- One space after the hashes: `## Overview`, not `##Overview`.
- A blank line before and after every heading.
- Never skip a level. An H2 is followed by an H2 or an H3, never an H4.
- Heading text is unique within the document and descriptive on its own, so generated anchors stay stable and linkable.
- No trailing punctuation or trailing hashes.

## Lists

- One marker style per list. Use `-` for bullets; never mix `-`, `*` and `+` within the same document.
- Indent nested items by four spaces, for both bulleted and numbered lists.
- For long or frequently edited numbered lists, use lazy numbering — every item `1.` — so inserting an item does not renumber the rest. For short, stable lists, explicit `1.`, `2.`, `3.` reads better in source.
- A blank line before and after the list.
- Prefer a list to a table when the data is one-dimensional. Lists are easier to write, easier to diff and easier to read in source.

## Code

- Always use fenced code blocks. Never use four-space-indented code blocks; they are invisible in source and break inside lists.
- **Always tag the fence with a language.** Use `text` when the content is not code — output, a tree, a plain snippet.
- Every fence that opens is closed. No unexplained prose immediately follows a closing fence.
- Commands are copy/paste-ready exactly as written.
- Use backticks for inline identifiers, file paths, filenames, commands, flags and environment-variable names.

````markdown
```bash
npm run build
```

```text
Result: PASS
```
````

## Tables

- **Every row must have an outside border.** Every row — header, separator and data alike — starts with `|` and ends with `|`. The borderless style that omits the outer pipes is not acceptable here, even though some renderers accept it.
- Use **padded separators** with aligned columns. This is what most formatters emit, so a table survives auto-formatting without a spurious diff.
- Every row has the same number of columns as the header. Extra cells are silently dropped by some renderers and missing cells render empty; a ragged table is the single most common Markdown defect in generated documents.
- A header row and a separator row are always present.
- Leave a blank line before the table. Some parsers otherwise treat the header as a continuation of the preceding paragraph.
- Use `—` for a cell with no value. Never leave a cell structurally empty where a value belongs.
- Add alignment colons (`| ---: |`, `| :---: |`) only where alignment genuinely aids reading, such as a numeric score column.

Invalid — no outside border:

```markdown
Dependency | Role
---------- | ---------------------
`next@16`  | Application framework
```

Invalid — leading pipe only:

```markdown
| Dependency | Role
| ---------- | ---------------------
| `next@16`  | Application framework
```

Valid:

```markdown
| Dependency | Role                  |
| ---------- | --------------------- |
| `next@16`  | Application framework |
| `react@19` | UI runtime            |
```

### Term and definition pairs

A glossary, a parameter list, a set of configuration keys — any block pairing a term with its meaning — is written as a two-column table: the term, then its meaning, with a header row naming both.

- **Do not bold or italicise the term.** The first column is already visually distinct, so emphasis inside it only adds noise.
- **Keep each meaning to one or two short sentences.** A paragraph-sized cell becomes one long unwrappable source line, so the row cannot be reviewed in a diff and reads as cramped once rendered. A term needing more than that gets a brief entry here and its full treatment in the document's prose.

```markdown
| Term           | Meaning                                                          |
| -------------- | ---------------------------------------------------------------- |
| Context window | The maximum input and output a model can handle in one request.  |
| Token          | The unit used to count text for model processing.                |
| Truncation     | Cutting content to fit. May be automatic or application-driven.  |
```

## Links

- Write descriptive link text. Never `here`, `link`, `this page`, or a bare URL used as its own label. Write the sentence naturally, then wrap the phrase that names the target.
- Use repository-relative paths for targets inside the repository: `[ENTITY_STRUCTURE.md](./ENTITY_STRUCTURE.md)`.
- Use absolute `https://` URLs for external targets.
- **Never** emit a `file://` URL, a `vscode-resource:` URL, or a local absolute filesystem path such as `/Users/...`, `/home/...` or `C:\Users\...`. These are portable to nobody and leak the authoring machine.
- For a URL long enough to disrupt the source line, use a reference link and define it just before the next heading.

## Diagrams

Write diagrams as Mermaid in a fenced block tagged `mermaid`, which renders natively in GitHub and in the common documentation frameworks.

Include a diagram only where it genuinely explains something better than prose would — a pipeline, a decision flow, a request/response sequence. Never invent structure in order to have something to draw.

## Emphasis and inline code

- Use `**bold**` for UI element names and run-in headings. Use the double-asterisk form, not double underscores.
- Use `*italic*` sparingly, for a term introduced inline in prose. A term in a definition table takes no emphasis at all — see "Term and definition pairs" under Tables.
- Do not use emphasis as a substitute for a heading.
- Prefer backticks to emphasis for anything that is code, a path or an identifier.

## Whitespace

- No trailing whitespace on any line.
- No `<br />`. A blank line creates a paragraph break; that is almost always what was wanted.
- A blank line between block elements — paragraphs, headings, lists, tables, fences.
- Exactly one newline at end of file.

## Inapplicable content

Two conventions exist, and which applies depends on the kind of document. The producing capability's instructions declare which kind it defines.

| Document kind | Convention |
| --- | --- |
| Fixed structure — every section is always present | Keep the heading, and write `Not applicable. <specific justification>` under it |
| Template with optional sections | Omit the section and its heading entirely |

In both cases the decision requires evidence that the concept genuinely does not apply. "Could not be found" is a documentation gap, not an inapplicable section.

## Line length

Soft-wrap prose at roughly 80 to 100 columns. Links, tables, headings and code blocks are exempt — breaking them hurts far more than the long line does.

This is a preference, not a validated rule. Do not reflow an existing document solely to satisfy it.
