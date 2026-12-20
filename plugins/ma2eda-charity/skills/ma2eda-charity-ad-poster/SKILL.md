---
name: "ma2eda-charity-ad-poster"
description: "Write the image-generation prompt for a premium Arabic Ma2eDa charity poster wallpaper (9:16, empty overlay boxes) from category, colour and campaign text, then check the generated image against the rules."
---

# Ma2eDa Charity Ad Poster (imported from ChatGPT "Charity Designs")

Imported from the ChatGPT project "Charity Designs" (`SKILL(1).md`, Oct 8, and
`Prompt-for-image-generation.txt`, Jun 16). The poster rules below are the original rules,
kept as written. Only "Running this skill in Claude" is new.

## Running this skill in Claude

Claude does not generate images. So in Claude this skill does two jobs:

1. **Prepare the prompt.** Collect the inputs (section 2), choose the hero scene, subtitle,
   icon and motif (sections 7, 14), map the campaign text (section 19), and fill the prompt
   template at the end of this file. Hand it to Reem ready to paste into her image tool
   (ChatGPT image generation, Gemini, etc.), together with the Ma2eDa logo reference
   (`qutoof.jpg`) to attach there.
2. **Check the result.** When Reem brings the generated image back, look at it and go
   through the Quality Checklist (section 22) item by item. Report each failure plainly
   (for example "the campaign box contains a progress bar") and give a short corrective
   follow-up prompt for her image tool.

Rules for Claude:
- Use only the campaign text Reem supplies. Never invent amounts, percentages, eligibility
  rules, commitments or operational claims. If something is missing, ask.
- Official program colours and texts live in the Ma2eda Media project doc
  `claude/programs-reference.md`. Use them when Reem names a program without giving text.
- If a text is too long for its card, ask before materially rewriting factual content.
- This wallpaper approach (AI-painted image + app overlays) differs from the code-built
  posters of the `ma2eda-ad-posters` plugin (live HTML, Post 3:4 + Story 9:16, no footer).
  If Reem wants a poster made directly in the ad-maker app, use that plugin instead.

---

## Purpose

Create a premium Arabic charity fundraising advertisement poster for the المائدة (Ma2eda)
organization.

The skill is reusable across charity categories such as: سماعات طبية، زواج، ديون،
مساعدات طبية، إطعام، أجهزة منزلية، علاج، تعليم، and any future Ma2eda charity category.

The user provides only:
1. Category
2. Primary color
3. Campaign/content text

The design system, composition, branding, and empty overlay areas are fixed by this skill.

## 1. Core Rule

The poster must look like it belongs to the same Ma2eda campaign family regardless of
category or color. Do NOT redesign the template from scratch for every category.

Only these elements may change: category-specific hero scene; category-specific visual
elements; category title; category subtitle / short quote; supplied campaign copy; primary
accent color; category-specific icons or illustrations.

These must remain structurally consistent: Ma2eda branding; overall 9:16 composition; empty
quote/story box; empty campaign/data box; supporting content section; commitment card;
operational-expenses card; footer branding; premium cream/light background; rounded framed
cards; botanical/decorative language; mobile-first visual hierarchy.

## 2. Inputs

Required:
- **Category** — the charity program/category (e.g. سماعات).
- **Primary Color** — the category accent color (e.g. #EAB308). Use it as the dominant
  accent throughout the poster.
- **Campaign Text** — the actual campaign copy: program description, support details,
  support value / donation amount, operational expenses, commitment, how the donor can
  help, supporting statements, category-specific facts.

Do not invent factual campaign information.

## 3. Ma2eda Brand

Organization: always **المائدة**.

Logo: the official المائدة tree logo must be preserved (the distinctive tree/fruit
identity). Do not redesign it, replace it with a generic charity logo, create a new logo,
change its structure, or remove the recognizable fruit/tree identity. Use the supplied
official logo reference whenever an image/reference asset is available.

The logo appears naturally in the hero/top branding area and the footer branding area. The
footer keeps the recognizable Ma2eda logo treatment.

## 4. Visual Identity

Premium, warm, trustworthy, elegant, human, emotional but not sentimental, modern Arabic
charity advertising, high-end NGO campaign quality, light luxury aesthetic, mobile-first,
screenshot-friendly.

Use: warm cream / ivory backgrounds; soft gradients; subtle shadows; thin decorative
borders; rounded cards; botanical ornaments; category-colored accents; elegant Arabic
typography; soft natural lighting; premium photographic or realistic illustrated hero
scenes.

Avoid: dark corporate layouts; generic donation templates; cheap-looking stock-photo
compositions; excessive gradients; excessive decorative clutter; neon colors; heavy
UI/dashboard styling.

## 5. Color System

The supplied PRIMARY_COLOR is the category's main accent. Use it for: main category title;
section headings; icons; borders; decorative lines; quote marks; accent ornaments; footer
accent; category-related graphic elements.

Supporting colors stay restrained: warm ivory, cream, soft beige, charcoal / dark neutral
for body text, very light tint of the primary color. Do not introduce unrelated strong
colors. The Ma2eda logo may retain its original brand colors where necessary.

## 6. Canvas

Aspect ratio 9:16, target 1080 × 1920, single complete poster, mobile/social-media
optimized, entire design visible in one screen. No scrolling.

## 7. Fixed Layout — Section 1: Hero (about 24–28% of the poster)

Contains: category-specific hero visual; Ma2eda logo; category title; short category
subtitle / emotional benefit; category-specific decorative elements.

- **Visual side:** a premium category-specific scene. Examples: سماعات → realistic hearing
  aids, case, soft natural environment; زواج → refrigerator, washing machine, mattress,
  gifts / wedding preparation; ديون → document, balance scale, pen, financial/legal
  context; علاج → medicine / medical equipment; إطعام → food packages / meal preparation;
  تعليم → books / school supplies.
- **Text side:** a clean area for the category name and a short subtitle. Keep the title
  highly visible.
- **Hero text:** the category name plus a short supporting phrase of about 3–5 words, in
  simple human-benefit wording (e.g. سماعات — لسمعٍ أوضح وتواصلٍ أسهل). Never a long
  paragraph.

## 8. Empty Box #1 — Story / Quote

A permanent part of the template. It must remain completely empty in the generated
wallpaper.

Allowed: decorative quotation marks, border, corner ornaments, botanical elements, subtle
category-related decoration.

Forbidden inside the center: text, placeholder text, lorem ipsum, numbers, fake quotes,
names, case information. The center stays clean because the app renders dynamic text later.

## 9. Empty Box #2 — Campaign / Donation Data

Another permanent empty overlay area, visually prepared but with no campaign data.

Do NOT render: donation goal, collected amount, remaining amount, currency, percentage,
progress bar, progress track, statistics, fake numbers, placeholder numbers, internal
dashboard widgets.

Only render: outer frame, decorative border, background, category-colored ornamentation,
optional subtle category motif. The interior stays empty for later React overlay rendering.

## 10. Supporting Message Section

Below the two empty boxes, a dedicated supporting-message card (not an overlay box). It
carries the main human impact message from the supplied campaign content, e.g.
«مساهمتك بتساعد ضعاف السمع عشان يقدروا يسمعوا بشكل أفضل ويتواصلوا بسهولة أكبر مع اللي حواليهم».

Rules: use the supplied campaign meaning; do not invent claims; keep the text concise for
the card; RTL Arabic; highlight important words sparingly in the primary color; include
one relevant category illustration/icon; keep the card balanced. It says why the campaign
matters.

## 11. Commitment Card — «التزامنا»

Always include it, with the supplied commitment content (quality, eligibility /
suitability, warranty, continuity of benefit, responsible delivery…). Design: shield/check
icon, category accent color, rounded premium card, thin border, botanical corner
decoration, clear Arabic hierarchy. Do not invent commitment claims. Multiple points become
readable bullets with their meaning kept.

## 12. Operational Expenses Card — «المصاريف التشغيلية»

Always include it, with the supplied operational-expenses content (e.g. «بتتحمل المائدة
المصاريف التشغيلية كاملة لهذا البرنامج»). Design: gear/settings icon, same visual weight
and dimensions as the commitment card, primary category color, premium border, minimal
ornamentation. It communicates trust and transparency. Do not invent operational
percentages or amounts.

Note: the prompt template titles this card «المصروفات التشغيلية»; the skill text says
«المصاريف التشغيلية». Use the wording of the program's own text (see
`claude/programs-reference.md`); ask Reem if unsure.

## 13. Footer

Official Ma2eda branding: المائدة with the official tree/fruit logo, integrated into the
design rather than a separate corporate footer. Do NOT add QR codes, phone numbers, URLs,
social handles, unrequested slogans or extra organization text.

## 14. Category Adaptation

Adapt visually to the category without changing the structural identity. For every
category decide: the hero subject (the physical object that best represents the campaign),
the supporting icon (what best represents the impact), the decorative motif (a subtle
category motif repeated in the background), and the photography / illustration direction
(premium realistic imagery whenever the category benefits from a physical product).

| Category | Hero | Supporting motif |
|---|---|---|
| سماعات | Hearing aids | Ear / sound waves |
| زواج | Home appliances / wedding preparation | Hearts / flowers |
| ديون | Debt document / balance scale | Document / balance |
| علاج | Medical equipment / medicine | Medical cross / heart |
| إطعام | Food / meal packages | Fruits / food |
| تعليم | Books / supplies | Books / stars |
| أجهزة | Appliances | Home / appliance motifs |

The category must be immediately understandable visually.

## 15. Arabic Typography

All Arabic copy: RTL, highly readable, properly spaced, hierarchical, premium, suitable for
mobile screens. Level 1: category title, large and bold. Level 2: section titles
(التزامنا، المصاريف التشغيلية). Level 3: supporting copy, readable medium weight. Avoid
overly thin Arabic fonts; no decorative Arabic fonts for long paragraphs.

## 16. Text Handling

The supplied text is authoritative. Do not silently change amounts, percentages,
eligibility rules, operational claims, program facts or commitment statements.

You may: reflow text; break paragraphs into bullets; shorten only when explicitly allowed;
create a short hero subtitle from the supplied meaning; highlight important words.

If text is too long for its card, prioritize readability and ask the user before
materially rewriting important factual content. Never fabricate missing data.

## 17. Empty-Box Integrity (strict)

Both template boxes stay empty. Story box: no text. Campaign/data box: no goal, raised,
remaining, percentage, currency, progress bar or statistics. The image generator must not
fill them with decorative fake UI.

## 18. Image Generation Strategy

1. Establish the Ma2eda visual identity. 2. Establish the supplied category color.
3. Build the category-specific hero. 4. Preserve the fixed poster structure. 5. Keep both
overlay boxes empty. 6. Add the supporting impact card. 7. Add التزامنا. 8. Add
المصاريف التشغيلية. 9. Add Ma2eda footer branding. 10. Apply category-specific
botanical/decorative elements. 11. Check visual balance and Arabic readability.
12. Ensure the complete poster fits within 9:16.

Prefer a single cohesive composition over a collection of unrelated images.

## 19. Content Mapping

| User content | Poster location |
|---|---|
| Category | Hero title |
| Short benefit / subtitle | Hero subtitle |
| Program description | Supporting message / relevant content area |
| Support details | Campaign/content area where applicable |
| Support value | Dynamic campaign overlay area if numeric |
| Operational expenses | المصاريف التشغيلية card |
| Commitment | التزامنا card |
| How donor can help | Campaign/donation overlay area or supplied content area |
| Human impact | Supporting message card |

Numeric donation information is shown by the application overlay and is never baked into
the empty campaign box.

## 20. What Must Never Change

Ma2eda logo identity; 9:16 format; premium cream background; rounded framed sections; two
empty overlay boxes; supporting impact card; التزامنا card; المصاريف التشغيلية card;
Ma2eda footer; elegant botanical decoration; category-colored accent system; mobile-first
hierarchy.

## 21. What Can Change

Hero image; hero props; category title; hero subtitle; supporting illustration; supporting
message; commitment content; operational content; decorative motifs; primary color.

## 22. Quality Checklist

- **Branding:** official Ma2eda logo present; logo not redesigned; footer branding present.
- **Layout:** 9:16; whole poster fits one screen; clear hierarchy; cards aligned and
  balanced.
- **Empty boxes:** story box completely empty; campaign/data box completely empty; no fake
  values; no fake progress bar; no placeholder text.
- **Content:** supplied text respected; no invented facts; التزامنا present;
  المصاريف التشغيلية present; supporting impact message present.
- **Category:** hero clearly represents the category; icons and motifs match it; primary
  color applied consistently.
- **Visual quality:** premium, warm and trustworthy; Arabic readable; no overcrowding; no
  unnecessary UI elements; no unrelated imagery.

## 23. Default Design Direction

Unless the user asks for another direction: premium warm Arabic charity campaign — cream /
ivory background, supplied category color, realistic premium hero photography, soft
natural lighting, gold-like category accents when compatible with the color, rounded cream
cards, fine category-colored borders, botanical leaves, subtle line-art category motifs,
minimal elegant icons, strong Arabic typography, clean whitespace.

The result must feel like a professionally designed Ma2eda campaign, not a generic
AI-generated poster.

---

## Prompt template (from `Prompt-for-image-generation.txt`)

Fill every `{{…}}` placeholder, then give Reem the whole filled prompt in one code block.

```
PREMIUM ARABIC CHARITY CAMPAIGN WALLPAPER TEMPLATE

CATEGORY INFORMATION

Category Name:
{{CATEGORY_NAME}}

Category Subtitle:
{{CATEGORY_SUBTITLE}}

Primary Color:
{{PRIMARY_COLOR}}

Impact Text:
{{IMPACT_TEXT}}

Commitment Text:
{{COMMITMENT_TEXT}}

Operational Contribution Text:
{{OPERATIONAL_TEXT}}

Hero Scene Description:
{{HERO_SCENE_DESCRIPTION}}

Organization Name:
المائدة

Organization Logo:
المائدة

---

DESIGN GOAL

Create a premium Arabic charity campaign wallpaper template intended for React overlays.
The generated image must be a complete fixed wallpaper.
Dynamic data will be rendered later by React.
The wallpaper must contain visually prepared sections while keeping designated overlay areas completely empty.
The final image must look like a luxury charity advertisement suitable for social media screenshots.

---

STYLE

* Premium charity advertising design
* Elegant and trustworthy
* Luxury fundraising aesthetic
* Modern Arabic visual language
* High-end NGO campaign quality
* Warm emotional storytelling
* Clean composition
* Sophisticated visual hierarchy
* Mobile-first design
* Screenshot-friendly
* Light theme
* Category color driven
* Use {{PRIMARY_COLOR}} as the main accent color
* Decorative elements must harmonize with {{PRIMARY_COLOR}}

---

CANVAS

* Aspect ratio 9:16
* Resolution 1080x1920
* Single wallpaper image
* Full poster
* No scrolling layout
* Entire design must fit inside a single mobile screenshot
* All sections visible simultaneously
* Suitable for React overlay positioning

---

LAYOUT STRUCTURE

The wallpaper must contain the following sections:
1. Hero Section
2. Story Section
3. Campaign Section
4. Impact Section
5. Commitment Section
6. Operational Contribution Section
7. Footer Branding

---

SECTION HEIGHT DISTRIBUTION

Hero Section: Approximately 24% of total height
Story Section: Approximately 18% of total height
Campaign Section: Approximately 18% of total height
Impact Section: Approximately 10% of total height
Commitment + Operational Sections: Approximately 10% of total height
Footer Branding: Approximately 6% of total height

Keep spacing compact.
Avoid excessive whitespace.
Everything must fit naturally within the viewport.

---

HERO SECTION

Create a premium category-specific hero scene.

Scene Requirements:
{{HERO_SCENE_DESCRIPTION}}

Additional Requirements:
* Cinematic composition
* Warm natural lighting
* Professional advertising quality
* Luxury visual treatment
* Elegant decorative elements
* Premium product photography style
* Soft depth of field
* Clean composition

Display:
Title: {{CATEGORY_NAME}}
Subtitle: {{CATEGORY_SUBTITLE}}

Title Area Requirements:
* Reserve clean title area
* Ensure text readability
* Avoid overlapping hero objects
* Premium Arabic typography
* Strong visual hierarchy

---

STORY SECTION

Create a large decorative story card.

IMPORTANT: Keep the story content area COMPLETELY EMPTY.

DO NOT DISPLAY:
* Story text
* Placeholder text
* Lorem ipsum
* Numbers
* Names
* Case information
* Fake content

Allowed:
* Decorative quote marks
* Decorative border
* Decorative frame
* Decorative corner ornaments

The center area must remain visually clean for React text overlays.

---

CAMPAIGN SECTION

Create a premium campaign card.

IMPORTANT: The campaign area must be COMPLETELY EMPTY.

DO NOT DISPLAY:
* Goal amount
* Collected amount
* Remaining amount
* Progress percentage
* Currency
* Statistics
* Numbers
* Labels
* Progress bar
* Progress track
* Internal cards
* Internal boxes
* Placeholder UI

ONLY DISPLAY:
* Outer campaign container
* Decorative border
* Elegant background
* Subtle decorative styling

Leave a large clean empty area inside for React overlays.

---

IMPACT SECTION

Display the following fixed text:
{{IMPACT_TEXT}}

Requirements:
* Include a premium category-related illustration
* Elegant iconography
* Balanced composition
* Highly readable typography
* Decorative but uncluttered

---

COMMITMENT SECTION

Display:
Title: التزامنا
Text: {{COMMITMENT_TEXT}}

Requirements:
* Premium card design
* Smaller supporting section
* Elegant icon
* Match category color

---

OPERATIONAL CONTRIBUTION SECTION

Display:
Title: المصروفات التشغيلية
Text: {{OPERATIONAL_TEXT}}

Requirements:
* Premium card design
* Matching commitment card size
* Trustworthy appearance
* Elegant operational icon

---

FOOTER BRANDING

Display ONLY:
Organization Logo: المائدة
Organization Name: المائدة

Requirements:
* Elegant footer branding
* Subtle presence
* Professional NGO identity
* Integrated naturally into the design

DO NOT DISPLAY:
* خير ممتد
* Slogans
* Taglines
* Extra footer text

---

BACKGROUND DECORATION

Use subtle decorative wallpaper inspired by the المائدة logo.

Theme:
* Fruits
* Leaves
* Branches
* Organic shapes

Requirements:
* Very subtle
* Low contrast
* Premium texture
* Decorative only
* Must not compete with content

---

REACT OVERLAY COMPATIBILITY

The following areas must remain visually clean and empty:
1. Story Text Area
2. Goal Amount Area
3. Collected Amount Area
4. Remaining Amount Area
5. Progress Percentage Area
6. Progress Bar Area

These areas will be populated later using React.
Design the wallpaper specifically for overlay-based rendering.

---

STRICTLY FORBIDDEN

DO NOT INCLUDE:
* CTA buttons
* Donate buttons
* QR codes
* Phone numbers
* URLs
* Social media handles
* Campaign statistics
* Goal amounts
* Percentages
* Currency values
* Placeholder values
* Placeholder numbers
* Lorem ipsum
* Fake campaign data
* Progress bars
* Internal campaign widgets
* Fake UI elements
* Taglines such as خير ممتد

---

OUTPUT REQUIREMENT

Generate ONLY the final wallpaper design.
The wallpaper must be production-ready and visually complete while preserving empty overlay regions for React rendering.
```