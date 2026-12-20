// Render every category of a built ad-maker page in both formats, with its sample story and a
// very long story, exactly as the Download button does (html-to-image, 1080 px wide, scale 1).
//
// Usage: node render_check.js <ad-maker.html> <out-dir> [category-key ...]
// Needs: playwright (require('playwright')) and html-to-image@1.11.11 — the script fetches the
// npm package into <out-dir>/.h2i if it is not there (CDN scripts may be blocked in a sandbox).
// Writes <key>-<format>[-long].png and prints the fitted story font size per render.
// A story font at the 20px floor means the text is too long for the box: flag it.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');

const LONG = 'أسرة بسيطة حالتها الصحية والمعيشية صعبة جداً، الأم بتعاني من مرض مزمن ومحتاجة متابعة مستمرة، والأب عامل يومية دخله ضعيف ومش ثابت، وعندهم ٤ أطفال في مراحل التعليم المختلفة. البيت سقفه بيسرّب مية في الشتا والحيطان متشققة والحمام مش صالح للاستخدام، ومحتاجين مساعدة ضرورية عشان يعيشوا حياة كريمة ومستقرة زي أي أسرة.';

(async () => {
  const [page, outDir, ...only] = process.argv.slice(2);
  if (!page || !outDir) { console.log('usage: node render_check.js <ad-maker.html> <out-dir> [keys...]'); process.exit(1); }
  fs.mkdirSync(outDir, { recursive: true });
  const h2iDir = path.join(outDir, '.h2i');
  const h2i = path.join(h2iDir, 'package/dist/html-to-image.js');
  if (!fs.existsSync(h2i)) {
    fs.mkdirSync(h2iDir, { recursive: true });
    execSync('npm pack html-to-image@1.11.11 --silent', { cwd: h2iDir });
    execSync('tar xzf html-to-image-1.11.11.tgz', { cwd: h2iDir });
  }
  let html = fs.readFileSync(page, 'utf8').replace(
    /<script src="https:\/\/cdn\.jsdelivr\.net\/npm\/html-to-image@[^"]+"><\/script>/,
    `<script src="file://${path.resolve(h2i)}"></script>`);
  const local = path.join(outDir, '.local.html');
  fs.writeFileSync(local, `<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1"></head><body>${html}</body></html>`);

  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1200, height: 2100 } });
  p.on('pageerror', e => console.log('PAGE ERROR:', e.message));
  await p.goto('file://' + path.resolve(local));
  await p.waitForTimeout(700);
  const keys = only.length ? only : await p.evaluate(() => Object.keys(CATS));
  for (const key of keys) {
    await p.selectOption('#cat', key); await p.waitForTimeout(200);
    for (const variant of ['sample', 'long']) {
      if (variant === 'long') await p.fill('#story', LONG);
      else await p.evaluate(k => { const s = CATS[k].sample; const set = (id, v) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event('input')); }; set('story', s.story); set('target', s.target); set('collected', s.collected); }, key);
      for (const fmt of ['post', 'story']) {
        await p.click('#fmt-' + fmt); await p.waitForTimeout(250);
        const res = await p.evaluate(async () => {
          const blob = await renderPng();
          const url = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(fr.result); fr.readAsDataURL(blob); });
          return { url, font: getComputedStyle(document.getElementById('quoteText')).fontSize };
        });
        const file = path.join(outDir, `${key}-${fmt}${variant === 'long' ? '-long' : ''}.png`);
        fs.writeFileSync(file, Buffer.from(res.url.split(',')[1], 'base64'));
        const px = parseFloat(res.font);
        console.log(`${key} ${fmt} ${variant}: story font ${px.toFixed(1)}px${px <= 20.5 ? '  <-- AT FLOOR, text too long' : ''}  -> ${file}`);
      }
    }
  }
  await b.close();
})();
