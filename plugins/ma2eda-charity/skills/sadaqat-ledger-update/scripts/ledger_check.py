#!/usr/bin/env python3
"""Read-only checks for صدقات 21.xlsx. Never saves a workbook.

  ledger_check.py recalc FILE.xlsx OUTDIR            # LibreOffice copy with all formulas recalculated (check only, never upload)
  ledger_check.py audit FILE.xlsx                    # rows with an Amount but no Year_Month helper; next free rows
  ledger_check.py values FILE.xlsx                   # allowed Category / SubCategory / Donor / From / Received By values
  ledger_check.py dupes FILE.xlsx ROWS.json          # same sheet + date + amount + name already in the sheet
  ledger_check.py reconcile OLD_RECALC NEW_RECALC ROWS.json REPORT.json
        # inserted rows read back exactly; no new formula errors anywhere; In/Out totals and
        # Monthly Balance of the touched month moved by exactly the new amounts
  ledger_check.py diff OLD.xlsx NEW.xlsx             # existing entries changed / deleted vs entries appended
  ledger_check.py monthly RECALC.xlsx                # Monthly Balance vs monthly totals computed from In / Out rows
  ledger_check.py bank RECALC.xlsx                   # Bank total (S73), Bank Actual (S74), Deficit (S75), rows with AC deficit != 0
  ledger_check.py sha256 FILE
"""
import hashlib, json, os, subprocess, sys, warnings
from collections import defaultdict
warnings.filterwarnings("ignore")
import openpyxl

LO_PROFILE = "/tmp/lo_ledger"
XCU = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>
</oor:items>"""
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
COLS = {"In": "ABCDEFGHIJKLM", "Out": "ABCDEFGHIJKLMNOPQR"}
NAME_COL = {"In": 5, "Out": 5}  # F: Donor / From


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def recalc(path, outdir):
    os.makedirs(f"{LO_PROFILE}/user", exist_ok=True)
    open(f"{LO_PROFILE}/user/registrymodifications.xcu", "w").write(XCU)
    os.makedirs(outdir, exist_ok=True)
    subprocess.run(["soffice", f"-env:UserInstallation=file://{LO_PROFILE}", "--headless", "--calc",
                    "--convert-to", "xlsx", "--outdir", outdir, path],
                   check=True, capture_output=True, timeout=600)
    print(os.path.join(outdir, os.path.basename(path)))


def wb_formulas(path):
    return openpyxl.load_workbook(path, read_only=True)


def audit(path):
    wb = wb_formulas(path)
    out = {}
    for sheet, hcol in (("In", 14), ("Out", 20)):
        missing, last = [], None
        for i, r in enumerate(wb[sheet].iter_rows(min_row=2, max_col=21, values_only=True), 2):
            if r[4] is not None:
                last = i
                if r[hcol] is None:
                    missing.append(i)
        out[sheet] = {"last_filled_row": last, "rows_missing_helper": len(missing),
                      "first_missing": missing[:1], "last_missing": missing[-1:]}
    print(json.dumps(out))


def values(path):
    wb = wb_formulas(path)
    al = list(wb["Alias"].iter_rows(min_row=2, values_only=True))
    pick = lambda i: sorted({str(r[i]).strip() for r in al if len(r) > i and r[i] not in (None, "")})
    recv = sorted({r[8] for r in wb["Out"].iter_rows(min_row=2, max_col=9, values_only=True) if r[8]})
    print(json.dumps({"categories_In_H_Out_H": pick(3), "out_categories_G": pick(6),
                      "subcategories_I": pick(8), "donors_O": pick(14), "received_by": recv},
                     ensure_ascii=False))


def dupes(path, rows_json):
    rows = json.load(open(rows_json, encoding="utf8"))
    wb = wb_formulas(path)
    hits = []
    for e in rows:
        v = e["values"]
        for i, r in enumerate(wb[e["sheet"]].iter_rows(min_row=2, max_col=8, values_only=True), 2):
            if (r[1], r[2], r[3]) == (v["B"], v["C"], v["D"]) and num(r[4]) == v["E"] and r[5] == v["F"]:
                hits.append({"sheet": e["sheet"], "row": i, "id": r[0]})
    print(json.dumps(hits))


def errors(wb):
    bad = set()
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("#") and c.value.rstrip("!?/0").upper() in (
                        "#N/A", "#REF", "#VALUE", "#NAME", "#DIV", "#NUM", "#NULL", "#SPILL", "#CALC"):
                    bad.add(f"{ws.title}!{c.coordinate}")
                elif isinstance(c.value, str) and c.value in ("#N/A", "#REF!", "#VALUE!", "#NAME?", "#DIV/0!", "#NUM!", "#NULL!"):
                    bad.add(f"{ws.title}!{c.coordinate}")
    return bad


def sheet_total(wb, sheet, paid_only=False):
    t = 0
    for r in wb[sheet].iter_rows(min_row=2, max_col=10, values_only=True):
        if num(r[4]) is not None and (not paid_only or r[9] == "Paid"):
            t += r[4]
    return t


def monthly(wb):
    d = {}
    for r in wb["Monthly Balance"].iter_rows(min_row=3, max_col=5, values_only=True):
        if r[1] in MONTHS and r[2]:
            d[(r[2], MONTHS.index(r[1]) + 1)] = (num(r[3]) or 0, num(r[4]) or 0)
    return d


def reconcile(old_path, new_path, rows_json, report_json):
    rows = json.load(open(rows_json, encoding="utf8"))
    report = json.load(open(report_json, encoding="utf8"))
    o = openpyxl.load_workbook(old_path, data_only=True, read_only=False)
    n = openpyxl.load_workbook(new_path, data_only=True, read_only=False)
    problems = []
    for e, rep in zip(rows, report):
        ws, r = n[e["sheet"]], rep["row"]
        if ws[f"A{r}"].value != rep["id"]:
            problems.append(f"{e['sheet']}!A{r} id {ws[f'A{r}'].value} != {rep['id']}")
        for col, want in e["values"].items():
            got = ws[f"{col}{r}"].value
            if isinstance(want, (int, float)):
                ok = num(got) is not None and abs(got - want) < 1e-9
            else:
                ok = got == want
            if not ok:
                problems.append(f"{e['sheet']}!{col}{r}: read back {got!r}, wanted {want!r}")
        key = "N" if e["sheet"] == "In" else "S"
        helper = "O" if e["sheet"] == "In" else "U"
        if str(ws[f"{key}{r}"].value).startswith("#") or ws[f"{key}{r}"].value in (None, ""):
            problems.append(f"{e['sheet']}!{key}{r} is {ws[f'{key}{r}'].value!r}")
        want_ym = f"{e['values']['B']}_{e['values']['C']}"
        if ws[f"{helper}{r}"].value != want_ym:
            problems.append(f"{e['sheet']}!{helper}{r} is {ws[f'{helper}{r}'].value!r}, wanted {want_ym}")
    new_err = errors(n) - errors(o)
    if new_err:
        problems.append(f"new formula errors: {sorted(new_err)[:20]}")
    add = defaultdict(float)
    for e in rows:
        add[e["sheet"]] += e["values"]["E"]
    if abs(sheet_total(n, "In") - sheet_total(o, "In") - add["In"]) > 1e-6:
        problems.append("In total did not move by the new amounts")
    paid_out = sum(e["values"]["E"] for e in rows if e["sheet"] == "Out" and e["values"].get("J", "Paid") == "Paid")
    if abs(sheet_total(n, "Out", True) - sheet_total(o, "Out", True) - paid_out) > 1e-6:
        problems.append("Out (Paid) total did not move by the new amounts")
    mo, mn = monthly(o), monthly(n)
    want = defaultdict(lambda: [0, 0])
    for e in rows:
        k = (e["values"]["B"], e["values"]["C"])
        if e["sheet"] == "In":
            want[k][0] += e["values"]["E"]
        elif e["values"].get("J", "Paid") == "Paid":
            want[k][1] += e["values"]["E"]
    for k in set(mo) | set(mn):
        d = (mn.get(k, (0, 0))[0] - mo.get(k, (0, 0))[0], mn.get(k, (0, 0))[1] - mo.get(k, (0, 0))[1])
        w = tuple(want.get(k, [0, 0]))
        if abs(d[0] - w[0]) > 1e-6 or abs(d[1] - w[1]) > 1e-6:
            problems.append(f"Monthly Balance {k} moved by {d}, wanted {w}")
    print(json.dumps({"ok": not problems, "problems": problems}, ensure_ascii=False))
    return 0 if not problems else 1


def entries(path):
    wb = wb_formulas(path)
    out = {}
    for sheet in ("In", "Out"):
        width = len(COLS[sheet])
        d = {}
        for i, r in enumerate(wb[sheet].iter_rows(min_row=2, max_col=width, values_only=True), 2):
            if r[4] is not None and r[0] is not None:
                d[r[0]] = [None if v is None else str(v) for v in r]
        out[sheet] = d
    return out


def diff(old, new):
    a, b = entries(old), entries(new)
    res = {}
    for sheet in ("In", "Out"):
        ch = [i for i in a[sheet] if i in b[sheet] and a[sheet][i] != b[sheet][i]]
        gone = [i for i in a[sheet] if i not in b[sheet]]
        added = [i for i in b[sheet] if i not in a[sheet]]
        res[sheet] = {"changed_ids": ch, "deleted_ids": gone, "added_ids": added}
    res["ok_append_only"] = all(not res[s]["changed_ids"] and not res[s]["deleted_ids"] for s in ("In", "Out"))
    print(json.dumps(res))
    return 0 if res["ok_append_only"] else 1


def monthly_check(recalc_path):
    """Independent month totals from the rows (In: all; Out: Paid) vs the Monthly Balance sheet."""
    wb = openpyxl.load_workbook(recalc_path, data_only=True, read_only=True)
    calc = defaultdict(lambda: [0, 0])
    for r in wb["In"].iter_rows(min_row=2, max_col=5, values_only=True):
        if num(r[4]) is not None and r[1] and r[2]:
            calc[(r[1], r[2])][0] += r[4]
    for r in wb["Out"].iter_rows(min_row=2, max_col=10, values_only=True):
        if num(r[4]) is not None and r[1] and r[2] and r[9] == "Paid":
            calc[(r[1], r[2])][1] += r[4]
    sheet = monthly(wb)
    bad = []
    for k, (i, o) in sorted(sheet.items()):
        ci, co = calc.get(k, [0, 0])
        if abs(ci - i) > 0.5 or abs(co - o) > 0.5:
            bad.append({"month": f"{k[0]}-{k[1]:02d}", "sheet_in": i, "rows_in": ci, "sheet_out": o, "rows_out": co})
    print(json.dumps({"ok": not bad, "mismatched_months": bad}))
    return 0 if not bad else 1


def bank_status(recalc_path):
    ws = openpyxl.load_workbook(recalc_path, data_only=True, read_only=True)["Category Balance"]
    rows = list(ws.iter_rows(min_row=1, max_row=77, max_col=29, values_only=True))
    bad = [{"row": i, "category": r[0], "sub": r[1], "deficit": r[28]}
           for i, r in enumerate(rows, 1) if 3 <= i <= 71 and num(r[28]) not in (None, 0)]
    print(json.dumps({"bank_total_S73": rows[72][18], "bank_actual_S74": rows[73][18],
                      "deficit_S75": rows[74][18], "category_deficits": bad}, ensure_ascii=False))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "recalc":
        recalc(*args)
    elif cmd == "audit":
        audit(*args)
    elif cmd == "values":
        values(*args)
    elif cmd == "dupes":
        dupes(*args)
    elif cmd == "reconcile":
        sys.exit(reconcile(*args))
    elif cmd == "diff":
        sys.exit(diff(*args))
    elif cmd == "monthly":
        sys.exit(monthly_check(*args))
    elif cmd == "bank":
        bank_status(*args)
    elif cmd == "sha256":
        print(hashlib.sha256(open(args[0], "rb").read()).hexdigest())
    else:
        raise SystemExit(__doc__)
