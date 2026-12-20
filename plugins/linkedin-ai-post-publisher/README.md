# LinkedIn AI Post Publisher

Turns one AIV roadmap topic into two things: a checked learning document, and a LinkedIn carousel with its caption.

## How it works

1. **Document.** Claude and ChatGPT each write a draft from authoritative sources, on their own. Claude merges them, then they review the merged draft together until ChatGPT agrees. Reem approves it, and it is saved to the project folder.
2. **Story.** The same idea is written at three lengths: Short (1 slide), Medium (2) and Long (3). ChatGPT reviews them against the document.
3. **Carousel.** Four designs are built at all three lengths and shown on one page with selectors. Reem picks a design and a length. It is built as a 1080×1350 vector PDF, and the chosen story becomes the caption, word for word.
4. **Schedule.** Reem picks Sunday, Tuesday or Thursday at 10:00 Cairo, and the post is scheduled through Typefully. If the upload is blocked, Reem posts by hand, or Claude posts through the built-in browser (Reem signs in and picks the PDF; Claude asks before clicking Post).

Plain English everywhere: everyday words, short sentences, every term explained.

## Reem answers three questions

Approve the document · pick the design and length on one page · pick the day (and "Post now?" when Claude posts in the browser).

## Where files go

The project folder is set once in `skills/ai-linkedin-posts/reference/aiv/roadmap.md` (her OneDrive `AI/Learning/aiv-learning`). Documents go in `docs/<domain>/`, stories and PDFs in `linkedin-stories/`.

## Needs

- The Claude desktop app linked to this session, for her files and the built-in browser (ChatGPT).
- ChatGPT signed in, with the project **AIV Learning Stories**.
- Typefully connected, for scheduling.
- LinkedIn signed in inside the built-in browser, if Claude should post there.

## Install

```bash
/plugin marketplace add KarimAter/ai-plugins
/plugin install linkedin-ai-post-publisher@reem-plugins
```
