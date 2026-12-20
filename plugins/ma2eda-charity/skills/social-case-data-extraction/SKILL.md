---
name: "social-case-data-extraction"
description: "Extract structured applicant/household data from a folder of scanned case documents (national ID cards, birth certificates, marriage certificates, pension/insurance records, utility bills, and a caseworker's narrative \"case study\"/\"بحث حالة\" write-up) into JSON matching the caseOfficialDataSchema / caseFamilyMembersDataSchema Zod contract (applicant identity fields + a caseFamilyData array of *other* household members only — the applicant is never repeated in that array). Use this whenever the user shares a Google Drive folder, or a batch of uploaded ID/certificate photos, and asks to extract, digitize, or structure family or household data for a case file — common in social welfare, NGO, or aid casework — even if they don't spell out every field or use the word \"skill\"."
---

## Purpose

A caseworker (often for a social welfare / NGO / aid program) has a folder of documents for one household — a mix of scanned photos of official documents (national ID, birth certificates, marriage certificates, social-insurance/pension records, utility bills) and, usually, a narrative case-study write-up (a .docx, often named after the applicant, e.g. "حالة <name>.docx" — literally "Case of <name>"). The goal is to turn all of that into JSON that matches the applicant's actual intake-form schema (given below), so it can be imported directly.

This is real personal data (national IDs, health conditions, income, debt) being processed for a legitimate administrative purpose. Treat it like any other case-management data entry task — extract carefully and flag uncertainty rather than guessing, but there's no need to refuse or hedge; this is normal casework.

## The target schema

The application's intake form is defined with Zod as follows. The applicant is `caseOfficialDataSchema`; each *other* household member is one entry in `caseFamilyData` (a `caseFamilyMembersDataSchema` array). **The applicant himself/herself must never appear as an entry in `caseFamilyData`** — their identity fields live only at the top level. This one bit the first version of this skill: the initial draft repeated the head of household as row 1 of the family array, which was wrong and had to be corrected — don't repeat that mistake.

```typescript
const caseOfficialDataSchema = z.object({
  firstName: humanNameValidation,        // applicant's given name
  fatherName: humanNameValidation,       // applicant's father's name
  grandFatherName: humanNameValidation,  // applicant's grandfather's name
  familyName: humanNameValidation,       // applicant's family/surname
  dateOfBirth: dateValidation,           // must be >=18 years ago (pastEnabledYears:100, futureEnabledYears:-18)
  identificationNumber: z.string(),      // national ID / official ID, as a string
  address: z.string().min(3).max(100),
  caseFamilyData: caseFamilyMembersDataSchema, // array of OTHER household members — never includes the applicant
});

const caseFamilyMembersDataSchema = z.array(
  z.object({
    name: humanNameValidation,
    dateOfBirth: dateValidation,          // no minimum age here (futureEnabledYears:0) — children are fine
    kinship: z.enum(kinship),             // relationship TO THE APPLICANT — see exact values below
    maritalStatus: z.enum(maritalStatus), // see exact values below
    health: healthStatusSchema,           // discriminated union, see below
    employment: employmentStatusSchema,   // discriminated union, see below
    debt: debtStatusSchema,               // discriminated union, see below
    externalAid: externalAidStatusSchema, // discriminated union, see below
    comment: optionalDescriptionValidation, // free-text, optional
  }),
);

// health: { status: "Good" }  |  { status: "Bad", diseaseDetails: { diseaseName: string } }
// employment: { status: "No" }  |  { status: "Yes", jobDetails: { jobName: string, monthlyIncome: number } }
// debt: { status: "No" }  |  { status: "Yes", debtDetails: { amount: number, reason: string } }
// externalAid: { status: "No" }  |  { status: "Yes", externalAidDetails: [{ entity: string, amount: number }, ...] }
```

**Confirmed enum values — use these exact strings (the *values*, not the object keys) in the JSON output:**

```typescript
export const kinship = {
  FATHER: 'Father',
  MOTHER: 'Mother',
  BROTHER: 'Brother',
  SISTER: 'Sister',
  SON: 'Son',
  DAUGHTER: 'Daughter',
  HUSBAND: 'Husband',
  WIFE: 'Wife',
  OTHER: 'Other',
} as const;

export const maritalStatus = {
  MARRIED: 'Married',
  SINGLE: 'Single',
  DIVORCED: 'Divorced',
  WIDOWED: 'Widowed',
} as const;

export const yesNoFeedback = {
  YES: 'Yes',
  NO: 'No',
} as const;
```

Two things fall out of this list that are easy to get wrong:

- **`kinship` has no in-law, grandparent, or cousin option.** A mother-in-law, father-in-law, grandmother, niece, etc. doesn't fit `FATHER`/`MOTHER`/`BROTHER`/`SISTER`/`SON`/`DAUGHTER`/`HUSBAND`/`WIFE` — use `Other` for these and name the actual relationship in that member's `comment` field so it isn't lost. The applicant's spouse is `Husband` or `Wife` depending on the applicant's gender, not a generic "spouse" value (there isn't one).
- **`maritalStatus` has no "engaged" option.** If a case document says someone is engaged (مخطوبة), that isn't a legal marital status in this schema — use `Single` and put the engagement detail (how long, wedding date, what's needed) in `comment`. Don't invent a value that isn't in the list above.

**`healthStatus`'s exact object/values weren't confirmed the same way as the three above** — treat `{ status: "Good" }` / `{ status: "Bad", diseaseDetails: { diseaseName } }` as the best-known shape (matching the `Yes`/`No`-style title-case string pattern the app uses elsewhere) and flag it in the companion notes file if you're not fully sure it's exact. If a future user hands you the real `healthStatus` object definition, replace this note and the shape above with theirs — don't keep guessing once you know.

If a future user gives you an updated or different version of this schema, use theirs instead of what's above — it's a reference for the current shape as of when this skill was last edited, not a guarantee it won't change.

## Step 1: Locate and list the source files

If given a Google Drive folder URL, pull the folder ID out of the URL path (`.../folders/<FOLDER_ID>`) and use the Drive search tool with `parentId = '<FOLDER_ID>'`. Ask for a generous `pageSize` (e.g. 50) and pass `excludeContentSnippets: true` on this first listing call — you just want the full file list (titles, ids, mime types) without paying for OCR snippets on every file yet. Folders like this often hold 15–30 images plus one document, and pagination tokens for this connector have been unreliable in practice, so prefer a single large-page call over relying on `nextPageToken`.

## Step 2: Read the case-study document first

If there's a .docx (or similar) that looks like a narrative case write-up, read it before touching the photos — it's almost always the cleanest and most authoritative source, typically already containing a family-composition table (name, age, kinship, marital status, education, occupation, health) plus prose describing income, expenses, debts, housing, needs, and the researcher's recommendation. Use the Drive "read file content" tool (the one that returns a natural-language / text representation, not a raw binary download) on it. This single document usually answers most of the family-member fields on its own — the photos are there to corroborate identity numbers and dates, not to redo this table from scratch. Remember the applicant's own row in this table is background context, not a `caseFamilyData` entry.

## Step 3: Read the supporting images

Call the same "read file content" tool on each image individually. Many scanned Egyptian civil documents (national ID, birth certificates, insurance/pension cards) OCR well through this path even though they're photos. Some will come back empty — that's normal for blurry shots, receipts with little text, or photos that aren't primarily textual (e.g. housing photos); don't force a read out of these, and don't burn effort trying to squeeze text out of every single one if the case document plus a few key IDs already cover the required fields.

**Do not use the raw "download file content" tool to pull image bytes into context "to view them."** It returns a giant base64 string that blows through per-call token limits and is not actually more accurate than the text-extraction tool for reading printed/handwritten text. If you genuinely need to visually verify something (e.g. two OCR passes disagree on a critical digit), open the file's Drive "view" URL in the browser tool and zoom into the relevant region instead — that's far cheaper than a raw download.

Cross-reference identity numbers across documents rather than trusting a single OCR pass: a national ID or birth date that appears identically on, say, both the insurance record and a child's birth certificate (as the father's ID) is high-confidence; a number that appears only once, especially in a garbled OCR snippet, should be flagged as uncertain in the output rather than stated as fact.

## Step 4: Decode Egyptian national IDs when present

The 14-digit Egyptian national ID encodes: digit 1 = century (2 → born 1900s, 3 → born 2000s), digits 2–3 = year, 4–5 = month, 6–7 = day, next 2 = governorate code, next 3 = sequence, last 1 = checksum. Use this to derive/cross-check date of birth — it's a reliable secondary source for DOB when the document itself doesn't spell out a birth date clearly, and a good sanity check against ages given in the case narrative (small mismatches of a year are common and not necessarily an error — just note them).

## Step 5: Map into the schema

Fill `caseOfficialDataSchema` for the applicant (first/father/grandfather/family name split from their full Arabic name, DOB from their national ID when possible, `identificationNumber`, `address`). Fill one `caseFamilyData` array entry per *other* household member found in the case document's family table — skip the applicant's own row entirely. Use the confirmed enum values above (title-case strings like `'Wife'`, `'Married'`, `'Yes'` — not the object keys, and not invented values like `'SPOUSE'` or `'ENGAGED'`). Where a member's marital-status or other field in the source table looks like an obvious copy-paste error (e.g. an elderly widow's row showing "under legal age" — clearly copied from a minor's row above it), don't silently repeat the error or silently "correct" it either — record your best inference in `comment` and say explicitly that you inferred it from context.

## Step 6: Deliver two files

1. **The schema-conformant JSON** (e.g. `<applicant_name>_case_data.json`) — an object matching `caseOfficialDataSchema` exactly, with no extra top-level keys, ready to import. Use `null` for any required-but-unknown field (e.g. an undocumented date of birth) rather than guessing one.
2. **A short companion notes file** (e.g. `<applicant_name>_case_notes.md`) covering anything that doesn't fit the schema: the applicant's own health/employment/debt/external-aid situation and income, household-level financial and housing context, the researcher's recommendation, any field you had to leave `null`, and roughly how many supporting images existed in the folder that you didn't individually transcribe (and why — usually because the case doc + a few ID documents already answered the schema). Once `kinship`/`maritalStatus`/`yesNoFeedback` are confirmed (as they are above), you no longer need to caveat those specific enums here — reserve the caveats for genuinely uncertain things, like the `healthStatus` shape or a name/date that conflicted across documents.

Save both to the outputs folder and present them. In chat, give a short summary (who the household is, the headline numbers, and the specific gaps/uncertainties) — don't paste the full JSON into the chat since it's already in the file. This is sensitive personal data: keep it as private files, not a published/shared web artifact, unless the user explicitly asks to publish it.

