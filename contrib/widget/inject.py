#!/usr/bin/env python3
"""Post-build hook: add the suggestion widget to the built static site (./site). Idempotent. No network.
Run after `python3 scripts/build_site.py` (build_site.py calls it automatically when this file exists).
- copies contrib/widget/suggest.js to site/suggest.js
- creates site/suggest/index.html (same look as site/about/index.html)
- adds <script src="/suggest.js" defer> before </body> in every site/**/*.html
Touches nothing outside site/."""
import pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
SITE = ROOT / 'site'
TAG = '<script src="/suggest.js" defer></script>'
if not SITE.is_dir():
    sys.exit('site/ missing: run scripts/build_site.py first')
shutil.copy(pathlib.Path(__file__).with_name('suggest.js'), SITE / 'suggest.js')

MAIN = """<h1>Suggest a change</h1>
<p id="suggest-target"></p>
<p>Choose a GitHub issue template. Include a public example and the part ID if you know it.</p>
<ul>
<li><a href="https://github.com/frsport/frsport-parts-taxonomy/issues/new?template=new-term.md">Suggest a missing part</a></li>
<li><a href="https://github.com/frsport/frsport-parts-taxonomy/issues/new?template=synonym-or-rename.md">Add a synonym or correct a name</a></li>
<li><a href="https://github.com/frsport/frsport-parts-taxonomy/issues/new">Report another issue</a></li>
</ul>
<p>Issues are public. Leave out private details and licensed catalog data.</p>
<p><a href="/contribute/">Read the contribution guide</a></p>
<div id="frs-suggest"></div>"""
base = SITE / 'about' / 'index.html'
if base.exists():
    h = base.read_text()
    h = re.sub(r'<title>.*?</title>', '<title>Suggest a change | FR SPORT Parts Taxonomy</title>', h, count=1, flags=re.S)
    h, n = re.subn(r'<main\b[^>]*>.*?</main>', lambda m: '<main id="main-content" tabindex="-1" class="w record-page">' + MAIN + '</main>', h, count=1, flags=re.S)
    if n == 0:
        h = None
else:
    h = None
if h is None:
    h = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Suggest a change | FR SPORT Parts Taxonomy</title><link rel="stylesheet" href="/style.css"></head><body>'
         '<main class="w">' + MAIN + '</main></body></html>')
h = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="Suggest a change to the FR SPORT Parts Taxonomy.">', h, count=1)
h = h.replace('<head>', '<head><meta name="robots" content="noindex">', 1)
h = h.replace(' aria-current="page"', '')
(SITE / 'suggest').mkdir(exist_ok=True)
(SITE / 'suggest' / 'index.html').write_text(h)

n = 0
for p in SITE.rglob('*.html'):
    s = p.read_text()
    if TAG in s or '</body>' not in s:
        continue
    p.write_text(s.replace('</body>', TAG + '</body>', 1))
    n += 1
print(f'contrib: suggest widget added to {n} pages')
