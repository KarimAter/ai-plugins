#!/usr/bin/env python3
"""
Composite a design's slides into ONE contact-sheet PNG.

Usage:
    python3 contact_sheet.py slide-1.png slide-2.png \
        -o /mnt/user-data/outputs/design-2.png \
        --title "Design 2 — Pipeline + Myth" \
        --subtitle "2 slides · swipe order left to right"

Design options are always shown as a single image. Never deliver the
individual slides — the whole carousel is judged at once, in reading order.
"""
import html
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "templates"

SLIDE_W = 540
SLIDE_H = 675          # 4:5 portrait, matching render.py's preview
GAP = 24
PAD = 40


def build_html(slides: list, title: str, subtitle: str) -> tuple:
    tmpl = (TEMPLATES / "contact-sheet.html").read_text(encoding="utf-8")

    total = len(slides)
    figures = []
    for i, path in enumerate(slides, start=1):
        figures.append(
            '<div class="slide"><img src="%s"><div class="cap">Slide %d of %d</div></div>'
            % (path.resolve().as_uri(), i, total)
        )

    width = PAD * 2 + total * SLIDE_W + (total - 1) * GAP
    out = tmpl.replace("{{SHEETWIDTH}}", str(width))
    out = out.replace("{{TITLE}}", html.escape(title))
    out = out.replace("{{SUBTITLE}}", html.escape(subtitle))
    out = out.replace("{{SLIDES}}", "".join(figures))
    return out, width


def main() -> None:
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)

    def take(flag, default):
        if flag in args:
            i = args.index(flag)
            value = args[i + 1]
            del args[i : i + 2]
            return value
        return default

    out_path = Path(take("-o", "/mnt/user-data/outputs/design.png"))
    title = take("--title", "Design")
    subtitle = take("--subtitle", "")

    slides = [Path(a) for a in args]
    if not slides:
        raise SystemExit("no slide images given")
    for slide in slides:
        if not slide.exists():
            raise SystemExit(f"slide not found: {slide}")

    if shutil.which("wkhtmltoimage") is None:
        raise SystemExit("wkhtmltoimage not found in PATH")

    markup, width = build_html(slides, title, subtitle)
    work = TEMPLATES / "_sheet.tmp.html"   # sits beside _base.css so fonts resolve
    work.write_text(markup, encoding="utf-8")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "wkhtmltoimage",
        "--enable-local-file-access",
        "--width", str(width),
        "--quality", "94",
        "--format", "png",
        str(work), str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    work.unlink(missing_ok=True)

    if proc.returncode != 0 or not out_path.exists():
        raise SystemExit(f"contact sheet failed:\n{proc.stderr}")

    if Image is not None:
        try:
            Image.open(out_path).convert("RGB").save(out_path, "PNG", optimize=True)
        except Exception as exc:                      # never fail the sheet over this
            print(f"note: could not optimize PNG ({exc})")

    print(f"sheet: {out_path}  ({len(slides)} slides, {out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
