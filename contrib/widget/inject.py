#!/usr/bin/env python3
"""Post-build hook: add the suggestion widget to the built static site (./site). Idempotent. No network.
Run after `python3 scripts/build_site.py` (build_site.py calls it automatically when this file exists).
- copies contrib/widget/suggest.js to site/suggest.js
- creates site/suggest/index.html (same look as site/about/index.html) unless the build already made it
- adds <script src="/suggest.js" defer> before </body> in every site/**/*.html
Touches nothing outside site/."""
import pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
SITE = ROOT / 'site'
TAG = '<script src="/suggest.js" defer></script>'
if not SITE.is_dir():
    sys.exit('site/ missing: run scripts/build_site.py first')
shutil.copy(pathlib.Path(__file__).with_name('suggest.js'), SITE / 'suggest.js')

MAIN = '<h1>Suggest a change</h1><p>Spot a missing part, a wrong name, a missing synonym or a bad mapping? Tell us. Use the words mechanics and enthusiasts use.</p><p>If you are classifying a product and the right term is not here, open the closest term and click <strong>Missing term</strong>. Tag the product with that closest term for now, send the name you need plus the product title or SKU, and keep going. The review panel adds the term; catalog bots later use the reassign list in <code>data/reassign-queue.jsonl</code> to move the product. Nothing is written to the store from this site.</p><div id="frs-suggest"><noscript>Turn on JavaScript to use this form, or open an issue on GitHub.</noscript></div>'
target = SITE / 'suggest' / 'index.html'
base = SITE / 'about' / 'index.html'
if target.exists() and 'id="frs-suggest"' in target.read_text():
    h = None  # scripts/build_site.py already wrote the suggest page in the site layout
elif base.exists():
    h = base.read_text()
    h = re.sub(r'<title>.*?</title>', '<title>Suggest a change | FR SPORT Parts Taxonomy</title>', h, count=1, flags=re.S)
    h, n = re.subn(r'<main\b[^>]*>.*?</main>', lambda m: '<main id="main-content" tabindex="-1" class="w">' + MAIN + '</main>', h, count=1, flags=re.S)
    if n == 0:
        h = None
else:
    h = None
if h is None and not (target.exists() and 'id="frs-suggest"' in target.read_text()):
    h = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Suggest a change | FR SPORT Parts Taxonomy</title><link rel="stylesheet" href="/style.css"></head><body>'
         '<main class="w">' + MAIN + '</main></body></html>')
if h is not None:
    h = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="Suggest a change to the FR SPORT Parts Taxonomy.">', h, count=1)
    h = h.replace('<head>', '<head><meta name="robots" content="noindex">', 1)
    (SITE / 'suggest').mkdir(exist_ok=True)
    target.write_text(h)

n = 0
for p in SITE.rglob('*.html'):
    s = p.read_text()
    if TAG in s or '</body>' not in s:
        continue
    p.write_text(s.replace('</body>', TAG + '</body>', 1))
    n += 1
print(f'contrib: suggest widget added to {n} pages')
