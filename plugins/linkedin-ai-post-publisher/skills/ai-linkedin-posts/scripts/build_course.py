#!/usr/bin/env python3
"""Build the AIV course: one self-contained HTML file.

    python3 build_course.py --docs <folder that holds docs/<domain>/*.md> -o aiv-course.html

The roadmap (reference/aiv/roadmap.md) gives the shape: 5 tracks, each with
its sections (concepts), each with its items. An item becomes a lesson when
`docs/<domain>/<item>.<kebab-name>.md` exists with `status: active`. An item
with only a `.draft.md` is shown as a lesson marked Draft (waiting for Reem's
approval) and does not count as done. Every other item is listed as "Coming
soon", so the whole roadmap is always visible.

The lesson is the document's full text, rendered from Markdown. Mermaid
diagrams are drawn to SVG here (mmdc), code is coloured here (Pygments), and
the fonts and icon are embedded, so the file works offline with nothing else
next to it. Colours and fonts are the LinkedIn post design's.
"""
import argparse
import base64
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

SKILL = Path(__file__).resolve().parent.parent
ROADMAP = SKILL / "reference" / "aiv" / "roadmap.md"
FONTS = SKILL / "assets" / "fonts"
ICON = SKILL / "assets" / "ai-post-icon.png"


# ---------------------------------------------------------------- roadmap ----
def parse_roadmap(path: Path):
    tracks, track, concept = [], None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## Track (\d+) — (.+)$", line)
        if m:
            track = {"n": m[1], "name": m[2].strip(), "concepts": []}
            tracks.append(track)
            concept = None
            continue
        if line.startswith("## "):          # "Path rule" and later notes end the list
            track = concept = None
            continue
        m = re.match(r"^### (\d+\.\d+) (.+)$", line)
        if m and track:
            concept = {"n": m[1], "name": m[2].strip(), "domain": "", "items": []}
            track["concepts"].append(concept)
            continue
        m = re.match(r"^Path: `<PROJECT_ROOT>/docs/([^/`]+)/?`", line)
        if m and concept:
            concept["domain"] = m[1]
            continue
        m = re.match(r"^(\d+)\. (.+)$", line)
        if m and concept:
            concept["items"].append({"n": f"{concept['n']}.{m[1]}", "name": m[2].strip()})
    if len(tracks) != 5:
        raise SystemExit(f"roadmap: expected 5 tracks, found {len(tracks)}")
    return tracks


def front_matter(text: str):
    meta, body = {}, text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for ln in text[3:end].splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = text[end + 4:]
    return meta, body


def find_doc(docs: Path, domain: str, item: str):
    folder = docs / "docs" / domain
    """Returns (file, is_draft, has_final). A draft waiting for Reem's approval
    wins, even over an existing final, so she always reads the version she is
    asked to approve. After approval the draft is deleted and the final shows."""
    if not folder.is_dir():
        return None, False, False
    files = sorted(folder.glob(f"{item}.*.md"))
    final = draft = None
    for f in files:
        meta, _ = front_matter(f.read_text(encoding="utf-8"))
        if meta.get("item") != item:
            continue
        if f.name.endswith(".draft.md"):
            draft = draft or f
        elif meta.get("status") == "active":
            final = final or f
    if draft:
        return draft, True, final is not None
    return final, False, final is not None


# ---------------------------------------------------------------- mermaid ----
MERMAID_CFG = {
    "theme": "base",
    "themeVariables": {
        "background": "transparent",
        "fontFamily": "Arial, 'Liberation Sans', Helvetica, sans-serif",
        "fontSize": "15px",
        "primaryColor": "#26262b",
        "primaryTextColor": "#ffffff",
        "primaryBorderColor": "#8B3D9B",
        "lineColor": "#a5a2ab",
        "secondaryColor": "#2b1d2e",
        "tertiaryColor": "#1f1f23",
        "clusterBkg": "#202024",
        "clusterBorder": "#E60000",
        "edgeLabelBackground": "#1A1A1D",
        "textColor": "#d9d7dd",
    },
    "flowchart": {"htmlLabels": False, "curve": "basis"},
}


def mermaid_svg(src: str, svg_id: str) -> str:
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        (t / "in.mmd").write_text(src, encoding="utf-8")
        (t / "cfg.json").write_text(json.dumps(MERMAID_CFG), encoding="utf-8")
        cmd = ["mmdc", "-i", str(t / "in.mmd"), "-o", str(t / "out.svg"),
               "-c", str(t / "cfg.json"), "-b", "transparent", "-I", svg_id]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or not (t / "out.svg").exists():
            raise SystemExit(f"mermaid failed for {svg_id}:\n{r.stderr[-800:]}")
        svg = (t / "out.svg").read_text(encoding="utf-8")
    return re.sub(r"^<\?xml[^>]*>\s*", "", svg)


def diagram_html(src: str, svg_id: str) -> str:
    """A left-to-right flowchart can be too wide to read when shrunk, so it is
    also drawn top-to-bottom. The page shows one of the two (Design lab: wide
    diagrams)."""
    svg = mermaid_svg(src, svg_id)
    m = re.match(r"\s*(flowchart|graph)\s+(LR|RL)\b", src)
    if not m:
        return f'<figure class="diagram">{svg}</figure>'
    w = re.search(r"max-width:\s*([\d.]+)px", svg)
    tall = mermaid_svg(re.sub(r"(flowchart|graph)\s+(LR|RL)", r"\1 TD", src, count=1), svg_id + "v")
    return (f'<figure class="diagram wide"><div class="dg-h" style="--w:{w[1] if w else 900}px">{svg}</div>'
            f'<div class="dg-v">{tall}</div></figure>')


# ---------------------------------------------------------------- lesson -----
FENCE = re.compile(r"^```(\w*)[^\n]*\n(.*?)^```[ \t]*$", re.S | re.M)
URL = re.compile(r"(?<![(\"'<=])\bhttps?://[^\s<>)\]]+[^\s<>)\].,;:'\"]")


def render_lesson(path: Path, item: str):
    meta, body = front_matter(path.read_text(encoding="utf-8"))
    body = re.sub(r"^# .+\n", "", body.lstrip(), count=1)        # title is in the header
    key = item.replace(".", "-")

    # Hold code fences aside so citation and URL rewriting never touch code.
    held, diagrams = [], 0

    def hold(m):
        nonlocal diagrams
        lang, code = m[1].lower(), m[2]
        if lang == "mermaid":
            diagrams += 1
            held.append(diagram_html(code, f"d-{key}-{diagrams}"))
            return f"\n\nHELD{len(held) - 1}END\n\n"
        held.append(m[0])
        return f"\n\nCODE{len(held) - 1}END\n\n"

    body = FENCE.sub(hold, body)
    body = URL.sub(lambda m: f"<{m[0]}>", body)
    body = re.sub(r"\[(\d{1,2})\](?![(:])",
                  lambda m: f'<sup class="cite"><a href="#src-{key}-{m[1]}">{m[1]}</a></sup>', body)
    body = re.sub(r"CODE(\d+)END", lambda m: held[int(m[1])], body)

    md = markdown.Markdown(
        extensions=["extra", "codehilite", "toc", "sane_lists"],
        extension_configs={
            "codehilite": {"guess_lang": False, "css_class": "hl"},
            "toc": {"slugify": lambda v, sep: f"{key}-" + re.sub(r"[^a-z0-9]+", "-", v.lower()).strip("-")},
        },
    )
    out = md.convert(body)
    out = re.sub(r"<p>HELD(\d+)END</p>", lambda m: held[int(m[1])], out)
    out = out.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")

    # Give each source in the Sources list an id, so the citation links land on it.
    m = re.search(r'(<h2 id="[^"]*">(?:Sources|References)</h2>\s*<ol>)(.*?)(</ol>)', out, re.S)
    if m:
        n = 0

        def li(_):
            nonlocal n
            n += 1
            return f'<li id="src-{key}-{n}">'
        out = out[:m.start(2)] + re.sub(r"<li>", li, m[2]) + out[m.end(2):]

    # Each h2 part becomes its own <section>, so it can animate in and be tracked
    # by the "On this page" list while the reader scrolls.
    out = re.sub(r"<h2 id=", '</section><section class="part"><h2 id=', out)
    out = ('<section class="part">' + out + "</section>").replace('<section class="part"></section>', "", 1)

    toc = []
    for t in md.toc_tokens:
        if t["level"] == 2:
            toc.append((t["id"], t["name"], 2))
            toc += [(c["id"], c["name"], 3) for c in t.get("children", []) if c["level"] == 3]
    words = len(re.findall(r"\w+", re.sub(r"<[^>]+>", " ", out)))
    return {"html": out, "toc": toc, "minutes": max(1, round(words / 200)), "meta": meta}


# ---------------------------------------------------------------- page -------
def font_face():
    rules = []
    for fam, file, w in [("Space Grotesk", "space-grotesk-latin-700-normal", 700),
                         ("Manrope", "manrope-latin-400-normal", 400),
                         ("Manrope", "manrope-latin-500-normal", 500),
                         ("Manrope", "manrope-latin-600-normal", 600),
                         ("Manrope", "manrope-latin-700-normal", 700),
                         ("JetBrains Mono", "jetbrains-mono-latin-400-normal", 400),
                         ("JetBrains Mono", "jetbrains-mono-latin-600-normal", 600)]:
        b64 = base64.b64encode((FONTS / f"{file}.woff2").read_bytes()).decode()
        rules.append(f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b64}) "
                     f"format('woff2');font-weight:{w};font-style:normal;font-display:swap;}}")
    return "\n".join(rules)


def pygments_css():
    from pygments.formatters import HtmlFormatter
    css = HtmlFormatter(style="github-dark").get_style_defs(".hl")
    return re.sub(r"\.hl\s*\{\s*background:[^}]*\}", "", css)


# Every look-and-feel choice is a CSS variable or an html[data-*] switch, so the
# Design lab (and later the final settings) only flip attributes and variables.
CSS = r"""
:root{
 --a1:#E60000;--a2:#8B3D9B;--grad:linear-gradient(135deg,var(--a1),var(--a2));
 --bg:#1A1A1D;--bg2:#141417;--panel:#1e1e22;--card:rgba(255,255,255,.035);--card-solid:#222226;
 --line:rgba(255,255,255,.09);--text:#d9d7dd;--muted:#a5a2ab;--dim:#6b6870;--head:#fff;--link:color-mix(in srgb,var(--a1) 65%,#fff);
 --code-bg:#121214;--diagram-bg:#1c1c20;
 --fs:16.5px;--lh:1.7;--side:320px;--content:860px;--toc:230px;--r:14px;--gap:1;
 --hfont:'Space Grotesk',sans-serif;--bfont:'Manrope',system-ui,sans-serif;
 --speed:.6s;--ease:cubic-bezier(.2,.7,.2,1)}
html[data-theme=light]{
 --bg:#f7f6f9;--bg2:#efedf2;--panel:#ffffff;--card:#ffffff;--card-solid:#ffffff;
 --line:rgba(20,10,30,.10);--text:#34313a;--muted:#5f5b66;--dim:#8f8a96;--head:#17141c;--link:color-mix(in srgb,var(--a1) 75%,#000)}
html[data-size=s]{--fs:15px}html[data-size=m]{--fs:16.5px}html[data-size=l]{--fs:18.5px}html[data-size=xl]{--fs:20.5px}
html[data-hfont=grotesk]{--hfont:'Space Grotesk',sans-serif}html[data-hfont=manrope]{--hfont:'Manrope',sans-serif}html[data-hfont=serif]{--hfont:Georgia,'Times New Roman',serif}html[data-hfont=system]{--hfont:system-ui,-apple-system,'Segoe UI',sans-serif}
html[data-bfont=manrope]{--bfont:'Manrope',system-ui,sans-serif}html[data-bfont=system]{--bfont:system-ui,-apple-system,'Segoe UI',sans-serif}html[data-bfont=serif]{--bfont:Georgia,'Times New Roman',serif}html[data-bfont=grotesk]{--bfont:'Space Grotesk','Manrope',sans-serif}
html[data-density=compact]{--gap:.75}html[data-density=spacious]{--gap:1.3}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;background:var(--bg);color:var(--text);font:400 var(--fs)/var(--lh) var(--bfont);-webkit-font-smoothing:antialiased;transition:background .4s,color .4s}
a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}
button{font-family:inherit}
:focus-visible{outline:3px solid var(--a1);outline-offset:3px;border-radius:6px}
.g{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
/* background glows */
.glow{position:fixed;border-radius:46%;pointer-events:none;z-index:0;filter:blur(10px)}
.glow.a{top:-260px;right:-220px;width:620px;height:620px;background:radial-gradient(circle,var(--a1),transparent 70%);opacity:.14}
.glow.b{bottom:-260px;left:-200px;width:560px;height:560px;background:radial-gradient(circle,var(--a2),transparent 70%);opacity:.14}
html[data-theme=light] .glow{opacity:.08}
html[data-glows=off] .glow{display:none}
html[data-glows=moving] .glow.a{animation:drift1 18s ease-in-out infinite alternate}
html[data-glows=moving] .glow.b{animation:drift2 22s ease-in-out infinite alternate}
@keyframes drift1{to{transform:translate(-180px,140px) scale(1.15)}}
@keyframes drift2{to{transform:translate(220px,-160px) scale(1.2)}}
/* top bar */
.bar{position:sticky;top:0;z-index:40;height:64px;display:flex;align-items:center;gap:14px;padding:0 22px;
 background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
.iconbtn{background:none;border:1px solid var(--line);color:var(--head);border-radius:10px;min-width:40px;height:40px;font-size:18px;cursor:pointer;display:inline-grid;place-items:center;padding:0 10px}
.iconbtn:hover{border-color:var(--a1)}
.bar .menu{display:none}
.brand{display:flex;align-items:center;gap:12px;color:var(--head);font:700 19px/1 var(--hfont);cursor:pointer}
.brand img{width:30px;height:auto}
html[data-theme=light] .brand img{filter:invert(1)}
.bar .prog{margin-left:auto;font-size:13px;color:var(--muted);display:flex;align-items:center;gap:10px}
.meter{width:120px;height:6px;border-radius:9px;background:color-mix(in srgb,var(--head) 9%,transparent);overflow:hidden}
.meter i{display:block;height:100%;background:var(--grad);border-radius:9px;transition:width 1.2s var(--ease)}
.readbar{position:fixed;top:64px;left:0;height:3px;width:0;background:var(--grad);z-index:41;transition:width .1s linear}
html[data-readbar=off] .readbar{display:none}
/* reader panel */
.pop{position:absolute;top:58px;right:16px;width:250px;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px;box-shadow:0 20px 60px rgba(0,0,0,.35);display:none}
.pop.open{display:block;animation:pop .25s var(--ease)}
@keyframes pop{from{opacity:0;transform:translateY(-6px) scale(.98)}}
.pop h4{margin:0 0 8px;font:700 12px/1 var(--bfont);letter-spacing:.1em;text-transform:uppercase;color:var(--dim)}
.seg{display:flex;gap:4px;background:var(--bg2);border:1px solid var(--line);border-radius:12px;padding:4px;margin-bottom:14px}
.seg button{flex:1;border:0;background:none;color:var(--muted);border-radius:9px;padding:7px 4px;cursor:pointer;font-weight:600;font-size:13px}
.seg button.on{background:var(--grad);color:#fff}
/* layout */
.wrap{position:relative;z-index:1;display:grid;grid-template-columns:var(--side) minmax(0,1fr)}
nav.side{position:sticky;top:64px;height:calc(100vh - 64px);overflow:auto;padding:18px 14px 40px;border-right:1px solid var(--line);background:color-mix(in srgb,var(--bg2) 60%,transparent)}
.side details{margin:0 0 6px}
.side summary{list-style:none;cursor:pointer;border-radius:12px;padding:10px 12px;display:flex;align-items:center;gap:10px;user-select:none;transition:background .2s}
.side summary::-webkit-details-marker{display:none}
.side summary:hover{background:var(--card)}
.side summary .chev{margin-left:auto;color:var(--dim);transition:transform .25s var(--ease);font-size:11px}
.side details[open]>summary .chev{transform:rotate(90deg)}
.side .track>summary{font:700 15px/1.3 var(--hfont);color:var(--head)}
.side .track>summary .num{flex:0 0 auto;width:26px;height:26px;border-radius:8px;display:grid;place-items:center;font-size:13px;background:color-mix(in srgb,var(--a1) 14%,transparent);border:1px solid color-mix(in srgb,var(--a1) 55%,transparent);color:var(--head)}
.side .concept{margin-left:14px;border-left:1px solid var(--line);padding-left:6px}
.side .concept>summary{font-weight:600;font-size:14px;color:var(--text);padding:8px 10px}
.side .concept>summary .count{font-size:11.5px;color:var(--dim);font-weight:500;margin-left:auto}
.side .concept>summary .chev{margin-left:8px}
.side details[open]>ul,.side details[open]>details{animation:open .35s var(--ease)}
@keyframes open{from{opacity:0;transform:translateY(-4px)}}
.side ul{list-style:none;margin:2px 0 8px;padding:0 0 0 8px}
.side li a,.side li>span{display:flex;gap:9px;align-items:baseline;padding:6px 10px;border-radius:9px;font-size:13.5px;line-height:1.35;transition:background .2s,color .2s,box-shadow .2s}
.side li a{color:var(--text)}
.side li a:hover{background:var(--card);text-decoration:none}
.side li a.on{color:var(--head);background:linear-gradient(90deg,color-mix(in srgb,var(--a1) 16%,transparent),color-mix(in srgb,var(--a2) 10%,transparent));box-shadow:inset 3px 0 0 var(--a1)}
html[data-active=pill] .side li a.on{background:var(--grad);color:#fff;box-shadow:none}
html[data-active=pill] .side li a.on .no{color:#fff}
html[data-active=glow] .side li a.on{background:var(--card);box-shadow:0 0 0 1px var(--a1),0 0 18px color-mix(in srgb,var(--a1) 45%,transparent)}
.side li>span{color:var(--dim);cursor:default}
.side li .no{font:600 11px/1 'JetBrains Mono',monospace;color:var(--muted);min-width:42px}
.side li>span .no{color:var(--dim)}
.side li .soon{margin-left:auto;font-size:10px;font-style:normal;letter-spacing:.08em;text-transform:uppercase;color:var(--dim);border:1px solid var(--line);border-radius:99px;padding:2px 7px}
.side li .done{margin-left:auto;color:#3fbf6a;font-size:12px;font-style:normal}
html[data-sidestyle=cards] .side .track{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:4px}
html[data-sidestyle=cards] .side .concept{border-left:0;margin-left:4px}
html[data-sidestyle=minimal] .side .concept{border-left:0;margin-left:6px}
html[data-sidestyle=minimal] .side .track>summary .num{background:none;border:0;color:var(--a1)}
main{min-width:0;padding:calc(40px*var(--gap)) 48px 90px}
.lessonwrap{display:grid;grid-template-columns:minmax(0,var(--content)) var(--toc);gap:56px;justify-content:center}
html[data-righttoc=off] .lessonwrap{grid-template-columns:minmax(0,var(--content))}
html[data-righttoc=off] .otp{display:none}
.view{max-width:var(--content);margin:0 auto}
.lesson.view{max-width:none}
/* cards */
.tcard,.lcard,.pager a,.toc a,.doc .diagram,.doc .table{border-radius:var(--r)}
.tcard,.lcard,.pager a{background:var(--card);border:1px solid var(--line)}
html[data-cards=flat] .tcard,html[data-cards=flat] .lcard,html[data-cards=flat] .pager a{background:var(--card-solid);border-color:transparent;box-shadow:0 6px 24px rgba(0,0,0,.18)}
html[data-cards=outline] .tcard,html[data-cards=outline] .lcard,html[data-cards=outline] .pager a{background:transparent;border:1.5px solid color-mix(in srgb,var(--a2) 45%,var(--line))}
html[data-cards=gradient] .tcard,html[data-cards=gradient] .lcard,html[data-cards=gradient] .pager a{border:1.5px solid transparent;background:linear-gradient(var(--bg),var(--bg)) padding-box,var(--grad) border-box}
.tcard,.lcard,.pager a{transition:border-color .25s,transform .25s var(--ease),box-shadow .25s}
.tcard:hover,.lcard:hover,.pager a:hover{transform:translateY(-3px);text-decoration:none}
html[data-hover=on] .tcard:hover,html[data-hover=on] .lcard:hover,html[data-hover=on] .pager a:hover{box-shadow:0 0 0 1px color-mix(in srgb,var(--a1) 60%,transparent),0 14px 40px color-mix(in srgb,var(--a1) 22%,transparent)}
/* home */
.hero h1{font:700 calc(var(--fs)*2.7)/1.1 var(--hfont);color:var(--head);margin:6px 0 14px}
.hero h1 .type::after{content:"";display:inline-block;width:3px;height:.9em;background:var(--a1);margin-left:4px;vertical-align:-.1em;animation:blink 1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
html[data-hero=shimmer] .hero h1 .g{background-size:220% 100%;background-image:linear-gradient(90deg,var(--a1),var(--a2),var(--a1));animation:shim 4s linear infinite}
@keyframes shim{to{background-position:-220% 0}}
.hero p{font-size:calc(var(--fs)*1.1);color:var(--muted);max-width:640px;margin:0 0 30px}
.badge{display:inline-flex;padding:7px 14px;border-radius:999px;border:1.5px solid var(--a1);font:700 11.5px/1 var(--bfont);letter-spacing:.12em;color:var(--head);text-transform:uppercase}
.tracks{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px}
.tcard{padding:20px;cursor:pointer}
.tcard .k{font:600 11.5px/1 'JetBrains Mono',monospace;letter-spacing:.12em;color:var(--muted);text-transform:uppercase}
.tcard h3{font:700 20px/1.25 var(--hfont);color:var(--head);margin:10px 0 12px}
.tcard .cs{font-size:13.5px;color:var(--muted);margin:0 0 14px;line-height:1.5}
.tcard .meter{width:100%}
.tcard .f{display:flex;justify-content:space-between;font-size:12.5px;color:var(--dim);margin-top:8px}
.next{margin-top:34px}
.next h2{font:700 22px/1.2 var(--hfont);color:var(--head);margin:0 0 14px}
.lgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.lcard{display:block;padding:14px 16px;color:var(--text)}
.lcard b{display:block;color:var(--head);font:700 16px/1.3 var(--hfont);margin-top:6px}
.lcard small{color:var(--dim)}
/* lesson head */
.crumb{font-size:13px;color:var(--dim);margin-bottom:16px}
.crumb a{color:var(--muted)}
.lesson h1.t{font:700 calc(var(--fs)*2.8)/1.08 var(--hfont);color:var(--head);margin:18px 0 10px}
html[data-titlestyle=full] .lesson h1.t{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
html[data-titlestyle=full] .lesson h1.t .g{background:none;-webkit-text-fill-color:inherit}
html[data-titlestyle=plain] .lesson h1.t .g{background:none;color:var(--head);-webkit-text-fill-color:var(--head)}
.lmeta{display:flex;flex-wrap:wrap;gap:16px;align-items:center;color:var(--muted);font-size:13.5px;margin-bottom:22px}
.mark{margin-left:auto;background:none;border:1px solid var(--line);color:var(--text);border-radius:99px;padding:7px 14px;font-weight:600;font-size:13px;cursor:pointer;transition:all .25s}
.mark.yes{border-color:#3fbf6a;color:#3fbf6a}
.toc{display:flex;flex-wrap:wrap;gap:8px;padding:14px 0 26px;border-bottom:1px solid var(--line);margin-bottom:10px}
.toc a{font-size:12.5px;color:var(--muted);border:1px solid var(--line);padding:5px 11px;background:var(--card);border-radius:99px}
.toc a:hover{color:var(--head);border-color:var(--a1);text-decoration:none}
html[data-chips=off] .toc{display:none}
/* lesson body */
.doc .part{padding-top:calc(6px*var(--gap))}
.doc h2{font:700 calc(var(--fs)*1.7)/1.2 var(--hfont);color:var(--head);margin:calc(46px*var(--gap)) 0 14px}
html[data-h2=bar] .doc h2::before{content:"";display:block;width:44px;height:4px;border-radius:4px;background:var(--grad);margin-bottom:14px}
html[data-h2=number] .doc{counter-reset:part}
html[data-h2=number] .doc h2{counter-increment:part;display:flex;gap:14px;align-items:baseline}
html[data-h2=number] .doc h2::before{content:counter(part,decimal-leading-zero);font:600 .55em/1 'JetBrains Mono',monospace;background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
html[data-h2=underline] .doc h2{padding-bottom:10px;border-bottom:2px solid transparent;border-image:var(--grad) 1}
html[data-h2=pill] .doc h2{display:inline-block;padding:6px 16px;border-radius:12px;background:color-mix(in srgb,var(--a1) 12%,transparent);border:1px solid color-mix(in srgb,var(--a1) 40%,transparent)}
.doc h3{font:700 calc(var(--fs)*1.2)/1.3 var(--hfont);color:var(--head);margin:calc(30px*var(--gap)) 0 10px}
.doc h4{font-size:var(--fs);color:var(--head);margin:22px 0 8px}
.doc{overflow-wrap:break-word}.doc a{overflow-wrap:anywhere}
.doc p,.doc li{color:var(--text)}
.doc p{margin:0 0 calc(16px*var(--gap))}
.doc strong{color:var(--head)}
.doc ul,.doc ol{padding-left:24px}
.doc li{margin:calc(6px*var(--gap)) 0}
.doc li::marker{color:var(--a1)}
.doc blockquote{margin:20px 0;padding:14px 20px;border-left:4px solid var(--a1);background:color-mix(in srgb,var(--a1) 7%,transparent);border-radius:12px}
.doc code{font:500 .88em 'JetBrains Mono',monospace;background:color-mix(in srgb,var(--head) 7%,transparent);border:1px solid var(--line);border-radius:6px;padding:1px 6px;color:var(--head)}
.doc .hl{background:var(--code-bg);border:1px solid var(--line);border-radius:var(--r);margin:18px 0;overflow:auto}
.doc .hl pre{margin:0;padding:18px 20px;font:400 13.5px/1.6 'JetBrains Mono',monospace;color:#e6e6e6}
.doc .hl code{background:none;border:0;padding:0;font:inherit;color:inherit}
.doc .table{overflow-x:auto;margin:18px 0;border:1px solid var(--line);background:var(--card)}
.doc table{border-collapse:collapse;width:100%;font-size:.88em}
.doc th{background:color-mix(in srgb,var(--head) 5%,transparent);color:var(--head);text-align:left;font-weight:700;padding:11px 14px;border-bottom:1px solid var(--line)}
.doc td{padding:10px 14px;border-bottom:1px solid var(--line);vertical-align:top}
.doc tr:last-child td{border-bottom:0}
.doc tbody tr{transition:background .2s}.doc tbody tr:hover{background:color-mix(in srgb,var(--a1) 6%,transparent)}
.doc .diagram{margin:20px 0;padding:22px;background:var(--diagram-bg);border:1px solid var(--line);overflow-x:auto;text-align:center}
.doc .diagram svg{max-width:100%;height:auto}
.doc .diagram svg .node rect,.doc .diagram svg .node polygon,.doc .diagram svg .node circle{stroke:var(--a2)!important}
.doc .diagram svg .cluster rect{stroke:var(--a1)!important}
.doc .diagram{color:#e8e6ec}.doc .diagram svg text,.doc .diagram svg tspan,.doc .diagram svg .nodeLabel,.doc .diagram svg .edgeLabel{fill:#e8e6ec!important;color:#e8e6ec!important}
.doc .diagram foreignObject p,.doc .diagram foreignObject span,.doc .diagram foreignObject div{color:#e8e6ec!important;margin:0}
.doc .diagram .dg-v{display:none}
html[data-wide=scroll] .doc .diagram .dg-h svg{min-width:var(--w);max-width:none}
html[data-wide=vertical] .doc .diagram .dg-h{display:none}
html[data-wide=vertical] .doc .diagram .dg-v{display:block}
html[data-wide=vertical] .doc .diagram .dg-v svg{max-height:900px}
.doc sup.cite{font-size:.68em;line-height:0}
.doc sup.cite a{color:var(--muted);padding:0 1px}
.doc sup.cite a::before{content:"["}.doc sup.cite a::after{content:"]"}
html[data-cites=hidden] .doc sup.cite{display:none}
.doc li[id]:target{background:color-mix(in srgb,var(--a1) 10%,transparent);border-radius:8px}
.doc hr{border:0;border-top:1px solid var(--line);margin:30px 0}
.pager{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:56px;padding-top:24px;border-top:1px solid var(--line)}
.pager a{display:block;padding:14px 18px;color:var(--text)}
.pager a.r{text-align:right;grid-column:2}
.pager small{display:block;color:var(--dim);font-size:12px}
.pager b{color:var(--head);font-family:var(--hfont)}
/* on this page (right) */
.otp{position:sticky;top:96px;align-self:start;max-height:calc(100vh - 120px);overflow:auto;padding-left:16px;font-size:13px}
.otp h5{margin:0 0 12px;font:700 11.5px/1 var(--bfont);letter-spacing:.12em;text-transform:uppercase;color:var(--dim)}
.otp ol{list-style:none;margin:0;padding:0;position:relative;border-left:1px solid var(--line)}
.otp li a{display:block;padding:5px 0 5px 14px;color:var(--muted);line-height:1.35;transition:color .2s}
.otp li.l3 a{padding-left:28px;font-size:12.5px;color:var(--dim)}
.otp li a:hover{color:var(--head);text-decoration:none}
.otp li a.on{color:var(--head);font-weight:600}
.otp .ind{position:absolute;left:-1.5px;width:2px;background:var(--grad);border-radius:2px;transition:top .35s var(--ease),height .35s var(--ease)}
.otp .pct{margin-top:16px;display:flex;align-items:center;gap:10px;color:var(--dim);font-size:12px}
.otp .pct .meter{width:90px}
.otp .totop{margin-top:12px;display:inline-block;color:var(--muted);font-size:12px;cursor:pointer;background:none;border:0;padding:0}
.otp .totop:hover{color:var(--head)}
/* motion: everything below only runs with animations on */
html[data-anim=on] .rv{opacity:0;transform:var(--from,translateY(18px));filter:var(--blur,none);transition:opacity var(--speed) var(--ease),transform var(--speed) var(--ease),filter var(--speed) var(--ease);transition-delay:var(--d,0s)}
html[data-anim=on] .rv.in{opacity:1;transform:none;filter:none}
html[data-reveal=fade]{--from:none}
html[data-reveal=up]{--from:translateY(22px)}
html[data-reveal=left]{--from:translateX(-26px)}
html[data-reveal=zoom]{--from:scale(.96)}
html[data-reveal=blur]{--from:translateY(10px);--blur:blur(8px)}
html[data-speed=fast]{--speed:.35s}html[data-speed=normal]{--speed:.6s}html[data-speed=slow]{--speed:.95s}
html[data-anim=on][data-pagefx=fade] .view.enter{animation:vfade var(--speed) var(--ease)}
html[data-anim=on][data-pagefx=slide] .view.enter{animation:vslide var(--speed) var(--ease)}
html[data-anim=on][data-pagefx=rise] .view.enter{animation:vrise var(--speed) var(--ease)}
@keyframes vfade{from{opacity:0}}
@keyframes vslide{from{opacity:0;transform:translateX(30px)}}
@keyframes vrise{from{opacity:0;transform:translateY(30px) scale(.985)}}
html[data-anim=on][data-draw=on] .diagram.rv .node,html[data-anim=on][data-draw=on] .diagram.rv .cluster{opacity:0;transition:opacity .5s var(--ease)}
html[data-anim=on][data-draw=on] .diagram.rv.in .node,html[data-anim=on][data-draw=on] .diagram.rv.in .cluster{opacity:1}
html[data-anim=off] *{animation:none!important;transition:none!important}
html[data-anim=off]{scroll-behavior:auto}
html[data-anim=off] .readbar{transition:none}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
/* design lab */
.labbtn{position:fixed;right:20px;bottom:20px;z-index:60;border:0;border-radius:999px;padding:12px 18px;background:var(--grad);color:#fff;font-weight:700;font-size:14px;cursor:pointer;box-shadow:0 10px 30px rgba(0,0,0,.35)}
.lab{position:fixed;top:0;right:0;bottom:0;width:360px;max-width:92vw;z-index:70;background:var(--panel);border-left:1px solid var(--line);box-shadow:-20px 0 60px rgba(0,0,0,.35);transform:translateX(105%);transition:transform .35s var(--ease);display:flex;flex-direction:column}
.lab.open{transform:none}
.lab:not(.open){visibility:hidden;transition:transform .35s var(--ease),visibility 0s .35s}
.lab header{display:flex;align-items:center;gap:10px;padding:16px 18px;border-bottom:1px solid var(--line)}
.lab header b{font:700 18px/1 var(--hfont);color:var(--head)}
.lab header small{color:var(--dim);font-size:12px}
.lab header .x{margin-left:auto}
.lab .body{overflow:auto;padding:6px 18px 20px;flex:1}
.lab details{border-bottom:1px solid var(--line);padding:6px 0}
.lab summary{cursor:pointer;list-style:none;font:700 14px/1 var(--hfont);color:var(--head);padding:12px 0}
.lab summary::-webkit-details-marker{display:none}
.lab summary::after{content:"+";float:right;color:var(--dim)}
.lab details[open] summary::after{content:"–"}
.lab .row{margin:0 0 12px}
.lab .row>label{display:block;font-size:12px;font-weight:600;color:var(--muted);margin-bottom:6px}
.lab .seg{margin:0;flex-wrap:wrap}
.lab .seg button{flex:1 0 auto;font-size:12px;padding:6px 8px}
.lab .sw{display:flex;gap:8px;flex-wrap:wrap}
.lab .sw button{width:34px;height:34px;border-radius:10px;border:2px solid transparent;cursor:pointer}
.lab .sw button.on{border-color:var(--head)}
.lab input[type=color]{width:46px;height:32px;border:1px solid var(--line);border-radius:8px;background:none;padding:2px;cursor:pointer}
.lab .colors{display:flex;gap:10px;align-items:center;font-size:12px;color:var(--muted)}
.lab footer{display:flex;gap:8px;padding:14px 18px;border-top:1px solid var(--line)}
.lab footer button{flex:1;border:1px solid var(--line);background:var(--card);color:var(--head);border-radius:10px;padding:10px;font-weight:700;cursor:pointer}
.lab footer button.main{background:var(--grad);border:0;color:#fff}
.lab textarea{width:100%;height:150px;margin-top:10px;background:var(--bg2);color:var(--text);border:1px solid var(--line);border-radius:10px;font:12px/1.5 'JetBrains Mono',monospace;padding:10px;display:none}
.lab textarea.show{display:block}
.scrim{display:none}
.drafttag{display:inline-block;margin-left:auto;font-style:normal;font-size:10px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#1a1300;background:#f5b942;border-radius:99px;padding:2px 8px;vertical-align:middle}
.lesson .badge+.drafttag{margin-left:10px;font-size:11px;padding:5px 11px}
.lcard small .drafttag{margin-left:8px}
.lcard.isdraft{border-style:dashed;border-color:#f5b94299}
.draftnote{margin:0 0 18px;padding:12px 16px;border-radius:12px;border:1px dashed #f5b942;background:rgba(245,185,66,.10);color:var(--text);font-size:14px}
.draftnote b{color:#f5b942;text-transform:uppercase;letter-spacing:.08em;font-size:12px}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media (max-width:1240px){.lessonwrap{grid-template-columns:minmax(0,var(--content))}.otp{display:none}html[data-righttoc=on] .toc{display:flex}}
@media (max-width:1080px){
 .bar .menu{display:inline-grid}
 .wrap{grid-template-columns:1fr}
 nav.side{position:fixed;top:64px;left:0;bottom:0;width:min(86vw,340px);height:auto;z-index:30;background:var(--panel);transform:translateX(-102%);visibility:hidden;transition:transform .3s var(--ease),visibility 0s .3s}
 body.nav nav.side{transform:none;visibility:visible;transition:transform .3s var(--ease)}
 body.nav .scrim{display:block;position:fixed;inset:64px 0 0 0;background:rgba(0,0,0,.5);z-index:25}
 main{padding:32px 28px 90px}
}
@media (max-width:960px){
 .bar .prog .meter,.bar .prog span{display:none}
 main{padding:26px 16px 90px}
 .hero h1{font-size:calc(var(--fs)*2.1)}
 .lesson h1.t{font-size:calc(var(--fs)*2.1)}
 .doc h2{font-size:calc(var(--fs)*1.45)}
 .pager{grid-template-columns:1fr}.pager a.r{grid-column:1}
 .labbtn{right:12px;bottom:12px;padding:10px 14px}
}
"""

# The Design lab: every option Reem can try while the look is being settled.
# key -> (group, label, kind, choices or None, default). "reader" options also
# appear in the reader's own Aa panel and stay after the lab is removed.
LAB = [
    ("Theme & colour", "theme", "Theme", "seg", [["dark", "Dark"], ["light", "Light"]], "dark"),
    ("Theme & colour", "palette", "Palette", "swatch", None, "emerald"),
    ("Theme & colour", "glows", "Background glows", "seg", [["off", "Off"], ["static", "Still"], ["moving", "Moving"]], "static"),
    ("Text", "size", "Text size", "seg", [["s", "S"], ["m", "M"], ["l", "L"], ["xl", "XL"]], "m"),
    ("Text", "hfont", "Heading font", "seg", [["grotesk", "Space Grotesk"], ["manrope", "Manrope"], ["serif", "Serif"], ["system", "System"]], "system"),
    ("Text", "bfont", "Body font", "seg", [["manrope", "Manrope"], ["grotesk", "Grotesk"], ["serif", "Serif"], ["system", "System"]], "system"),
    ("Text", "lh", "Line spacing", "seg", [["1.55", "Tight"], ["1.7", "Normal"], ["1.85", "Airy"]], "1.7"),
    ("Text", "titlestyle", "Lesson title", "seg", [["last", "Last word colour"], ["full", "All colour"], ["plain", "Plain"]], "last"),
    ("Text", "h2", "Part headings", "seg", [["bar", "Bar"], ["number", "Numbered"], ["underline", "Underline"], ["pill", "Pill"], ["plain", "Plain"]], "underline"),
    ("Text", "cites", "Source numbers [1]", "seg", [["shown", "Show"], ["hidden", "Hide"]], "shown"),
    ("Layout", "content", "Reading width", "seg", [["720px", "720"], ["800px", "800"], ["860px", "860"], ["960px", "960"]], "860px"),
    ("Layout", "side", "Menu width", "seg", [["280px", "280"], ["320px", "320"], ["360px", "360"]], "320px"),
    ("Layout", "sidestyle", "Menu style", "seg", [["lines", "Lines"], ["cards", "Cards"], ["minimal", "Minimal"]], "lines"),
    ("Layout", "active", "Current lesson in menu", "seg", [["bar", "Bar"], ["pill", "Pill"], ["glow", "Glow"]], "bar"),
    ("Layout", "righttoc", "'On this page' on the right", "seg", [["on", "On"], ["off", "Off"]], "on"),
    ("Layout", "chips", "Part links under the title", "seg", [["on", "On"], ["off", "Off"]], "off"),
    ("Layout", "wide", "Wide diagrams", "seg", [["fit", "Fit width"], ["scroll", "Scroll sideways"], ["vertical", "Stack vertically"]], "vertical"),
    ("Layout", "cards", "Card style", "seg", [["glass", "Glass"], ["flat", "Flat"], ["outline", "Outline"], ["gradient", "Gradient edge"]], "glass"),
    ("Layout", "r", "Corners", "seg", [["6px", "Sharp"], ["14px", "Soft"], ["22px", "Round"]], "14px"),
    ("Layout", "density", "Spacing", "seg", [["compact", "Compact"], ["normal", "Normal"], ["spacious", "Spacious"]], "normal"),
    ("Animation", "anim", "Animations", "seg", [["on", "On"], ["off", "Off"]], "on"),
    ("Animation", "reveal", "Parts appear by", "seg", [["fade", "Fade"], ["up", "Slide up"], ["left", "Slide in"], ["zoom", "Zoom"], ["blur", "Blur"]], "up"),
    ("Animation", "unit", "What appears at a time", "seg", [["block", "Each block"], ["part", "Whole part"]], "block"),
    ("Animation", "speed", "Speed", "seg", [["fast", "Fast"], ["normal", "Normal"], ["slow", "Slow"]], "normal"),
    ("Animation", "stagger", "One after another", "seg", [["on", "On"], ["off", "Off"]], "on"),
    ("Animation", "pagefx", "Opening a lesson", "seg", [["none", "None"], ["fade", "Fade"], ["slide", "Slide"], ["rise", "Rise"]], "rise"),
    ("Animation", "draw", "Diagrams draw in", "seg", [["on", "On"], ["off", "Off"]], "on"),
    ("Animation", "readbar", "Reading progress bar", "seg", [["on", "On"], ["off", "Off"]], "on"),
    ("Animation", "hover", "Glow on hover", "seg", [["on", "On"], ["off", "Off"]], "on"),
    ("Animation", "hero", "Home headline", "seg", [["static", "Still"], ["typing", "Typing"], ["shimmer", "Shimmer"]], "typing"),
    ("Animation", "count", "Progress counts up", "seg", [["on", "On"], ["off", "Off"]], "on"),
]
PALETTES = {
    "vodafone": ["#E60000", "#8B3D9B"], "red": ["#E60000", "#ff5a5a"], "purple": ["#8B3D9B", "#c06bd4"],
    "ocean": ["#0ea5e9", "#6366f1"], "sunset": ["#f97316", "#ec4899"], "emerald": ["#10b981", "#0ea5e9"],
    "gold": ["#f59e0b", "#E60000"], "mono": ["#9ca3af", "#e5e7eb"],
}

JS = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const LAB = D.lab, PAL = D.palettes, H = document.documentElement;
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
};
const DEF = Object.fromEntries(LAB.map(o => [o[1], o[5]]));
const SAVED = store.get('aiv-lab', {});
let S = Object.assign({}, DEF, SAVED);
if (!('anim' in SAVED) && window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) S.anim = 'off';
let done = store.get('aiv-done', {});
const VARS = { content: '--content', side: '--side', r: '--r', lh: '--lh' };

function apply() {
  for (const [k, v] of Object.entries(S)) {
    if (VARS[k]) H.style.setProperty(VARS[k], v);
    else if (k === 'palette') {
      const [a, b] = S.custom1 && S.palette === 'custom' ? [S.custom1, S.custom2] : (PAL[v] || PAL.vodafone);
      H.style.setProperty('--a1', a); H.style.setProperty('--a2', b);
    } else if (k !== 'custom1' && k !== 'custom2') H.dataset[k] = v;
  }
  $$('[data-k]').forEach(b => { const on = S[b.dataset.k] === b.dataset.v; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); });
  const c1 = $('#c1'), c2 = $('#c2');
  if (c1) { const p = S.palette === 'custom' ? [S.custom1, S.custom2] : PAL[S.palette] || PAL.vodafone; c1.value = p[0]; c2.value = p[1]; }
  store.set('aiv-lab', S);
}
function set(k, v) { S[k] = v; apply(); if (['reveal', 'stagger', 'anim', 'speed', 'draw', 'unit'].includes(k)) replay(); if (k === 'hero' || k === 'anim') hero(); }

/* ---------- lab panel, built from the option list ---------- */
function buildLab() {
  const groups = {};
  LAB.forEach(o => (groups[o[0]] = groups[o[0]] || []).push(o));
  let h = '';
  for (const [g, opts] of Object.entries(groups)) {
    h += '<details' + (g === 'Theme & colour' ? ' open' : '') + '><summary>' + g + '</summary>';
    for (const [, k, label, kind, choices] of opts) {
      h += '<div class="row"><label>' + label + '</label>';
      if (kind === 'swatch') {
        h += '<div class="sw">' + Object.entries(PAL).map(([n, [a, b]]) =>
          '<button title="' + n + '" data-k="palette" data-v="' + n + '" style="background:linear-gradient(135deg,' + a + ',' + b + ')"></button>').join('') + '</div>';
        h += '<div class="colors" style="margin-top:10px">Custom <input type="color" id="c1"> <input type="color" id="c2"></div>';
      } else {
        h += '<div class="seg">' + choices.map(([v, t]) => '<button data-k="' + k + '" data-v="' + v + '">' + t + '</button>').join('') + '</div>';
      }
      h += '</div>';
    }
    h += '</details>';
  }
  $('#labbody').innerHTML = h;
  const custom = () => { S.palette = 'custom'; S.custom1 = $('#c1').value; S.custom2 = $('#c2').value; apply(); };
  $('#c1').oninput = custom; $('#c2').oninput = custom;
}
document.addEventListener('click', e => {
  const b = e.target.closest('[data-k]');
  if (b) { set(b.dataset.k, b.dataset.v); return; }
  const m = e.target.closest('.mark');
  if (m) { const id = m.dataset.id; if (done[id]) delete done[id]; else done[id] = 1; store.set('aiv-done', done); marks(); markBtn(id); return; }
  const t = e.target.closest('.tcard');
  if (t) {
    $$('.side .track').forEach(d => d.open = d.dataset.t === t.dataset.t);
    toggleMenu(true);
    $('.side .track[data-t="' + t.dataset.t + '"]').scrollIntoView({ block: 'start', behavior: S.anim === 'on' ? 'smooth' : 'auto' });
  }
  if (!e.target.closest('#reader') && !e.target.closest('#aa') && $('#reader').classList.contains('open')) setReader(false);
});
function setReader(open) { $('#reader').classList.toggle('open', open); $('#aa').setAttribute('aria-expanded', String(open)); }
$('#aa').onclick = () => setReader(!$('#reader').classList.contains('open'));
function openLab() { $('.lab').classList.add('open'); $('.labbtn').setAttribute('aria-expanded', 'true'); $('.lab').focus(); }
function closeLab() { $('.lab').classList.remove('open'); $('.labbtn').setAttribute('aria-expanded', 'false'); $('.labbtn').focus(); }
$('.labbtn').onclick = openLab;
$('.lab .x').onclick = closeLab;
$('#reset').onclick = () => { S = Object.assign({}, DEF); apply(); replay(); hero(); };
$('#copy').onclick = () => {
  const out = {}; for (const k in S) if (S[k] !== DEF[k]) out[k] = S[k];
  const txt = JSON.stringify(Object.keys(out).length ? out : S, null, 1);
  const ta = $('#json'); ta.value = txt; ta.classList.add('show'); ta.select();
  try { navigator.clipboard.writeText(txt).then(() => { $('#copy').textContent = 'Copied'; setTimeout(() => $('#copy').textContent = 'Copy my choices', 1500); }).catch(() => {}); } catch (e) {}
};
function toggleMenu(open) {
  const was = document.body.classList.contains('nav');
  document.body.classList.toggle('nav', open);
  const m = $('.menu');
  m.setAttribute('aria-expanded', String(open));
  m.setAttribute('aria-label', open ? 'Close the course menu' : 'Open the course menu');
  if (open && !was && getComputedStyle(m).display !== 'none') { const f = $('.side a.on') || $('.side summary'); if (f) f.focus(); }
  if (!open && was && getComputedStyle(m).display !== 'none') m.focus();
}
$('.menu').onclick = () => toggleMenu(!document.body.classList.contains('nav'));
$('.scrim').onclick = () => toggleMenu(false);
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  if ($('.lab').classList.contains('open')) { closeLab(); return; }
  if ($('#reader').classList.contains('open')) { setReader(false); $('#aa').focus(); return; }
  if (document.body.classList.contains('nav')) toggleMenu(false);
});
$('.brand').onclick = () => { location.hash = '#/'; };

/* ---------- sidebar marks ---------- */
function marks() {
  $$('.side li a').forEach(a => {
    let s = a.querySelector('.done');
    if (done[a.dataset.id] && !s) { s = document.createElement('i'); s.className = 'done'; s.textContent = '✓'; a.appendChild(s); }
    if (!done[a.dataset.id] && s) s.remove();
  });
}
function markBtn(id) {
  const b = document.querySelector('.mark[data-id="' + id + '"]'); if (!b) return;
  const read = !!done[id];
  b.classList.toggle('yes', read); b.textContent = read ? '✓ Read' : 'Mark as read'; b.setAttribute('aria-pressed', String(read));
}
function openTo(id) {
  $$('.side a.on').forEach(x => x.classList.remove('on'));
  const a = id && $('.side a[data-id="' + id + '"]'); if (!a) return;
  a.classList.add('on');
  let p = a.parentElement; while (p) { if (p.tagName === 'DETAILS') p.open = true; p = p.parentElement; }
  a.scrollIntoView({ block: 'nearest' });
}

/* ---------- reveal on scroll ---------- */
let io;
function targets(v) {
  return v.id === 'home' ? [...v.querySelectorAll('.hero > *, .tcard, .next h2, .lcard')]
    : [...v.querySelectorAll('.crumb, .badge, h1.t, .lmeta, .toc, .pager a, ' + (S.unit === 'part' ? '.doc .part' : '.doc .part > *'))];
}
function replay() {
  if (io) io.disconnect();
  const v = $('.view:not([hidden])'); if (!v) return;
  const els = targets(v);
  $$('.rv').forEach(el => { el.classList.remove('rv', 'in'); });
  els.forEach(el => { el.classList.add('rv'); el.classList.remove('in'); el.style.removeProperty('--d'); });
  if (S.anim !== 'on') { els.forEach(el => el.classList.add('in')); return; }
  io = new IntersectionObserver(list => {
    let i = 0;
    list.filter(x => x.isIntersecting).forEach(x => {
      const el = x.target;
      if (S.stagger === 'on') el.style.setProperty('--d', (Math.min(i++, 8) * 0.07) + 's');
      el.classList.add('in'); io.unobserve(el);
      if (el.classList.contains('diagram')) draw(el);
      el.querySelectorAll && el.querySelectorAll('.diagram').forEach(draw);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.06 });
  els.forEach(el => io.observe(el));
}
function draw(fig) {
  if (S.anim !== 'on' || S.draw !== 'on') return;
  fig.querySelectorAll('path.flowchart-link, .edgePaths path').forEach((p, i) => {
    let L = 0; try { L = p.getTotalLength(); } catch (e) {}
    if (!L) return;
    p.style.transition = 'none'; p.style.strokeDasharray = L; p.style.strokeDashoffset = L;
    p.getBoundingClientRect();
    p.style.transition = 'stroke-dashoffset 0.9s ease ' + (0.25 + i * 0.12) + 's';
    p.style.strokeDashoffset = 0;
  });
}

/* ---------- home: typing headline, counters ---------- */
let typing;
function hero() {
  const el = $('#home .hero h1 .g'); if (!el) return;
  const full = el.dataset.text || (el.dataset.text = el.textContent);
  clearInterval(typing); el.classList.remove('type'); el.textContent = full;
  if (S.hero !== 'typing' || S.anim !== 'on' || $('#home').hidden) return;
  let n = 0; el.textContent = ''; el.classList.add('type');
  typing = setInterval(() => { el.textContent = full.slice(0, ++n); if (n >= full.length) { clearInterval(typing); setTimeout(() => el.classList.remove('type'), 1500); } }, 55);
}
function counters() {
  $$('#home .meter i').forEach(i => { const w = i.dataset.w; if (S.anim === 'on' && S.count === 'on') { i.style.width = '0'; requestAnimationFrame(() => setTimeout(() => i.style.width = w, 60)); } else i.style.width = w; });
  $$('#home [data-n]').forEach(s => {
    const end = +s.dataset.n;
    if (S.anim !== 'on' || S.count !== 'on' || !end) { s.textContent = end; return; }
    let k = 0; const step = () => { s.textContent = Math.round(end * Math.min(1, ++k / 30)); if (k < 30) requestAnimationFrame(step); }; step();
  });
}

/* ---------- right side: "On this page" with scroll spy ---------- */
let spy;
function onThisPage(v) {
  if (spy) spy.disconnect();
  const nav = v.querySelector('.otp'); if (!nav) return;
  const links = [...nav.querySelectorAll('a[data-to]')], ind = nav.querySelector('.ind');
  const heads = links.map(a => document.getElementById(a.dataset.to)).filter(Boolean);
  const mark = a => {
    links.forEach(x => x.classList.toggle('on', x === a));
    if (a && ind) { ind.style.top = a.offsetTop + 'px'; ind.style.height = a.offsetHeight + 'px'; }
  };
  const pick = () => {
    let cur = heads[0];
    for (const h of heads) if (h.getBoundingClientRect().top < 140) cur = h;
    mark(links.find(a => a.dataset.to === (cur && cur.id)));
  };
  spy = { disconnect() { pickHeading = () => {}; } };
  pickHeading = pick;
  pick();
}
function readbar() {
  const v = $('.lesson:not([hidden])');
  if (!v) { $('.readbar').style.width = '0'; return; }
  const doc = v.querySelector('.doc'), r = doc.getBoundingClientRect();
  const start = window.scrollY + r.top - 84, end = start + doc.offsetHeight - window.innerHeight + 84;
  const p = end <= start ? 100 : Math.max(0, Math.min(100, ((window.scrollY - start) / (end - start)) * 100));
  $('.readbar').style.width = p + '%';
  const m = v.querySelector('.otp .pct i'), t = v.querySelector('.otp .pct span');
  if (m) { m.style.width = p + '%'; t.textContent = Math.round(p) + '% read'; }
}
let pickHeading = () => {}, ticking = false;
window.addEventListener('scroll', () => {
  if (ticking) return; ticking = true;
  requestAnimationFrame(() => { ticking = false; readbar(); pickHeading(); });
}, { passive: true });

/* ---------- routing ---------- */
function show() {
  const id = decodeURIComponent(location.hash.replace(/^#\/?/, ''));
  if (id && !id.startsWith('/') && !document.getElementById('lesson-' + id) && document.getElementById(id)) return; // in-page jump
  if (document.body.classList.contains('nav')) toggleMenu(false);
  $$('.view').forEach(v => { v.hidden = true; v.classList.remove('enter'); });
  const v = (id && document.getElementById('lesson-' + id)) || $('#home');
  v.hidden = false; void v.offsetWidth; v.classList.add('enter');
  if (v.id === 'home') { openTo(null); document.title = 'AIV Learning'; hero(); counters(); }
  else { openTo(id); markBtn(id); document.title = v.dataset.title + ' · AIV Learning'; onThisPage(v); }
  window.scrollTo(0, 0); replay(); readbar();
}
document.addEventListener('click', e => {
  const a = e.target.closest('a[data-to]');
  if (a) { e.preventDefault(); document.getElementById(a.dataset.to).scrollIntoView({ behavior: S.anim === 'on' ? 'smooth' : 'auto', block: 'start' }); }
  const tt = e.target.closest('.totop'); if (tt) window.scrollTo({ top: 0, behavior: S.anim === 'on' ? 'smooth' : 'auto' });
});
window.addEventListener('hashchange', show);
buildLab(); apply(); marks(); show();
"""


def esc(s):
    return html.escape(s, quote=True)


def title_html(name):
    words = name.split()
    if len(words) == 1:
        return f'<span class="g">{esc(name)}</span>'
    return esc(" ".join(words[:-1])) + f' <span class="g">{esc(words[-1])}</span>'


def build(docs: Path, out: Path, lab: bool = True):
    tracks = parse_roadmap(ROADMAP)
    lessons, order = {}, []
    for t in tracks:
        for c in t["concepts"]:
            for it in c["items"]:
                f, is_draft, has_final = find_doc(docs, c["domain"], it["n"])
                if f:
                    lessons[it["n"]] = render_lesson(f, it["n"]) | {"file": f.name, "draft": is_draft, "has_final": has_final}
                    order.append(it["n"])
                    print(f"  lesson {it['n']} {it['name']}  <- {f.name}")
    total = sum(len(c["items"]) for t in tracks for c in t["concepts"])
    if not lessons:
        raise SystemExit("no lessons found: check --docs points at the folder that holds docs/")
    names = {i["n"]: i["name"] for t in tracks for c in t["concepts"] for i in c["items"]}
    final = {n for n in order if lessons[n]["has_final"]}      # a new draft shows, but does not count as done
    drafts = [n for n in order if lessons[n]["draft"]]
    dtag = '<em class="drafttag">Draft</em>'

    # sidebar
    side = []
    for t in tracks:
        side.append(f'<details class="track" data-t="{t["n"]}"><summary><span class="num">{t["n"]}</span>'
                    f'{esc(t["name"])}<span class="chev">▶</span></summary>')
        for c in t["concepts"]:
            cc = sum(1 for i in c["items"] if i["n"] in final)
            side.append(f'<details class="concept"><summary>{esc(c["n"])} {esc(c["name"])}'
                        f'<span class="count">{cc}/{len(c["items"])}</span><span class="chev">▶</span></summary><ul>')
            for i in c["items"]:
                if i["n"] in lessons:
                    side.append(f'<li><a href="#/{i["n"]}" data-id="{i["n"]}"><span class="no">{i["n"]}</span>{esc(i["name"])}'
                                f'{dtag if lessons[i["n"]]["draft"] else ""}</a></li>')
                else:
                    side.append(f'<li><span title="Coming soon"><span class="no">{i["n"]}</span>{esc(i["name"])}'
                                f'<em class="soon">Soon</em></span></li>')
            side.append("</ul></details>")
        side.append("</details>")

    # home
    cards = []
    for t in tracks:
        n_items = sum(len(c["items"]) for c in t["concepts"])
        n_done = sum(1 for c in t["concepts"] for i in c["items"] if i["n"] in final)
        cs = " · ".join(c["name"] for c in t["concepts"])
        nsec = len(t["concepts"])
        cards.append(f'<div class="tcard" data-t="{t["n"]}"><div class="k">Track {t["n"]}</div>'
                     f'<h3>{esc(t["name"])}</h3><p class="cs">{esc(cs)}</p>'
                     f'<div class="meter"><i data-w="{100 * n_done / n_items:.1f}%"></i></div>'
                     f'<div class="f"><span><span data-n="{n_done}">{n_done}</span> of {n_items} lessons</span>'
                     f'<span>{nsec} section{"s" if nsec > 1 else ""}</span></div></div>')
    lcards = "".join(f'<a class="lcard{" isdraft" if lessons[n]["draft"] else ""}" href="#/{n}"><small>{n} · {lessons[n]["minutes"]} min read'
                     f'{dtag if lessons[n]["draft"] else ""}</small><b>{esc(names[n])}</b></a>' for n in order)
    ready = f'Lessons ready ({len(final)})' + (f' · {len(drafts)} draft{"s" if len(drafts) > 1 else ""} waiting for approval' if drafts else "")
    home = (f'<section class="view" id="home"><div class="hero"><span class="badge">AI Vanguard · Learning roadmap</span>'
            f'<h1>Learn AI, <span class="g">one idea at a time</span></h1>'
            f'<p>Five tracks, from the foundations to production. Each lesson explains one roadmap item in plain English, '
            f'checked against its sources.</p></div><div class="tracks">{"".join(cards)}</div>'
            f'<div class="next"><h2>{ready}</h2><div class="lgrid">{lcards}</div></div></section>')

    # lessons
    where = {i["n"]: (t, c) for t in tracks for c in t["concepts"] for i in c["items"]}
    views = []
    for k, n in enumerate(order):
        L, (t, c) = lessons[n], where[n]
        chips = "".join(f'<a href="#{i}" data-to="{i}">{nm}</a>' for i, nm, lv in L["toc"] if lv == 2)
        otp = "".join(f'<li class="l{lv}"><a href="#{i}" data-to="{i}">{nm}</a></li>' for i, nm, lv in L["toc"])
        n_parts = sum(1 for x in L["toc"] if x[2] == 2)
        prev = (f'<a href="#/{order[k-1]}"><small>← Previous</small><b>{order[k-1]} {esc(names[order[k-1]])}</b></a>'
                if k > 0 else "<span></span>")
        nxt = (f'<a class="r" href="#/{order[k+1]}"><small>Next →</small><b>{order[k+1]} {esc(names[order[k+1]])}</b></a>'
               if k + 1 < len(order) else "")
        views.append(
            f'<article class="view lesson" id="lesson-{n}" data-title="{esc(names[n])}" hidden><div class="lessonwrap"><div>'
            f'<div class="crumb"><a href="#/">Home</a> › Track {t["n"]} — {esc(t["name"])} › {esc(c["n"])} {esc(c["name"])}</div>'
            f'<span class="badge">{n} · {esc(names[n])}</span>{dtag if L["draft"] else ""}<h1 class="t">{title_html(names[n])}</h1>'
            + ('<div class="draftnote" role="note"><b>Draft</b> · Waiting for approval. This lesson may still change.</div>' if L["draft"] else "") +
            f'<div class="lmeta"><span>{L["minutes"]} min read</span><span>{n_parts} parts</span>'
            f'<button class="mark" data-id="{n}">Mark as read</button></div>'
            f'<div class="toc">{chips}</div><div class="doc">{L["html"]}</div>'
            f'<div class="pager">{prev}{nxt}</div></div>'
            f'<aside class="otp"><h5>On this page</h5><ol><span class="ind"></span>{otp}</ol>'
            f'<div class="pct"><div class="meter"><i></i></div><span>0% read</span></div>'
            f'<button type="button" class="totop">↑ Back to top</button></aside></div></article>')

    icon = base64.b64encode(ICON.read_bytes()).decode()
    data = json.dumps({"order": order, "lab": LAB, "palettes": PALETTES})
    lab_html = ('<button class="labbtn" aria-expanded="false" aria-controls="lab">✦ Design lab</button>'
                '<aside class="lab" id="lab" aria-labelledby="labtitle" tabindex="-1"><header><div><b id="labtitle">Design lab</b><br>'
                '<small>Try options. Your choices stay in this browser.</small></div>'
                '<button class="iconbtn x" aria-label="Close the Design lab">✕</button></header>'
                '<div class="body" id="labbody"></div>'
                '<footer><button id="reset">Reset</button><button class="main" id="copy">Copy my choices</button></footer>'
                '<div style="padding:0 18px 16px"><textarea id="json" readonly></textarea></div></aside>') if lab else \
               '<div hidden><div id="labbody"></div><button class="labbtn"></button><div class="lab"><button class="x"></button>' \
               '<button id="reset"></button><button id="copy"></button><textarea id="json"></textarea></div></div>'
    reader = ('<div class="pop" id="reader" role="group" aria-label="Reading settings"><h4>Theme</h4><div class="seg"><button data-k="theme" data-v="dark">Dark</button>'
              '<button data-k="theme" data-v="light">Light</button></div><h4>Text size</h4><div class="seg">'
              '<button data-k="size" data-v="s">S</button><button data-k="size" data-v="m">M</button>'
              '<button data-k="size" data-v="l">L</button><button data-k="size" data-v="xl">XL</button></div></div>')
    var_keys = {"content": "--content", "side": "--side", "r": "--r", "lh": "--lh"}
    defaults = {o[1]: o[5] for o in LAB}
    a1, a2 = PALETTES[defaults["palette"]]
    attrs = " ".join(f'data-{k}="{v}"' for k, v in defaults.items() if k not in var_keys and k != "palette")
    style = ";".join([f"--a1:{a1}", f"--a2:{a2}"] + [f"{var_keys[k]}:{defaults[k]}" for k in var_keys])
    page = f"""<!doctype html>
<html lang="en" {attrs} style="{style}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AIV Learning</title>
<style>{font_face()}{CSS}{pygments_css()}</style></head>
<body><div class="glow a"></div><div class="glow b"></div>
<header class="bar"><button class="iconbtn menu" aria-label="Open the course menu" aria-expanded="false" aria-controls="course-menu">☰</button>
<div class="brand"><img alt="" src="data:image/png;base64,{icon}"><span>AIV <span class="g">Learning</span></span></div>
<div class="prog"><span>{len(final)} of {total} lessons</span><div class="meter"><i style="width:{100 * len(final) / total:.1f}%"></i></div></div>
<button class="iconbtn" id="aa" aria-label="Reading settings" aria-expanded="false" aria-controls="reader" title="Theme and text size">Aa</button>{reader}</header>
<div class="readbar"></div>
<div class="wrap"><div class="scrim"></div><nav class="side" id="course-menu" aria-label="Course">{"".join(side)}</nav>
<main>{home}{"".join(views)}</main></div>
{lab_html}
<script type="application/json" id="data">{data}</script>
<script>{JS}</script></body></html>"""
    out.write_text(page, encoding="utf-8")
    print(f"course: {out}  ({len(final)} of {total} lessons, {len(drafts)} draft, {out.stat().st_size / 1024:.0f} KB, lab {'on' if lab else 'off'})")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--docs", required=True, help="the folder that holds docs/<domain>/ (the project root or a staged copy)")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--no-lab", action="store_true", help="leave out the Design lab (once the look is settled)")
    a = ap.parse_args()
    build(Path(a.docs), Path(a.out), lab=not a.no_lab)


if __name__ == "__main__":
    sys.exit(main())
