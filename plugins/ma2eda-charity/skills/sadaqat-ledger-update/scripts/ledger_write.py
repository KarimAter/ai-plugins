#!/usr/bin/env python3
"""Write ledger rows into صدقات 21.xlsx by patching only the target sheet XML.

Usage:
  ledger_write.py write  IN.xlsx OUT.xlsx ROWS.json
  ledger_write.py fill-helper IN.xlsx OUT.xlsx            # back-fill Year_Month helper (In!O, Out!U)
  ledger_write.py verify BACKUP.xlsx NEW.xlsx
  ledger_write.py bank IN.xlsx OUT.xlsx BANK.json         # Category Balance: add to Bank (S) cells, set Bank Actual (S74)
     BANK.json: {"add": [{"category": "صدقة", "subcategory": null, "amount": 1000}], "actual": 116340}

ROWS.json: [{"sheet": "In"|"Out", "values": {"B": 2026, "C": 12, "D": 16, "E": 500, "F": "Name", ...}}]
Columns are letters. Numbers are written as numbers, strings as inline strings.
Formula columns (In!N, In!O, Out!S, Out!U) are filled by the script, never by the caller.
Never opens the workbook with openpyxl for writing; every zip part that is not changed is copied byte-for-byte.
"""
import json, re, sys, zipfile
from xml.sax.saxutils import escape

FORMULAS = {
    "In": {
        "N": ("", 'CONCATENATE(VLOOKUP(In!F{r},Alias!O:P,2,),VLOOKUP(In!H{r},Alias!D:E,2,0),'
                  'IF(I{r}="","",VLOOKUP(In!I{r},Alias!I:K,3,0)),D{r},C{r},B{r},E{r},A{r})'),
        "O": ("str", '_xlfn.CONCAT(B{r},"_",C{r})'),
    },
    "Out": {
        "S": ("", 'CONCATENATE(VLOOKUP(H{r},Alias!D:E,2,0),IF(G{r}="","",VLOOKUP(G{r},Alias!I:K,3,0)),'
                  'D{r},C{r},B{r},O{r},A{r})'),
        "U": ("str", '_xlfn.CONCAT(B{r},"_",C{r})'),
    },
}
HELPER = {"In": "O", "Out": "U"}
TEMPLATE_COLS = set("BCDJK")  # prepared rows may hold these in advance
DEFAULTS = {"In": {"J": "Received", "K": "Cash"}, "Out": {"J": "Paid", "K": "Cash"}}
REQUIRED = {"In": ["B", "C", "D", "E", "F", "H"], "Out": ["B", "C", "D", "E", "F", "H", "I"]}
ALLOWED = {"In": set("BCDEFGHIJKLM"), "Out": set("BCDEFGHIJKLMNOPQR")}

ROW_RE = re.compile(r'<row r="(\d+)"([^>]*?)(?:/>|>(.*?)</row>)', re.S)
CELL_RE = re.compile(r'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)


def check_values(sheet, vals):
    """Amount > 0 and numeric, real calendar date, plain text for text columns."""
    import datetime
    from decimal import Decimal, InvalidOperation
    vals = dict(vals)
    try:
        amt = Decimal(str(vals["E"]))
    except InvalidOperation:
        raise SystemExit(f"{sheet}: Amount is not a number: {vals['E']!r}")
    if not amt.is_finite() or amt <= 0:
        raise SystemExit(f"{sheet}: Amount must be > 0, got {amt}")
    if amt.as_tuple().exponent < -2:
        raise SystemExit(f"{sheet}: Amount has more than 2 decimals: {amt}")
    vals["E"] = int(amt) if amt == amt.to_integral_value() else float(amt)
    try:
        datetime.date(int(vals["B"]), int(vals["C"]), int(vals["D"]))
    except (ValueError, TypeError):
        raise SystemExit(f"{sheet}: not a real date {vals.get('B')}-{vals.get('C')}-{vals.get('D')}")
    for c in "BCD":
        vals[c] = int(vals[c])
    for c, v in vals.items():
        if c not in "BCDE" and v is not None and not isinstance(v, str):
            raise SystemExit(f"{sheet}: column {c} must be text")
        if isinstance(v, str) and v.startswith("="):
            raise SystemExit(f"{sheet}: column {c} looks like a formula; not allowed")
    return vals


def col_num(c):
    n = 0
    for ch in c:
        n = n * 26 + ord(ch) - 64
    return n


def sheet_paths(z):
    wb = z.read("xl/workbook.xml").decode("utf8")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf8")
    rid = {m.group(1): m.group(2) for m in re.finditer(r'<Relationship Id="([^"]+)"[^>]*Target="([^"]+)"', rels)}
    out = {}
    for m in re.finditer(r'<sheet name="([^"]+)" sheetId="\d+" r:id="([^"]+)"', wb):
        t = rid[m.group(2)]
        out[m.group(1)] = "xl/" + t.lstrip("/").replace("xl/", "", 1) if not t.startswith("xl/") else t
    return out


def cells_of(body):
    return {m.group(1): m.group(0) for m in CELL_RE.finditer(body or "")}


def has_content(cell_xml):
    return cell_xml is not None and ("<v>" in cell_xml or "<f" in cell_xml or "<is>" in cell_xml)


def cell_attr(cell_xml, name):
    m = re.search(r'\s%s="([^"]*)"' % name, cell_xml or "")
    return m.group(1) if m else None


def num_value(cell_xml):
    m = re.search(r"<v>([^<]*)</v>", cell_xml or "")
    try:
        return float(m.group(1)) if m else None
    except ValueError:
        return None


def make_cell(col, r, style, value=None, formula=None, ftype=""):
    s = f' s="{style}"' if style is not None else ""
    ref = f"{col}{r}"
    if formula is not None:
        t = f' t="{ftype}"' if ftype else ""
        return f'<c r="{ref}"{s}{t}><f>{escape(formula.format(r=r))}</f></c>'
    if isinstance(value, bool):
        raise ValueError("booleans not supported")
    if isinstance(value, (int, float)):
        v = repr(value) if isinstance(value, float) else str(value)
        return f'<c r="{ref}"{s}><v>{v}</v></c>'
    text = escape(str(value))
    sp = ' xml:space="preserve"' if text != text.strip() else ""
    return f'<c r="{ref}"{s} t="inlineStr"><is><t{sp}>{text}</t></is></c>'


def rebuild_row(r, attrs, cells):
    ordered = sorted(cells.items(), key=lambda kv: col_num(kv[0]))
    return f'<row r="{r}"{attrs}>' + "".join(x for _, x in ordered) + "</row>"


def patch_calc(parts):
    """Remove calcChain and force full recalculation on open."""
    names = set(parts)
    if "xl/calcChain.xml" in names:
        del parts["xl/calcChain.xml"]
        ct = parts["[Content_Types].xml"].decode("utf8")
        ct = re.sub(r'<Override PartName="/xl/calcChain.xml"[^>]*/>', "", ct)
        parts["[Content_Types].xml"] = ct.encode("utf8")
        rels = parts["xl/_rels/workbook.xml.rels"].decode("utf8")
        rels = re.sub(r'<Relationship [^>]*Target="calcChain.xml"[^>]*/>', "", rels)
        parts["xl/_rels/workbook.xml.rels"] = rels.encode("utf8")
    wb = parts["xl/workbook.xml"].decode("utf8")
    if "<calcPr" in wb:
        if "fullCalcOnLoad" not in wb:
            wb = re.sub(r"<calcPr", '<calcPr fullCalcOnLoad="1"', wb, count=1)
    else:
        wb = wb.replace("</workbook>", '<calcPr fullCalcOnLoad="1"/></workbook>')
    parts["xl/workbook.xml"] = wb.encode("utf8")


def load(path):
    z = zipfile.ZipFile(path)
    infos = z.infolist()
    parts = {i.filename: z.read(i.filename) for i in infos}
    return z, infos, parts


def save(infos, parts, out):
    with zipfile.ZipFile(out, "w") as zo:
        for i in infos:
            if i.filename in parts:
                zi = zipfile.ZipInfo(i.filename, i.date_time)
                zi.compress_type = i.compress_type
                zi.external_attr = i.external_attr
                zo.writestr(zi, parts[i.filename])


def check_ids(sheet, rows, last, need):
    """IDs of real entries are unique; the prepared rows after `last` exist, are empty,
    and their IDs (if any) continue the sequence without clashing."""
    seen, ids = {}, []
    for r, attrs, body in rows:
        if r == 1 or r > last:
            continue
        c = cells_of(body)
        if not has_content(c.get("E")):
            continue
        v = num_value(c.get("A"))
        if v is None:
            print(f"WARNING {sheet}: row {r} has an Amount but no ID (existing data, not changed)", file=sys.stderr)
            continue
        if v in seen:
            raise SystemExit(f"{sheet}: ID {int(v)} used twice (rows {seen[v]} and {r})")
        seen[v] = r
        ids.append(v)
    nxt = max(ids) + 1
    byrow = {r: b for r, a, b in rows}
    for k in range(need):
        r = last + 1 + k
        if r not in byrow:
            raise SystemExit(f"{sheet}: prepared rows used up at row {r}; ask Reem to add rows in Excel")
        c = cells_of(byrow[r])
        if any(has_content(c.get(col)) for col in "EFGHI"):
            raise SystemExit(f"{sheet}: prepared row {r} already has data")
        v = num_value(c.get("A"))
        if v is not None and (v != nxt + k or v in seen):
            raise SystemExit(f"{sheet}: prepared row {r} has ID {int(v)}, expected {int(nxt + k)}")


def last_filled(rows):
    """Row number of the last row whose Amount (E) has content."""
    last = 1
    for r, attrs, body in rows:
        if has_content(cells_of(body).get("E")):
            last = r
    return last


def write(inp, out, rows_json):
    entries = json.load(open(rows_json, encoding="utf8"))
    z, infos, parts = load(inp)
    paths = sheet_paths(z)
    report = []
    for sheet in ("In", "Out"):
        mine = [e for e in entries if e["sheet"] == sheet]
        if not mine:
            continue
        p = paths[sheet]
        xml = parts[p].decode("utf8")
        rows = [(int(m.group(1)), m.group(2), m.group(3)) for m in ROW_RE.finditer(xml)]
        byrow = {r: (a, b) for r, a, b in rows}
        last = last_filled(rows)
        check_ids(sheet, rows, last, len(mine))
        prev_cells = cells_of(byrow[last][1])
        prev_id = num_value(prev_cells.get("A"))
        if prev_id is None:
            raise SystemExit(f"{sheet}: last filled row {last} has no numeric ID")
        for e in mine:
            vals = e["values"]
            bad = set(vals) - ALLOWED[sheet]
            if bad:
                raise SystemExit(f"{sheet}: columns not allowed: {sorted(bad)}")
            missing = [c for c in REQUIRED[sheet] if vals.get(c) in (None, "")]
            if missing:
                raise SystemExit(f"{sheet}: missing required columns {missing}")
            vals = check_values(sheet, vals)
            r = last + 1
            if r not in byrow:
                raise SystemExit(f"{sheet}: no prepared row {r}; stop and ask Reem to add rows")
            attrs, body = byrow[r]
            cells = cells_of(body)
            above = cells_of(byrow[last][1])
            if has_content(cells.get("E")):
                raise SystemExit(f"{sheet}: row {r} Amount not empty")
            want_id = int(prev_id) + 1
            have_id = num_value(cells.get("A"))
            if have_id is not None and int(have_id) != want_id:
                raise SystemExit(f"{sheet}: row {r} prepared ID {have_id} != expected {want_id}")
            merged = dict(DEFAULTS[sheet])
            merged.update(vals)
            merged["A"] = want_id
            for col, val in merged.items():
                if val in (None, ""):
                    continue
                cur = cells.get(col)
                if has_content(cur):
                    if col == "A" or (col in DEFAULTS[sheet] and col not in vals):
                        continue  # keep prepared ID / prepared Status, Type
                    if col not in TEMPLATE_COLS:
                        raise SystemExit(f"{sheet}: cell {col}{r} already has content")
                    # prepared template value (Year, Month, Status, Type): caller's value wins
                style = cell_attr(cur, "s") or cell_attr(above.get(col), "s")
                cells[col] = make_cell(col, r, style, value=val)
            for col, (ftype, f) in FORMULAS[sheet].items():
                if not has_content(cells.get(col)):
                    style = cell_attr(cells.get(col), "s") or cell_attr(above.get(col), "s")
                    cells[col] = make_cell(col, r, style, formula=f, ftype=ftype)
            new_row = rebuild_row(r, attrs, cells)
            old = ROW_RE.search(xml, xml.find(f'<row r="{r}"'))
            xml = xml[: old.start()] + new_row + xml[old.end():]
            byrow[r] = (attrs, new_row[new_row.find(">") + 1: -6])
            report.append({"sheet": sheet, "row": r, "id": want_id})
            last, prev_id = r, want_id
        parts[p] = xml.encode("utf8")
    patch_calc(parts)
    save(infos, parts, out)
    print(json.dumps(report, ensure_ascii=False))


def fill_helper(inp, out):
    z, infos, parts = load(inp)
    paths = sheet_paths(z)
    report = {}
    for sheet, col in HELPER.items():
        p = paths[sheet]
        xml = parts[p].decode("utf8")
        ftype, f = FORMULAS[sheet][col]
        n = 0

        def fix(m):
            nonlocal n
            r, attrs, body = int(m.group(1)), m.group(2), m.group(3)
            cells = cells_of(body)
            if r == 1 or not has_content(cells.get("E")) or has_content(cells.get(col)):
                return m.group(0)
            prev = cells.get(col)
            style = cell_attr(prev, "s")
            cells[col] = make_cell(col, r, style, formula=f, ftype=ftype)
            n += 1
            return rebuild_row(r, attrs, cells)

        xml = ROW_RE.sub(fix, xml)
        parts[p] = xml.encode("utf8")
        report[sheet] = n
    patch_calc(parts)
    save(infos, parts, out)
    print(json.dumps(report))


BANK_COL, ACTUAL_CELL, TOTAL_ROW = "S", "S74", 73


def bank(inp, out, bank_json):
    """Append +amount to the Bank (S) cell of each category row in 'Category Balance'
    and write the real bank balance into S74 (Bank Actual C)."""
    spec = json.load(open(bank_json, encoding="utf8"))
    z, infos, parts = load(inp)
    p = sheet_paths(z)["Category Balance"]
    xml = parts[p].decode("utf8")
    sst = shared_strings(parts)
    rows = {int(m.group(1)): m for m in ROW_RE.finditer(xml)}
    if "Bank Actual C" not in sst or "Bank" not in sst:
        raise SystemExit("Category Balance layout changed: labels not found")
    # labels must still be where we expect
    lab = cells_of(rows[74].group(3)).get("R")
    if not lab or text_of(lab, sst) != "Bank Actual C" or text_of(cells_of(rows[2].group(3)).get("S"), sst) != "Bank":
        raise SystemExit("Category Balance layout changed: R74 / S2 labels not as expected; stop")
    index = {}
    for r, m in rows.items():
        if r < 3 or r >= TOTAL_ROW:
            continue
        c = cells_of(m.group(3))
        a, b = text_of(c.get("A"), sst), text_of(c.get("B"), sst)
        if a:
            index.setdefault((a.strip(), (b or "").strip()), []).append(r)
    edits = {}
    for item in spec.get("add", []):
        key = (item["category"].strip(), (item.get("subcategory") or "").strip())
        hits = index.get(key, [])
        if len(hits) != 1:
            raise SystemExit(f"Category Balance: {len(hits)} rows for {key}; stop and ask Reem")
        amt = item["amount"]
        if not isinstance(amt, (int, float)) or isinstance(amt, bool) or amt == 0:
            raise SystemExit(f"bad amount {amt!r}")
        edits.setdefault(hits[0], []).append(amt)
    for r, amts in edits.items():
        m = rows[r]
        cells = cells_of(m.group(3))
        cur = cells.get(BANK_COL)
        style = cell_attr(cur, "s")
        if cur and 't="shared"' in cur:
            raise SystemExit(f"S{r} is a shared formula; stop")
        add = "".join(f"{a:+g}" for a in amts)
        fm = re.search(r"<f>([^<]*)</f>", cur or "")
        if fm:
            new_f = fm.group(1).replace("&amp;", "&") + add
        elif num_value(cur) is not None:
            new_f = f"{num_value(cur):g}{add}"
        elif not has_content(cur):
            new_f = add.lstrip("+")
        else:
            raise SystemExit(f"S{r} holds text; stop")
        cells[BANK_COL] = f'<c r="S{r}"' + (f' s="{style}"' if style else "") + f"><f>{escape(new_f)}</f></c>"
        new_row = rebuild_row(r, m.group(2), cells)
        xml = xml.replace(m.group(0), new_row, 1)
        rows = {int(mm.group(1)): mm for mm in ROW_RE.finditer(xml)}
    if spec.get("actual") is not None:
        act = spec["actual"]
        if not isinstance(act, (int, float)):
            raise SystemExit("actual must be a number")
        m = rows[74]
        cells = cells_of(m.group(3))
        style = cell_attr(cells.get("S"), "s")
        cells["S"] = make_cell("S", 74, style, value=act)
        xml = xml.replace(m.group(0), rebuild_row(74, m.group(2), cells), 1)
    parts[p] = xml.encode("utf8")
    patch_calc(parts)
    save(infos, parts, out)
    print(json.dumps({"bank_rows": {f"S{r}": a for r, a in edits.items()}, "actual": spec.get("actual")}, ensure_ascii=False))


def shared_strings(parts):
    x = parts.get("xl/sharedStrings.xml", b"").decode("utf8")
    out = []
    for si in re.findall(r"<si>(.*?)</si>", x, re.S):
        out.append("".join(re.findall(r"<t[^>]*>([^<]*)</t>", si)))
    return out


def text_of(cell, sst):
    if not cell:
        return None
    if ' t="s"' in cell:
        v = re.search(r"<v>(\d+)</v>", cell)
        return sst[int(v.group(1))] if v else None
    t = re.search(r"<t[^>]*>([^<]*)</t>", cell)
    if t:
        return t.group(1)
    v = re.search(r"<v>([^<]*)</v>", cell)
    return v.group(1) if v else None


def verify(backup, new):
    za, zb = zipfile.ZipFile(backup), zipfile.ZipFile(new)
    a = {i.filename: za.read(i.filename) for i in za.infolist()}
    b = {i.filename: zb.read(i.filename) for i in zb.infolist()}
    allowed_change = {"xl/workbook.xml", "[Content_Types].xml", "xl/_rels/workbook.xml.rels"}
    sheets = set(sheet_paths(zb).values())
    problems = []
    for name in a:
        if name not in b:
            if name != "xl/calcChain.xml":
                problems.append(f"part removed: {name}")
            continue
        if a[name] != b[name] and name not in allowed_change and name not in sheets:
            problems.append(f"part changed: {name}")
    for name in b:
        if name not in a:
            problems.append(f"part added: {name}")
    import xml.dom.minidom as _m
    for name in b:
        if name.endswith(".xml") or name.endswith(".rels"):
            try:
                _m.parseString(b[name])
            except Exception as e:
                problems.append(f"XML does not parse: {name}: {e}")
    norm = lambda t: re.sub(r"<calcPr[^>]*/>", "", t)
    if norm(a["xl/workbook.xml"].decode("utf8")) != norm(b["xl/workbook.xml"].decode("utf8")):
        problems.append("workbook.xml changed outside <calcPr>")
    for n_, pat in [("[Content_Types].xml", r'<Override PartName="/xl/calcChain.xml"[^>]*/>'),
                    ("xl/_rels/workbook.xml.rels", r'<Relationship [^>]*Target="calcChain.xml"[^>]*/>')]:
        if re.sub(pat, "", a[n_].decode("utf8")) != b[n_].decode("utf8"):
            problems.append(f"{n_} changed beyond calcChain removal")
    tags = ["<dataValidation ", "<x14:dataValidation ", "<conditionalFormatting", "<autoFilter",
            "<extLst", "<mergeCell ", "<legacyDrawing", "<hyperlink "]
    changed_cells = {}
    for p in sheets:
        sa, sb = a[p].decode("utf8"), b[p].decode("utf8")
        for t in tags:
            if sa.count(t) != sb.count(t):
                problems.append(f"{p}: count of {t} {sa.count(t)} -> {sb.count(t)}")
        if sa.count("<row ") != sb.count("<row "):
            problems.append(f"{p}: row count {sa.count('<row ')} -> {sb.count('<row ')}")
        head_a, head_b = sa.split("<sheetData", 1)[0], sb.split("<sheetData", 1)[0]
        tail_a, tail_b = sa.split("</sheetData>", 1)[1], sb.split("</sheetData>", 1)[1]
        if head_a != head_b or tail_a != tail_b:
            problems.append(f"{p}: XML outside sheetData changed")
        for m in ROW_RE.finditer(sb):
            refs = [(c.group(1), c.group(2)) for c in CELL_RE.finditer(m.group(3) or "")]
            if any(rn != m.group(1) for _, rn in refs):
                problems.append(f"{p}: row {m.group(1)} holds a cell of another row")
            cols = [col_num(c) for c, _ in refs]
            if cols != sorted(set(cols)):
                problems.append(f"{p}: row {m.group(1)} cells duplicated or out of order")
        ca = {m.group(1) + m.group(2): m.group(0) for m in CELL_RE.finditer(sa)}
        cb = {m.group(1) + m.group(2): m.group(0) for m in CELL_RE.finditer(sb)}
        diff = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k))
        if diff:
            changed_cells[p] = diff
    print(json.dumps({"ok": not problems, "problems": problems, "changed_cells": changed_cells}, ensure_ascii=False))
    return 0 if not problems else 1


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "write":
        write(*sys.argv[2:5])
    elif cmd == "fill-helper":
        fill_helper(*sys.argv[2:4])
    elif cmd == "bank":
        bank(*sys.argv[2:5])
    elif cmd == "verify":
        sys.exit(verify(*sys.argv[2:4]))
    else:
        raise SystemExit(__doc__)
