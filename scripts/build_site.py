#!/usr/bin/env python3
"""Build the static site for taxonomy.frsport.com from data/*.json.
Writes only under ./site/ (build output, not committed). No network."""
import json, html, pathlib, shutil, collections
from content_pages import content_pages
from site_content import homepage, layout, reading_page, release_context
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
OUT = ROOT / 'site'
T = json.load(open(DATA / 'terms.json'))
C = json.load(open(DATA / 'categories.json'))
terms, cats = T['terms'], C['categories']
e = lambda s: html.escape(str(s), quote=True)
VT = {'car': 'Car', 'light_truck': 'Light truck', 'hd_truck': 'Heavy-duty truck', 'motorcycle': 'Motorcycle',
      'scooter': 'Scooter', 'atv_utv': 'ATV / UTV', 'snowmobile': 'Snowmobile', 'pwc': 'Personal watercraft',
      'marine': 'Marine', 'rv': 'RV', 'bicycle_ebike': 'Bicycle / e-bike'}
import re, sys
REPO = 'https://github.com/frsport/frsport-parts-taxonomy'
if T.get('repository') != REPO: sys.exit('ABORT: unexpected repository URL in data')
TID, CID = re.compile(r'FRS-T-\d{4,}'), re.compile(r'FRS-C-\d{4}')
for _t in terms:
    if not TID.fullmatch(_t['id']) or not CID.fullmatch(_t['family']['id']) or not CID.fullmatch(_t['group']['id']): sys.exit(f"ABORT: bad id {_t['id']!r}")
for _c in cats:
    if not CID.fullmatch(_c['id']) or (_c.get('parent_id') and not CID.fullmatch(_c['parent_id'])): sys.exit(f"ABORT: bad id {_c['id']!r}")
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
    return layout(title, body, desc, version=T['version'])

if OUT.exists(): shutil.rmtree(OUT)  # build output only, rebuilt each run
OUT.mkdir()
(OUT / 'style.css').write_text(CSS)
byid = {c['id']: c for c in cats}
kids = collections.defaultdict(list)
for c in cats: kids[c['parent_id']].append(c)
tg = collections.defaultdict(list)
for t in terms: tg[t['group']['id']].append(t)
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
    rows = [('ID', f'<code>{t["id"]}</code>'),
            ('Family › Group', f'<a href="../../c/{t["family"]["id"]}/">{e(t["family"]["name"])}</a> › <a href="../../c/{t["group"]["id"]}/">{e(t["group"]["name"])}</a>'),
            ('Synonyms', ''.join(f'<span class="pill">{e(s)}</span>' for s in t['synonyms']) or '<span class="mut">None yet</span>'),
            ('Vehicle types', ''.join(f'<span class="pill">{e(VT.get(v, v))}</span>' for v in t['vehicle_types']) or '<span class="mut">Not set</span>')]
    s = t.get('shopify')
    rows.append(('Shopify category', f'{e(s["path"])}<br><code>{e(s["gid"])}</code>' if s else '<span class="mut">Not mapped yet</span>'))
    g = t.get('google')
    rows.append(('Google product category', f'{e(g["path"])}<br><code>{e(g["id"])}</code>' if g else '<span class="mut">Not mapped yet</span>'))
    body = f'<div class="crumb"><a href="../../">Home</a> › <a href="../../c/{t["family"]["id"]}/">{e(t["family"]["name"])}</a> › <a href="../../c/{t["group"]["id"]}/">{e(t["group"]["name"])}</a></div><h1>{e(t["name"])}</h1><table>' + \
        ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in rows) + f'</table><p class="mut">See a mistake? <a href="{REPO}/issues/new">Open an issue</a> or send a pull request.</p>'
    desc = f'{t["name"]}: part type {t["id"]} in {t["group"]["name"]}.' + (f' Also called {", ".join(t["synonyms"][:4])}.' if t['synonyms'] else '')
    w(f't/{t["id"]}/index.html', page(f'{t["name"]} | FR SPORT Parts Taxonomy', body, 2, desc))

# Search
idx = [[t['id'], t['name'], t['synonyms'], t['group']['name'], t['family']['name']] for t in terms]
w('search-index.json', json.dumps(idx, ensure_ascii=False, separators=(',', ':')))
w('search/index.html', page('Search | FR SPORT Parts Taxonomy', """<h1>Search part types</h1><p><input id="q" autofocus placeholder="Type a part name or synonym"></p><p id="n" class="mut"></p><ul id="res"></ul>
<script>
let I=[];const q=document.getElementById('q'),R=document.getElementById('res'),N=document.getElementById('n');
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const nz=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
function run(){const v=nz(q.value);history.replaceState(null,'','?q='+encodeURIComponent(q.value));if(!v){R.innerHTML='';N.textContent=I.length+' part types';return}
const w=v.split(' ');let out=[];for(const t of I){const n=nz(t[1]),sy=t[2].map(nz),all=[n,...sy].join(' | ')+' | '+nz(t[3]);
if(!w.every(x=>all.includes(x)))continue;let s=n===v?0:n.startsWith(v)?1:n.includes(v)?2:sy.some(y=>y.includes(v))?3:4;out.push([s,t])}
out.sort((a,b)=>a[0]-b[0]||a[1][1].localeCompare(b[1][1]));N.textContent=out.length+' matches';
R.innerHTML=out.slice(0,200).map(([s,t])=>{const m=t[2].filter(y=>w.every(x=>nz(y).includes(x)));return '<li><a href="../t/'+t[0]+'/">'+esc(t[1])+'</a> <span class="mut">· '+esc(t[4])+' › '+esc(t[3])+(m.length?' · also: '+esc(m.slice(0,3).join(', ')):'')+'</span></li>'}).join('')}
fetch('../search-index.json').then(r=>r.json()).then(d=>{I=d;q.value=new URLSearchParams(location.search).get('q')||'';run()});q.addEventListener('input',run);
</script>""", 1))

# Home and shared site assets
context = release_context(T, terms, cats)
context['download_bytes'] = {name: (DATA / name).stat().st_size for name in ('terms.json', 'categories.json')}
shutil.copytree(ROOT / 'scripts' / 'site_assets', OUT / 'assets')
browse_url = '/explorer/' if (OUT / 'explorer' / 'index.html').is_file() else '/#categories'
w('index.html', layout('FR SPORT Parts Taxonomy', homepage(context, terms, cats),
                       'Find parts by their common names, browse categories, and download FR SPORT’s open parts taxonomy.',
                       version=T['version'], main_class='home-page', browse_url=browse_url))

# Content pages and release downloads
guides = content_pages(context)
for slug, (title, description, article) in guides.items():
    body = reading_page(slug, title, description, article)
    w(f'{slug}/index.html', layout(f'{title} | FR SPORT Parts Taxonomy', body, description,
                                   version=T['version'], active=slug, main_class='reading-page', browse_url=browse_url))
(OUT / 'data').mkdir()
shutil.copy(DATA / 'terms.json', OUT / 'data/terms.json'); shutil.copy(DATA / 'categories.json', OUT / 'data/categories.json')
for filename in ('LICENSE', 'LICENSE-DATA', 'NOTICE'):
    shutil.copy(ROOT / filename, OUT / 'data' / f'{filename}.txt')
w('404.html', page('Page not found | FR SPORT Parts Taxonomy',
                   '<h1>Page not found</h1><p><a href="/">Go to the homepage</a> or <a href="/search/">search for a part</a>.</p>', 0))
w('robots.txt', 'User-agent: *\nAllow: /\nSitemap: https://taxonomy.frsport.com/sitemap.xml\n')
urls = ['', 'search/', 'about/'] + [f'c/{c["id"]}/' for c in cats] + [f't/{t["id"]}/' for t in terms]
urls += [f'{slug}/' for slug in guides if f'{slug}/' not in urls]
w('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>https://taxonomy.frsport.com/{u}</loc></url>' for u in urls) + '</urlset>\n')
print('pages', len(urls), 'files', sum(1 for _ in OUT.rglob('*') if _.is_file()))
