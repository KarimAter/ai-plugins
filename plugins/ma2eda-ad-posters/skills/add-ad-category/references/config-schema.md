# Category config — `<library>/<key>/config.json`

One folder per category in the library: `config.json` + the four images it names.
`categories/debt/` in this skill is the complete worked example; copy its shape.

```jsonc
{
  "key": "marriage",            // folder name; lowercase latin, kebab-case (used in file names)
  "order": 2,                   // position in the page's category list
  "name": "زواج",               // label in the category list
  "title": "زواج",              // big header word(s); keep to 1–2 short words
  "subtitle": "بداية حياة زوجية\nكريمة",   // exactly two lines, split with \n
  "colors": {
    "primary": "#7c4dcc",       // title, curved line in the hero, badges, progress fill, logo tree, quote marks
    "ink":     "#2e2240",       // body text; a very dark tone of primary (not pure black)
    "bg":      "#fcf9fd",       // page colour: near white with a faint tint of primary
    "card":    "#fffaf7",   // card fill, opaque, near white (cards hide the fruit layer)
    "line":    "#d9c8f0",       // card borders; light tint of primary (~30% strength)
    "track":   "#ebe6ef",       // empty part of the progress bar; light neutral
    "muted":   "#9d8fb0"        // placeholder text
  },
  "images": {
    "hero": "hero.jpg",                // full-width header image, no text (make_hero.py)
    "sprig": "sprig-side.png",         // small leaf sprig, transparent PNG
    "missionIcon": "icon-mission.png"  // round line icon, transparent PNG, ~1:1
  },
  "mission": "مساهمتك بتساعد في …",   // 1–2 sentences, ≤ ~140 characters
  "card1": { "title": "التزامنا", "items": ["…", "…", "…"] },  // 2–3 items, ≤ ~70 chars each
  "card2": { "title": "المصروفات التشغيلية", "text": "…" },    // ≤ ~90 characters
  "sample": { "story": "…", "target": 20000, "collected": 12250 }, // example shown on first open
  "titleBox": {                 // OPTIONAL: only when the hero's curved line / leaves reach into
    "post":  { "top": 150, "right": 30, "width": 390, "scale": 0.82 },  // the default title spot
    "story": { "top": 240, "right": 30, "width": 400, "scale": 0.85 }   // (defaults: post top 84,
  }                             // story top 160, right 40, width 430, scale 1). Any key may be left out.
}
```

## Images
| Key | What | Size guide | Source |
|---|---|---|---|
| hero | full-width header: photo on the left, curved line, clean area on the right for the live title | ≥ 850 px wide, ~1.6:1 | `make_hero.py clean` on the old template header, or `make_hero.py compose` from a photo |
| sprig | small leaf sprig | ~110×140 | cut from a card corner, or reuse debt's |
| missionIcon | round line icon in a circle | ~160×170 | cut from the old template's mission card, or reuse debt's |

If a category has no own sprig, copy debt's `sprig-side.png` and
recolour them toward `primary` (hue shift with PIL) rather than leaving brown leaves on a blue
category. If there is no fitting mission icon, reuse debt's and say so.

## Choosing colours
- From an old template: sample the title colour → `primary`; a light card border → `line`;
  the page background → `bg` (`cut_assets.py colors`). Derive `ink` as primary darkened to
  ~20% lightness.
- From scratch: take the colour the user names; derive the rest as above.
- Check contrast: `primary` on `bg` must read as a bold title; `ink` on `bg` must be clearly
  dark. Avoid neon or pure-saturated primaries; mute them slightly.

## Title placement
The title column defaults to the right side (right 40, width 430; post top 84, story top 160).
Titles are always one line and shrink automatically to the column width. If the hero's curved
line or corner leaves reach into that spot (seen in render_check), add `titleBox` to move the
column lower / narrower or scale the title down — e.g. hearing and renovation in the library.
