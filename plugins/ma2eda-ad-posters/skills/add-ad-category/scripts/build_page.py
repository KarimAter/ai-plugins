#!/usr/bin/env python3
"""Build the shared Ma2eDa ad-maker page from a category library.

Usage:
  python3 build_page.py --library <dir> --out <ad-maker.html> [--skill <skill dir>]

<library>/<key>/config.json + the images it names. Categories are sorted by "order", then key.
The page inlines every image and the Alexandria fonts as data: URIs, so it works as a
single file (Artifact page, phone, offline) and html-to-image can export it.
Also writes <out dir>/app-handoff/ (see write_handoff).
"""
import argparse, base64, json, pathlib, shutil, sys

AR = ("U+0600-06FF,U+0750-077F,U+0870-088E,U+0890-0891,U+0897-08E1,U+08E3-08FF,U+200C-200E,"
      "U+2010-2011,U+204F,U+2E41,U+FB50-FDFF,U+FE70-FE74,U+FE76-FEFC")
LA = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,"
      "U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
REQUIRED = ["key", "name", "title", "subtitle", "colors", "images", "mission", "card1", "card2", "sample"]
COLORS = ["primary", "ink", "bg", "card", "line", "track", "muted"]
IMAGES = ["hero", "sprig", "missionIcon"]
MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def data_uri(p: pathlib.Path) -> str:
    return f"data:{MIME[p.suffix.lower()]};base64," + base64.b64encode(p.read_bytes()).decode()


def load_library(lib: pathlib.Path):
    cats, errors = [], []
    for cfg in sorted(lib.glob("*/config.json")):
        try:
            c = json.loads(cfg.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"{cfg}: invalid JSON ({e})"); continue
        miss = [k for k in REQUIRED if k not in c]
        miss += [f"colors.{k}" for k in COLORS if k not in c.get("colors", {})]
        miss += [f"images.{k}" for k in IMAGES if k not in c.get("images", {})]
        if not c.get("card1", {}).get("items"): miss.append("card1.items")
        for k in IMAGES:
            f = cfg.parent / c.get("images", {}).get(k, "")
            if k in c.get("images", {}) and not f.is_file(): miss.append(f"file {f.name}")
        if miss:
            errors.append(f"{cfg.parent.name}: missing {', '.join(miss)}"); continue
        c["_dir"] = cfg.parent
        cats.append(c)
    cats.sort(key=lambda c: (c.get("order", 999), c["key"]))
    return cats, errors


def build(lib, out, skill):
    cats, errors = load_library(lib)
    if errors:
        print("Library problems:\n  " + "\n  ".join(errors)); sys.exit(1)
    if not cats:
        print("No categories found in", lib); sys.exit(1)
    fonts = []
    for w in (400, 600, 800):
        for sub, rng in (("arabic", AR), ("latin", LA)):
            f = skill / "shared/fonts" / f"alexandria-{sub}-{w}-normal.woff2"
            fonts.append("@font-face{font-family:'Alexandria';font-style:normal;font-weight:%d;font-display:block;"
                         "src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}"
                         % (w, base64.b64encode(f.read_bytes()).decode(), rng))
    shared = {"pattern": data_uri(skill / "shared/pattern.png"),
              "logoMask": data_uri(skill / "shared/logo-mask.png"),
              "logoFruits": data_uri(skill / "shared/logo-fruits.png")}
    js = {}
    for c in cats:
        d = c["_dir"]
        js[c["key"]] = {
            "name": c["name"], "title": c["title"], "subtitle": c["subtitle"], "colors": c["colors"],
            "assets": {k: data_uri(d / c["images"][k]) for k in IMAGES},
            "mission": c["mission"], "card1": c["card1"], "card2": c["card2"], "sample": c["sample"],
            "titleBox": c.get("titleBox"),
        }
    t = (skill / "template/template.html").read_text(encoding="utf-8")
    t = (t.replace("{{FONTS}}", "\n".join(fonts))
          .replace("{{ASSETS}}", json.dumps(shared))
          .replace("{{CATS}}", json.dumps(js, ensure_ascii=False)))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(t, encoding="utf-8")
    print(f"Built {out} ({len(t)//1024} KB) with categories: " + ", ".join(c["key"] for c in cats))
    write_handoff(cats, out.parent / "app-handoff", skill)


def write_handoff(cats, dst, skill):
    """Files for Claude Code (Next.js app): public/ads/... images + adCategories.json."""
    if dst.exists(): shutil.rmtree(dst)
    pub = dst / "public/ads"
    (pub).mkdir(parents=True)
    for f in ("pattern.png", "logo-mask.png", "logo-fruits.png"):
        shutil.copy(skill / "shared" / f, pub / f)
    reg = {}
    for c in cats:
        (pub / c["key"]).mkdir()
        imgs = {}
        for k in IMAGES:
            src = c["_dir"] / c["images"][k]
            shutil.copy(src, pub / c["key"] / src.name)
            imgs[k] = f"/ads/{c['key']}/{src.name}"
        reg[c["key"]] = {k: v for k, v in c.items() if not k.startswith("_") and k != "images"} | {"images": imgs}
    (dst / "adCategories.json").write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy(skill / "template/template.html", dst / "reference-template.html")
    shutil.copy(skill / "references/app-handoff.md", dst / "HANDOFF-for-Claude-Code.md")
    print("Wrote app handoff to", dst)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", required=True, type=pathlib.Path)
    ap.add_argument("--out", required=True, type=pathlib.Path)
    ap.add_argument("--skill", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent)
    a = ap.parse_args()
    build(a.library, a.out, a.skill)
