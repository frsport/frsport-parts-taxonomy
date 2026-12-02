#!/usr/bin/env python3
"""Build the static site for taxonomy.frsport.com from data/*.json.
Writes only under ./site/ (build output, not committed). No network."""
import json, html, pathlib, shutil, collections
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
OUT = ROOT / 'site'
T = json.load(open(DATA / 'terms.json'))
C = json.load(open(DATA / 'categories.json'))
SRC = json.load(open(DATA / 'synonym-sources.json')) if (DATA / 'synonym-sources.json').exists() else {'sources': {}}
BRAND_SYN = {}
for _tid, _ents in (SRC.get('sources') or {}).items():
    for _e in _ents or []:
        src = str((_e or {}).get('source') or '')
        if src.startswith('brand:') and _e.get('synonym'):
            BRAND_SYN.setdefault(_tid, set()).add(_e['synonym'].casefold())
terms = [t for t in T['terms'] if 'merged_into' not in t]
cats = [c for c in C['categories'] if 'merged_into' not in c]
e = lambda s: html.escape(str(s), quote=True)
VT = {'car': 'Car', 'light_truck': 'Light truck', 'hd_truck': 'Heavy-duty truck', 'motorcycle': 'Motorcycle',
      'scooter': 'Scooter', 'atv_utv': 'ATV / UTV', 'snowmobile': 'Snowmobile', 'pwc': 'Personal watercraft',
      'marine': 'Marine', 'rv': 'RV', 'bicycle_ebike': 'Bicycle / e-bike'}
import re, sys
REPO = 'https://github.com/frsport/frsport-parts-taxonomy'
if T.get('repository') != REPO: sys.exit('ABORT: unexpected repository URL in data')
TID, CID = re.compile(r'FRS-T-[0-9]{4,}'), re.compile(r'FRS-C-[0-9]{4,}')
for records, active, pattern in [(T['terms'], terms, TID), (C['categories'], cats, CID)]:
    live_ids = {record['id'] for record in active}
    for record in records:
        if not pattern.fullmatch(record['id']):
            sys.exit(f"ABORT: bad id {record['id']!r}")
        if 'merged_into' in record and record['merged_into'] not in live_ids:
            sys.exit(f"ABORT: {record['id']} has no active redirect target")
for t in terms:
    if not all(CID.fullmatch(t[key]['id']) for key in ('category', 'subcategory')):
        sys.exit(f"ABORT: bad category id on {t['id']}")
for c in cats:
    if c['parent_id'] is not None and not CID.fullmatch(c['parent_id']):
        sys.exit(f"ABORT: bad parent id on {c['id']}")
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
byid = {c['id']: c for c in cats}
kids = collections.defaultdict(list)
for c in cats: kids[c['parent_id']].append(c)
tg = collections.defaultdict(list)
for t in terms: tg[t['subcategory']['id']].append(t)
fams = [c for c in cats if c['level'] == 1]
def w(path, s):
    p = (OUT / path).resolve()
    if OUT.resolve() not in p.parents: sys.exit(f'ABORT: path escapes site/: {path}')
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(s)

# Home
cards = ''.join(f'<div class="card"><h3><a href="c/{f["id"]}/">{e(f["name"])}</a></h3><div class="mut">{sum(len(tg[g["id"]]) for g in kids[f["id"]])} part types</div>'
                + ''.join(f'<a class="pill" href="c/{g["id"]}/">{e(g["name"])}</a>' for g in kids[f['id']]) + '</div>' for f in fams)
w('index.html', page('FR SPORT Parts Taxonomy', f"""<h1>FR SPORT Parts Taxonomy</h1>
<p class="mut">An open, shopper-first list of {len(terms):,} vehicle and performance part types in {len(fams)} categories and {len(cats)-len(fams)} subcategories. Each part type has common synonyms, vehicle-type tags, and links to the Shopify Standard Product Taxonomy and Google product categories.</p>
<p><input id="q" placeholder="Search part types and synonyms, e.g. cold air intake, carrier bearing" onkeydown="if(event.key==='Enter')location.href='search/?q='+encodeURIComponent(this.value)"></p>
<div class="grid">{cards}</div>""", 0, 'Open-source vehicle parts taxonomy: part types, synonyms, Shopify and Google category links.'))

# Category pages
for c in cats:
    d = 2
    if c['level'] == 1:
        body = f'<div class="crumb"><a href="../../">Home</a></div><h1>{e(c["name"])}</h1><p class="mut">{e(c["description"])}</p><div class="grid">' + ''.join(
            f'<div class="card"><h3><a href="../{g["id"]}/">{e(g["name"])}</a></h3><div class="mut">{len(tg[g["id"]])} part types</div></div>' for g in kids[c['id']]) + '</div>'
    else:
        p = byid.get(c['parent_id'])
        lst = sorted(tg[c['id']], key=lambda t: t['name'].lower())
        body = (f'<div class="crumb"><a href="../../">Home</a> › <a href="../{p["id"]}/">{e(p["name"])}</a></div>' if p else '') + \
            f'<h1>{e(c["name"])}</h1><p class="mut">{e(c["description"])}</p><p class="mut">{len(lst)} part types · <code>{c["id"]}</code></p><ul class="terms">' + \
            ''.join(f'<li><a href="../../t/{t["id"]}/">{e(t["name"])}</a></li>' for t in lst) + '</ul>'
    w(f'c/{c["id"]}/index.html', page(f'{c["name"]} | FR SPORT Parts Taxonomy', body, d, c['description']))

# Term pages
for t in terms:
    category, subcategory = t['category'], t['subcategory']
    category_path = f'<a href="../../c/{category["id"]}/">{e(category["name"])}</a> › <a href="../../c/{subcategory["id"]}/">{e(subcategory["name"])}</a>'
    rows = [('ID', f'<code>{t["id"]}</code>'),
            ('Synonyms', ''.join(f'<span class="pill">{e(s)}</span>' for s in t['synonyms'] if s.casefold() not in BRAND_SYN.get(t['id'], set())) or '<span class="mut">None yet</span>'),
            ('Vehicle types', ''.join(f'<span class="pill">{e(VT.get(v, v))}</span>' for v in t['vehicle_types']) or '<span class="mut">Not set</span>')]
    brand_pills = ''.join(f'<span class="pill">{e(s)}</span>' for s in t['synonyms'] if s.casefold() in BRAND_SYN.get(t['id'], set()))
    if brand_pills:
        rows.append(('Brand names', brand_pills))
    if positions := t.get('attributes', {}).get('position'):
        rows.append(('Position', ', '.join(e(value) for value in positions)))
    s = t.get('shopify')
    rows.append(('Shopify category', f'{e(s["path"])}<br><code>{e(s["gid"])}</code>' if s else '<span class="mut">Not mapped yet</span>'))
    g = t.get('google')
    rows.append(('Google product category', f'{e(g["path"])}<br><code>{e(g["id"])}</code>' if g else '<span class="mut">Not mapped yet</span>'))
    body = f'<div class="crumb"><a href="../../">Home</a> › {category_path}</div><h1>{e(t["name"])}</h1><p>{e(t["definition"])}</p><table>' + \
        ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in rows) + f'</table><p class="mut">See a mistake? <a href="{REPO}/issues/new">Open an issue</a> or send a pull request.</p>'
    w(f't/{t["id"]}/index.html', page(f'{t["name"]} | FR SPORT Parts Taxonomy', body, 2, t['definition']))

# Keep old bookmarks working in a static file browser and on the Worker.
redirect_aliases = collections.defaultdict(list)
for directory, records, active in [('c', C['categories'], cats), ('t', T['terms'], terms)]:
    active_names = {record['id']: record['name'] for record in active}
    for record in records:
        if 'merged_into' not in record:
            continue
        target_id = record['merged_into']
        target_name = e(active_names[target_id])
        target_url = f'../{target_id}/'
        w(f'{directory}/{record["id"]}/index.html', f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{target_name} | FR SPORT Parts Taxonomy</title>
<link rel="canonical" href="{target_url}"><meta http-equiv="refresh" content="0; url={target_url}"></head>
<body><p>{e(record['name'])} has moved to <a href="{target_url}">{target_name}</a>.</p></body></html>''')
        if directory == 't':
            redirect_aliases[target_id].extend([record['name'], *record['synonyms']])

# Search
idx = []
for t in terms:
    names = [*t['synonyms'], *redirect_aliases[t['id']]]
    aliases = []
    seen = {t['name'].casefold()}
    for alias in names:
        if alias.casefold() not in seen:
            aliases.append(alias)
            seen.add(alias.casefold())
    idx.append([t['id'], t['name'], aliases, t['subcategory']['name'], t['category']['name']])
w('search-index.json', json.dumps(idx, ensure_ascii=False, separators=(',', ':')))
w('search/index.html', page('Search | FR SPORT Parts Taxonomy', """<h1>Search part types</h1><p><input id="q" autofocus placeholder="Type a part name or synonym"></p><p id="n" class="mut"></p><ul id="res"></ul>
<script>
let I=[];const q=document.getElementById('q'),R=document.getElementById('res'),N=document.getElementById('n');
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const nz=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
function run(){const v=nz(q.value);history.replaceState(null,'','?q='+encodeURIComponent(q.value));if(!v){R.innerHTML='';N.textContent=I.length+' part types';return}
const w=v.split(' ');let out=[];for(const t of I){const n=nz(t[1]),sy=t[2].map(nz),all=[n,...sy].join(' | ')+' | '+nz(t[3]);
if(!w.every(x=>all.includes(x)))continue;let s=n===v?0:sy.includes(v)?1:n.startsWith(v)?2:n.includes(v)?3:sy.some(y=>y.includes(v))?4:5;out.push([s,t])}
out.sort((a,b)=>a[0]-b[0]||a[1][1].localeCompare(b[1][1]));N.textContent=out.length+' matches';
R.innerHTML=out.slice(0,200).map(([s,t])=>{const m=t[2].filter(y=>w.every(x=>nz(y).includes(x)));return '<li><a href="../t/'+t[0]+'/">'+esc(t[1])+'</a> <span class="mut">· '+esc(t[4])+' › '+esc(t[3])+(m.length?' · also: '+esc(m.slice(0,3).join(', ')):'')+'</span></li>'}).join('')}
fetch('../search-index.json').then(r=>r.json()).then(d=>{I=d;q.value=new URLSearchParams(location.search).get('q')||'';run()});q.addEventListener('input',run);
</script>""", 1))

# About + data
w('about/index.html', page('About | FR SPORT Parts Taxonomy', f"""<h1>About</h1>
<p>The FR SPORT Parts Taxonomy is an open list of vehicle and performance part types, written in the words shoppers and mechanics use. It is organized part type first, then tagged by vehicle type (car, truck, motorcycle, powersports, marine, bicycle and more).</p>
<p>Each part type has a stable ID (<code>FRS-T-0001</code>), synonyms, a category and subcategory (<code>FRS-C-0001</code>), and, where one fits, a link to the <a href="https://github.com/Shopify/product-taxonomy">Shopify Standard Product Taxonomy</a> and the matching Google product category from Shopify's official open-source crosswalk.</p>
<h2>Download</h2><ul><li><a href="../data/terms.json">terms.json</a> ({len(terms):,} active part types)</li><li><a href="../data/categories.json">categories.json</a> ({len(cats)} active categories and subcategories)</li></ul>
<h2>Contribute</h2><p>Suggestions are welcome. Read <a href="{REPO}/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>, then open an issue or a pull request on <a href="{REPO}">GitHub</a>.</p>
<h2>License</h2><p>MIT. Shopify taxonomy names and IDs come from Shopify/product-taxonomy (MIT).</p>""", 1))
(OUT / 'data').mkdir()
shutil.copy(DATA / 'terms.json', OUT / 'data/terms.json'); shutil.copy(DATA / 'categories.json', OUT / 'data/categories.json')
w('404.html', page('Not found | FR SPORT Parts Taxonomy', '<h1>Page not found</h1><p><a href="/">Back to the taxonomy</a> or <a href="/search/">search</a>.</p>', 0).replace('href="style.css"', 'href="/style.css"').replace('<a href="">', '<a href="/">').replace('href="search/"', 'href="/search/"').replace('href="about/"', 'href="/about/"'))
w('robots.txt', 'User-agent: *\nAllow: /\nSitemap: https://taxonomy.frsport.com/sitemap.xml\n')
urls = ['', 'search/', 'about/'] + [f'c/{c["id"]}/' for c in cats] + [f't/{t["id"]}/' for t in terms]
w('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>https://taxonomy.frsport.com/{u}</loc></url>' for u in urls) + '</urlset>\n')
print('pages', len(urls), 'files', sum(1 for _ in OUT.rglob('*') if _.is_file()))

# Optional contribution widget (see docs/CONTRIBUTIONS.md). No-op when contrib/ is absent.
_inject = ROOT / 'contrib' / 'widget' / 'inject.py'
if _inject.exists():
    import runpy; runpy.run_path(str(_inject))
