---
name: ai-linkedin-posts
description: Turn an AIV roadmap topic into a checked learning document, a lesson in the AIV course, and a LinkedIn carousel. Claude and ChatGPT each draft the document from authoritative sources, review it together until they agree, and Reem approves it. The approved document becomes a lesson in one offline HTML course built from the roadmap. Then it writes the same idea at three lengths (Short, Medium, Long), reviews them with ChatGPT, builds four carousel designs at all three lengths on one page where Reem picks both, and delivers a 1080x1350 vector PDF with the story as the caption, scheduled through Typefully, or posted through the built-in browser when Typefully cannot take the file. Use when Reem names a roadmap topic or item number (for example "1.1.3 Tokens"), asks for an AIV document, an AIV LinkedIn post, an AI explainer post, or a carousel for an AIV topic.
---

# AIV learning document → LinkedIn carousel

One topic goes in. Out come a checked learning document, the same document as a lesson in the AIV course, and a LinkedIn carousel PDF with its caption.

## Rules that apply everywhere

- **Plain English first.** Everyday words, short sentences, every term explained the first time. This rule wins over everything else except accuracy. Read [reference/aiv/writing-style.md](reference/aiv/writing-style.md) and run `scripts/plain_check.py` on every draft and story before showing it. Fix every flagged sentence, unless the change would make it less accurate. Then keep it and say why.
- **Only what the sources say.** The document comes from authoritative sources. The story comes only from the document. The slides come only from the story. Never add a fact, number, example or label at any step. The one exception: a worked example in the document may use made-up numbers, clearly labelled as made up. Its steps and conclusions still need sources.
- **Decide, then ask.** Reem answers five questions and nothing else: approve the document, pick the post's topics, pick the design and length (on one page), pick the caption's topics, pick the day. When Claude posts in the browser, it also asks "Post now?" before clicking Post. Decide the rest yourself.
- **ChatGPT reviews every stage.** Use [reference/chatgpt-loop.md](reference/chatgpt-loop.md). Nothing is "agreed" until ChatGPT's last answer says AGREED.

## Where things live

Everything is on Reem's computer, in the project folder set as `<PROJECT_ROOT>` in [reference/aiv/roadmap.md](reference/aiv/roadmap.md) (her OneDrive `AI/Learning/aiv-learning`).

| What | Where |
|---|---|
| Learning documents | `<PROJECT_ROOT>/docs/<domain>/<item>.<kebab-name>.md` |
| Course | `<PROJECT_ROOT>/course/aiv-course.html` (one file, all lessons) |
| Carousel PDF | `<PROJECT_ROOT>/linkedin-stories/<item>.<kebab-name>.carousel.pdf` |
| Caption (final) | `<PROJECT_ROOT>/linkedin-stories/<item>.<kebab-name>.caption.txt` |

The stories file (all three lengths) stays in the cloud workspace. It is not saved to Reem's folder.

Read and write these with the `mcp__remote-devices__*` tools. Render in the cloud workspace, then commit the PDF, caption and course back with `device_commit_files`.

---

## Stage 1 — The document

Rules: [reference/aiv/generation-rules.md](reference/aiv/generation-rules.md). Template: [reference/aiv/content-template.md](reference/aiv/content-template.md).

1. **Place the topic.** Find its item number, Track, Concept and folder in `roadmap.md`. Tell Reem the placement and scope in a few lines. If the topic does not fit, ask.
2. **Check for an existing document.** If `<item>.<kebab-name>.md` exists, treat it as one more input. Check and merge it like the two new drafts. Do not trust it as it is.
3. **Draft twice, apart.** In the item's chat, send ChatGPT the brief: topic, placement, scope, template, writing style and source rules. Ask for a full draft with source links. At the same time, write your own draft from your own research. Do not read ChatGPT's draft until yours is finished.
4. **Merge.** Section by section, keep the simpler, clearer explanation. Open every source behind every claim you keep. Where the drafts disagree, the primary source decides.
5. **Plain-English check.** Run `scripts/plain_check.py` on the merged draft and fix what it flags.
6. **Review together.** Send the merged draft to ChatGPT. Loop until AGREED (at most 4 rounds). Run the plain check again on what the review changed.
7. **Approval — question 1.** Save it as `<item>.<kebab-name>.draft.md`. Rebuild the course (step 10) so the draft shows as a lesson marked **Draft**. Reem reads it there. Show her the sources, what the review changed, and anything still uncertain. Ask: Approve, Edit, or Need to understand first. If Reem edits, check the changed parts against their sources. Send only those parts to ChatGPT, and ask again once it says AGREED.
8. **If Reem needs to understand first.** Explain the hard part in plain English with a small example that uses numbers. Work the numbers out with a script. Offer to add the example to the document. If she agrees, the new section goes through the source check, `scripts/plain_check.py` and ChatGPT before you ask again.
9. **Save the final.** Re-read the draft file, set `status: active`, write the final `.md` in one write, delete the draft.
10. **Update the course.** Run this after step 7 and again after step 9. Stage every document under `<PROJECT_ROOT>/docs/` (all domains), including the item's `.draft.md` while it waits for approval. Run `scripts/build_course.py --docs <root> -o aiv-course.html`, where `<root>` is the staged copy of `aiv-learning`: the folder that holds `docs/` with every domain folder, not one domain folder. Open it with Playwright at 1360 and 390 wide: no console errors, no sideways scrolling, and the new lesson shows its diagram and tables. Then write it to Reem's computer with `device_commit_files`, at `<PROJECT_ROOT>/course/aiv-course.html`.
    - The course follows `roadmap.md`: 5 tracks, then their sections, then their items. An item with a final document is a lesson: the document's full text. An item with a `.draft.md` shows the draft, marked Draft with a note that it may still change, even when a final document also exists. A new draft does not count as done. Every other item shows "Coming soon".
    - Lesson text only. The LinkedIn post is not part of the course.
    - Never edit the course HTML by hand. Fix the document or the script, then rebuild.

## Stage 2 — The story

1. **Read the final document.** Refuse a `.draft.md` or anything not `status: active`.
2. **Topics — question 2.** Never choose the post's topics alone. Ask Reem with `AskUserQuestion`:
   - First, which topic the post leads with. Offer the 4 strongest topics from the document, each a short label plus a one-line description of what it covers. Include only numbers supported by the document; omit numbers if none apply. She may type her own.
   - Then offer up to 4 additional topics from the document, excluding the lead topic, as checkboxes (`multiSelect`), and ask her to pick 1 or 2. Include only numbers supported by the document; omit numbers if none apply. If she names a broad topic (for example "pros and cons"), offer its parts as checkboxes in the same way (for example the pros, then the cons).
   - Every topic must come from the document. All three lengths cover the same chosen topics, in the same order.
   - If she asks for a wording change (for example "earlier messages" instead of "earlier calls"), use it in every length, and keep it accurate to the document.
   - If she asks for a new or rewritten passage, do not write it straight in. First offer 3 or 4 short wording options with `AskUserQuestion`, each with its text in `preview`, all from the document. Use the one she picks (with any change she types) in every length where it fits. ChatGPT then reviews it for facts and wording before the slides are rebuilt.
3. **Write it three times.** Each length is complete on its own, not a cut-down version of the next.

   | Length | Slides | Words |
   |---|---|---|
   | Short | 1 | 110–140 |
   | Medium | 2 | 220–280 |
   | Long | 3 | 330–420 |

   Only facts from the document. British spelling. A complete story takes the reader from not knowing to knowing. It covers what the thing is, what goes wrong without it and how it works. Say what to do only when the document gives a practical action. Otherwise end with the most useful lesson from the document. Do not add headings inside a story.
4. **File shape.** Frontmatter (`source_doc`, `item`, `title`, `generated`), a `**Concept:**` line, then `## Short — one image`, `## Medium — two images`, `## Long — three images`. Check it with `scripts/read_story.py`.
5. **Check and review.** Run `scripts/plain_check.py`. Then ChatGPT reviews the stories against the document only, in the same chat, until AGREED. Then ChatGPT does a wording pass: simple, easy and explanatory, with no vague "it" or "they" as a subject (see [reference/chatgpt-loop.md](reference/chatgpt-loop.md)). Slides use the agreed wording.
6. **Score.** Give each length its word count, a score out of 10, and one line on how well it explains the idea alone. Pick one to recommend. Reem chooses the length on the design page (Stage 3).
7. **Keep** the stories file in the cloud workspace. Do not save it to `linkedin-stories/`: only the chosen length is saved, as the caption (Stage 3).

## Stage 3 — The carousel

### Four designs, all three lengths

Build **four** designs, each at all three lengths: 12 sets of slides. The designs differ in which layout leads, the mix of layouts, diagram-led versus text-led slides, and which sentence becomes the headline. Each length uses only the text of its own story section. Write the content JSONs from one build script, so a fix reaches every design.

Use only layouts the story can fill from its own text — [reference/layout-selection.md](reference/layout-selection.md):

| Layout | The story must contain |
|---|---|
| 1 Pipeline | An ordered sequence of stages |
| 2 Comparison | Exactly two things being weighed |
| 3 Analogy | An analogy with something to map onto |
| 4 Artifact | A real before/after input or output |
| 5 Anatomy | A system with 3–5 named parts |
| 6 Myth | A stated misconception and its correction |

If fewer than four fit, layouts repeat across designs. Say which designs share one and what separates them. Never use a layout the story cannot fill. That is where made-up content starts.

**Slide 1 must work alone.** Most readers never swipe. Every other slide must make sense by itself too.

**Diagrams must match the document** and use only details from that length's story. For example, in a decoder-only model a token only links to itself and earlier tokens. Never draw a link to a later word.

**Badge:** `<item> · <TITLE IN CAPS> · <n>/<total>`, taken from the document frontmatter. Never invent a track name.

### Design page — question 3

1. Run `scripts/check_provenance.py <story-length.txt> d<n>-<length>-*.json` for every design and length, against that length's story text. Fix every INVENTED finding before rendering.
2. Render each slide with `scripts/render.py <json> -o <dir>/d<n>-<length>-<k>.png --preview`. Previews are 540×675. Any other size is cropped: do not use it.
3. Look at the slides with `Read` (join a few into one image to check them faster).
4. Build one page with `scripts/design_page.py`. It has a design selector, a length selector, the slides, and the caption with its word count, score and recommendation. Save it to `/mnt/user-data/outputs/<item>-post-designs.html`, open it once with Playwright to check it, then send it with `SendUserFile` (display: render).
5. Ask Reem to reply with her pick, for example "Design 1, Long".

### PDF and caption

1. **Build the PDF** from the chosen design and length's JSON files only, in slide order. The page count must match the chosen length. Use `scripts/build_pdf.py <json…> -o <file>.pdf --title "<title>"`. It renders the HTML through Chromium to vector text with the fonts embedded, at 1080×1350. It refuses a file with no embedded fonts. In the PDF, each highlighted headline letter gets its own solid colour from the gradient, because PDF viewers show a hairline box around gradient-clipped text. Never build a PDF from the PNGs: that makes the text blurry on phones. Rasterise every page with `pdftoppm -png -r 100` and look at each one.
2. **Caption topics — question 4.** After the pick, ask with `AskUserQuestion` (`multiSelect`) which extra topics the caption should cover. The caption always covers the chosen story's topics. Offer up to 4 additional topics from the document, excluding topics already chosen for the PDF, plus "No extra topics". "No extra topics" cannot go with other choices: if Reem picks it together with a topic, ask again.
   - No extra topics: the caption is the chosen story, word for word.
   - Extra topics: add a `## Caption` section to the stories file. It is the chosen story, with one short paragraph per added topic, written only from the document and placed before the closing line. Run `scripts/plain_check.py`. ChatGPT reviews only the added paragraphs against the document, until AGREED.
3. **Build the caption** with `scripts/build_caption.py <stories file> <Short|Medium|Long|Caption> -o caption.txt --tags "<tags>"`. It copies that section word for word, plus hashtags from [reference/hashtags.md](reference/hashtags.md). Nothing else. See [reference/caption-spec.md](reference/caption-spec.md).
4. **Print the caption** in full in the chat.
5. Commit the PDF and the caption (`<item>.<kebab-name>.caption.txt`) to `<PROJECT_ROOT>/linkedin-stories/`. If Reem changes the length, rebuild and replace both the PDF and the caption. If she changes only the caption, replace the caption only. If the text that was finally posted differs from the file, replace the file with the posted text.

### Schedule — question 5

1. Get the Cairo time: `TZ=Africa/Cairo date "+%A %Y-%m-%d %H:%M %z"`. Never assume the offset.
2. Offer the next Sunday, Tuesday and Thursday at 10:00 Cairo, each with its full date, plus "Hold". Skip any slot less than an hour away. Ask with `AskUserQuestion`. Reem may type her own time instead. Read it as Cairo time unless she names another time zone. If it is unclear, confirm the date, time and zone. Never use a time in the past.
3. If Reem picks **Hold**, do not upload or schedule. Keep the PDF and caption ready and stop.
4. If she picks a day, upload and schedule:
   - `create_media_upload` with `social_set_id: 332805`, then PUT the file with `curl -T`.
   - Wait for `get_media_status` to say ready.
   - `create_draft` with `publish_at` set to the chosen time, in ISO 8601 with its offset.
   - Never `"now"`, never `confirm_publish`, never `plan_at`.
5. **If the upload is blocked** (a 403 from the proxy for `typefully-user-uploads.s3.amazonaws.com`), do not retry or work around it. Tell Reem. Send her the PDF and the caption as a text file, so she can post by hand.
6. If Typefully is not connected, say so and do the same.
7. **If Reem asks Claude to post or schedule it in LinkedIn**, use the built-in browser: [reference/linkedin-browser-post.md](reference/linkedin-browser-post.md). Reem signs in and picks the PDF herself. Claude does the rest, and asks before clicking Post or Schedule.

---

## Reference

### Provenance check

```bash
python3 scripts/check_provenance.py story.txt d1.json d2.json --caption caption.txt
```

| Severity | Fields | Action |
|---|---|---|
| INVENTED | diagram, myth, reality, artifact, column fields | A defect. Trace each word to the story or remove it. Never render past one. |
| REWORDED | headline, subhead, paragraphs, catch, takeaway | Expected. Check concrete nouns, names and numbers only. |

A verbatim caption reports nothing. Any finding on the caption means it was not built by the script.

### Slide capacity (1080×1350, measured)

| Field | Limit |
|---|---|
| `headline` | **27 characters max**, 5–8 words |
| `subhead` | ≤12 words |
| `para1` | ≤38 words |
| `para2` | ≤26 words |
| `catch` (optional) | ≤15 words |
| `takeaway` (optional) | ≤13 words |
| Myth / reality card | ≤14 words each |
| Diagram label | ≤5 words, SVG font-size 20–24 |

About 90–120 words per slide. Top to bottom: badge, headline, subhead, diagram, paragraphs, then a foot pinned to the bottom with the catch and takeaway. Lots of empty space means the slide is under-filled: write closer to the limits.

### Placeholders

All layouts: `track`, `headline`, `subhead`, `para1`, `para2`. Optional: `catch`, `takeaway` — leave one out when there is nothing real to say, and its block disappears.

| Layout | File | Extra |
|---|---|---|
| 1 Pipeline | layout-1-pipeline.html | `diagram` |
| 2 Comparison | layout-2-comparison.html | `label_a`, `diagram_a`, `note_a`, `label_b`, `diagram_b`, `note_b` |
| 3 Analogy | layout-3-analogy.html | `diagram` |
| 4 Artifact | layout-4-artifact.html | `label_bad`, `artifact_bad`, `label_good`, `artifact_good` |
| 5 Anatomy | layout-5-anatomy.html | `diagram` |
| 6 Myth | layout-6-myth.html | `myth`, `reality`, `diagram` |

- `headline` — wrap the key term in `<span class="hl">…</span>` for the gradient. The whole headline must fit on one line, or the wrapped words vanish. `render.py` refuses anything over 27 characters.
- Layout 2 — card A is red and card B purple. Set `"tones": "swap"` to make card A purple and card B red, for example "Pros | Cons" with the cons in red.
- `catch` — starts lowercase; the template adds "The catch:".
- `takeaway` — a statement, never a question; the template adds "Takeaway →".
- `diagram` — always build with `scripts/diagram.py` (`chain`, `anatomy`, `stack`, `fanout`, `growing`). `growing` shows requests that resend the history; with `answer_word="Answer"` each request holds the earlier messages and their answers, then the new message. It sizes each box to its label and raises instead of overflowing. Set the viewBox height to where the drawing ends.
- Layout 4 artifacts — real text a reader can read, using `<span class="k">` and `<span class="v">`.

Palette: `#E60000` red · `#8B3D9B` / `#B65AC8` purple · `#FFFFFF` headline · `#D9D7DD` body · `#A5A2AB` secondary · `#8A8790` notes · `#1A1A1D` background.

### Tools

- `scripts/design_page.py`: the one-page design and length picker (Stage 3).
- `scripts/build_course.py`: the AIV course (Stage 1, step 10). Needs `mmdc` for the diagrams and Python `markdown` and `pygments`.

- `wkhtmltoimage` (previews): older WebKit, no flexbox `gap`. Install with `apt-get install -y wkhtmltopdf` if missing.
- Chromium via Playwright (PDF): already installed; never run `playwright install`.
- Fonts are in `assets/fonts/`. Never load Google Fonts.
