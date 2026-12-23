"""Build the explorer as static node pages with a small shared navigation index."""
import csv
import io
import json
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
import re

from explorer_mappings import public_mapping_rows
from explorer_details import detail_html, landing_html, node_href, synonym_text


ASSETS = Path(__file__).resolve().parent


def category_ref(term, current_key, legacy_key):
    return term[current_key if current_key in term else legacy_key]['id']


def explorer_tree(terms, categories):
    """Index canonical nodes and check permanent links before writing paths."""
    nodes = {}
    for records, prefix in ((categories, 'C'), (terms, 'T')):
        for node in records:
            key = node['id']
            if not re.fullmatch(rf'FRS-{prefix}-[0-9]{{4,}}', key) or key in nodes:
                raise ValueError(f'Invalid or duplicate node ID: {key!r}')
            nodes[key] = node

    children = defaultdict(list)
    parents = {}
    counts = Counter()
    for key, node in nodes.items():
        if 'merged_into' in node:
            target = nodes.get(node['merged_into'])
            if not target or 'merged_into' in target or target['id'][:6] != key[:6]:
                raise ValueError(f'Invalid redirect target for {key}')
            continue
        if key.startswith('FRS-T-'):
            parent = category_ref(node, 'subcategory', 'group')
            top = category_ref(node, 'category', 'family')
            if nodes.get(parent, {}).get('level') != 2 or nodes[parent].get('parent_id') != top:
                raise ValueError(f'Invalid subcategory for {key}')
            counts[parent] += 1
            counts[top] += 1
        else:
            parent = node['parent_id']
            if not ((node['level'] == 1 and parent is None) or
                    (node['level'] == 2 and nodes.get(parent, {}).get('level') == 1)):
                raise ValueError(f'Invalid category hierarchy for {key}')
        parents[key] = parent
        children[parent].append(node)
    for siblings in children.values():
        siblings.sort(key=lambda n: (n['name'].casefold(), n['id']))
    return nodes, children, parents, counts


def site_frame(version):
    """Use the content site's frame when the shared templates are installed."""
    if (ASSETS / 'site_content.py').is_file():
        from site_content import site_footer, site_header
        return (site_header(active='explorer', skip_target='node-detail', browse_url='/explorer/'),
                site_footer(version), '<link rel="stylesheet" href="/assets/content.css">')
    header = f'''<a class="skip-link" href="#node-detail">Skip to details</a>
<header class="site-header"><div class="header-inner">
<a class="brand" href="/"><img class="fr-logo" src="/assets/frsport_rect_logo.svg" width="198" height="27" alt="FR SPORT"><span>Parts Taxonomy</span></a>
<nav aria-label="Site"><a href="/explorer/" aria-current="location">Explorer</a><a href="/about/">About</a></nav>
<span class="release">Release {escape(version)}</span></div></header>'''
    return header, '', ''


def shell(title, description, frame, detail, root_links, *, search_page=False):
    header, footer, frame_style = frame
    search_form = '''<form id="explorer-search-form" role="search" action="/search/">
<label class="sr-only" for="explorer-search">Search by part name, synonym or ID</label>
<div class="search-box"><input id="explorer-search" name="q" type="search" placeholder="Part name, synonym or ID" autocomplete="off" spellcheck="false">
<button id="explorer-clear" type="button" hidden>Clear</button></div></form>'''
    navigation = f'''<noscript><p class="detail-note">Search requires JavaScript. Browse the category links below.</p></noscript>
<nav id="explorer-nav" aria-labelledby="explorer-nav-label">{root_links}</nav>'''
    if search_page:
        body = f'''<main id="node-detail" class="search-page" tabindex="-1">
<div class="detail-heading"><h1>Search parts</h1>{search_form}</div>
<div class="search-summary"><h2 id="explorer-nav-label">Browse categories</h2>
<p id="explorer-status" role="status">Loading…</p></div>
{navigation}
<p class="search-help">Missing a name? <a href="/suggest/">Suggest a change</a>.</p>
</main>'''
    else:
        body = f'''<div class="explorer-layout"><aside class="browser-panel" aria-label="Taxonomy browser">
<details open id="explorer-sidebar"><summary>Browse &amp; search</summary>
<div class="browser-body"><div class="browser-head"><h2>Taxonomy explorer</h2>
{search_form}</div>
<h3 id="explorer-nav-label">Browse categories</h3><p id="explorer-status" role="status" aria-live="polite"></p>
{navigation}</div></details></aside>
<main id="node-detail" tabindex="-1">{detail}</main></div>'''
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} | FR SPORT Parts Taxonomy</title><meta name="description" content="{escape(description)}">
<link rel="icon" href="/assets/thumbnailSq2.png" type="image/png" sizes="200x200">
<link rel="apple-touch-icon" href="/assets/thumbnailSq2.png">
<meta property="og:image" content="https://taxonomy.frsport.com/assets/thumbnailSq2.png">
<meta property="og:image:width" content="200"><meta property="og:image:height" content="200">
<meta name="twitter:card" content="summary"><meta name="twitter:image" content="https://taxonomy.frsport.com/assets/thumbnailSq2.png">
<link rel="stylesheet" href="/explorer/explorer.css">{frame_style}<script defer src="/explorer/explorer.js"></script></head>
<body>{header}
{body}{footer}</body></html>'''


def redirect_html(old, target):
    href = node_href(target)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(target['name'])} | FR SPORT Parts Taxonomy</title>
<link rel="canonical" href="{href}"><meta http-equiv="refresh" content="0;url={href}"></head>
<body><main><h1>{escape(old['name'])}</h1><p>This entry moved to
<a href="{href}">{escape(target['name'])} ({escape(target['id'])})</a>.</p></main></body></html>'''


def synonym_sidecar(data_dir):
    path = Path(data_dir) / 'synonym-sources.json'
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text())
    return payload.get('sources', payload) if isinstance(payload, dict) else {}


def annotate_synonyms(node, sources):
    tagged = {}
    for entry in sources.get(node['id'], []) or []:
        if not isinstance(entry, dict):
            continue
        name = entry.get('synonym') or entry.get('text') or entry.get('name')
        source = entry.get('source') or entry.get('tag')
        if isinstance(name, str) and name.strip() and isinstance(source, str) and source.strip():
            tagged.setdefault(name.casefold(), []).append(source.strip())
    out = []
    for entry in node.get('synonyms') or []:
        text = synonym_text(entry)
        if not text:
            continue
        item = dict(entry) if isinstance(entry, dict) else {'text': text}
        if 'text' not in item:
            item['text'] = text
        tags = []
        for value in (item.get('tags'), item.get('sources'), item.get('source')):
            if isinstance(value, str) and value:
                tags.append(value)
            elif isinstance(value, list):
                tags.extend(t for t in value if isinstance(t, str) and t)
        for source in tagged.get(text.casefold(), []):
            if source not in tags:
                tags.append(source)
        if tags:
            item['tags'] = tags
        out.append(item)
    return out


def optional_graph_sidecars(data_dir):
    data_dir = Path(data_dir)
    attrs = {}
    if (data_dir / 'attributes.json').is_file():
        for a in json.loads((data_dir / 'attributes.json').read_text(encoding='utf-8')).get('attributes', []):
            if 'merged_into' not in a:
                attrs[a['id']] = a
    term_attrs = {}
    if (data_dir / 'term-attributes.json').is_file():
        for row in json.loads((data_dir / 'term-attributes.json').read_text(encoding='utf-8')).get('terms', []):
            term_attrs[row['term_id']] = [attrs[aid] for aid in row.get('attribute_ids', []) if aid in attrs]
    app_rules = {}
    if (data_dir / 'part-applicability.json').is_file():
        for rule in json.loads((data_dir / 'part-applicability.json').read_text(encoding='utf-8')).get('rules', []):
            app_rules[rule['term_id']] = rule
    brand_links = {}
    if (data_dir / 'brands.json').is_file():
        for b in json.loads((data_dir / 'brands.json').read_text(encoding='utf-8')).get('brands', []):
            if 'merged_into' in b:
                continue
            names = [b.get('name', ''), b.get('official_name', '')] + list(b.get('synonyms', [])) + list(b.get('sub_brands', []))
            for name in names:
                if name and name.casefold() not in brand_links:
                    brand_links[name.casefold()] = b['id']
    vehicles_by_id = {}
    if (data_dir / 'vehicles.json').is_file():
        for v in json.loads((data_dir / 'vehicles.json').read_text(encoding='utf-8')).get('vehicles', []):
            if 'merged_into' not in v:
                make_name = v['make']['name'] if isinstance(v.get('make'), dict) else v.get('make', '')
                vehicles_by_id[v['id']] = f"{make_name} {v['name']}".strip()
    term_edges = defaultdict(list)
    if (data_dir / 'vehicle-part-edges.json').is_file():
        for edge in json.loads((data_dir / 'vehicle-part-edges.json').read_text(encoding='utf-8')).get('edges', []):
            vid = edge['vehicle_id']
            term_edges[edge['term_id']].append({
                'vehicle_id': vid,
                'vehicle_label': vehicles_by_id.get(vid, vid),
                'relation': edge['relation'],
                'years': edge.get('years'),
                'note': edge.get('note', ''),
            })
    return term_attrs, app_rules, brand_links, term_edges


def spec_sheet(term_id, attributes):
    """Only FR SPORT product fields belong in the blank worksheet."""
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(['Part type ID', 'Field ID', 'Key', 'Specification', 'Value', 'Unit', 'Type',
                     'Multiple values', 'Options', 'Guidance', 'Source'])
    for attr in attributes:
        if attr.get('scope') != 'product_spec':
            continue
        cells = [term_id, attr['id'], attr['handle'], attr['name'], '', attr.get('unit', ''), attr['value_type'],
                 'Yes' if attr['multi'] else 'No', ' | '.join(attr.get('values', [])), attr['description'], '']
        # Reviewed contributions can still start with a spreadsheet operator.
        writer.writerow(["'" + c if c.lstrip().startswith(('=', '+', '-', '@')) else c for c in cells])
    return '\ufeff' + out.getvalue()


def build_explorer(write, terms_data, categories_data, data_dir):
    terms, categories = terms_data['terms'], categories_data['categories']
    sidecar = public_mapping_rows(data_dir)
    synonym_sources = synonym_sidecar(data_dir)
    term_attrs, app_rules, brand_links, term_edges = optional_graph_sidecars(data_dir)
    nodes, children, parents, counts = explorer_tree(terms, categories)
    frame = site_frame(terms_data['version'])
    mapping_metadata = {
        'shopify': {'version': terms_data.get('shopify_taxonomy_version')},
        'google': {'version': terms_data.get('google_taxonomy_version'), 'source': terms_data.get('google_mapping_source')},
    }
    roots = children[None]
    root_links = '<ul class="tree-list">' + ''.join(
        f'<li class="tree-row"><a class="tree-link" href="{node_href(node)}">{escape(node["name"])}</a></li>'
        for node in roots) + '</ul>'
    landing = landing_html(roots, counts)
    for route, title in [('explorer', 'Parts explorer'), ('search', 'Search part types')]:
        write(f'{route}/index.html', shell(title, 'Browse the FR SPORT parts tree or search by name, synonym or ID.',
                                           frame, landing, root_links, search_page=route == 'search'))
    for filename in ('explorer.js', 'explorer.css'):
        write(f'explorer/{filename}', (ASSETS / filename).read_text())

    index, legacy_index = [], {}
    former_names = defaultdict(list)
    for key, node in nodes.items():
        entry = {'id': key, 'name': node['name'], 'parent_id': parents.get(key)}
        synonyms = [name for value in node.get('synonyms', []) if (name := synonym_text(value))]
        if synonyms:
            entry['synonyms'] = synonyms
        path = node_href(node).lstrip('/') + 'index.html'
        if 'merged_into' in node:
            entry['merged_into'] = node['merged_into']
            write(path, redirect_html(node, nodes[node['merged_into']]))
            if key.startswith('FRS-T-'):
                former_names[node['merged_into']].extend([node['name'], *synonyms])
        else:
            ancestors = []
            parent = parents[key]
            while parent:
                ancestors.insert(0, nodes[parent])
                parent = parents[parent]
            display = dict(node)
            if synonym_sources.get(key) or node.get('synonyms'):
                display['synonyms'] = annotate_synonyms(node, synonym_sources)
            if term_attrs.get(key):
                display['metafields'] = term_attrs[key]
                if key.startswith('FRS-T-') and any(a['scope'] == 'product_spec' for a in term_attrs[key]):
                    sheet = node_href(node) + 'spec-sheet.csv'
                    write(sheet.lstrip('/'), spec_sheet(key, term_attrs[key]))
                    display['spec_sheet'] = sheet
            if app_rules.get(key):
                display['applicability'] = app_rules[key]
            if term_edges.get(key):
                display['vehicle_edges'] = term_edges[key]
            detail = detail_html(display, ancestors, children.get(key, []), counts=counts, mapping_metadata=mapping_metadata,
                                 sidecar_mappings=sidecar.get(key), brand_links=brand_links)
            description = node.get('definition') or node.get('description') or f'{node["name"]} in the FR SPORT Parts Taxonomy.'
            write(path, shell(node['name'], str(description), frame, detail, root_links))
            if key.startswith('FRS-T-'):
                legacy_index[key] = [key, node['name'], list(synonyms), ancestors[-1]['name'], ancestors[0]['name']]
        index.append(entry)
    write('explorer/index.json', json.dumps({'nodes': index}, ensure_ascii=False, separators=(',', ':')))
    # Older clients understand the five-column index but cannot resolve redirect rows.
    for key, aliases in former_names.items():
        name, synonyms = legacy_index[key][1:3]
        seen = {s.casefold() for s in [name, *synonyms]}
        for alias in aliases:
            if alias.casefold() not in seen:
                synonyms.append(alias)
                seen.add(alias.casefold())
    write('search-index.json', json.dumps(list(legacy_index.values()), ensure_ascii=False, separators=(',', ':')))
