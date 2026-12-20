#!/usr/bin/env python3
"""
Diagram builders that size boxes to their text.

Import these instead of hand-writing SVG:

    import sys; sys.path.insert(0, "scripts")
    from diagram import chain, anatomy, stack, fanout, growing, svg

**Why this exists.** Hand-rolled diagrams divide the width evenly between
nodes, which silently breaks the moment one label is longer than the others:
"Generation settings" spilled out of its box while "Input" sat in a box three
times wider than it needed. Nothing in the render pipeline catches that — the
PNG renders, the PDF renders, and the overflow is only visible to a human
looking closely.

Every builder here measures each label, gives each box the width its text
actually needs plus padding, and raises if the result cannot fit the canvas.
Run `python3 diagram.py --selftest` to check the measurements still hold.

Widths come from a per-character table for Manrope, which is what all SVG text
in these layouts uses. It is an approximation, deliberately generous: a label
that measures 2% wide is padded, not clipped.
"""
import sys

GREY = "#8A8790"
TEXT = "#D9D7DD"
RED = "#E60000"
PURPLE = "#8B3D9B"
NODE_FILL = "rgba(255,255,255,0.05)"

# Manrope advance widths as a fraction of font-size, by character class.
# Measured from rendered text, rounded up.
_WIDE = set("MW@%")
_NARROW = set("iljtIf.,:;'!|()[]{}-")
_DIGIT = set("0123456789")


def text_width(s: str, size: float, weight: str = "600") -> float:
    """Approximate rendered width of `s` at `size` px in Manrope."""
    w = 0.0
    for ch in s:
        if ch == " ":
            w += 0.26
        elif ch in _WIDE:
            w += 0.90
        elif ch in _NARROW:
            w += 0.30
        elif ch in _DIGIT:
            w += 0.58
        elif ch.isupper():
            w += 0.66
        else:
            w += 0.55
    if weight in ("600", "700", "bold"):
        w *= 1.04
    return w * size


def label(cx, y, text, size=20, fill=TEXT, weight="600"):
    return (f'<text x="{cx}" y="{y}" font-family="Manrope" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="middle">{text}</text>')


def box(x, y, w, h, stroke=GREY, r=10, fill=NODE_FILL):
    return (f'<rect x="{round(x,1)}" y="{round(y,1)}" width="{round(w,1)}" '
            f'height="{round(h,1)}" rx="{r}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="1.5"/>')


def arrow(x1, x2, y, stroke=GREY):
    return (f'<line x1="{round(x1,1)}" y1="{y}" x2="{round(x2-8,1)}" y2="{y}" '
            f'stroke="{stroke}" stroke-width="1.8"/>'
            f'<path d="M{round(x2-9,1)},{y-5} L{round(x2,1)},{y} '
            f'L{round(x2-9,1)},{y+5} Z" fill="{stroke}"/>')


def svg(body, w, h):
    return f'<svg viewBox="0 0 {round(w)} {round(h)}">{body}</svg>'


def chain(nodes, total=880, gap=26, top=14, h=76, size=20, accents=None,
          pad=30, min_w=96):
    """Left-to-right boxes, each sized to its own label.

    `nodes` items are a string, or a (line1, line2) tuple for a two-line label.
    Raises if the row cannot fit `total` — shorten a label or drop a node
    rather than letting text escape its box.
    """
    accents = accents or {}
    widths = []
    for n in nodes:
        if isinstance(n, tuple):
            need = max(text_width(part, size) for part in n)
        else:
            need = text_width(n, size)
        widths.append(max(min_w, need + pad * 2))

    span = sum(widths) + gap * (len(nodes) - 1)
    if span > total:
        # Shrink the gaps first; only then report failure.
        tight = max(14, (total - sum(widths)) / max(1, len(nodes) - 1))
        if sum(widths) + tight * (len(nodes) - 1) > total:
            longest = max(nodes, key=lambda n: text_width(
                n if isinstance(n, str) else max(n, key=len), size))
            raise ValueError(
                f"chain needs {round(span)}px but only {total}px is available. "
                f"Longest label: {longest!r}. Shorten it, split it over two "
                f"lines as a tuple, or use fewer nodes."
            )
        gap = tight
        span = sum(widths) + gap * (len(nodes) - 1)

    parts, x, mid = [], 0.0, top + h / 2
    for i, n in enumerate(nodes):
        w = widths[i]
        parts.append(box(x, top, w, h, accents.get(i, GREY)))
        cx = round(x + w / 2, 1)
        if isinstance(n, tuple):
            parts.append(label(cx, round(mid - size * 0.18, 1), n[0], size))
            parts.append(label(cx, round(mid + size * 1.02, 1), n[1], size))
        else:
            parts.append(label(cx, round(mid + size * 0.36, 1), n, size))
        if i < len(nodes) - 1:
            parts.append(arrow(x + w + 5, x + w + gap - 5, round(mid, 1)))
        x += w + gap
    return "".join(parts), span, top + h


def anatomy(centre, parts, total=890, accent=PURPLE, size=21, centre_size=28):
    """A central element with four labelled satellites on dotted leaders."""
    if len(parts) != 4:
        raise ValueError(f"anatomy takes exactly 4 parts, got {len(parts)}")
    sat_w = max(max(text_width(p, size) for p in parts) + 56, 200)
    c_w = max(text_width(centre, centre_size) + 70, 200)
    if sat_w * 2 + c_w + 60 > total:
        raise ValueError(
            f"anatomy needs {round(sat_w*2+c_w+60)}px but only {total}px is "
            f"available. Shorten the longest of: {parts!r}"
        )
    cx0 = (total - c_w) / 2
    out = [box(cx0, 96, c_w, 66, accent, 14, "rgba(139,61,155,0.12)"),
           label(cx0 + c_w / 2, 140, centre, centre_size)]
    rows = [(0, 14, "right"), (0, 196, "right"),
            (total - sat_w, 14, "left"), (total - sat_w, 196, "left")]
    for i, (sx, sy, side) in enumerate(rows):
        out.append(box(sx, sy, sat_w, 52, GREY, 10))
        out.append(label(sx + sat_w / 2, sy + 33, parts[i], size))
        edge = sx + sat_w if side == "right" else sx
        target = cx0 if side == "right" else cx0 + c_w
        ey = 114 if sy < 100 else 150
        midx = (edge + target) / 2
        out.append(f'<path d="M{round(edge,1)},{sy+26} L{round(midx,1)},{sy+26} '
                   f'L{round(midx,1)},{ey} L{round(target,1)},{ey}" fill="none" '
                   f'stroke="{GREY}" stroke-width="1.3" stroke-dasharray="4 4"/>')
        bx = edge + (17 if side == "right" else -17)
        out.append(f'<circle cx="{round(bx,1)}" cy="{sy+26}" r="13" fill="{accent}"/>')
        out.append(label(bx, sy + 32, str(i + 1), 16, "#fff", "700"))
    return svg("".join(out), total, 262)


def stack(rows, total=400, tone="red", size=17):
    """Disconnected bars — the 'separate narrow systems' shape."""
    fill = "rgba(230,0,0,0.07)" if tone == "red" else "rgba(139,61,155,0.10)"
    stroke = "rgba(230,0,0,0.4)" if tone == "red" else "rgba(139,61,155,0.5)"
    h, gapy = 30, 8
    out = []
    for i, t in enumerate(rows):
        if text_width(t, size) + 20 > total:
            raise ValueError(f"stack row too wide for {total}px: {t!r}")
        y = i * (h + gapy)
        out.append(f'<rect x="0" y="{y}" width="{total}" height="{h}" rx="7" '
                   f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')
        out.append(label(total / 2, y + h * 0.66, t, size))
    return svg("".join(out), total, len(rows) * (h + gapy) - gapy)


def fanout(centre, rows, total=400, size=17):
    """One box feeding several outputs — structurally the opposite of stack."""
    h, gapy = 30, 8
    height = len(rows) * (h + gapy) - gapy
    c_w = max(text_width(centre, size) + 36, 110)
    r_w = max(max(text_width(r, size) for r in rows) + 30, 150)
    if c_w + 40 + r_w > total:
        raise ValueError(f"fanout needs {round(c_w+40+r_w)}px, have {total}px")
    rx = total - r_w
    mid = height / 2
    out = [box(0, mid - h / 2, c_w, h, PURPLE), label(c_w / 2, mid + h * 0.16, centre, size),
           f'<path d="M{round(c_w+2,1)},{round(mid,1)} L{round(c_w+20,1)},{round(mid,1)}" '
           f'fill="none" stroke="{GREY}" stroke-width="1.6"/>']
    for i, t in enumerate(rows):
        y = i * (h + gapy)
        out.append(f'<path d="M{round(c_w+20,1)},{round(mid,1)} '
                   f'L{round(c_w+20,1)},{y+h/2} L{round(rx-2,1)},{y+h/2}" fill="none" '
                   f'stroke="{GREY}" stroke-width="1.6"/>')
        out.append(f'<rect x="{round(rx,1)}" y="{y}" width="{round(r_w,1)}" height="{h}" '
                   f'rx="7" fill="rgba(139,61,155,0.10)" stroke="rgba(139,61,155,0.5)" '
                   f'stroke-width="1.3"/>')
        out.append(label(rx + r_w / 2, y + h * 0.66, t, size))
    return svg("".join(out), total, height)


def growing(rows=3, total=880, size=20, row_word="Request", item_word="Message",
            answer_word=None):
    """Requests that grow: each request resends the history, then adds the new
    message (red). With answer_word="Answer", the history holds each earlier
    message and its answer, so request 3 is M1, A1, M2, A2, M3. Items sent
    again are purple. Shows how a chat resends its history."""
    h, gapy, gapx = 52, 14, 10

    def items(k):
        out = []
        for j in range(1, k):
            out.append(f"{item_word} {j}")
            if answer_word:
                out.append(f"{answer_word} {j}")
        return out + [f"{item_word} {k}"]

    width = max(len(items(k)) for k in range(1, rows + 1))
    lab_w = text_width(f"{row_word} {rows}", size) + 22
    item_w = (total - lab_w - gapx * width) / width
    need = max(text_width(t, size) for k in range(1, rows + 1) for t in items(k)) + 16
    if item_w < need:
        raise ValueError(f"growing: items need {round(need)}px, have {round(item_w)}px")
    out = []
    for k in range(1, rows + 1):
        y = (k - 1) * (h + gapy)
        out.append(f'<text x="0" y="{y + h * 0.62}" font-family="Manrope" font-size="{size}" '
                   f'font-weight="700" fill="#FFFFFF">{row_word} {k}</text>')
        row = items(k)
        for j, t in enumerate(row):
            x = lab_w + j * (item_w + gapx)
            new = j == len(row) - 1
            out.append(box(x, y, item_w, h, RED if new else PURPLE,
                           fill="rgba(230,0,0,0.12)" if new else "rgba(139,61,155,0.14)"))
            out.append(label(x + item_w / 2, y + h * 0.62, t, size, "#FFFFFF" if new else TEXT))
    return svg("".join(out), total, rows * (h + gapy) - gapy)


def _selftest() -> int:
    bad = 0
    body, span, bot = chain(["Input", "The model", "Generation settings",
                             "Likely next tokens"], total=880)
    if span > 880:
        print(f"FAIL chain span {span} > 880"); bad += 1
    else:
        print(f"ok   chain fits: {round(span)}/880px, height {round(bot)}")
    try:
        chain(["An extremely long label that cannot possibly fit here",
               "another one just as long", "and a third"], total=880)
        print("FAIL oversized chain did not raise"); bad += 1
    except ValueError:
        print("ok   oversized chain raises")
    anatomy("Model", ["Application", "Tokenizer", "Context window",
                      "Generation settings"])
    print("ok   anatomy builds")
    stack(["Rules engine", "Classifier", "Template system"])
    fanout("LLM", ["Route tickets", "Tag messages", "Write replies"])
    print("ok   stack + fanout build")
    return bad


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(1 if _selftest() else 0)
    print(__doc__)
