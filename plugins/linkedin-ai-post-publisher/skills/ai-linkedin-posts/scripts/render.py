#!/usr/bin/env python3
"""
Render an AI LinkedIn post image from a layout template + content JSON.

Usage:
    python3 render.py content.json [-o /mnt/user-data/outputs/post.png] [--preview]

content.json must contain "layout" (1-6) plus the placeholder values that
layout needs. Any {{PLACEHOLDER}} left unfilled raises an error rather than
shipping a broken image.

--preview delivers a 540x675 slide: the page is always rendered at the full
1080x1350 canvas and then downscaled, because wkhtmltoimage cannot scale a
fixed-width layout down (--width below the canvas width is ignored, --height
crops the canvas instead of fitting it, and --zoom does not move the fixed
1080px shell). Use --preview for the slides that go into a design contact
sheet; re-render the chosen design without it before uploading.
"""
import json
import subprocess
import sys
import re
import shutil
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "templates"

CANVAS = 1080      # width; the layouts are a fixed 1080px shell, never render narrower
CANVAS_H = 1350    # height: 4:5 portrait, the mobile-first LinkedIn carousel size
PREVIEW = 540      # preview width, reached by downscaling the full render
PREVIEW_H = 675    # preview height, same 4:5

# The gradient headline span silently loses its wrapped fragment in
# wkhtmltoimage's WebKit, so an over-long headline renders with a word missing.
# The ceiling dropped from 31 to 27 when the headline grew 54px -> 60px for
# mobile legibility; re-measure it if the type scale changes again.
HEADLINE_MAX_CHARS = 27

# Blocks removed wholesale when their value is missing or blank, so a slide
# never carries an empty card or an invented line written only to fill a slot.
OPTIONAL_BLOCKS = {
    "catch": r'\s*<div class="catch">.*?</div>',
    "takeaway": r'\s*<div class="takeaway">.*?</div>',
}

LAYOUTS = {
    1: "layout-1-pipeline.html",
    2: "layout-2-comparison.html",
    3: "layout-3-analogy.html",
    4: "layout-4-artifact.html",
    5: "layout-5-anatomy.html",
    6: "layout-6-myth.html",
}


def check_headline(value: str) -> None:
    text = re.sub(r"<[^>]+>", "", str(value))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > HEADLINE_MAX_CHARS:
        raise SystemExit(
            f"headline is {len(text)} characters, ceiling is {HEADLINE_MAX_CHARS}: "
            f"{text!r}\nIt would wrap, and the wrapped words would vanish from the "
            f"image. Shorten it."
        )


def build_html(content: dict) -> str:
    layout = int(content["layout"])
    if layout not in LAYOUTS:
        raise SystemExit(f"layout must be 1-6, got {layout}")

    check_headline(content.get("headline", ""))

    html = (TEMPLATES / LAYOUTS[layout]).read_text(encoding="utf-8")

    # `catch` and `takeaway` are optional. A slide that has no genuine failure
    # mode should not carry an invented one just to fill the slot — that is the
    # same pressure that produces invented diagram labels. Drop the whole block
    # when the value is absent or blank, rather than rendering an empty card.
    for opt, pattern in OPTIONAL_BLOCKS.items():
        if not str(content.get(opt, "")).strip():
            html = re.sub(pattern, "", html, flags=re.S)

    # Layout 2 colours card A red and card B purple. tones="swap" makes card A
    # purple and card B red, so "Pros | Cons" can keep that order with cons red.
    if layout == 2 and content.get("tones") == "swap":
        html = html.replace("</style>", ".col-a{border-color:rgba(139,61,155,.5)}.tag-a{background:#8B3D9B}"
                            ".col-b{border-color:rgba(230,0,0,.35)}.tag-b{background:#E60000}</style>", 1)

    for key, value in content.items():
        if key in ("layout", "tones"):
            continue
        html = html.replace("{{%s}}" % key.upper(), str(value))

    missing = re.findall(r"\{\{([A-Z_]+)\}\}", html)
    if missing:
        raise SystemExit(
            f"layout {layout} still needs: {', '.join(sorted(set(missing)))}"
        )
    return html


def render(content: dict, out_path: Path, preview: bool = False) -> Path:
    if shutil.which("wkhtmltoimage") is None:
        raise SystemExit("wkhtmltoimage not found in PATH")

    work = TEMPLATES / "_render.tmp.html"   # sits beside _base.css so relative paths resolve
    work.write_text(build_html(content), encoding="utf-8")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Always shoot the full canvas. The layouts are a fixed 1080px shell, so
    # wkhtmltoimage will not scale them down: --width smaller than the shell is
    # ignored, --zoom leaves the shell where it is, and --height simply crops
    # the canvas to that many pixels. A preview asked for that way came back
    # 1080x540 — the top half of the slide, headline only. Downscaling after
    # the render is the only thing that actually fits the whole slide.
    cmd = [
        "wkhtmltoimage",
        "--enable-local-file-access",
        "--width", str(CANVAS),
        "--height", str(CANVAS_H),
        "--quality", "94",
        "--format", "png",
        str(work), str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    work.unlink(missing_ok=True)

    if proc.returncode != 0 or not out_path.exists():
        raise SystemExit(f"render failed:\n{proc.stderr}")

    # wkhtmltoimage emits a ~4.5MB PNG for a 1080x1350 canvas. Re-encoding with
    # PIL drops it to ~200KB with no visible loss, and the same pass is what
    # resizes a preview down to 540x540.
    if Image is not None:
        try:
            img = Image.open(out_path).convert("RGB")
            if preview:
                img = img.resize((PREVIEW, PREVIEW_H), Image.LANCZOS)
            img.save(out_path, "PNG", optimize=True)
        except Exception as exc:                      # never fail the render over this
            print(f"note: could not optimize PNG ({exc})")
    elif preview:
        # Pillow is what does the downscale; without it the slide stays full
        # size. It is still a whole, correct slide, and the contact sheet caps
        # every slide at 540px wide in CSS, so the sheet looks the same.
        print("note: Pillow not installed — preview slide left at full size")

    return out_path


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)

    content = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))

    out = Path("/mnt/user-data/outputs/ai-post.png")
    if "-o" in sys.argv:
        out = Path(sys.argv[sys.argv.index("-o") + 1])

    result = render(content, out, preview="--preview" in sys.argv)
    dims = ""
    if Image is not None:
        try:
            w, h = Image.open(result).size
            dims = f"{w}x{h}, "
        except Exception:
            pass
    # Dimensions are printed so a square slide that came out cropped is
    # obvious in the log instead of being spotted only in the sheet.
    print(f"rendered: {result}  ({dims}{result.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
