# Posting through the built-in browser

Use this when Reem asks Claude to post, and Typefully cannot take the PDF. That happens when the upload is blocked or Typefully is not connected.

Load the `built-in-browser` skill first. The tools are `mcp__remote-devices__Claude_Browser__*`.

## What Claude cannot do

- **Sign in.** If LinkedIn shows the sign-in page, pause the browser work. Ask Reem to sign in herself in the browser pane. Resume only after she says sign-in is done. Never type a password. A Google sign-in pop-up pauses all browser scripts until she finishes or closes it.
- **Attach the PDF.** The built-in browser cannot reach files on Reem's computer. Reem clicks **Choose file** herself. Everything else Claude does.

## Steps

1. **Open the feed.** Open `https://www.linkedin.com/feed/` in a new tab. Check that "Start a post" is there (a sign-in page means step "Sign in" above).
2. **Widen the page.** `page.setViewportSize({ width: 1280, height: 900 })`.
3. **Open the post window.** Click "Start a post".
4. **Type the caption.** Click the text box. Split `caption.txt` on blank lines. Insert each paragraph on its own with `page.keyboard.insertText(paragraph)`. Press Enter twice between paragraphs, so there is exactly one blank line between them. The hashtag line goes last, with no Enter after it. Then read the text box back and check it matches the caption before going on.
   - **Never press Escape** in the post window. It opens "Save this post as a draft?". If that appears, close it with its X button. Do not click Discard.
5. **Open the document step.** Click **+** in the post window's toolbar. Clicking **+** can wipe the caption. Read the text box back. If it is empty or different, type the caption again as in step 4 and check it again. Then click the **Document** icon (its tooltip says "Document"). A "Share a document" window opens.
6. **Hand over to Reem.** Reset the viewport (`setViewportSize(null)`), call `browser.show()`, and ask her to click **Choose file** and pick `<item>.<kebab-name>.carousel.pdf` from `linkedin-stories/`. Wait for "done".
7. **Title.** Take a screenshot and check the page count matches the chosen length. Type the document title (58 characters at most), then click **Done**.
8. **Check.** Scroll the post window. Confirm that the caption ends with the hashtags and that the document card shows the title and the right page count. Check the account name at the top is the one Reem expects, and that the audience reads "Post to Anyone". If either is wrong or unclear, stop and ask Reem.
9. **Schedule instead** (when Reem picked a time). Step 8's checks come first: the account name is the one Reem expects and the audience reads "Post to Anyone"; if either is wrong or unclear, stop and ask Reem. Click the clock icon next to **Post**. Check the Date. Click Time and pick the time from the list, then press Tab so the line "Posting at …" updates. Check that line shows the chosen day and time; the browser uses Cairo time. Click **Confirm**. The **Post** button becomes **Schedule**. Ask with `AskUserQuestion`: "Schedule it" or "Not yet", and say whose account it posts as, that it is public, and the time. Never click Schedule without a yes. After the click, wait for "Post scheduled". If the result is unclear, check **View scheduled posts** first. Never click Schedule a second time unless you have confirmed the first attempt did not schedule the post. Then go to the last step (Report) and give Reem the scheduled time instead of a link.
10. **Ask before posting** (only when Reem wants it posted now). Use `AskUserQuestion`: "Post now" or "Not yet". Say whose account it posts as and that it is public right away. Never click Post without a yes in this step.
11. **Post.** Click **Post**. On "Promote this post", click **No thanks**. Never click "Try boost".
12. **Report.** Read the "View post" link and give it to Reem.

**If the result is unclear** after clicking Post, check the feed or the "View post" link first. This includes a timeout or a closed page. Never click Post a second time unless you have confirmed the first attempt did not publish.

## Clicking by position

`page.mouse` is not available. Use `tab.click(x, y)` with positions from a `tab.screenshot()` taken just before. After any change to the page size, take a new screenshot first.
