# Reem's AI plugins

Plugins I built for **Claude** (Claude Code and claude.ai) and **GitHub Copilot CLI**.

## Install

**Claude Code** — add this repo as a plugin marketplace, then install what you need:

```bash
/plugin marketplace add KarimAter/ai-plugins
/plugin install ai-bridge@reem-plugins
```

**Copilot CLI** — add the same repo as a marketplace (Copilot reads `.github/plugin/marketplace.json`), or install one plugin by its path:

```bash
copilot plugin marketplace add KarimAter/ai-plugins
copilot plugin marketplace browse reem-plugins
copilot plugin install ai-bridge@reem-plugins
copilot plugin install KarimAter/ai-plugins:plugins/aiv-learning-material
```

## Plugins

| Plugin | For | What it does |
|---|---|---|
| `ai-bridge` | Claude Code + Copilot CLI (needs both CLIs signed in, and Python 3) | Claude Code and Copilot CLI review, discuss (up to 3 rounds) or hand off work to each other. Includes a plan guardrail hook. |
| `aiv-learning-material` | Copilot CLI | Turns an AIV roadmap topic into a reviewed study document, then into one LinkedIn post idea at three lengths. |
| `linkedin-ai-post-publisher` | Claude | Turns an AIV topic into a checked document, a course lesson and a LinkedIn carousel PDF. |
| `ma2eda-ad-posters` | Claude | Builds Ma2eDa (المائدة) Instagram ad categories in one fixed poster design. |
| `ma2eda-charity` | Claude | Charity poster prompts, a donation ledger, and social-case data extraction. |
| `quran-tafsir` | Claude | Quran page audio clips and weekly youth tafsir lesson pages. |
| `dev-workflow` | Claude | Plan features as small stories, and split stories. |
| `writing-standards` | Copilot CLI | Plain English and Markdown writing rules. |

Values like `<ONEDRIVE_ITEM_ID>`, `<YOUR_GOOGLE_ACCOUNT>` and `<YOUR_WORK_FOLDER>` are placeholders. Replace them with your own before use.

## License

MIT for the original code and text. Fonts and Ma2eDa brand images keep their own terms: see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
