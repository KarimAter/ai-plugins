#!/usr/bin/env python3
"""
Build the LinkedIn carousel as a TRUE VECTOR PDF.

    python3 build_pdf.py d2-1.json d2-2.json d2-3.json \
        -o /mnt/user-data/outputs/post.pdf --title "LLM Fundamentals"

LinkedIn renders a PDF as a swipeable document post: pages show whole, nothing
is cropped, and the reader stays in the feed. Attaching the same slides as
separate images instead gets them tiled and centre-cropped — the first and
last words of a headline disappear.

**Never build this PDF out of the PNGs.** A PDF of pasted PNGs contains no
fonts: every letter is a grid of pixels that LinkedIn re-compresses at each
zoom level, which is what makes a carousel look soft on a phone. Measured on
this deck: 1,033 KB of raster with 0 embedded fonts, against 217 KB of vector
with the real families embedded.

**Rendered with Chromium, not wkhtmltopdf.** wkhtmltopdf rasterises every
glyph drawn with a `@font-face` font (TTF or WOFF2 alike — it loads the face
for display but cannot embed it), and its page box does not line up with the
fixed 1080px shell, so pages come out undersized on a larger sheet. Chromium's
print-to-PDF embeds the bundled woff2 faces as subsetted vector fonts and
takes an exact pixel page size. Inline SVG diagrams stay vector through it too.

Verify any build with `pdffonts`: Manrope and Space Grotesk must be listed. An
empty table means the pages are raster and the build has silently regressed.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import build_html, TEMPLATES, CANVAS, CANVAS_H   # noqa: E402

# background-clip:text draws the gradient as a clipped box, and PDF viewers
# (poppler, MuPDF, LinkedIn's converter) show a hairline of that box around
# the highlighted words. So in the PDF each highlighted letter gets its own
# solid colour, sampled from the same gradient by its position. It looks the
# same, stays vector, and has no clip box at all.
HL_SOLID_JS = """
() => {
  const a = [0xE6, 0x00, 0x00], b = [0x8B, 0x3D, 0x9B];
  document.querySelectorAll('h1 .hl').forEach(hl => {
    const text = hl.textContent;
    hl.textContent = '';
    const spans = [...text].map(ch => {
      const s = document.createElement('span');
      s.textContent = ch;
      hl.appendChild(s);
      return s;
    });
    hl.style.background = 'none';
    hl.style.webkitBackgroundClip = 'border-box';
    hl.style.backgroundClip = 'border-box';
    hl.style.webkitTextFillColor = 'currentColor';
    const box = hl.getBoundingClientRect();
    spans.forEach(s => {
      const r = s.getBoundingClientRect();
      const t = Math.min(1, Math.max(0, (r.left + r.width / 2 - box.left) / (box.width || 1)));
      const c = a.map((v, i) => Math.round(v + (b[i] - v) * t));
      s.style.color = 'rgb(' + c.join(',') + ')';
      s.style.webkitTextFillColor = 'rgb(' + c.join(',') + ')';
    });
  });
}
"""


def render_pages(slides, out_pdf: Path, height_px: int, title: str) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit(
            "playwright missing: pip install playwright --break-system-packages\n"
            "(Chromium itself is already installed; do not run `playwright install`.)"
        )

    work = TEMPLATES / "_pdf.tmp.html"
    parts = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": CANVAS, "height": height_px})
        for i, src in enumerate(slides, start=1):
            content = json.loads(Path(src).read_text(encoding="utf-8"))
            html = build_html(content)
            work.write_text(html, encoding="utf-8")
            page.goto(work.resolve().as_uri())
            page.wait_for_timeout(600)          # let the bundled fonts settle
            page.evaluate(HL_SOLID_JS)
            part = out_pdf.parent / f"_page-{i}.pdf"
            page.pdf(
                path=str(part),
                width=f"{CANVAS}px",
                height=f"{height_px}px",
                margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
                print_background=True,
                scale=1,
            )
            parts.append(part)
            print(f"  page {i}: {Path(src).name} -> layout {content['layout']}")
        browser.close()
    work.unlink(missing_ok=True)

    if len(parts) == 1:
        shutil.copy(parts[0], out_pdf)
    else:
        merge = ["qpdf", "--empty", "--pages"] + [str(p) for p in parts] + ["--", str(out_pdf)]
        proc = subprocess.run(merge, capture_output=True, text=True)
        if proc.returncode not in (0, 3) or not out_pdf.exists():
            raise SystemExit(f"qpdf merge failed:\n{proc.stderr}")

    if title:
        # LinkedIn shows the document title over page 1; without it the file
        # name is used, which is rarely what a reader should see.
        try:
            from pypdf import PdfReader, PdfWriter
            reader, writer = PdfReader(str(out_pdf)), PdfWriter()
            for pg in reader.pages:
                writer.add_page(pg)
            writer.add_metadata({"/Title": title})
            tmp = out_pdf.with_suffix(".titled.pdf")
            with open(tmp, "wb") as fh:
                writer.write(fh)
            shutil.move(str(tmp), str(out_pdf))
        except ImportError:
            print("  note: pypdf missing — title not embedded")

    for p in parts:
        p.unlink(missing_ok=True)
    return len(parts)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slides", nargs="+", help="content JSONs, in slot order")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--title", default="",
                    help="document title LinkedIn shows over page 1")
    ap.add_argument("--height", type=int, default=CANVAS_H,
                    help=f"page height in px (default {CANVAS_H}, the 4:5 portrait canvas)")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = render_pages(args.slides, out, args.height, args.title)

    fonts = subprocess.run(["pdffonts", str(out)], capture_output=True, text=True)
    rows = [l for l in fonts.stdout.splitlines()[2:] if l.strip()]
    families = sorted({r.split()[0].split("+")[-1] for r in rows})

    print(f"\npdf: {out}  ({n} pages, {out.stat().st_size:,} bytes)")
    print(f"  page size : {CANVAS}x{args.height} px")
    if args.height != CANVAS_H:
        print(f"  WARNING   : canvas is {CANVAS}x{CANVAS_H}; pages will be cropped or padded")
    print(f"  fonts     : {len(rows)} embedded — {', '.join(families) or 'NONE'}")

    if not rows:
        raise SystemExit(
            "NO EMBEDDED FONTS — the pages are raster, not vector. Do not ship "
            "this; the text will look soft on a phone."
        )
    if not any("Manrope" in f for f in families):
        raise SystemExit(
            f"Manrope is not embedded (got: {', '.join(families)}). The pages "
            "rendered in a fallback typeface."
        )

    text = subprocess.run(["pdftotext", str(out), "-"], capture_output=True, text=True)
    words = len(text.stdout.split())
    print(f"  selectable: {words} words extracted")
    if words < 20:
        raise SystemExit("almost no extractable text — the pages are still raster.")


if __name__ == "__main__":
    main()
