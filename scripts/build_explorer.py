"""Build the explorer as static node pages with a small shared navigation index."""
import json
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
import re
import unicodedata

from explorer_mappings import public_mapping_rows
from explorer_details import detail_html, landing_html, name_html, node_href, synonym_text


ASSETS = Path(__file__).resolve().parent


def name_key(name):
    """Sort names the way explorer.js does (Intl.Collator, numeric, base sensitivity): 3-Way before 12V."""
    text = ''.join(c for c in unicodedata.normalize('NFKD', name) if not unicodedata.combining(c)).casefold()
    return [int(part) if i % 2 else part for i, part in enumerate(re.split(r'([0-9]+)', text))]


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
        siblings.sort(key=lambda n: (name_key(n['name']), n['id']))
    return nodes, children, parents, counts


def tree_rows(nodes, children):
    """Top tree rows, written exactly as explorer.js renders them (collapsed)."""
    rows = []
    for node in nodes:
        key, name = escape(node['id']), escape(node['name'])
        kind = 'term' if node['id'].startswith('FRS-T-') else ('subcategory' if node.get('parent_id') else 'category')
        marker = (f'<button class="tree-toggle" type="button" data-toggle="{key}" aria-expanded="false" '
                  f'aria-label="Expand {name}"></button>' if children.get(node['id']) else '<span class="tree-spacer"></span>')
        rows.append(f'<li><div class="tree-row" data-kind="{kind}">{marker}'
                    f'<a class="tree-link" href="{node_href(node)}" data-id="{key}">{name_html(node["name"])}</a></div></li>')
    return '<ul class="tree-list">' + ''.join(rows) + '</ul>'


def shared_name_kinds(nodes):
    """Names used by more than one live entry, with the kinds of entry that use them."""
    kinds = defaultdict(list)
    for key, node in nodes.items():
        if 'merged_into' not in node:
            kinds[node['name'].casefold()].append('term' if key.startswith('FRS-T-') else 'category')
    return {name: found for name, found in kinds.items() if len(found) > 1}


def page_title(node, ancestors, shared_names):
    """Tab titles stay unique where two entries share a name: Wheels (part type), Brakes (Bicycles & E-Bikes)."""
    kinds = shared_names.get(node['name'].casefold())
    if not kinds:
        return node['name']
    if node['id'].startswith('FRS-T-'):
        return f'{node["name"]} (part type)'
    if ancestors and kinds.count('category') > 1:
        return f'{node["name"]} ({ancestors[-1]["name"]})'
    return node['name']


def site_frame(version, active='explorer'):
    """Use the content site's frame when the shared templates are installed."""
    if (ASSETS / 'site_content.py').is_file():
        from site_content import HEAD_SCRIPTS, site_footer, site_header
        return (site_header(active=active, skip_target='node-detail', browse_url='/explorer/'),
                site_footer(version), '<link rel="stylesheet" href="/assets/content.css">' + HEAD_SCRIPTS)
    header = f'''<a class="skip-link" href="#node-detail">Skip to details</a>
<header class="site-header"><div class="header-inner">
<a class="brand" href="/"><img class="fr-logo" src="/assets/frsport_rect_logo.svg" width="198" height="27" alt="FR SPORT"><span>Parts Taxonomy</span></a>
<nav aria-label="Site"><a href="/explorer/" aria-current="location">Explorer</a><a href="/about/">About</a></nav>
<span class="release">Release {escape(version)}</span></div></header>'''
    return header, '', ''


# Landing pages: on a search URL, mark the page before first paint so the landing content stays hidden
# until explorer.js shows the results.
QUERY_FLAG = ('<script>if((new URLSearchParams(location.search).get("q")||"").trim()){'
              'document.documentElement.classList.add("has-query");'
              'var l=document.createElement("link");l.rel="preload";l.as="fetch";l.crossOrigin="anonymous";'
              'l.href="/explorer/words.json";document.head.appendChild(l)}</script>')
# Category and part type pages: on phones the browse panel starts closed. Closing it before first paint
# keeps the page from jumping when explorer.js loads.
CLOSE_ON_PHONES = ('<script>if(matchMedia("(max-width: 47.99em)").matches)'
                   'document.getElementById("explorer-sidebar").open=false</script>')


def shell(title, description, frame, detail, root_links, landing=False, status=''):
    header, footer, frame_style = frame
    page_class = 'explorer-page explorer-landing' if landing else 'explorer-page'
    early = QUERY_FLAG if landing else ''
    close = '' if landing else CLOSE_ON_PHONES
    loading = '' if landing else '<p class="tree-loading" aria-hidden="true">Loading categories…</p>'
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} | FR SPORT Parts Taxonomy</title><meta name="description" content="{escape(description)}">
<link rel="icon" href="/assets/thumbnailSq2.png" type="image/png" sizes="200x200">
<link rel="apple-touch-icon" href="/assets/thumbnailSq2.png">
<meta property="og:image" content="https://taxonomy.frsport.com/assets/thumbnailSq2.png">
<meta property="og:image:width" content="200"><meta property="og:image:height" content="200">
<meta name="twitter:card" content="summary"><meta name="twitter:image" content="https://taxonomy.frsport.com/assets/thumbnailSq2.png">
<link rel="preload" href="/explorer/tree.json" as="fetch" crossorigin>
<link rel="stylesheet" href="/explorer/explorer.css">{frame_style}{early}<script defer src="/explorer/explorer.js"></script></head>
<body class="{page_class}">{header}
<div class="explorer-layout"><aside class="browser-panel" aria-label="Taxonomy browser">
<details open id="explorer-sidebar"><summary>Browse &amp; search</summary><div class="browser-head"><h2>Parts explorer</h2>
<form id="explorer-search-form" role="search" action="/search/">
<label class="sr-only" for="explorer-search">Search by part name, synonym or ID</label>
<div class="search-box"><input id="explorer-search" name="q" type="search" placeholder="Part name, synonym or ID" autocomplete="off" spellcheck="false">
<button id="explorer-clear" type="button" hidden>Clear</button></div></form></div>
<h3 id="explorer-nav-label">Browse categories</h3><p id="explorer-status" role="status" aria-live="polite">{escape(status)}</p>
<noscript><p class="detail-note">Search requires JavaScript. Browse the category links below.</p></noscript>
{loading}<nav id="explorer-nav" aria-labelledby="explorer-nav-label">{root_links}</nav></details>{close}</aside>
<main id="node-detail" tabindex="-1">{detail}</main></div>{footer}</body></html>'''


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


def build_explorer(write, terms_data, categories_data, data_dir):
    terms, categories = terms_data['terms'], categories_data['categories']
    sidecar = public_mapping_rows(data_dir)
    synonym_sources = synonym_sidecar(data_dir)
    nodes, children, parents, counts = explorer_tree(terms, categories)
    frame = site_frame(terms_data['version'])
    # Category and part type pages sit under Browse parts; the header marks the section, not the page.
    node_frame = site_frame(terms_data['version'], active='node')
    mapping_metadata = {
        'shopify': {'version': terms_data.get('shopify_taxonomy_version')},
        'google': {'version': terms_data.get('google_taxonomy_version'), 'source': terms_data.get('google_mapping_source')},
    }
    roots = children[None]
    root_links = tree_rows(roots, children)
    shared_names = shared_name_kinds(nodes)
    status = f'{len(roots)} top {"category" if len(roots) == 1 else "categories"}'
    landings = [('explorer', 'Browse parts', 'Browse the FR SPORT parts tree by category and subcategory, '
                 'or search by name, synonym or ID.'),
                ('search', 'Search part types', 'Search FR SPORT part types and categories by the name you know, '
                 'a synonym or an FRS ID.')]
    for route, title, description in landings:
        route_frame = frame if route == 'explorer' else site_frame(terms_data['version'], active=route)
        write(f'{route}/index.html', shell(title, description, route_frame, landing_html(roots, counts, title),
                                           root_links, landing=True, status=status))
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
            detail = detail_html(display, ancestors, children.get(key, []), counts=counts, mapping_metadata=mapping_metadata,
                                 sidecar_mappings=sidecar.get(key))
            description = node.get('definition') or node.get('description') or f'{node["name"]} in the FR SPORT Parts Taxonomy.'
            write(path, shell(page_title(node, ancestors, shared_names), str(description), node_frame, detail,
                              root_links, status=status))
            if key.startswith('FRS-T-'):
                legacy_index[key] = [key, node['name'], list(synonyms), ancestors[-1]['name'], ancestors[0]['name']]
        index.append(entry)
    write('explorer/index.json', json.dumps({'nodes': index}, ensure_ascii=False, separators=(',', ':')))
    # explorer.js loads the tree first and the synonyms after it, so the tree shows sooner.
    tree = [{k: v for k, v in entry.items() if k != 'synonyms'} for entry in index]
    words = {entry['id']: entry['synonyms'] for entry in index if entry.get('synonyms')}
    write('explorer/tree.json', json.dumps({'nodes': tree}, ensure_ascii=False, separators=(',', ':')))
    write('explorer/words.json', json.dumps(words, ensure_ascii=False, separators=(',', ':')))
    # Older clients understand the five-column index but cannot resolve redirect rows.
    for key, aliases in former_names.items():
        name, synonyms = legacy_index[key][1:3]
        seen = {s.casefold() for s in [name, *synonyms]}
        for alias in aliases:
            if alias.casefold() not in seen:
                synonyms.append(alias)
                seen.add(alias.casefold())
    write('search-index.json', json.dumps(list(legacy_index.values()), ensure_ascii=False, separators=(',', ':')))
