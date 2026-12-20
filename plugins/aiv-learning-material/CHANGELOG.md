# Changelog

All notable changes to this plugin are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this plugin adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.5.0] - 2026-12-20

### Removed

- `aiv-linkedin-story` (v1, several different ideas per document) and `aiv-linkedin-story-v3` (one short story). Only `aiv-linkedin-story-v2` stays: its Short / Medium / Long shape is the one the `linkedin-ai-post-publisher` Claude plugin reads.
- The v1 hook `hooks/aiv-linkedin-story/` and its `hooks.json` entry. `validate_story_versions.sh` now checks `.stories-v2.md` only, and `no_patch_gate.sh` protects study documents and `.stories-v2.md` files only.
- The shared `_paths.sh` helper is now bundled at `com.github.copilot/hooks/common/_paths.sh`. Hooks use, in order: `$COPILOT_COMMON_HOOKS`, the bundled copy, then `~/.copilot/agents/hooks/common`.

## [1.4.0] - 2026-09-21

### Changed

- **Story files now carry prose and nothing else.** The Source anchors table, the v2 `**Score:**` lines and `## Recommendation`, and the `## Deferred material` table have all moved out of the artifact and into the chat report. None of them was ever part of what the publishing system consumes; they are bookkeeping for the human reviewing the run, and they belong where that person is already looking. Each skill now specifies exactly what the report prints, so the output is consistent between runs rather than improvised.
- Grounding is still verified, and a failure now changes the story rather than being recorded next to it. Each skill checks every quote is a literal substring of the source document before writing; when one is not, the prose has drifted and gets revised until it matches, or the claim is dropped. This is a skill-level self-check, because the anchors no longer reach disk for a hook to read.
- All three hooks now fail on anything left in a file that belongs in the report — a `Source anchors` or `Deferred material` section, a `**Score:**` line, a `Recommendation` section, or any table with a Quote column.

### Added

- **`validate_stories.sh` gained the prose-versus-source cross-check that v2 and v3 already had.** Removing the anchors table would otherwise have left v1 with no grounding enforcement at all: its quote and section checks were gated on a table that no longer exists, and it had no fallback. It now shares `harvest`, `check_numbers` and `check_acronyms` with the other hook — a multi-digit figure absent from the source document fails, a bare digit warns, an unknown all-caps acronym warns — plus the source `status: active` check. This is the one place where the change makes a skill stricter rather than simply moving something: v1 previously passed a fabricated statistic and now blocks it.

### Removed

- v1's `check_quote`, `check_section`, `closest_line`, the `SECTIONS` constant and the `in_anchors` table parsing; v2/v3's per-size score requirement, score-format checks, `scored[]` array and `rec_count` counter. Every one of them read input that no longer reaches disk.

### Notes

- The v2 hook change was not optional cleanup. The per-size score and the recommendation count were *positive* requirements, so moving them to the report without touching the awk would have produced four blocking errors on every v2 write.
- v1 deliberately does not gain the British-spelling warning. That skill leaves voice to the publishing system; only v2 and v3 declare British English.

## [1.3.0] - 2026-09-20

### Changed

- **A generated file is now replaced, not patched.** Nothing previously defined the "update an existing document" path — `skills/aiv-learning-material/SKILL.md` advertised "update" as a trigger but no rule or procedure said how — so a regeneration fell back on patching the document section by section. That is dozens of tool calls where one would do, it re-runs every `create|edit` hook on each of them, and a patch that misses a section leaves the document half old and half new. The Final stage now deletes the previous final before writing the new one, in a single write.
- The Final stage gained a step and the order is now documented as load-bearing: the old final is deleted, the new one written, and only then is the `.draft.md` removed. The draft must still be on disk when the final is written or `draft_gate.sh` denies it, and it is what makes the content recoverable if the run dies between the delete and the write.
- `aiv-learning-material.agent.md` declares the `shell` tool. It previously had no way to delete anything, which made the rule above unexecutable. Its use is pinned to deleting the topic's own `.draft.md` or final `.md`, and the Never list says so.

### Added

- `no_patch_gate.sh`, a `preToolUse` deny on any edit-family call against an existing final `docs/**/*.md` or story file. A create is never denied, a file that does not exist yet is never denied, and a `.draft.md` is exempt — review feedback legitimately revises a draft in place, and a `preToolUse` hook cannot tell a regeneration from a one-line correction, so that half of the rule lives in the skills.
- A fast-path bail in all five existing hooks. Every one of them is registered for `create|edit`, so every one ran on every write in the session, spawning bash and two or three `jq` processes before discovering the path was irrelevant. Each now rejects on a single shell `case` against the raw payload first. Measured on an unrelated file, 20 writes through the whole hook set: **9.12s before across five hooks, 3.80s after across six** — 456ms down to 190ms per write, a 58% cut while adding a hook rather than removing one. The five-hook comparison alone is 9.12s to 3.20s. It cannot produce a false negative; every path a hook can act on contains its substring, so a payload without it had no possible match.

### Notes

- `draft_gate.sh` denies edits of a published final document while `validate_doc.sh` check 10 explicitly exempts them. The two disagree, with nothing on record explaining why. This release does not depend on resolving it and leaves it alone rather than changing enforcement behaviour as a side effect.

## [1.2.0] - 2026-09-20

### Added

- Two sibling skills to `aiv-linkedin-story`, for the cases it does not serve. `aiv-linkedin-story-v2` tells **one** concept at three lengths — Short at one image, Medium at two, Long at three — scores each out of 10 and recommends the length that best explains the concept, so the reviewer chooses a size rather than an idea. `aiv-linkedin-story-v3` writes a single concise, self-explanatory story of 110–280 words. The plugin installs four skills.
- `validate_story_versions.sh` / `.awk`, one hook serving both new skills, wired into `hooks.json`. It matches `*.stories-v2.md` and `*.story-v3.md`; `validate_stories.sh` matches `*.stories.md` and cannot match either, so the two run independently on every write.
- Grounding without written evidence. Both new skills drop the source-anchor table, so the hook cross-checks the story against `source_doc` directly: a multi-digit figure absent from the document fails, a bare digit warns, and an all-caps acronym absent from it warns. A `Source anchors` heading or a `Quote` column left in the file is itself a failure — the evidence is not meant to be in the story.
- British English for both new skills, warned on by the hook. This is a deliberate departure from `aiv-linkedin-story`, which leaves spelling to the downstream publishing system; nothing in the rules declares a variant, so each new skill states its own.

### Notes

- The number check is tiered rather than absolute. A source writing "three steps" and a story writing "3 steps" is not an invention, so single digits warn where multi-digit and decimal figures fail.
- Acronym checking covers all-caps tokens only. Capitalised ordinary words cannot be told from sentence openings without parsing, and guessing there produces noise rather than findings.

## [1.1.0] - 2026-09-20

### Added

- The `aiv-linkedin-story` skill and its `validate_stories.sh` / `validate_stories.awk` validation hook now ship with this plugin. It already depended on the plugin's `roadmap.instructions.md` and `content-template.instructions.md`, reaching into them across directories; those are now plain internal links. The plugin installs two skills.

### Changed

- `validate_stories.sh` resolves the shared `_paths.sh` through `COPILOT_COMMON_HOOKS` instead of a relative path into the old tree, matching the other four hooks.
- Its wiring moved from the standalone `~/.copilot/hooks/aiv-linkedin-story.json`, which used a hardcoded absolute path and no matcher, into this plugin's `hooks.json`.
- `plugin.json` description now covers both capabilities.
- README rewritten to document this plugin only — what it contains, how to install and run it, what it depends on and how it is versioned.

### Removed

- `~/.copilot/skills/aiv-linkedin-story/`, `~/.copilot/hooks/validate_stories.{sh,awk}` and `~/.copilot/hooks/aiv-linkedin-story.json`. The plugin is their only home.

## [1.0.1] - 2026-09-20

### Fixed

- **The three gates were not reliably firing.** Their `hooks.json` matcher was `(?i).*(write|edit|create|…).*`. The CLI anchors matchers as `^(?:PATTERN)$` and compiles them with Node's `RegExp`, which rejects inline flags — `(?i)` raises `Invalid group`. Replaced with `create|edit`, the two tools whose arguments actually carry a file path.

### Added

- `validate_doc.sh` check 10: a newly **created** final document must have a sibling `.draft.md` on disk, or the draft/approval gate was skipped. This gives the draft invariant a `postToolUse` backstop; it previously rested only on `draft_gate.sh`, a `preToolUse` hook, and `preToolUse` denial is reported broken upstream ([copilot-cli#3874](https://github.com/github/copilot-cli/issues/3874)) and is not enforced in subagents ([copilot-cli#2392](https://github.com/github/copilot-cli/issues/2392)). Scoped to the `create` tool so later edits of an already-promoted document are exempt.
- README section on what the hooks can and cannot enforce, including that skills are invocable by any agent and that no hook payload carries agent identity, so enforcement is effect-based rather than caller-based.

## [1.0.0] - 2026-09-20

### Added

- First packaged release. The AIV learning-material agent, skill, rules and enforcement hooks are now one installable, versioned unit in the Agent Plugins 1.0 format, instead of four loose directories under `~/.copilot`.
- `plugin.json` manifest declaring the `1.0.0` version.
- `com.github.copilot/hooks/hooks.json`, replacing the hook wiring that previously lived in the agent's frontmatter with hardcoded absolute paths.

### Changed

- Hook scripts resolve the shared `_paths.sh` helper through `COPILOT_COMMON_HOOKS` (default `~/.copilot/agents/hooks/common`) instead of a relative path into the old tree.
- Hook scripts accept both `tool_input` and `toolArgs` as the stdin payload field, so the gates survive either hook-invocation shape.
- `_roadmap.sh` parses the roadmap from the plugin's own `rules/` directory.

### Migration

- The agent, skill, rules and hooks were removed from `~/.copilot/{agents,skills,instructions}`; this plugin is now their only home.
- `~/.copilot/hooks/common.json` was added to wire the shared `validate_markdown.sh` once for every agent, replacing the per-agent frontmatter copies previously carried by this agent and by `readme-assistant`.
- The `aiv-linkedin-brief` skill reads this plugin's `roadmap.instructions.md` and `content-template.instructions.md`; its links were repointed at the plugin. Those two files are a **public surface** — changing their item numbering or section set is a breaking change for that skill too.

### Notes

- The current metadata schema is the six-field one (`title`, `item`, `track`, `concept`, `level`, `status`) with `<track>.<concept>.<item>.<kebab-name>.md` filenames. Any change to either is a **major** bump, since it invalidates already-generated documents.
- The shared common layer — `instructions/common/markdown.instructions.md` and `agents/hooks/common/` — is used by every agent in the configuration and is deliberately **not** bundled here. See the README's dependency table.
