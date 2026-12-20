#!/usr/bin/env python3
"""Build one HTML page where Reem picks a design and a length together.

Usage:
    python3 design_page.py --stories <stories-v2.md> --png-dir <dir> --title "<item> <title>" \
        --design "1|Analogy first|Opens with ..." --design "2|..." ... \
        --score "Short|7|one line" --score "Medium|9|one line" --score "Long|8|one line" \
        --recommend Medium -o /mnt/user-data/outputs/<item>-post-designs.html

<png-dir> must hold the 540x675 previews named d<n>-<short|medium|long>-<k>.png
(Short has k=1, Medium k=1..2, Long k=1..3), rendered with render.py --preview.
The caption panel shows each story section exactly as build_caption.py will copy it.
The page is self-contained: images are embedded as JPEG data URIs.
"""
import argparse
import base64
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image

SLIDES = {"short": 1, "medium": 2, "long": 3}


def story_sections(path):
    text = Path(path).read_text()
    out = {}
    for name in ("Short", "Medium", "Long"):
        m = re.search(rf"^## {name}\b.*?$\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        if not m:
            sys.exit(f"stories file has no '## {name}' section")
        out[name.lower()] = m.group(1).strip()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stories", required=True)
    ap.add_argument("--png-dir", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--design", action="append", required=True, help="n|name|one-line description")
    ap.add_argument("--score", action="append", required=True, help="Length|score|one line")
    ap.add_argument("--recommend", required=True, choices=["Short", "Medium", "Long"])
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()

    designs = {}
    for d in a.design:
        n, name, desc = d.split("|", 2)
        designs[int(n)] = (name, desc)
    scores = {}
    for s in a.score:
        length, val, line = s.split("|", 2)
        scores[length.lower()] = [int(val), line]

    imgs, missing = {}, []
    for n in designs:
        for length, count in SLIDES.items():
            for k in range(1, count + 1):
                p = Path(a.png_dir) / f"d{n}-{length}-{k}.png"
                if not p.exists():
                    missing.append(p.name)
                    continue
                buf = io.BytesIO()
                Image.open(p).convert("RGB").save(buf, "JPEG", quality=88)
                imgs[f"d{n}-{length}-{k}"] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    if missing:
        sys.exit("missing previews: " + ", ".join(missing))

    stories = story_sections(a.stories)
    data = {
        "imgs": imgs, "stories": stories,
        "words": {k: len(v.split()) for k, v in stories.items()},
        "names": {n: v[0] for n, v in designs.items()},
        "desc": {n: v[1] for n, v in designs.items()},
        "score": scores, "rec": a.recommend.lower(), "title": a.title,
    }
    html = PAGE.replace("__DATA__", json.dumps(data)).replace("__TITLE__", a.title)
    Path(a.out).write_text(html)
    print(f"wrote {a.out} ({Path(a.out).stat().st_size // 1024} KB, {len(imgs)} slides)")


PAGE = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Post Designs</title>
<style>
:root{--bg:#121214;--panel:#1c1c20;--line:#2e2d33;--text:#ecebef;--muted:#a5a2ab;--red:#E60000;--purple:#B65AC8;}
@media (prefers-color-scheme: light){:root:not([data-theme="dark"]){--bg:#f6f5f8;--panel:#ffffff;--line:#dedbe3;--text:#1a1a1d;--muted:#5d5a63;}}
:root[data-theme="dark"]{--bg:#121214;--panel:#1c1c20;--line:#2e2d33;--text:#ecebef;--muted:#a5a2ab;}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}
.wrap{max-width:1240px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:22px;margin:0 0 4px}.sub{color:var(--muted);margin:0 0 20px}
.controls{display:flex;flex-wrap:wrap;gap:18px;margin-bottom:18px}
.group .t{display:block;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-bottom:6px}
.seg{display:flex;flex-wrap:wrap;gap:6px}
.seg button{border:1px solid var(--line);background:var(--panel);color:var(--text);padding:8px 12px;border-radius:999px;cursor:pointer;font:inherit}
.seg button.on{border-color:var(--red);background:var(--red);color:#fff}
.info{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-bottom:16px}
.info b{color:var(--purple)}
.slides{display:flex;gap:14px;overflow-x:auto;padding-bottom:8px;scroll-snap-type:x mandatory}
.slide{flex:0 0 auto;width:min(380px,86vw);scroll-snap-align:start}
.slide img{width:100%;display:block;border-radius:10px;border:1px solid var(--line)}
.slide .n{font-size:12px;color:var(--muted);margin-top:6px;letter-spacing:.06em}
.cap{margin-top:22px;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.cap h2{font-size:16px;margin:0 0 8px}.cap .meta{color:var(--muted);font-size:13px;margin-bottom:10px}
.cap p{margin:0 0 10px;white-space:pre-wrap}
.pick{margin-top:16px;color:var(--muted);font-size:14px}
</style></head><body><div class="wrap">
<h1>__TITLE__: post designs</h1>
<p class="sub">Pick a design and a length. Every word on the slides comes from the agreed story. The caption under the slides is the story, posted word for word, with hashtags added.</p>
<div class="controls">
 <div class="group"><span class="t">Design</span><div class="seg" id="dseg"></div></div>
 <div class="group"><span class="t">Length</span><div class="seg" id="lseg"></div></div>
</div>
<div class="info" id="info"></div>
<div class="slides" id="slides"></div>
<div class="cap"><h2>Caption (the story)</h2><div class="meta" id="meta"></div><div id="story"></div></div>
<p class="pick" id="pick"></p>
</div>
<script>
const D=__DATA__;
const ids=Object.keys(D.names).map(Number).sort();
let d=ids[0],L=D.rec;
const Ls=[['short','Short · 1 slide'],['medium','Medium · 2 slides'],['long','Long · 3 slides']];
function btns(){
 const ds=document.getElementById('dseg');ds.innerHTML='';
 ids.forEach(i=>{const b=document.createElement('button');b.textContent=i+' · '+D.names[i];b.className=i===d?'on':'';b.onclick=()=>{d=i;draw()};ds.appendChild(b)});
 const ls=document.getElementById('lseg');ls.innerHTML='';
 Ls.forEach(([k,t])=>{const b=document.createElement('button');b.textContent=t+(k===D.rec?'  ★':'');b.className=k===L?'on':'';b.onclick=()=>{L=k;draw()};ls.appendChild(b)});
}
function draw(){
 btns();
 const n={short:1,medium:2,long:3}[L];
 document.getElementById('info').innerHTML='<b>Design '+d+' · '+D.names[d]+'</b> — '+D.desc[d];
 const s=document.getElementById('slides');s.innerHTML='';
 for(let k=1;k<=n;k++){const w=document.createElement('div');w.className='slide';
  const img=document.createElement('img');img.alt='Design '+d+' slide '+k;img.src=D.imgs['d'+d+'-'+L+'-'+k];
  const c=document.createElement('div');c.className='n';c.textContent='SLIDE '+k+' OF '+n;w.appendChild(img);w.appendChild(c);s.appendChild(w)}
 const sc=D.score[L];
 document.getElementById('meta').textContent=D.words[L]+' words · score '+sc[0]+'/10 · '+sc[1]+(L===D.rec?' (recommended)':'');
 const st=document.getElementById('story');st.innerHTML='';
 D.stories[L].split(/\n\s*\n/).forEach(p=>{const e=document.createElement('p');e.textContent=p;st.appendChild(e)});
 document.getElementById('pick').textContent='To choose, tell Claude: "Design '+d+', '+L[0].toUpperCase()+L.slice(1)+'".';
}
draw();
</script></body></html>'''

if __name__ == "__main__":
    main()
