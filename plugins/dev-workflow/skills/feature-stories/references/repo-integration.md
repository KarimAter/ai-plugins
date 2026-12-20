# Repo layout and Claude Code integration

## The planning folder
```
planning/
  README.md               how the planning works, the rules, links (no feature list)
  roadmap.md              one table: # · feature · goal · hard blockers · runs in parallel with · wave ·
                          release · status; then waves at a glance, gates, story titles, releases
  business-decisions.md   BD-nn: decision · source; "Replaced decisions"; open questions; owner answers
  decisions.md            TD-nn: decision · why · from feature · status (proposed / approved)
  constitution.md         the real file; .specify/memory/constitution.md is a link to it
  database design         approved data design (one file; e.g. Drizzle with a description on every field)
  planning-overview.html  built by tools/ from the files above; never edited by hand
  tools/                  the script that builds the overview page
  engineering/            coding standards, dependencies, parallel work
  prompts/                run-feature.md, reviewer prompts
  features/Fn-name/       stories.md (owner) · spec.md, tasks.md (Spec Kit)
  archive/                older planning material, reference only
```
- Link: `ln -s ../../planning/constitution.md .specify/memory/constitution.md` (relative, committed).
- Moving existing folders: do it in one commit, when no feature is being built on a branch; update every
  path that scripts, tests, lint config and CLAUDE.md use.
- CLAUDE.md states that `planning/` is the only planning source and `archive/` is never built from.
- Feature folders must start with `F<number>-` (ID tools match `^F\d+-`).
- After a feature is merged its folder keeps only stories.md, spec.md and tasks.md. The run prompt's last
  step deletes plan.md, research.md, data-model.md, quickstart.md, contracts/ and checklists/; lasting
  content from them goes into decisions.md (proposed) first.

## Write rules
- Creating or updating `stories.md`, `roadmap.md`, `business-decisions.md`, `decisions.md`, `README.md`, the
  constitution and the database design happens only through this skill's approved process (owner
  decision). Claude Code during a build never edits them, except the Status column in roadmap.md and
  "proposed" TD lines in decisions.md.
- Unclear story, or a story that contradicts a BD line → "Agent questions" at the end of spec.md; that story
  becomes `needs-human`.
- After changing any source of the overview page, run its build script and check the counts it prints.

## IDs and traceability
- Story n.m criterion k of feature Fn → `[Fn-USm-ACk]`; cases → `[Fn-USm-ACk#case]`.
- After `/speckit-specify`, a traceability check compares stories.md and spec.md: every story and criterion
  present with its ID and its original wording, word for word (extra detail goes in separate lines); it
  fails otherwise. The project's ID-coverage tool must read `planning/features/` and this ID form.
- Renumbering features changes IDs only for features not yet built; built features keep their IDs.

## Saving files
- Use whatever access exists: local edits in a local session; device tools when the repo is on the user's
  machine (prefer a shell there; stage only for steps it cannot do); a clone otherwise.
- Run the repo's formatter on the saved files. Commit or push only when asked; when Claude Code makes the
  signed commits, give the owner a paste-in message listing what to commit and the checks to run.
- Deleting files on the user's machine may need the owner's permission first.
- Some folders (e.g. `.claude/`) may refuse remote writes, and some paths may be git-excluded locally: tell
  the owner.
- When Claude Code is mid-run on the same branch, do not edit shared rule files from outside; give the owner a
  paste-in message so Claude Code applies the change itself.
- Save new or changed planning pages on main or a separate planning branch, never on a feature branch that
  is being built.
- Keep the project's own copies of key documents (if the workspace has a project knowledge area) in step.
