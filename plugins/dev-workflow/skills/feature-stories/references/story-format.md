# Feature page format

File: `planning/features/Fn-name/stories.md`. Business reader first; technical reader last.

```markdown
# Fn — <Feature name>

**Goal:** <two lines: what the business gets, and why now>
**Hard blockers:** <features that must be merged first, and gates that must be approved, or "none">
**Wave:** <n> · runs in parallel with <features> · **Release:** <R1 …>

*Status: draft → models agree (<date>) → approved by <owner> (<date>)* — only the last one is handed to Claude Code

## Stories

### Story n.1 — <short title>
**As** <one role>, **I want** <one goal>, **so that** <business reason>.

**Summary acceptance criteria**
1. <checkable outcome with a made-up but realistic example>
2. …            (3–6 lines per story)

## Not in this feature
- <what is left out, so nobody builds it by accident>

## Open questions
| # | Question | Proposed default |

## Rule cases (only for tricky rules)
| # | Situation | Expected result |

## Technical notes (for Claude Code — business readers can stop here)
- 0. Anything that must happen first.
- Constraints, files, patterns, tests to add, what NOT to do. Refer to decisions as TD-nn.

## Proposed technical decisions (moved to planning/decisions.md on approval; only the IDs stay here)
| ID | Decision | Why |
```

## Story rules
1. **One role, one goal.** A named user type, "the team", or "the system" for automatic behaviour.
2. **Small:** 3–6 acceptance lines; more → split the story. 3–7 stories per feature; more → split the feature.
3. **Business words** in stories and criteria: no table, field, library, protocol, status-code or file names.
   A standard may be named with a plain explanation ("passes the standard contrast check (WCAG AA)").
4. **Checkable:** each line can become a test. Bad: "consistent typography". Good: "every page fits a
   1024-pixel-wide screen without sideways scrolling".
5. **Realistic, made-up examples** in criteria.
6. **A regression story** when the feature changes existing behaviour.
7. **An approval story** when the owner must sign off a look or a design (e.g. a showcase page).
8. **Follow business-decisions.md.** Technical notes list the BD and TD IDs the feature builds on.

## Test levels
| Level | What | Written by |
|---|---|---|
| 1 | Business scenarios = acceptance criteria | Claude + ChatGPT; owner decides |
| 2 | Rule cases = example tables for tricky rules | Claude + ChatGPT; owner decides |
| 3 | Edge, error, limit and concurrency cases | Spec Kit; owner skims in plan mode |
| — | All test code | Claude Code, before the feature code |
