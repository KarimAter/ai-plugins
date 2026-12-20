---
name: "feature-stories"
description: Plan, split, write, review and deliver software features as small business stories owned by the product owner, built by Claude Code with Spec Kit. Use when planning or re-splitting features, writing or reviewing stories and acceptance criteria, drafting and cross-reviewing them with ChatGPT, making technical decisions, reviewing the database design, setting up the test process, saving approved planning files to the repo's planning/ folder, or handing a feature to Claude Code. Not for ordinary coding or bug fixing.
---

# Feature stories

A method for building a product feature by feature. The product owner owns short business pages;
Claude and ChatGPT draft and cross-review them; Claude Code turns each approved page into spec, plan,
tests and code with Spec Kit. The owner reads only business text; technical detail sits below it, in
the decision record, or in the plan shown in plan mode.

## Three states — never mix them
1. **Models agree:** Claude and ChatGPT have cross-reviewed and both sign off a draft.
2. **Owner approves:** the product owner says yes (or changes it). Only the owner makes business and
   technical decisions; the models propose and recommend.
3. **Approved in the repo:** the page is saved with `Status: approved by <owner> (<date>)`.

Allowed status path: `draft` → `models agree` → `approved by <owner>`. A page may be shared at any status,
but only an owner-approved page is saved as approved and handed to Claude Code.

## Where things live (`references/repo-integration.md`)
```
planning/
  README.md               how the planning works and the rules; links to the files below (no feature list)
  roadmap.md              features, waves, blockers, gates, releases, status (one table)
  business-decisions.md   THE record of business decisions (BD-nn), owned by the product owner
  decisions.md            THE record of technical decisions (TD-nn)
  constitution.md         lasting principles (Spec Kit reads it through a link in .specify/memory/)
  database design         the approved data design (changes only through the schema-change process)
  planning-overview.html  one readable page built by tools/ from the files above
  engineering/            coding standards, dependencies, parallel work
  prompts/                run prompt for Claude Code, reviewer prompts
  features/Fn-name/       stories.md (owner) + spec.md and tasks.md (Spec Kit); nothing else after merge
```

## Who owns what
| Content | Drafted by | Decided by |
|---|---|---|
| Feature list, order, dependencies | Claude + ChatGPT | Owner |
| Stories + acceptance criteria (test level 1) | Claude + ChatGPT | Owner |
| Rule cases — example tables for tricky rules (test level 2) | Claude + ChatGPT | Owner |
| Technical decisions (TD-nn), technical notes | Claude + ChatGPT | Owner |
| Constitution, CLAUDE.md rules | Claude proposes | Owner |
| spec.md details, edge and error cases (test level 3), plan, tasks | Spec Kit / Claude Code | Owner skims in plan mode |
| Test code and feature code | Claude Code | Gates + the AI reviewer in the run |
Spec Kit may add detail and test cases; it never changes or drops a story or an acceptance criterion.

## Workflow for one feature
1. **Read before writing:** planning/README.md, roadmap.md, business-decisions.md, decisions.md, the
   constitution, CLAUDE.md, the last merged feature and the code the feature touches. Use whatever access
   exists (local files, device tools, a cloned repo); never assume what is in the repo. Check git status:
   which features are merged, what is uncommitted.
2. **Check order:** the feature's blockers are done or planned before it, and its wave is the current
   one; update roadmap.md if a split or new requirement changed it. Features in one wave are written
   together, each on its own page.
3. **Ask before drafting** (`references/questions.md`): business gaps and the technical decisions this
   feature forces. Tappable questions, recommendation first. Assess every area; ask only where a
   decision is really needed.
4. **Two independent drafts, then cross-review** (`references/review-loop.md`) until the models agree.
5. **Final wording pass by Claude:** business language above "Technical notes"; every criterion checkable.
6. **Send the draft to the owner** as a file: what came from each side, what was pushed back, open
   questions with proposed defaults. Wait for the owner's decision.
7. **Save after approval** (`references/repo-integration.md`): the page, new business decisions into
   business-decisions.md (newer wins; the older moves to "Replaced"), new TDs into decisions.md (the page
   keeps only their IDs), status in roadmap.md; run the formatter; rebuild the overview page. Commit or
   push only when asked (Claude Code makes the signed commits).
8. **Hand over** with the run prompt (`references/run-feature-prompt.md`). It includes a traceability check:
   every approved story and criterion appears in spec.md with its ID and its original wording, word for word
   (Spec Kit adds detail separately, never rewrites ours).
9. **Stay one or two features ahead** of the build. Save new planning pages on main or a separate planning
   branch, never on the branch Claude Code is building.

## Special flows
- Database design and later schema changes: `references/database-review.md`.
- Test process (what runs per story, reviews, helpers): `references/test-process.md`.
- Re-splitting features: offer 2–3 split options with a recommendation; map old work to new features;
  record blockers, waves and gates in roadmap.md before any feature is marked "ready to build".
- Roadmap: list every feature at a high level (goal, hard blockers, runs in parallel with, wave, release,
  status) and write full stories only one or two features ahead. Number features in build order
  (F1, F2 …; the folder name must start with `F<number>-`, no letters like F7a); renumber when the owner
  inserts a feature. A **gate** is an owner approval that later features wait for.
- Design-gate feature (a UI built on made-up data before the real data exists): dev-only page, its own
  small view data type, data through one function (mock now, real later), no database or server code,
  and an approval story. The features that use the real data list it as a blocker "(approved)".
- One worked example (GERC): `references/examples.md`. Examples illustrate; they are not defaults.

## Rules
- A story has one role and one goal and 3–6 acceptance lines; a feature usually has 3–7 stories.
- Story IDs: story n.m, criterion k → `[Fn-USm-ACk]` in spec.md and test titles.
- Decide explicitly, and record as a TD: lists of choices (code or database), permissions and roles, what is
  stored vs computed, libraries.
- Anything from plan mode that matters beyond one feature goes into decisions.md marked "proposed"; when the owner
  approves, its status changes to "approved" (or the line is removed if rejected). Chat is lost; files stay.
- Fewer moving parts (tables, libraries, review rounds) as long as tests and the database still protect the
  behaviour and the data.
- Every business rule in a story follows business-decisions.md; refer to BD IDs in the technical notes.
  A story that needs a new or changed rule asks the owner first; the answer becomes a new BD line.
- Never put real company data, people's names or record numbers in the repo; use made-up examples.
- Talk to the owner in simple English; tables when they help a choice.
