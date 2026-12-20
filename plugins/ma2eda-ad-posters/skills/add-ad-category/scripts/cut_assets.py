#!/usr/bin/env python3
"""Cut image pieces for a new category from an old flat template (or any image).

Subcommands
  grid    <image> <out.png>                 overlay a coordinate grid (every 50 px) to read crop boxes
  photo   <image> <x0> <y0> <x1> <y1> <out.jpg>
          crop the header photo as-is (JPEG). Take only the photo, never baked-in text.
  key     <image> <x0> <y0> <x1> <y1> <out.png> [--bg R,G,B] [--thr 70] [--clear x0,y0,x1,y1 ...]
          crop a decoration/icon and remove the plain page background -> transparent PNG.
          --bg defaults to the median colour of the image border of the crop.
          --clear zeroes alpha in boxes (crop-relative) to drop stray bits (text, border lines).
  strokes <image> <x0> <y0> <x1> <y1> <out.png> <#hex> [--lo 45] [--hi 90]
          keep only the saturated line strokes of an icon (drops soft blobs / pale circles behind
          it) and paint them in one solid colour (use the category primary) -> transparent PNG.
  colors  <image> <x,y> [<x,y> ...]          print pixel colours (hex) to sample the palette
  preview <png> <out.png>                    composite a transparent PNG on dark grey to check the cut
"""
import sys
import numpy as np
from PIL import Image, ImageDraw


def grid(src, out):
    im = Image.open(src).convert("RGB"); d = ImageDraw.Draw(im)
    w, h = im.size
    for x in range(0, w, 50):
        d.line([(x, 0), (x, h)], fill=(255, 0, 0) if x % 100 == 0 else (255, 160, 160), width=1)
        if x % 100 == 0: d.text((x + 2, 2), str(x), fill=(200, 0, 0))
    for y in range(0, h, 50):
        d.line([(0, y), (w, y)], fill=(0, 0, 255) if y % 100 == 0 else (160, 160, 255), width=1)
        if y % 100 == 0: d.text((2, y + 2), str(y), fill=(0, 0, 200))
    im.save(out); print(out, im.size)


def photo(src, x0, y0, x1, y1, out):
    im = Image.open(src).convert("RGB").crop((x0, y0, x1, y1))
    im.save(out, quality=88); print(out, im.size)


def key(src, x0, y0, x1, y1, out, bg=None, thr=70, clears=()):
    a = np.asarray(Image.open(src).convert("RGB").crop((x0, y0, x1, y1))).astype(np.float32)
    if bg is None:
        border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
        bg = np.median(border, axis=0)
    bg = np.array(bg, np.float32)
    d = np.sqrt(((a - bg) ** 2).sum(-1))
    al = np.clip((d - 8) / thr, 0, 1)
    for (cx0, cy0, cx1, cy1) in clears:
        al[cy0:cy1, cx0:cx1] = 0
    col = np.clip((a - bg * (1 - al[..., None])) / np.maximum(al, 1e-3)[..., None], 0, 255)
    Image.fromarray(np.dstack([col, al * 255]).astype(np.uint8), "RGBA").save(out, optimize=True)
    print(out, (x1 - x0, y1 - y0), "bg", bg.astype(int).tolist())


def strokes(src, x0, y0, x1, y1, out, hexcol, lo=45, hi=90):
    a = np.asarray(Image.open(src).convert("RGB").crop((x0, y0, x1, y1))).astype(np.float32)
    ch = a.max(-1) - a.min(-1)
    al = np.clip((ch - lo) / (hi - lo), 0, 1)
    h = hexcol.lstrip('#'); rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    col = np.zeros_like(a); col[...] = rgb
    Image.fromarray(np.dstack([col, al * 255]).astype(np.uint8), "RGBA").save(out, optimize=True)
    print(out, (x1 - x0, y1 - y0))


def colors(src, pts):
    im = Image.open(src).convert("RGB")
    for p in pts:
        x, y = map(int, p.split(","))
        r, g, b = im.getpixel((x, y)); print(f"{x},{y}  #{r:02x}{g:02x}{b:02x}  ({r},{g},{b})")


def preview(src, out):
    i = Image.open(src).convert("RGBA"); c = Image.new("RGBA", i.size, (60, 60, 60, 255))
    c.alpha_composite(i); c.convert("RGB").save(out); print(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(1)
    cmd = a.pop(0)
    if cmd == "grid": grid(a[0], a[1])
    elif cmd == "photo": photo(a[0], *map(int, a[1:5]), a[5])
    elif cmd == "key":
        bg, thr, clears, rest = None, 70, [], a[6:]
        i = 0
        while i < len(rest):
            if rest[i] == "--bg": bg = list(map(float, rest[i + 1].split(","))); i += 2
            elif rest[i] == "--thr": thr = float(rest[i + 1]); i += 2
            elif rest[i] == "--clear":
                i += 1
                while i < len(rest) and not rest[i].startswith("--"):
                    clears.append(tuple(map(int, rest[i].split(",")))); i += 1
            else: i += 1
        key(a[0], *map(int, a[1:5]), a[5], bg, thr, clears)
    elif cmd == "strokes":
        lo = float(a[a.index("--lo") + 1]) if "--lo" in a else 45
        hi = float(a[a.index("--hi") + 1]) if "--hi" in a else 90
        strokes(a[0], *map(int, a[1:5]), a[5], a[6], lo, hi)
    elif cmd == "colors": colors(a[0], a[1:])
    elif cmd == "preview": preview(a[0], a[1])
    else: print(__doc__); sys.exit(1)
