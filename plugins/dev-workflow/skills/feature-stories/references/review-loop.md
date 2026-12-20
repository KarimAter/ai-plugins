# Drafting with ChatGPT until the models agree

Model agreement is NOT owner approval. After the models agree, the owner decides.

## Protocol
1. **Context pack, identical for both:** product in 3 lines, stack, facts checked in the repo today, the
   owner's decisions so far, the feature's purpose and dependencies, and the format rules
   (`story-format.md`). Ask ChatGPT: "write your own version".
2. **Independent drafts:** Claude writes its full draft before reading ChatGPT's. ChatGPT never sees
   Claude's draft before finishing its own.
3. **Cross-review message** to ChatGPT, containing: Claude's full draft; ChatGPT's complete draft (pasted
   again in full, not only excerpts); Claude's lettered critique of BOTH drafts (A, B, C…): what Claude takes from
   ChatGPT, what Claude disagrees with and why, open conflicts. Ask: "answer each point AGREE / DISAGREE +
   one line, give your own critique of my draft, then write the MERGED page".
4. **Repeat on open points only.** Facts from the repo and the owner's decisions win over generic advice;
   push back with reasons. Stop when both sign off ("AGREED") — the page status becomes
   `models agree`, not approved. Usually 1–3 rounds.
5. **Claude's final wording pass** — no new content.
6. **Report to the owner:** what came from each side, what was pushed back, what is open.

Design mode (database, architecture, process): ask for "severity (HIGH/MEDIUM/LOW) + concrete failure
scenario + fix, then APPROVED or NOT APPROVED" — APPROVED means the models agree; the owner still decides.

## Using ChatGPT through a browser (when a browser tool is available)
- Read the browser's own skill first (e.g. `built-in-browser` or `chrome-browser`) and load its tools.
- New chat: open `https://chatgpt.com/`. Continue a review in its existing chat URL so earlier rounds stay.
- Type: click the textbox "Ask ChatGPT", insert the text, click the button whose name starts with "Send".
  A single paste may be limited (e.g. 20,000 characters): insert long texts in parts, then send once.
- Wait while a stop button (`[data-testid="stop-button"]` / `[aria-label*="Stop"]`) is present; continue
  waiting in the next script if needed. Read `main` text and slice after your own message's last line.
- After a timeout, read the page before re-sending. Redefine helpers if the script sandbox reset.
- If not signed in, ask the person to sign in; never type passwords.
- No browser available: give the owner the context pack to paste into ChatGPT and paste the answer back.
