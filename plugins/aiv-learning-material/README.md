# aiv-learning-material

A GitHub Copilot CLI plugin for producing AIV learning content. `aiv-learning-material` turns a roadmap topic into a reviewed Markdown study document; `aiv-linkedin-story-v2` turns an approved study document into one grounded LinkedIn post idea at three lengths.

## Install

```bash
copilot plugin install ~/.copilot/plugins/aiv-learning-material
copilot plugin list
copilot plugin uninstall aiv-learning-material
```

Re-run the install after editing anything here.

## Use

Study document, from a roadmap topic:

```text
/agent aiv-learning-material
generate Reranking
```

It stops twice: once to show the roadmap classification and ask clarifying questions, once at the `.draft.md` for you to edit. On approval it writes `<PROJECT_ROOT>/docs/<domain>/<track>.<concept>.<item>.<kebab-name>.md` and deletes the draft.

Post stories, from an approved study document. `aiv-linkedin-story-v2` writes to `<PROJECT_ROOT>/linkedin-stories/`. It never edits the study document and never publishes. Its Short / Medium / Long file is the shape the `linkedin-ai-post-publisher` Claude plugin reads.

| Skill | Ask for | Writes |
| --- | --- | --- |
| `aiv-linkedin-story-v2` | "give me a short and a long version of Reranking" | **One** idea at three lengths — Short at one image, Medium at two, Long at three. Scores and a recommendation are printed in the report. `<item>.<kebab-name>.stories-v2.md` |

The story file carries prose only. The source anchors, the scores and the recommendation, and the deferred-material notes are printed in the chat report instead of written into the artifact. Grounding is checked against the study document itself rather than against quotes copied into the file. It is written in British English.

`<PROJECT_ROOT>` is declared in `roadmap.instructions.md`.

Write documents through the edit tools. Anything written with `bash` — a heredoc, `cp`, `sed -i` — is not validated.

Regenerating replaces a file rather than patching it: the old one is deleted and the new one written in a single pass. `no_patch_gate.sh` denies an edit-family call against an existing study document or story file, so this is enforced rather than merely preferred. A `.draft.md` is exempt, since review feedback revises it in place.

## Contents

```text
aiv-learning-material/
├── plugin.json
├── README.md
├── CHANGELOG.md
├── skills/
│   ├── aiv-learning-material/SKILL.md
│   └── aiv-linkedin-story-v2/SKILL.md
└── com.github.copilot/
    ├── agents/
    │   └── aiv-learning-material.agent.md
    ├── rules/aiv-learning-material/
    │   ├── roadmap.instructions.md           # classification, domain paths, filenames
    │   ├── generation-rules.instructions.md  # draft gate, sourcing, promote sequence
    │   ├── content-template.instructions.md  # canonical sections, metadata schema
    │   └── writing-style.instructions.md     # the teaching voice
    └── hooks/
        ├── hooks.json
        ├── aiv-generated-files/
        │   └── no_patch_gate.sh              # generated files are replaced whole, never patched
        ├── aiv-learning-material/
        │   ├── draft_gate.sh                 # no final document without an approved draft
        │   ├── roadmap_gate.sh               # the item must exist in the roadmap
        │   ├── validate_doc.sh               # frontmatter, path, sections, citations, draft gate
        │   └── _roadmap.sh
        └── aiv-linkedin-story-versions/
            ├── validate_story_versions.sh    # v2: prose-only shape, grounding, structure, bands
            └── validate_story_versions.awk
```

Both skills and the agent read the rules files; the rules are the only place a rule is written down.

## Requires

Three files outside this plugin, shared with the rest of the configuration:

| Path | |
| --- | --- |
| `~/.copilot/instructions/common/markdown.instructions.md` | Markdown standard |
| `~/.copilot/agents/hooks/common/_paths.sh` | shared helper |
| `~/.copilot/hooks/common.json` | wires `validate_markdown.sh` |

If your configuration root is not `~/.copilot`:

```bash
export COPILOT_COMMON_HOOKS=/path/to/your/.copilot/agents/hooks/common
```

## Versioning

The version lives in `plugin.json` and follows semver.

| Bump | When |
| --- | --- |
| **patch** | Wording, typo, or a bug fix that changes no rule. |
| **minor** | New skill, new roadmap item, new template section, new check, or a relaxed rule. |
| **major** | Metadata schema change, filename convention change, removed section — anything that invalidates already-generated documents, including the stories files that quote them. |

Bump `version` in `plugin.json` and add a `CHANGELOG.md` entry in the same change.
