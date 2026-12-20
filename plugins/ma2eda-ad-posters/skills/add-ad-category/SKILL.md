---
name: add-ad-category
description: Adds a new category (e.g. زواج، عيون، تجديد بيوت، دواء) to the Ma2eDa (المائدة) Instagram ad-maker in the fixed poster design — fruit-pattern background, full-width photo header with the title on it, small coloured logo top-left, story box, progress box, mission card and two info cards — in Post 3:4 (1080×1440) and Story 9:16 (1080×1920). Use when the user says "add a category", "make the marriage ad", "redesign the eyes template", "new category poster", "apply the design to the marriage category", hands over an old Ma2eDa template image, or gives a photo plus texts for a new ad category. Also use to change a category's texts, colours or photo.
---

# Add a Ma2eDa ad category

Turn one category into the shared poster design and add it to the one shared ad-maker page.
The layout is fixed (`template/template.html`); a category supplies only texts, colours and
four images. Read `references/design-spec.md` and `references/config-schema.md` before starting.

Skill folder layout (paths below are relative to this skill's folder):
- `template/template.html` — the page + poster layout (do not edit per category)
- `shared/` — fruit pattern, logo mask + fruits, Alexandria fonts (same for every category)
- `categories/debt/` — the complete worked example and the seed of a new library
- `scripts/make_hero.py` (full-width header image), `scripts/cut_assets.py`,
  `scripts/build_page.py`, `scripts/render_check.js`
- `references/` — design spec, config schema, app handoff text

`make_hero.py` needs OpenCV: `pip install --break-system-packages opencv-python-headless`.

Track the work with a task list: inputs → images → config → build → check → publish → save.

## 1. Find the category library
The library is a folder of category folders (`<key>/config.json` + images). It is the user's
record of every category built so far.
- Look first in the user's connected folders for `code-templates/library/` (Ma2eDa ads folder,
  e.g. `…\Media\Ad Templates\code-templates\library`). If the computer is linked, copy it into
  the workspace to work on.
- Otherwise ask the user to attach the library (or the last `library` zip). If they have none,
  start a new library from `categories/debt/`.
- Work on a copy in the workspace; never edit the user's files in place until step 7.

## 2. Gather the inputs (two ways)
Ask only for what is missing, in one AskUserQuestion round at most.

**A. From an old flat template image** (like the original Debt/Marriage/Eyes PNGs):
1. `python3 scripts/cut_assets.py grid <image> grid.png`, then view `grid.png` to read
   coordinates.
2. Make the hero (full-width header, no text):
   `python3 scripts/make_hero.py clean <image> <header_end_y> <x0,y0,x1,y1> hero.jpg [--keep …]`
   — the box covers the baked-in title block (title, subtitle, hearts, divider, ornaments) on
   the right of the curved line; `header_end_y` is just above the first card's border. View
   `hero.jpg` and `hero-mask.png`; protect corner leaves with `--keep`; re-run until no letter,
   dot or ornament is left and the photo and curved line are untouched.
3. Cut the small pieces (see the image table in config-schema.md):
   - `missionIcon`: the round icon of the mission card → `key` with the page bg. If a soft blob
     or leaf sits behind it, keep only the line strokes (alpha from colour saturation).
   - `sprig`: a small leaf sprig from a card corner → `key`; use `--clear` to drop box border
     lines or stray letters. Check each cut with `preview` and view it.
4. Sample colours with `colors` (title → primary, card border → line, page → bg).
5. Transcribe every fixed text exactly as printed (title, two-line subtitle, mission, card1
   title + bullets, card2 title + text). Arabic read from an image can be misread: show the
   transcription to the user and ask them to confirm or correct it before building.

**B. From a photo + texts + colour:** the user gives the header photo, title, subtitle,
mission, card texts and a main colour. Build the hero with
`python3 scripts/make_hero.py compose <photo> <primary> <bg> hero.jpg` (photo left, fading into
the page, curved line in primary). Reuse debt's sprig (hue-shifted toward `primary`) and mission
icon unless the user gives their own; say which pieces were reused.

Missing texts: card2 is usually the same for every category ("المصروفات التشغيلية" /
"بتتحمل المائدة المصاريف التشغيلية كاملة لهذا البرنامج"); propose it and confirm.
Never invent the mission or commitments wording — ask.

## 3. Write the config
Create `<library>/<key>/config.json` following config-schema.md, with the images next to it.
Derive the colour set from `primary` as the schema explains. Add a realistic `sample` (an
example case story and amounts, clearly an example).

## 4. Build the page
```bash
python3 scripts/build_page.py --library <library> --out <work>/ad-maker.html
```
It validates every config (missing fields or files stop the build with a list), inlines all
images and fonts, and writes `<work>/app-handoff/` for Claude Code.

## 5. Check the renders
```bash
node scripts/render_check.js <work>/ad-maker.html <work>/shots <key>
```
Renders Post and Story with the sample story and a ~400-character story, exactly like the
Download button. View the PNGs and check:
- title + subtitle + heart divider sit right of the curved line, nothing overlaps it;
  if the title runs into the curved line or the corner leaves, add `titleBox` to the config
  (see "Title placement" in config-schema.md) and re-run;
- the hero subject is visible and no baked-in letter or ornament is left in it;
- logo tree reads in `primary`; colours look like one family; text is clearly dark;
- story text stays inside its box; a line reading "AT FLOOR" means shorten the category's
  mission or bullets (ask the user), not the layout;
- no empty band at the bottom; cards fill the height.
Fix and re-run once; keep it to one fix pass unless something is clearly broken.

## 6. Publish the shared page
The page is one Artifact named "Ma2eDa Ad Maker" that holds every category.
- If it was published earlier in this conversation, publish the same file path again.
- Otherwise find it (`Artifact` list; title "Ma2eDa Ad Maker"), read it, then publish
  `<work>/ad-maker.html` to that `url`. Only create a new artifact if none exists.
- Declare `capabilities: {"downloads": true}` (the Download button saves the PNG through it;
  the page falls back to a long-press image when it is missing).

## 7. Save back
Write to the user's folder (via the computer link when present, else send as files):
- `code-templates/library/<key>/` (config + images) — the updated library;
- `code-templates/app-handoff/` — regenerated in full (images, `adCategories.json`,
  `reference-template.html`, `HANDOFF-for-Claude-Code.md`);
- `code-templates/samples/<key>-post.png`, `<key>-story.png`.
Without a computer link, zip `library/` and `app-handoff/` and send them.

## 8. Report
In plain words: which category was added, what was cut from the image vs reused, anything the
user should check (a transcription, a reused icon, a long text), that the shared page now
lists the category, and that the app handoff is updated for Claude Code.
