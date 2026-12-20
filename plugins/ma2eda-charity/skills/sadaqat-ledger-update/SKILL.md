---
name: "sadaqat-ledger-update"
description: "Log a Ma2eDa donation or expense from Reem's voice note or message into the صدقات 21 Excel file: OneDrive (main), Google Drive and the local copy in <LOCAL_FOLDER>."
---

# Log a donation or expense in صدقات 21

Reem sends voice notes or short messages (often Egyptian Arabic) about money that came in (donation) or went out (expense), one by one during the day or as one list. Entries are collected, then written to the workbook on OneDrive **once, at the end of the day, after a bank check**, and the same file is copied to Google Drive and her computer right after. A 9:17 pm task catches up any copy that was missed.

**OneDrive is the master copy.** Reply to Reem in simple English. Keep reports short; give technical detail only when she must act.

The worst failure is not a crash. It is a file that opens fine but has wrong totals, a donation written twice, or someone's change silently overwritten. Every step below exists to stop those.

Reviewed twice with ChatGPT (2026-12-16). Full test on 2026-12-16 (write to OneDrive, Google and local, then restore) passed.

## Places

| What | Where |
|---|---|
| **Main workbook** | OneDrive root, `صدقات 21.xlsx`, driveId `<ONEDRIVE_DRIVE_ID>`, itemId `<ONEDRIVE_ITEM_ID>`. Download with read_resource `file:///<ONEDRIVE_DRIVE_ID>/<itemId>?as=file`: it returns the bytes, `sha256` and `version`. |
| **Sync state** | OneDrive root, `صدقات 21 sync-state.json`. Last synced state of every copy plus the transaction log. Always saved with `ifVersion`. |
| Google mirror | <YOUR_GOOGLE_ACCOUNT> (never <OTHER_GOOGLE_ACCOUNT>). Current file id in sync-state `google.fileId` (first id `<GOOGLE_FILE_ID>`). Kept `readOnly: true`. Its id changes on every update, so don't rely on a fixed Google link. |
| Local mirror | `<LOCAL_FOLDER>\صدقات 21.xlsx`, through the device tools. |

Only Claude writes, and only to OneDrive. The mirrors get the same bytes. Never build a version from a mirror. The Google mirror is also the "last synced" snapshot used to see what changed on OneDrive.

### sync-state.json

```json
{"onedrive": {"version": "...", "sha256": "..."},
 "google": {"fileId": "...", "etag": "...", "sha256": "...", "oldFileIds": []},
 "local": {"mtimeMs": 0, "sha256": "..."},
 "pending": [{"key": "...", "sheet": "In", "values": {"...": "..."}, "bank": {"category": "صدقة", "subcategory": null, "amount": 1000}}],
 "log": [{"key": "2026-12-16T05:31:42+02:00_<sha256 of message text, 12 chars>_1",
          "sheet": "In", "id": 5087, "row": 5086, "payloadSha": "...", "values": {"B": 2026, "...": "..."},
          "baseVersion": "...", "state": "reserved|onedrive|google|local|complete"}]}
```

- **First run only:** create it from the current files after Reem's OK (her OK is the baseline).
- **Missing or unreadable later:** do NOT create a new empty one (an empty log could let a donation be written twice). Stop and tell Reem; rebuild only from OneDrive's version history with her OK.
- Every save: read the latest sync-state, merge your change into it, save with its `ifVersion`; on CONFLICT re-read and merge again. Never save an older copy over a newer one.
- Trim to the newest 500 entries, but never drop an entry that is not `complete`.

## Workbook facts (checked 2026-12-16)

- **In** (money in): A ID, B Year, C Month, D Day, E Amount, F Donor, G Donor2, H Category, I SubCategory, J Status, K Type, L Cashed, M Comment, N IncomeId (formula), O Year_Month helper (formula).
- **Out** (money out): A ID, B Year, C Month, D Day, E Amount, F From (fund paid from), G SubCategory, H Category, I Received By, J Status, K Payment Type, L Cashed, M Comment, N Beneficiary, O Beneficiary Code, P Document#, Q Project, R Project Code, S TransactionId (formula), U Year_Month helper (formula).
- Rows are pre-made below the last entry (ID in A; sometimes Year/Month, Status, Type; the N / S formula). New entries go into the rows right after the last filled Amount. IDs are not row numbers. If the prepared rows run out, stop and ask Reem to add rows in Excel.
- **Monthly Balance**: In counts every In row by In!O; Out counts only `Paid` Out rows by Out!U. A pending Out row does not change Monthly Balance until it becomes Paid. Category Balance In ignores Status.
- Dropdowns use x14 data validations (`extLst`) and the named ranges `MyDependentList` / `OutList`. openpyxl deletes these, so never save the workbook with openpyxl, pandas, LibreOffice or similar.
- Calculation mode is automatic (`<calcPr calcId="191028"/>`). If it ever shows `calcMode="manual"`, stop and ask.
- **Known issues (2026-12-16):**
  - Helper formula missing on 274 In rows (from row 3574) and 597 Out rows (from row 2368). Monthly Balance is wrong from early 2026 (shown accumulated balance 2,195,892; true about 272,076). Until repaired, warn Reem once per session that Monthly Balance is not reliable.
  - Out row 2567 (Feb 2026) has an Amount but no ID. Reported, not changed.
  - Monthly Balance January 2021 has `+1250` typed into its formula on purpose; `monthly` check will always show that month.
  - The stale 2023 lock file `~$صدقات 21.xlsx` was deleted on 2026-12-16. A new `~$` file now means Excel really has the file open.

## Helper repair (separate job, only with Reem's OK)

1. `python3 $W fill-helper main.xlsx fixed.xlsx` (adds the helper only to rows that have an Amount and no helper).
2. `python3 $W verify main.xlsx fixed.xlsx`: only In!O / Out!U cells changed, nothing else.
3. Recalc both, then `python3 $C monthly rc/fixed.xlsx`: every month must match the totals computed from the rows (Jan 2021 excepted, see above). `python3 $C reconcile` is not used here; also check no new formula errors (compare `errors` via reconcile with an empty rows file, or by hand).
4. Show Reem a before / after table of Monthly Balance (In, Out, Accumulative) for every changed month. Upload only after her OK, by steps 10–13.

## Value rules

- Status: In `Received`, Out `Paid`, unless Reem says pending. Type / Payment Type: `Cash` unless she says `Wallet`.
- Nothing else has a default. Ask if date, amount, donor / From, category, or (Out) Received By is missing or unclear.
- **Dates:** Cairo time (Africa/Cairo). Resolve "النهارده", "امبارح", "الخميس اللي فات" from the time Reem sent the message; show the real date in the confirmation table. If year or month is unclear, ask.
- **Amount:** above 0, at most 2 decimals. If Reem says a sum, write the result and show it.
- **Names and categories** must match a value from `python3 $C values main.xlsx` exactly:
  1. exact after trimming and unifying أ/إ/آ→ا, ة→ه, ى→ي: use it;
  2. otherwise show the closest one or two and ask. Never pick a donor, beneficiary or fund by similarity alone.
- **Donor not in Alias!O:** IncomeId would be #N/A, so do not write the donation. If Reem asks to add the donor, that is a separate approved change to the Alias sheet; verify it, then write the donation.
- Don't put beneficiaries' personal details in chat beyond what the row needs.

## Bank check (Category Balance)

- `S2` label `Bank`. Each category row (A = category, B = subcategory) has a **Bank (S) cell**: a running sum kept as a formula like `=5152+4100+…`. Its Deficit (AC) = book balance (M) − money held (S:AB) and must stay 0.
- `S73` = total of the Bank column. **`S74` "Bank Actual C" = the real bank balance**, typed. `S75` = Deficit = S73 − S74, must be 0.
- `python3 $C bank rc/main.xlsx` prints S73, S74, S75 and any category with a non-zero deficit.
- `python3 $W bank in.xlsx out.xlsx bank.json` appends `+amount` (or `-amount`) to each category's S cell and writes S74. It stops if a category row is missing or appears twice, or if the labels moved.

**Which entries touch the bank:** every donation goes to the bank unless Reem says it went elsewhere (cash, a person, QNB, CIB, wallet): then ask, write only the In row, and leave the bank cells to her. An expense **paid from the bank** subtracts its amount from the row of its **From** fund (Out!F, with Out!G as subcategory when that row exists). Pending (not Paid) expenses do not touch the bank.

## The day flow

1. **Start (first message of a session, or when Reem asks):** download OneDrive, recalc, and tell her in one line: *Bank Actual (S74) = X · Bank total (S73) = Y · Deficit = Z*, plus pending entries waiting, if any.
2. **During the day:** for each note, parse it, show the row(s), and on her OK add them to `pending` in sync-state (with their keys and their bank effect). Nothing is written to the workbook yet. Show the running total: "pending: n entries, bank +A".
3. **Close the day** (Reem says so, sends the list, or gives the bank balance):
   1. show all pending rows in one table, and **expected bank = current S73 + bank effect of all pending**;
   2. ask for the real bank balance (if she has not given it);
   3. **equal** (to the pound): go on to the Steps below with all pending rows at once, plus `bank.json` = the S-cell changes and `actual` = her number;
   4. **not equal:** write nothing. Show expected, actual and the difference, and help find it: list pending entries whose amount equals the difference or half of it, and ask what is missing or wrong.
4. After a successful close, `S75` must be 0 and no category deficit may appear; if not, roll back (don't upload) and tell her.

## Steps

`W=scripts/ledger_write.py`, `C=scripts/ledger_check.py`.

1. **Parse** the note into transactions. Key each one: full message time (seconds, Cairo) + `_` + first 12 hex of sha256 of the message text (or the audio file's sha256 if there is one) + `_` + its number in the note.
2. **Read state.** Download the workbook (keep `version`, `sha256`) and sync-state.json (keep its version).
3. **Recover first.** For every log entry not `complete`:
   - `reserved`: look in OneDrive at its reserved `id`. If that row holds exactly its saved `values`, mark it `onedrive` (it was written; never write again). If the ID is not used, write it now (from step 6). If the ID holds something else, stop and ask Reem.
   - `onedrive` / `google` / `local`: finish only the missing mirror steps.
4. **OneDrive changed outside Claude?** If OneDrive `sha256` is not sync-state `onedrive.sha256`: download the Google mirror (the last synced file) and run `python3 $C diff google.xlsx main.xlsx`. New entries only (`ok_append_only: true`): fine, continue. Any `changed_ids` or `deleted_ids`: show Reem the IDs and ask before going on; never pass an unexplained change on to the mirrors without her OK. Also run `python3 $C audit main.xlsx`.
5. **Mirror check.** Google: get_file_metadata; etag must equal sync-state. Local (if the computer answers): sha256 via device_bash must equal sync-state `local.sha256`. Any difference: stop and ask. Do not merge workbooks.
6. **Duplicates.** If a new key is already in the log, it was handled: don't write it. Run `python3 $C dupes main.xlsx rows.json`; same date + amount + name already in the sheet: ask Reem whether it is a repeat.
7. **Confirm with Reem.** Small table per transaction (sheet, date, amount, name, category, subcategory, type, comment). Nothing is written before she says OK. (In the day flow this OK happened per entry; at close, she confirms the whole list and the bank balance.)
8. **Reserve.** Write the rows, then the bank cells: `python3 $W write main.xlsx step1.xlsx rows.json > report.json` and `python3 $W bank step1.xlsx new.xlsx bank.json` (the write the script checks IDs are unique, the prepared rows exist and are empty, and the prepared IDs continue the sequence). Save each transaction in the log with its key, reserved `id` and `row` from report.json, its `values`, `payloadSha`, `baseVersion` = OneDrive version, state `reserved`. Save sync-state before uploading anything.
9. **Verify** (all must pass, else stop and tell Reem):
   - `python3 $W verify main.xlsx new.xlsx`: only the new row cells changed; every other zip part byte-identical; sheet XML outside cell data identical; workbook.xml changed only in `<calcPr>`; XML parses; cells in order, no duplicates.
   - `python3 $C recalc main.xlsx rc && python3 $C recalc new.xlsx rc` (LibreOffice checking copies, never uploaded), then `python3 $C reconcile rc/main.xlsx rc/new.xlsx rows.json report.json`: rows read back exactly, IncomeId / TransactionId not an error, helper = `Year_Month`, no new formula errors anywhere, In and Out (Paid) totals and that month's Monthly Balance moved by exactly the new amounts.
   - `python3 $C diff main.xlsx new.xlsx`: `ok_append_only: true` and `added_ids` = the reserved IDs.
   - `python3 $C bank rc/new.xlsx`: `deficit_S75` = 0, `bank_actual_S74` = Reem's number, no `category_deficits`; and S73 moved by exactly the bank effect. `verify` must show only the new row cells plus the touched S cells and S74 changed.
10. **Commit to OneDrive:** upload new.xlsx with `conflictBehavior: replace` and `ifVersion` = version from step 2 (tested: a stale version is refused with CONFLICT). On CONFLICT go back to step 2. If the upload result is unclear, do not upload again: go to step 3. Read back with `?as=file`; its sha256 must equal new.xlsx. Log state `onedrive`; save sync-state `onedrive`.
11. **Mirrors right after the close.** The workbook is written once a day (at close), so update the mirrors straight away by running steps 4–6 of "Daily mirror sync" below (Google: new file → check size → readOnly → save id → trash old; local: lock / sha256 rules, backup, write, check). If the computer is off or the local copy is skipped, say so; the 9:17 pm task catches it up. Mark entries `complete` when both mirrors match OneDrive.
12. **Report** in one or two lines: rows added (sheet + ID), new Bank Actual and Deficit, and which copies match OneDrive.

## Daily mirror sync (scheduled task)

One recurring daily task, needs the computer, folder `<LOCAL_FOLDER>`, name "Sync صدقات 21 mirrors". Its prompt must say: use the skill sadaqat-ledger-update, section "Daily mirror sync", then:

1. Read sync-state.json (if missing or unreadable: stop and message Reem). Download the OneDrive workbook (sha256, version).
2. If OneDrive sha256 equals both `google.sha256` and `local.sha256`: nothing to do; mark waiting entries `complete`.
3. **Full check of the day's changes:** download the Google mirror (= last synced file) and run `diff google.xlsx onedrive.xlsx`. Added IDs must be exactly the log entries in state `onedrive`; any changed / deleted ID or unknown added ID: stop and message Reem. Recalc both and run `monthly` on the new one (known mismatched months excepted until the helper repair).
4. **Google:** etag must equal sync-state, else stop and message Reem. Then the replacement order: upload as a new file (no conversion, description `sync <sha 12>`), check size, set `readOnly: true` and confirm, save fileId / etag / sha256 to sync-state (old id into `oldFileIds`), then trash old ids. If a run stopped half way, search Drive for the `sync <sha>` file before uploading again.
5. **Local:** compute the local sha256.
   - equals OneDrive: already synced, just update sync-state `local`;
   - equals sync-state `local.sha256` (unchanged but behind): if any `~$صدقات 21.xlsx` exists, skip today; else back up to `<LOCAL_FOLDER>\_sync_backup\صدقات 21 <date>.xlsx` (keep newest 10), write with device_commit_files using `expectedMtimeMs`, check sha256 = OneDrive, update sync-state;
   - differs from both: someone edited the local file; change nothing, message Reem.
6. Mark entries `complete` when both mirrors match OneDrive. Save sync-state with ifVersion (merge on CONFLICT). Message Reem only if something needs her.

## One-time checks for Reem

After the first real write and after the helper repair, Reem opens the OneDrive file in Excel online once and checks: the Category and SubCategory dropdowns, the new rows, Category Balance and Monthly Balance. Repeat only after the scripts or the workbook layout change.

## Don'ts

- Don't write before Reem says OK.
- Don't change or delete existing rows unless Reem asks (the helper repair is a separate approved job).
- Don't save the workbook with openpyxl, pandas, LibreOffice or any tool that rewrites the whole file. LibreOffice copies are only for checking.
- Don't convert the Google copy to Google Sheets or edit it there.
- Don't create a fresh sync-state after the first run.
- Don't use the <OTHER_GOOGLE_ACCOUNT> Google account.
