# Ma2eDa Ad Posters

Turns any donation category (ديون، زواج، عيون، تجديد بيوت، دواء …) into the Ma2eDa poster
design and adds it to one shared "Ma2eDa Ad Maker" page, where you type the case story and
amounts and save an Instagram-ready image.

## What you get per category
- **Post** 1080×1440 (3:4) and **Story** 1080×1920 (9:16), same design.
- Fruit pattern behind everything, header photo with the arch and title, small coloured logo
  top-left, story box that fits the text automatically, progress box, mission card, two info
  cards. No text is baked into images.
- On the page: Post/Story switch, **Download** (exact-size PNG) and **Screenshot mode**.
- Files for the app (Claude Code): images, `adCategories.json`, the reference layout and a
  handoff note.

## How to use
Say for example:
- "Add the marriage category" and attach the old marriage template image, or
- "Add a medicine category" with a photo, the texts and a main colour.

The skill cuts the pieces it needs from the image, asks you to confirm the texts it read,
builds and checks both sizes, updates the shared page and saves everything to your
`Ad Templates\code-templates` folder (library, app handoff, sample images).

## Skill
- `add-ad-category` — the whole workflow above. Debt is included as the worked example.

## Install

```bash
/plugin marketplace add KarimAter/ai-plugins
/plugin install ma2eda-ad-posters@reem-plugins
```
