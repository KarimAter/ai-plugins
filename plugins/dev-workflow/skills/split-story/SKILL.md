---
name: split-story
description: 'Splits one large software user story into smaller vertical slices of 5 story points or less, sized against the current repository, and writes them to docs/user-stories/<ticket-key>-split.md using a fixed template. Use when asked to split a user story, break a story down, slice a story, make a story smaller, or cut a story into vertical slices. Shows an outline and waits for approval before writing.'
---

# Split Story

Take one large user story, cut it into vertical slices that each ship on their
own, size them against the code in the current repository, and write the result
to a single Markdown file.

## When to use

A request to split, break down, slice or shrink a software user story, or to
turn one big story into several smaller ones. The story text is pasted into the
chat.

## Constraints

- The only file you may write is `docs/user-stories/<ticket-key>-split.md`.
- Never write anything before the user approves the outline.
- Never edit source code, configuration, or the original story.

## Procedure

1. **Read the story.** Pull out the user, the goal, the acceptance criteria and
   the ticket key, such as `CIAM-4444`. If there is no key, ask for one and
   stop until you get it.
2. **Learn the repository.** Use the workspace root unless the user gives a
   path. Read `README*` and the build file (`package.json`, `pom.xml`,
   `pyproject.toml`, `go.mod`, or similar) to learn the stack. Search for the
   modules, routes, components, services and tests the story touches, and keep
   the real file paths — you will name them in the output. Check
   `docs/user-stories/` for earlier split files and follow their wording.
3. **Split into vertical slices.** Each slice is a thin end-to-end piece of
   working behaviour, covering UI, API and data as far as it needs to, that can
   be tested and shipped alone. Shared groundwork becomes its own slice only
   when two or more later slices need it first.
4. **Size each slice** against the code you found, on the scale 1, 2, 3, 5.
   Anything above 5 is split again. If a slice cannot get to 5 or less because
   too much is unknown, mark it and propose a short research task instead.
5. **Show the outline** — one line per slice with title, points and what it
   depends on — then stop and wait for the user to approve or change it.
6. **Write the file** `docs/user-stories/<ticket-key>-split.md`, following the
   template below exactly. Create `docs/user-stories/` if it is missing. If the
   file already exists, ask before overwriting it.

## Output template

Copy this shape on every run. Fill the placeholders, keep the headings and
their order, and change nothing else. Repeat the `###` story block once per
slice, the build-order item once per slice, and the coverage row once per
original acceptance criterion.

```markdown
# <TICKET-KEY> — Story split

- **Original story:** <title or link>
- **Split on:** <YYYY-MM-DD>
- **Slices:** <n>
- **Total points:** <sum>

## Summary

<One paragraph: what the original story asks for, and the line this split follows.>

## Stories

### <TICKET-KEY>-<n> — <title>

**Points:** <1 | 2 | 3 | 5>
**Depends on:** <TICKET-KEY>-<n>, or None

As a <user>, I want <goal>, so that <benefit>.

**Acceptance criteria**

1. Given <context>, when <action>, then <outcome>.

**Touches**

- `<path/from/this/repo>` — <what changes>

## Build order

1. <TICKET-KEY>-<n> — <why it comes first>

## Coverage

| #   | Original acceptance criterion | Covered by       |
| --- | ----------------------------- | ---------------- |
| 1   | <criterion>                   | <TICKET-KEY>-<n> |

## Open questions

- <question>, or None
```
