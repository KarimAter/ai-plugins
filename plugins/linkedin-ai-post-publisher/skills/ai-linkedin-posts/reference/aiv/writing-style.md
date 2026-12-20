# AIV Writing Style — plain English

This is the most important rule in this plugin. Anyone should be able to read the document and the post once and understand it, including people whose first language is not English.

## Core rule

Say the simple idea first, in everyday words. Then give the technical name.

> Good: "The model reads text as small pieces called **tokens**."
> Bad: "Tokenisation segments input sequences into subword units."

## Words

- Use common, everyday words. Write "use", not "utilise". "Help", not "facilitate". "Show", not "demonstrate". "Start", not "initiate".
- Explain every technical term the first time it appears, in one short plain sentence.
- Never use a technical term before you have explained it.
- No idioms, no clever phrases, no marketing words ("game-changer", "revolutionary", "leverage", "unlock").

## Sentences

- One idea per sentence.
- Aim for 15 words. Never more than 22.
- Use active voice: "The model predicts the next token", not "The next token is predicted".
- Name the subject. Do not start a sentence with a vague "it" or "they". Write "Large language models do not remember earlier messages", not "It does not remember". Headlines follow the same rule.
- Explain as you go. Each sentence should be clear when skimmed on its own: name the subject where needed and include enough context to understand the point. Do not force repetition when a clear reference to the previous sentence works.
- Short paragraphs: 2 to 4 sentences.

## Content

- Keep it simple. Cut anything the reader does not need to understand the idea.
- Use a real-world comparison when it makes the idea clearer, then say where the comparison stops being true.
- Stay technically correct. Simple does not mean wrong.
- Write for engineers, but never for experts only. Do not make it childish.

## Check

Run `python3 scripts/plain_check.py <file>` before showing any draft or story. Fix every sentence it flags, unless the change would make it less accurate. Then keep it and say why.
