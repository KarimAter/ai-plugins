# Questions while planning a feature

Tappable questions (e.g. AskUserQuestion): ≤ 4 per card, recommended option first marked "(Recommended)",
one-line reason per option, each question understandable alone. Assess every area below for each feature,
but ask only where a decision is really needed. If the owner does not understand, explain with a plain
example and ask again. Record answers: business → business-decisions.md (BD-nn) and the feature page; technical → proposed TD.
The owner may answer "will explain" or with free text: wait for it, and keep working on parts it does
not block.

## Business
- Which roles do this? Can one person hold several?
- What is in, what is explicitly out?
- Edge decisions with business impact (can a decision be changed? can a cancelled item be restored, by
  whom? what does a register hide?).

## Technical decisions this feature may force (ask during story planning, not later)
| Area | Question | Usual recommendation |
|---|---|---|
| Choice lists | Code (release to change) or database (admin edits)? | Code when rules depend on the values |
| Permissions / roles | Where do permissions and roles live? Scope? Several roles per user? Who manages them? | Permissions in code, roles in the database, scope per assignment, admins manage, changes logged |
| Stored vs computed | Can this be computed from other data? | Compute; store only human input and history |
| Multi-value fields | Arrays or link tables? | Arrays + database checks when data is small |
| History | What must be kept; can it be edited? | Append-only |
| Time | One time zone? All-day rules? | One portal time zone; exclusive end |
| UI kit / look | Which kit and style? Brand? Dark mode? | One standard kit via its CLI; brand via theme variables |
| Libraries | Needed now? Free only? | Only when a story needs it; check the licence (paid plugins out unless the owner agrees); one line of reason each |
| Data loading | Server or browser? | Server first |
| Notifications | Channels? Keep every attempt? | Latest status unless a report needs attempts |
| Hosting | Long-running server or serverless? | Decides scheduled jobs (timers vs external cron) |

## UI / design-gate features
- Which layouts and views? Which extras on made-up data (filters, badges, special views)? Phone layout?
- How complete is a dummy form (layout only, or with checks)? Week start day? Default view?
- Who approves the design, and is anyone else shown it first?

## Where technical input goes
| Scope | Place |
|---|---|
| Lasting, project-wide | `planning/decisions.md` (TD-nn) — the only record; pages refer to TD IDs |
| Short always-on agent rules | `CLAUDE.md` |
| Business rule | `planning/business-decisions.md` (BD-nn) |
| Data model | the approved database design, then the schema code (schema-first) |
| One feature | Technical notes on its page |
| How one feature is built | plan mode; Claude Code writes corrections into plan.md (and a proposed TD if lasting) |
