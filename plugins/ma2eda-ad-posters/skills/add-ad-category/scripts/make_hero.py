#!/usr/bin/env python3
"""Make the full-width hero image for a category header (no text in it).

clean   <template.png> <header_end_y> <x0,y0,x1,y1> <out.jpg> [--keep x0,y0,x1,y1 ...] [--erase x0,y0,x1,y1 ...]
        From an old flat template: keep the header (photo, curved line, leaves) and erase the
        baked-in title block inside the box (title, subtitle, hearts, divider, ornaments) by
        inpainting. <header_end_y> = last row above the first card's border (exclude the border).
        --keep protects areas inside the box that must stay (e.g. corner leaves).
        --erase fully inpaints extra rectangles anywhere (e.g. an old logo baked into the photo;
        the live logo + halo is drawn over that corner, so a soft fill there is fine).
        Writes <out>-mask.png too: view it and the result; widen/narrow the box if letters remain.

compose <photo> <primary #hex> <bg #hex> <out.jpg>
        From a plain photo: 1080x680 canvas in the bg colour; photo on the left ~60% (cover),
        fading into the bg toward the right; a curved line in the primary colour separating the
        photo from the clean title area — same structure as the original templates.
Needs: opencv-python-headless (pip install --break-system-packages opencv-python-headless).
"""
import sys
import numpy as np


def clean(src, hend, box, out, keeps, erases=()):
    import cv2
    im = cv2.imread(src)[:hend]
    x0, y0, x1, y1 = box
    roi = im[y0:y1, x0:x1].astype(np.float32)
    bg = np.median(roi.reshape(-1, 3), axis=0)
    d = np.sqrt(((roi - bg) ** 2).sum(-1))
    m = np.zeros(im.shape[:2], np.uint8)
    m[y0:y1, x0:x1] = (d > 22).astype(np.uint8) * 255
    for kx0, ky0, kx1, ky1 in keeps:
        m[ky0:ky1, kx0:kx1] = 0
    m = cv2.dilate(m, np.ones((7, 7), np.uint8), iterations=2)
    for ex0, ey0, ex1, ey1 in erases:
        m[ey0:ey1, ex0:ex1] = 255
    res = cv2.inpaint(im, m, 9, cv2.INPAINT_TELEA)
    cv2.imwrite(out, res, [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite(out.rsplit('.', 1)[0] + '-mask.png', m)
    print(out, res.shape[1], 'x', res.shape[0])


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def compose(photo, primary, bgc, out):
    from PIL import Image, ImageDraw
    W, H = 1080, 680
    bg = Image.new('RGB', (W, H), hexrgb(bgc))
    p = Image.open(photo).convert('RGB')
    pw = int(W * 0.62)
    s = max(pw / p.width, H / p.height)
    p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
    p = p.crop(((p.width - pw) // 2, (p.height - H) // 2, (p.width - pw) // 2 + pw, (p.height - H) // 2 + H))
    fade = np.ones((H, pw), np.float32)
    ramp = int(pw * 0.35)
    fade[:, pw - ramp:] = np.linspace(1, 0, ramp)[None, :]
    bg.paste(p, (0, 0), Image.fromarray((fade * 255).astype(np.uint8)))
    # curved line: arc of a large circle whose left edge passes ~x=0.55W
    d = ImageDraw.Draw(bg)
    r = int(H * 1.25)
    cx, cy = int(W * 0.55) + r, int(H * 0.35)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=hexrgb(bgc), outline=hexrgb(primary), width=7)
    bg.save(out, quality=90)
    print(out, W, 'x', H)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(1)
    if a[0] == 'clean':
        keeps, erases, cur = [], [], None
        for t in a[5:]:
            if t in ('--keep', '--erase'): cur = keeps if t == '--keep' else erases
            elif cur is not None: cur.append(list(map(int, t.split(','))))
        clean(a[1], int(a[2]), list(map(int, a[3].split(','))), a[4], keeps, erases)
    elif a[0] == 'compose':
        compose(a[1], a[2], a[3], a[4])
    else:
        print(__doc__); sys.exit(1)
