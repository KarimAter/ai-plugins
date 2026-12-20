# Test process setup

Decide once per project; revisit when it feels slow or fragile. Ask with tappable questions. The chosen
setup goes into the constitution (test-first principle, Definition of Done, workflow), CLAUDE.md and the
run prompt. If Claude Code is mid-run on the same branch, give the owner a paste-in message so Claude Code
applies the change itself.

## Questions (recommended option first)
1. **Red per story:** only the story's new tests (Recommended) · full gate.
2. **Green per story:** story tests + all unit/integration tests (Recommended) · affected tests only · full gate.
3. **Browser (e2e) tests during a feature:** only stories tagged [e2e] (Recommended) · only at the end of
   the feature · every story.
4. **Pre-commit:** lint + format on changed files (Recommended) · full check.
5. **Full gate** (all tests, build, e2e, lint, types, format, ID coverage, traceability): end of feature and
   before merge (Recommended) · only before merge.
6. **AI reviewer inside the run:** plan once + feature end ≤ 2 rounds (Recommended) · plan only · plan and
   feature end until it approves, ≤ 3 rounds each.
7. **Independent reviewer started by the person:** keep, as an attacker that does not see the first
   reviewer's findings (Recommended) · not until asked.
8. **Helpers (multi-select):** check the database/containers are up first · reuse the production build when no
   input changed · a setup failure is not a red run · mutation tests only for the highest-risk rule module.

## Never changes
- Tests are written and committed before the code; red fails because the behaviour is missing.
- Every acceptance criterion has a passing test titled with its ID; a feature with a missing ID is not done.
- Never delete, skip or weaken a test to pass a gate.
- Every red/green run is logged (story, commit, command, exit code, test count, result, time).

One project's choice is in `examples.md`.
