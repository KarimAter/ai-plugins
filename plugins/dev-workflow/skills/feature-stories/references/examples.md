# Worked example: GERC (a release-calendar portal)

Illustration only. Do not copy these choices as defaults.

## A good story
### Story 3.2 — See only my market's events
**As** a VF-PT analyst, **I want** my calendar to show only the events that concern VF-PT, **so that** I am
not lost among 4,000 items.
1. A release raised by VF-PT shows in the VF-PT calendar.
2. A VF-ES release that impacts VF-PT also shows.
3. A freeze for ALL MARKETS shows in every market calendar.
4. A VF-ES release that does not impact VF-PT does not show.

## A rule-case table
| # | Situation | Expected |
|---|---|---|
| RC-1 | VF-PT freeze + VCI change impacting VF-PT, same night | Flagged as a possible clash |
| RC-2 | Two freezes on the same night | Not a clash |

## Feature split chosen (8 Dec 2026, renumbered in build order)
| Wave | Features (run in parallel) |
|---|---|
| 0 | F1 UI foundation |
| 1 | F2 Calendar UI (design gate, made-up data) · F3 Database |
| 2 | F4 Sign-in and access · F5 Clash rule (pure calculation) · F6 SharePoint import tool |
| 3 | F7 Calendars · F8 Manage events · F9 Find events (F7 and F8 wait for the approved F2 design) |
| gate | F10 Go-live (final import, deployment, switch-over) |
| 4 | F11 Clash answers · F12 Notifications |
| 5 | F13 Reports · F14 GERC Agent |
Releases: F1–F10 "replace SharePoint", F11–F12 "clash management", F13–F14 "reports and agent".
Lessons: split a one-off migration tool from the go-live day; a pure rule (clash) can start as soon as the
data shapes exist; a design gate on made-up data lets the look be approved while the database is built.

## Test process chosen (8 Dec 2026)
Red = story's new tests · green = story tests + all unit/integration · e2e only at the end of the feature ·
pre-commit on changed files · full gate at feature end and before merge · AI reviewer (Fable via ai-bridge):
plan until it approves, feature end until it approves, max 3 rounds · no independent reviewer until asked ·
all four helpers.

## Database outcome
7 business tables after three review rounds (v7): events (series + exception rows), event history, clash
decisions (pairs computed live; an answer counts while a fingerprint of its inputs matches),
notifications, roles, role assignments, access history; plus the sign-in user table and a job record.
All drop-down lists fixed in code with generated database checks; one save function writes events.

## Business decisions record
About 60 BD lines built from the requirements hub, meeting transcripts, the old SharePoint list and the
owner's answers; contradictions settled with "the newer wins", older lines kept under "Replaced".
