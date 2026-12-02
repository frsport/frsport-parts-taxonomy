#!/usr/bin/env python3
"""Build the static site for taxonomy.frsport.com from data/*.json.
Writes only under ./site/ (build output, not committed). No network."""
import json, html, pathlib, shutil, collections
from build_explorer import build_explorer, category_ref
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
OUT = ROOT / 'site'
T = json.load(open(DATA / 'terms.json'))
C = json.load(open(DATA / 'categories.json'))
terms, cats = T['terms'], C['categories']
e = lambda s: html.escape(str(s), quote=True)
import sys
REPO = 'https://github.com/frsport/frsport-parts-taxonomy'
if T.get('repository') != REPO: sys.exit('ABORT: unexpected repository URL in data')
CSS = """
:root{--fg:#111;--mut:#5b6470;--bg:#fff;--card:#f6f7f9;--acc:#d71920;--line:#e3e6ea}
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--fg);background:var(--bg)}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
header{border-bottom:3px solid var(--acc);background:#111;color:#fff}header .w{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header a{color:#fff;font-weight:700}header nav a{font-weight:500;margin-right:14px;opacity:.9}
.w{max-width:1100px;margin:0 auto;padding:14px 20px}h1{font-size:1.8rem;margin:.4em 0}h2{margin-top:1.6em}
.mut{color:var(--mut)}.crumb{font-size:.9rem;color:var(--mut)}.pill{display:inline-block;background:var(--card);border:1px solid var(--line);border-radius:99px;padding:2px 10px;margin:2px 4px 2px 0;font-size:.9rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.card h3{margin:0 0 6px;font-size:1.05rem}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:8px;border-bottom:1px solid var(--line);vertical-align:top}
th{width:190px;color:var(--mut);font-weight:600}code{background:var(--card);padding:1px 5px;border-radius:4px}
#q{width:100%;font-size:1.1rem;padding:12px 14px;border:2px solid var(--line);border-radius:10px}#q:focus{outline:none;border-color:var(--acc)}
ul.terms{columns:2 300px;padding-left:18px}ul.terms li{break-inside:avoid;margin:3px 0}#res li{margin:6px 0}
footer{border-top:1px solid var(--line);margin-top:40px}footer .w{font-size:.9rem;color:var(--mut)}
"""
def page(title, body, depth, desc=''):
    r = '../' * depth
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc or title)}"><link rel="stylesheet" href="{r}style.css"></head><body>
<header><div class="w"><a href="{r}">FR SPORT Parts Taxonomy</a><nav><a href="{r}">Browse</a><a href="{r}search/">Search</a><a href="{r}about/">About</a><a href="{REPO}">GitHub</a></nav></div></header>
<main class="w">{body}</main>
<footer><div class="w">Open data under the MIT License. {len(terms):,} part types. Version {e(T['version'])}. Maintained by <a href="https://frsport.com">FR SPORT</a>. <a href="{REPO}">Contribute on GitHub</a>.</div></footer></body></html>"""

if OUT.exists(): shutil.rmtree(OUT)  # build output only, rebuilt each run
OUT.mkdir()
(OUT / 'style.css').write_text(CSS)
kids = collections.defaultdict(list)
for c in cats:
    if 'merged_into' not in c: kids[c['parent_id']].append(c)
tg = collections.defaultdict(list)
for t in terms:
    if 'merged_into' not in t: tg[category_ref(t, 'subcategory', 'group')].append(t)
fams = [c for c in cats if c.get('level') == 1 and 'merged_into' not in c]
def w(path, s):
    p = (OUT / path).resolve()
    if OUT.resolve() not in p.parents: sys.exit(f'ABORT: path escapes site/: {path}')
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(s)

# Home
cards = ''.join(f'<div class="card"><h3><a href="c/{f["id"]}/">{e(f["name"])}</a></h3><div class="mut">{sum(len(tg[g["id"]]) for g in kids[f["id"]])} part types</div>'
                + ''.join(f'<a class="pill" href="c/{g["id"]}/">{e(g["name"])}</a>' for g in kids[f['id']]) + '</div>' for f in fams)
w('index.html', page('FR SPORT Parts Taxonomy', f"""<h1>FR SPORT Parts Taxonomy</h1>
<p class="mut">An open, shopper-first list of {len(terms):,} vehicle and performance part types in {len(fams)} families and {len(cats)-len(fams)} groups. Each part type has common synonyms, vehicle-type tags, and links to the Shopify Standard Product Taxonomy and Google product categories.</p>
<p><input id="q" placeholder="Search part types and synonyms, e.g. cold air intake, carrier bearing" onkeydown="if(event.key==='Enter')location.href='search/?q='+encodeURIComponent(this.value)"></p>
<div class="grid">{cards}</div>""", 0, 'Open-source vehicle parts taxonomy: part types, synonyms, Shopify and Google category links.'))

# Browse, search and permanent category/term links
build_explorer(w, T, C, DATA)

# About + data
w('about/index.html', page('About | FR SPORT Parts Taxonomy', f"""<h1>About</h1>
<p>The FR SPORT Parts Taxonomy is an open list of vehicle and performance part types, written in the words shoppers and mechanics use. It is organized part type first, then tagged by vehicle type (car, truck, motorcycle, powersports, marine, bicycle and more).</p>
<p>Each part type has a stable ID (<code>FRS-T-0001</code>), synonyms, a family and group (<code>FRS-C-0001</code>), and, where one fits, a link to the <a href="https://github.com/Shopify/product-taxonomy">Shopify Standard Product Taxonomy</a> and the matching Google product category from Shopify's official open-source crosswalk.</p>
<h2>Download</h2><ul><li><a href="../data/terms.json">terms.json</a> ({len(terms):,} part types)</li><li><a href="../data/categories.json">categories.json</a> ({len(cats)} families and groups)</li></ul>
<h2>Contribute</h2><p>Suggestions are welcome. Read <a href="{REPO}/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>, then open an issue or a pull request on <a href="{REPO}">GitHub</a>.</p>
<h2>License</h2><p>MIT. Shopify taxonomy names and IDs come from Shopify/product-taxonomy (MIT).</p>""", 1))
(OUT / 'data').mkdir()
shutil.copy(DATA / 'terms.json', OUT / 'data/terms.json'); shutil.copy(DATA / 'categories.json', OUT / 'data/categories.json')
w('404.html', page('Not found | FR SPORT Parts Taxonomy', '<h1>Page not found</h1><p><a href="/">Back to the taxonomy</a> or <a href="/search/">search</a>.</p>', 0).replace('href="style.css"', 'href="/style.css"').replace('<a href="">', '<a href="/">').replace('href="search/"', 'href="/search/"').replace('href="about/"', 'href="/about/"'))
w('robots.txt', 'User-agent: *\nAllow: /\nSitemap: https://taxonomy.frsport.com/sitemap.xml\n')
urls = ['', 'explorer/', 'search/', 'about/'] + [f'c/{c["id"]}/' for c in cats if 'merged_into' not in c] + [f't/{t["id"]}/' for t in terms if 'merged_into' not in t]
w('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>https://taxonomy.frsport.com/{u}</loc></url>' for u in urls) + '</urlset>\n')
print('pages', len(urls), 'files', sum(1 for _ in OUT.rglob('*') if _.is_file()))
