# Ma2eDa poster design — the fixed parts

The layout lives in `template/template.html` and is the same for every category. Do not change
it per category; a category only supplies texts, colours and four images (see config-schema.md).
Change the template only when the user asks for a design change, and then for all categories.

## Canvas
| Format | Size (px) | Ratio | Instagram use |
|---|---|---|---|
| Post | 1080 × 1440 | 3:4 | feed post; fits the 3:4 profile grid with no crop |
| Story | 1080 × 1920 | 9:16 | story |

The canvas is never stretched. The editor preview scales it with `transform: scale()`; the
Download button renders it at exactly 1080 px wide (html-to-image, pixelRatio 1).

## Layers, top to bottom of the canvas (RTL page)
1. **Background:** the category `bg` colour (near white). The fruit illustration
   (`shared/pattern.png`, gold line art on transparent, tiled at 1080 px, 55% opacity) is a
   separate deepest layer: it shows only in the empty gaps. The header and every card are solid
   and cover it.
2. **Header** (post 440 px, story 640 px tall)
   - Full-width `hero` image (object-fit cover; post centred at 42%, story at 30%): the photo on
     the left, the curved line in the category colour and the clean area on the right, exactly
     like the original templates but with no text. A soft gradient (post 120 px, story 150 px)
     fades its bottom into the page colour.
   - Live title block on the clean right side (column right 40 px, width 430 px; post top 84,
     story top 160): title (Alexandria 800, post 120 px / story 150 px, `primary`, soft tinted
     shadow), two-line subtitle (Alexandria 400, post 33 / story 42 px, `ink`), then the divider:
     a fine `primary` line on each side with a heart in the middle.
   - Logo, small, in the top-left corner: post left 18 / top 14 / width 150; story left 22 /
     top 18 / width 180. Tree + wordmark painted in `primary` through `shared/logo-mask.png`;
     `shared/logo-fruits.png` on top in its own colours; soft light halo behind.
3. **Body cards** (post padding 4/40/36, gap 16; story 6/48/56, gap 24), in this order:
   - **Quote box** — takes all free height (`flex:1`). Case story, Alexandria 600, centred,
     line-height 1.7, auto-fitted between 20 px and 50 px (post) / 62 px (story). Quote marks in
     `primary` (” top-right, “ bottom-left) and a small `sprig` top-left.
   - **Progress box** — one row: تم تجميع | الهدف (bigger, with جنيه under it) | المتبقي, then a
     progress bar (`track` background, `primary` fill, filled from the right). Numbers use
     Western digits with commas (`toLocaleString('en-US')`).
   - **Mission card** — `missionIcon` (round line icon), a thin vertical rule, the mission text,
     a small `sprig` at the far left.
   - **Two info cards** side by side: right = `card1` (round `primary` badge with a shield icon,
     title, ornament, bullet list); left = `card2` (gear badge, title, ornament, one paragraph).
   - Cards: solid (`card` fill with a white top gradient), 1.5 px `line` border, 28 px radius,
     a fine inner line in `primary` at low strength, soft layered shadow tinted with `primary`.
   - Premium details: title with a soft tinted shadow; goal number in `primary`; progress fill as
     a `primary` gradient with a glow and a white end dot; badges with a gradient and soft ring;
     ornament and separator lines fade out at their ends.
4. **No footer.** The cards run to the bottom.

## Rules
- No text inside images. Every word on the poster is live text from the config or the editor.
- The story text must fit its box in both formats. Check with a long story (~400 characters):
  if the fitted font hits the 20 px floor, shorten the fixed texts (mission, card1 items) of
  that category before changing the layout.
- Story view on Instagram: the profile row covers the top-left corner and the reply bar the
  bottom ~120 px while someone watches. The logo sits under the profile row on purpose (poster
  look first). Never put the case story, title or amounts in those zones.
- Arabic text is RTL; keep `dir="rtl"` on the canvas.
