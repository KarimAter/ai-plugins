# The ChatGPT loop

How to work with ChatGPT in this plugin. Both the document stage and the story stage use it.

## Where

- ChatGPT project: **AIV Learning Stories** — `<YOUR_CHATGPT_PROJECT_URL>`
- One chat per roadmap item, named `<item> <title>` (for example `1.1.2 Transformer Architecture`). The document drafts, the reviews and the story review for that item all stay in that one chat, so ChatGPT keeps the context.
- If the chat for the item already exists, open it. Do not start a second one.

## Tools

Use the built-in browser on Reem's computer (`mcp__remote-devices__Claude_Browser__browser_repl`). Load the `built-in-browser` skill first.

## Steps

1. **Open and check sign-in.** Open chatgpt.com. If the page shows a sign-in button instead of the profile, call `browser.show()`, ask Reem to sign in inside the Claude desktop app, and wait.
2. **Make the page wide.** The side panel is narrow and hides the sidebar. Run `page.setViewportSize({ width: 1280, height: 900 })`. If a "Show sidebar" button is visible, click it. Reset with `setViewportSize(null)` when finished.
3. **Open the chat.** In the sidebar, open the project, then the item's chat, or use "New chat in AIV Learning Stories".
4. **Attach long text as a file, not as typed text.** Build the text in page JS in parts of about 20 KB (`window.__rv` parts), make a `new File([...], "<name>.md", { type: "text/markdown" })`, set it on the page's `input[type=file]` with a `DataTransfer`, and dispatch `change`. Wait until the attachment chip shows.
5. **Write the prompt.** Fill the "Ask ChatGPT" box, then click the button named "Send". Never press Enter inside a long prompt; it can send early. Check that the message appears in the chat before you wait for the answer.
6. **Wait for the full answer.** Find the last `h4` whose text starts with "ChatGPT said" and read its parent element. (Older pages use `[data-message-author-role="assistant"]` instead.) Only accept it if it comes **after** the last "You said" heading. Before the new reply starts, the last "ChatGPT said" is still the old answer, and an old "AGREED" can look like a new one. Check its text length every 2 seconds and stop when it has not grown for 6 seconds. The stop button is not a reliable signal.
7. **Read the answer** from that element's `innerText`. Each review usually needs one to three rounds. Save each prompt and answer in the scratchpad as `review-<item>-<round>.md`, so the review history can be shown later.

## Rules for every review

- Ask for **disagreements only**, in this format, one per line:
  `ID · Severity (Must / Should) · Section · Draft says · Source says (or: Problem) · Exact fix · Primary link`
  Use `UNSURE` when a claim cannot be checked.
- Ask ChatGPT to also flag **plain-English problems**: a hard word, a long sentence, a term used before it is explained, a vague "it" or "they" as a subject, or a sentence that does not explain itself. These use Severity `Should` and Section + the sentence.
- **Wording pass for stories and slides.** After the facts are agreed, ask ChatGPT for one more pass on wording only: simple, easy and explanatory for anyone, including people whose first language is not English. Keep the agreed facts, meaning, examples, numbers and scope unchanged. Do not add or remove claims. If a sentence cannot be made clearer without changing its meaning, flag it instead of rewriting it. Reply format: `ID · Length · Story says · Problem · Exact new wording`.
- **Check every finding yourself** before you accept it. Open the primary link. Reply to each ID with `AGREE`, `PARTIAL` (with your correction and link) or `DISAGREE` (with your reason and link).
- Repeat until ChatGPT replies **AGREED** with nothing left open.
- **At most 4 rounds.** If it is still not agreed after round 4, stop, list the open points for Reem, and let her decide.
- Never call something agreed unless ChatGPT's last answer says AGREED.
- **Later changes:** after a stage is agreed, send ChatGPT only the changed part (for example, one new section) and ask it to review only that.
- **When replying to findings,** quote the exact new wording for each ID. Then ChatGPT can check the fix without the whole file again.
- Report to Reem: how many rounds, what changed, and anything still UNSURE.
