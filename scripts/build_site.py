#!/usr/bin/env python3
"""Build the static site for taxonomy.frsport.com from data/*.json.
Writes only under ./site/ (build output, not committed). No network."""
import json, html, pathlib, shutil, collections
from build_explorer import build_explorer
from content_pages import content_pages
from explorer_mappings import public_mapping_rows
from site_content import (SUGGEST_LEAD, homepage, layout, notfound_page, reading_page,
                          release_context, suggest_article)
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
      'marine': 'Marine', 'rv': 'RV', 'bicycle_ebike': 'Bicycle / e-bike', 'non_vehicle': 'Non-vehicle'}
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
def page(title, body, depth, desc='', active=''):
    return layout(title, body, desc, version=T['version'], active=active, main_class='w record-page', browse_url='/explorer/')

if OUT.exists(): shutil.rmtree(OUT)  # build output only, rebuilt each run
OUT.mkdir()
(OUT / 'style.css').write_text(CSS)
shutil.copytree(ROOT / 'scripts' / 'site_assets', OUT / 'assets')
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
            ('Vehicle types', ''.join(f'<span class="pill">{e(VT.get(v, v))}</span>' for v in (t['vehicle_types'] or ['non_vehicle'])))]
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

# Search index (simple search and explorer both use names + synonyms, including retired names)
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

# Explorer (also writes /explorer/ and /search/)
build_explorer(w, T, C, DATA)

# Homepage, guides, downloads
context = release_context(T, T['terms'], C['categories'], public_mapping_rows(DATA))
context['download_bytes'] = {name: (DATA / name).stat().st_size for name in ('terms.json', 'categories.json')}
w('index.html', layout(
    'FR SPORT Parts Taxonomy',
    homepage(context, T['terms'], C['categories']),
    'A free field guide to the names people use at the parts counter, mapped to Shopify, Google Shopping, Meta and Microsoft categories.',
    version=T['version'], main_class='home-page', browse_url='/explorer/'))
guides = content_pages(context)
for slug, (title, description, article) in guides.items():
    body = reading_page(slug, title, description, article)
    w(f'{slug}/index.html', layout(f'{title} | FR SPORT Parts Taxonomy', body, description,
                                   version=T['version'], active=slug, main_class='reading-page',
                                   browse_url='/explorer/'))

(OUT / 'data').mkdir()
shutil.copy(DATA / 'terms.json', OUT / 'data/terms.json')
shutil.copy(DATA / 'categories.json', OUT / 'data/categories.json')
shutil.copy(ROOT / 'LICENSE', OUT / 'data/LICENSE.txt')

w('404.html', layout('Page not found | FR SPORT Parts Taxonomy', notfound_page(),
                     'This page does not exist. Search the FR SPORT Parts Taxonomy or browse its categories.',
                     version=T['version'], main_class='reading-page', browse_url='/explorer/'))
# Suggest page frame; contrib/widget/suggest.js adds the form inside #frs-suggest.
w('suggest/index.html', layout('Suggest a change | FR SPORT Parts Taxonomy',
                               reading_page('suggest', 'Suggest a change', SUGGEST_LEAD, suggest_article()),
                               'Suggest a change to the FR SPORT Parts Taxonomy.', version=T['version'],
                               active='suggest', main_class='reading-page', browse_url='/explorer/',
                               head_extra='<meta name="robots" content="noindex">'))
w('robots.txt', 'User-agent: *\nAllow: /\nSitemap: https://taxonomy.frsport.com/sitemap.xml\n')
urls = ['', 'explorer/', 'search/', 'suggest/']
urls += [f'{slug}/' for slug in guides]
urls += [f'c/{c["id"]}/' for c in cats] + [f't/{t["id"]}/' for t in terms]
# unique, stable order
seen = set()
ordered = []
for u in urls:
    if u not in seen:
        seen.add(u)
        ordered.append(u)
w('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>https://taxonomy.frsport.com/{u}</loc></url>' for u in ordered) + '</urlset>\n')
print('pages', len(ordered), 'files', sum(1 for _ in OUT.rglob('*') if _.is_file()))

# Optional contribution widget (see docs/CONTRIBUTIONS.md). No-op when contrib/ is absent.
_inject = ROOT / 'contrib' / 'widget' / 'inject.py'
if _inject.exists():
    import runpy; runpy.run_path(str(_inject))
