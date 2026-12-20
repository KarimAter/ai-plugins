# Run prompt for Claude Code (one feature)

Save as `planning/prompts/run-feature.md`. The owner opens Claude Code in plan mode, pastes it, changes the
first line, approves the plan. Fill the bracketed steps from the chosen test process (`test-process.md`).

```
FEATURE = <Fn-name>

Build this feature from start to end: specify → plan → tasks → implement.

## Before you start (plan mode)
1. Read CLAUDE.md, planning/constitution.md, planning/README.md, planning/roadmap.md,
   planning/business-decisions.md, planning/decisions.md, the database design (if the feature touches
   data) and planning/features/<FEATURE>/stories.md.
2. Check planning/roadmap.md: this feature is "ready to build", every hard blocker is merged and every
   gate it waits for is approved. If not, stop and tell me.
3. Show me your plan: main design choices, files to create or change, stories in order, the extra test cases
   per story, any schema change (as a proposal), open questions. Wait for my approval.

## After I approve, run without stopping
1. Branch <FEATURE> from main.
2. Set .specify/feature.json to {"feature_directory": "planning/features/<FEATURE>"}.
3. /speckit-specify from stories.md: copy every story and acceptance criterion word for word with IDs
   [Fn-USm-ACk]; add detail and edge cases as separate lines, never drop or reword ours. Follow decisions.md and the technical notes.
4. Traceability check: every story and criterion of stories.md is in spec.md with its ID and its original
   wording, word for word. Fix spec.md until it passes.
5. /speckit-plan. Anything I correct that matters beyond this feature: add it to decisions.md as "proposed".
6. /speckit-tasks, then /speckit-analyze; fix CRITICAL and HIGH issues.
7. [Plan review by the AI reviewer, per the chosen test process.]
8. /speckit-implement, one story at a time: [red run], commit the tests, write the code, [green run], commit.
9. [Full gate] when all stories are green, then [end review]; fix; [full gate] again before merge.
10. Clean the feature folder: move anything lasting into decisions.md as "proposed", then delete plan.md,
    research.md, data-model.md, quickstart.md, contracts/ and checklists/. Keep stories.md, spec.md and
    tasks.md. Run the ID and traceability checks again.

## Stop and ask me only when
- a feature this one depends on is not merged;
- a test looks wrong;
- a schema change outside the approved design is needed;
- the reviewer still does not approve after the maximum rounds;
- it is time for my approval points (the plan; the look or design, if the feature has an approval story).

## Always
- Never edit stories.md, planning/README.md, roadmap.md (except Status), business-decisions.md,
  decisions.md (except "proposed" lines), the constitution or the database design.
- Unclear story, or one that contradicts business-decisions.md → "Agent questions" at the end of spec.md,
  mark it needs-human, continue with the others.
- Never weaken, skip or delete a test. Commit after each story.

## When done, give me
- The full gate result (every ID has a passing test) and the traceability check result.
- Tasks per story; acceptance criteria with no test (must be 0).
- Reviewer findings and fixes; proposed TDs and schema proposals waiting for me.
- What I must check by hand before merge.
- Confirmation that the feature folder holds only stories.md, spec.md and tasks.md.
```
