# Database design and schema changes

## First design (usually right after the UI foundation)
1. **Collect needs:** fields of the source system, workflows (who creates, changes, decides), reports now
   and later, history/audit, notifications, access model.
2. **Ask the owner** (tappable): naming, lists in code vs database, arrays vs link tables, history depth,
   role model and scope, time zone, what registers hide. Explain unknown terms with a plain example.
3. **Draft** the design file (e.g. Drizzle code with a plain description on every field, so the owner and
   AI agents can read it): owner decisions at the top; tables, columns, constraints,
   triggers, indexes; the fewest tables that still let the database protect the data.
4. **Ask of every table: can it be computed from other data?** If yes, compute it like a report; store
   only human input and history.
5. **Review with ChatGPT in design mode** (`review-loop.md`) until APPROVED. Accept integrity and
   concurrency fixes; push back, with reasons, on added tables or complexity the owner rejected.
   Typical findings: races (row or advisory locks in one documented order), append-only history (trigger +
   no UPDATE/DELETE grant), derived columns re-derived by trigger, uniqueness of "current" rows,
   privilege escalation in role admin, keeping at least one admin.
6. **Owner decides.** Save the design; write the database feature's stories from it. That feature's first
   output is the real schema code, reviewed once as a diff (schema-first).

## Later schema changes (controlled, never silent)
1. A feature needs a change → Claude Code (or the planner) writes a short proposal: what, why, impact on
   existing data and features, migration and back-out.
2. Models review it (design mode).
3. The owner approves the proposal (or rejects it).
4. Only then: update the database design file and record the TD as approved in decisions.md.
5. Then the feature writes the migration and its tests.

## Patterns that worked in one project (examples, not defaults)
- Lists fixed in code → generated CHECK constraints and IMMUTABLE lookup functions; the generated migration
  re-validates existing rows; values are retired with `active = false`, never removed.
- RBAC → permissions in code, roles in the database, optional scope per assignment, one permission rule
  everywhere ("global OR scoped"), admin always global with all permissions, access management reserved to
  admin, append-only access log with snapshots.
- Human decisions stored with a fingerprint of their inputs; a decision counts only while the fingerprint
  still matches (no stored "rounds" or re-open state).
