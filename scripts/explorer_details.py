"""Render the explorer's node details as static, linkable HTML."""
from html import escape
import re
import unicodedata
from urllib.parse import quote, urlsplit


VEHICLE_NAMES = {
    'car': 'Car', 'light_truck': 'Light truck', 'hd_truck': 'Heavy-duty truck',
    'motorcycle': 'Motorcycle', 'scooter': 'Scooter', 'atv_utv': 'ATV / UTV',
    'snowmobile': 'Snowmobile', 'pwc': 'Personal watercraft', 'marine': 'Marine',
    'rv': 'RV', 'bicycle_ebike': 'Bicycle / e-bike', 'non_vehicle': 'Non-vehicle',
}
MARKETPLACES = {
    'shopify': 'Shopify', 'google': 'Google Shopping', 'ebay': 'eBay',
    'amazon': 'Amazon', 'meta': 'Meta', 'facebook': 'Facebook',
    'microsoft': 'Microsoft', 'bing': 'Bing',
}
SUPPLIERS = {'turn14': 'Turn 14', 'motorstate': 'Motorstate'}
LABELS = {
    **MARKETPLACES, **SUPPLIERS, 'id': 'ID', 'gid': 'Global ID',
    'category_id': 'Category ID', 'source_url': 'Source URL', 'url': 'URL',
    'vehicle_types': 'Vehicle types', 'position_values': 'Position',
}


def label(key):
    return LABELS.get(key, key.replace('_', ' ').capitalize())


def node_href(node):
    kind = 't' if node['id'].startswith('FRS-T-') else 'c'
    return f'/{kind}/{quote(node["id"], safe="")}/'


def quantity(n, singular, plural=None):
    noun = singular if n == 1 else (plural or singular + 's')
    return f'{n:,} {noun}'


def section(title, content, count=None):
    counter = f' <span class="section-count">{count:,}</span>' if count else ''
    return f'<section class="detail-section"><h2>{escape(title)}{counter}</h2>{content}</section>'


def name_html(name):
    """A name joined by slashes (Motor/Resistor/Connector) may wrap after a slash, not mid-word."""
    return escape(name).replace('/', '/<wbr>')


# Every trail starts at Home and names the explorer as the header does, as on the reading pages.
CRUMB_ROOT = '<li><a href="/">Home</a></li>'


def breadcrumbs(node, ancestors):
    parts = [CRUMB_ROOT, '<li><a href="/explorer/">Browse parts</a></li>']
    for parent in ancestors:
        parts.append(f'<li><a href="{node_href(parent)}">{name_html(parent["name"])}</a></li>')
    parts.append(f'<li><span aria-current="page">{name_html(node["name"])}</span></li>')
    return '<nav aria-label="Breadcrumb" class="detail-crumbs"><ol>' + ''.join(parts) + '</ol></nav>'


def toolbar(node, ancestors, term):
    """Copy buttons (hidden without scripts) and, on part types, the feedback links."""
    path = ' > '.join(item['name'] for item in [*ancestors, node])
    actions = [('id', 'Copy ID', node['id']), ('path', 'Copy path', path), ('link', 'Copy link', node_href(node))]
    buttons = ''.join(f'<button type="button" data-copy="{kind}" value="{escape(value)}">{title}</button>'
                      for kind, title, value in actions)
    copy = (f'<div class="detail-actions" role="group" aria-label="Copy entry details">{buttons}'
            '<span class="copy-status" role="status" aria-live="polite"></span></div>')
    feedback = ''
    if term:
        query = f'term={quote(node["id"], safe="")}&amp;name={quote(node["name"], safe="")}'
        feedback = ('<div class="detail-feedback" role="group" aria-label="Feedback on this part type">'
                    f'<a class="action-link" id="frs-suggest-btn" href="/suggest/?{query}">Suggest a change</a>'
                    f'<a class="action-link" id="frs-missing-btn" href="/suggest/?{query}&amp;kind=missing" '
                    'title="Keep going: park this product on this closest term and tell us the name you need.">'
                    'Missing term</a></div>')
    return f'<div class="detail-toolbar">{copy}{feedback}</div>'


# Lists longer than this read as a compact A-Z list instead of cards, so a large subcategory stays scannable.
COMPACT_AFTER = 60
# Lists longer than this open on their first COMPACT_SHOW entries; Show all, a letter or the filter
# (explorer.js) reaches the rest. Without JavaScript the whole list shows.
COLLAPSE_AFTER = 100
COMPACT_SHOW = 60


def child_meta(child, counts):
    term = child['id'].startswith('FRS-T-')
    meta = child['id'] if term else quantity(counts.get(child['id'], 0), 'part type')
    return f'<span class="{"child-meta" if term else "child-meta child-count"}">{escape(meta)}</span>'


def child_links(children, counts, title='Part types', skip=None):
    if len(children) > COMPACT_AFTER:
        return compact_links(children, counts, title, skip)
    items = [f'<li><a href="{node_href(child)}"><span class="child-name">{name_html(child["name"])}</span>'
             f'{child_meta(child, counts)}</a></li>' for child in children]
    return '<ul class="detail-children">' + ''.join(items) + '</ul>'


def first_letter(name):
    """The letter a name is listed under; digits and symbols share 0-9."""
    char = unicodedata.normalize('NFKD', name.strip())[:1].upper()
    return char if 'A' <= char <= 'Z' else '0\u20139'


def compact_links(children, counts, title, skip=None):
    """A long list: a filter (explorer.js), a row of letters, and one-line links grouped by first letter.
    skip is (title, id) of the next section, which a link above the list jumps to."""
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    noun = title.lower()
    groups = {}
    for child in children:
        groups.setdefault(first_letter(child['name']), []).append(child)

    def anchor(letter):
        return f'{slug}-{"0-9" if len(letter) > 1 else letter.lower()}'

    letters = ''.join(f'<a href="#{anchor(letter)}">{letter}</a>' for letter in groups)
    collapse = len(children) > COLLAPSE_AFTER
    blocks, listed = [], 0
    for letter, items in groups.items():
        group_more = ' more' if collapse and listed >= COMPACT_SHOW else ''
        links = []
        for child in items:
            more = ' class="more"' if collapse and listed >= COMPACT_SHOW else ''
            links.append(f'<li{more}><a href="{node_href(child)}"><span class="child-name">{name_html(child["name"])}</span> '
                         f'{child_meta(child, counts)}</a></li>')
            listed += 1
        blocks.append(f'<div class="letter-group{group_more}"><h3 id="{anchor(letter)}">{letter}</h3>'
                      f'<ul class="compact-children">{"".join(links)}</ul></div>')
    show_all = (f'<button class="show-more list-more" type="button" aria-controls="{slug}-list" aria-expanded="false">'
                f'Show all {len(children):,} {noun}</button>' if collapse else '')
    finder = (f'<div class="list-filter"><label class="sr-only" for="{slug}-filter">Filter {noun} by name or ID</label>'
              f'<div class="search-box"><input class="list-filter-input" id="{slug}-filter" type="search" '
              f'placeholder="Filter {len(children):,} {noun}" autocomplete="off" spellcheck="false" '
              f'data-noun="{escape(noun)}"></div>'
              '<p class="list-filter-status" role="status" aria-live="polite"></p>'
              + (f'<a class="list-skip" href="#{skip[1]}">Skip to {skip[0].lower()}<span aria-hidden="true">&nbsp;↓</span></a>'
                 if skip else '') + '</div>')
    return (f'{finder}<nav class="letter-index" aria-label="{escape(title)} by first letter">{letters}</nav>'
            f'<div class="letter-groups" id="{slug}-list">{"".join(blocks)}</div>{show_all}'
            '<p class="list-filter-empty" hidden></p>')


# On a search URL, name the results before explorer.js loads, so the heading does not change under the reader.
QUERY_TITLE = ('<script>(function(){var q=(new URLSearchParams(location.search).get("q")||"").trim();if(!q)return;'
               'var h=document.getElementById("landing-title");h.textContent="Results for \\u201c";'
               'q.split("/").forEach(function(p,i){if(i)h.append("/",document.createElement("wbr"));if(p)h.append(p)});'
               'h.append("\\u201d");var n=Math.max.apply(null,q.replace(/[-\\u2013]/g,"$& ").split(/[\\s/]+/).map(function(w){return w.length}));'
               'if(n>12){h.setAttribute("data-long","");h.style.setProperty("--word",n+2)}'
               '})()</script>')


# Searches that show what the box understands: names, plural forms and shop shorthand.
SEARCH_EXAMPLES = ('brake pads', 'CAI', 'oil filter', 'spark plugs', 'coilovers', 'floor mats', 'turbocharger', 'wiper blades')


def search_examples(roots):
    chips = ''.join(f'<a href="/search/?q={quote(q, safe="")}">{escape(q)}</a>'.replace('%20', '+') for q in SEARCH_EXAMPLES)
    note = (f'<p class="landing-note">Not sure what it’s called? <a href="/explorer/">Browse all '
            f'{quantity(len(roots), "category", "categories")}</a>.</p>')
    return section('Try a search', f'<div class="suggested">{chips}</div>{note}')


def landing_html(roots, counts, title='Browse parts'):
    n_terms = sum(counts.get(root['id'], 0) for root in roots)
    searching = title.startswith('Search')
    lead = ('Type a part name, synonym or ID in the search box. Matching part types appear here.' if searching else
            'Choose a category to browse its part types, or search for a part by name or synonym.')
    # The search page suggests searches; the category list is already in the sidebar there.
    browse = search_examples(roots) if searching else section('Categories', child_links(roots, counts), len(roots))
    return (
        f'<div class="detail-heading"><nav aria-label="Breadcrumb" class="detail-crumbs"><ol>{CRUMB_ROOT}'
        f'<li><span aria-current="page">{"Search" if searching else "Browse parts"}</span></li></ol></nav>'
        f'<h1 id="landing-title" data-title="{escape(title)}">{escape(title)}</h1>{QUERY_TITLE}'
        f'<p class="detail-meta">{quantity(len(roots), "category", "categories")} · '
        f'{quantity(n_terms, "part type")}</p>'
        f'<p class="detail-description">{lead}</p></div>'
        # On a search URL the loading line shows until explorer.js renders the count and the results.
        '<p class="search-loading" role="status">Searching…</p>'
        '<section class="detail-section search-results-main" id="search-results" hidden></section>'
        f'<div id="landing-browse">{browse}</div>'
    )


def fields(rows, css='detail-fields'):
    items = ''.join(f'<div><dt>{escape(name)}</dt><dd>{value}</dd></div>' for name, value in rows)
    return f'<dl class="{css}">{items}</dl>'


def present(value):
    return value is not None and value != '' and value != [] and value != {}


def as_list(value):
    if isinstance(value, list):
        return value
    return [value] if present(value) else []


def display_value(value, key=''):
    """Values in a public attribute or mapping can be scalars, lists or records."""
    if isinstance(value, dict):
        return fields([(label(k), display_value(v, k)) for k, v in value.items() if present(v)])
    if isinstance(value, list):
        items = ''.join(f'<li>{display_value(v, key)}</li>' for v in value if present(v))
        return f'<ul class="detail-pills">{items}</ul>'
    if isinstance(value, bool):
        return 'Yes' if value else 'No'
    text = str(value)
    if key == 'vehicle_types':
        text = VEHICLE_NAMES.get(text, label(text))
    elif key in ('position', 'positions', 'position_values') and text.islower():
        text = label(text)
    elif key == 'id' or key.endswith('_id') or key == 'gid':
        return f'<code>{id_html(text)}</code>'
    elif key == 'url' or key.endswith('_url') or text.startswith(('https://', 'http://')):
        try:
            parsed = urlsplit(text)
            if (parsed.scheme in ('http', 'https') and parsed.hostname and not parsed.username
                    and not parsed.password and not any(c.isspace() or c == '\\' for c in text)):
                return f'<a href="{escape(text)}">{escape(text)}</a>'
        except ValueError:
            pass
    return escape(text)


def id_html(text):
    """A long ID wraps before its last segment, which stays whole (gid://shopify/TaxonomyCategory/ | vp-1-4-1-8)."""
    head, slash, tail = text.rpartition('/')
    if not slash or not tail:
        return escape(text)
    return f'{escape(head)}/<wbr><span class="id-tail">{escape(tail)}</span>'


def attributes_html(node):
    attrs = node.get('attributes') or {}
    if isinstance(attrs, list):
        attrs = {a.get('name') or a.get('key'): a.get('values', a.get('value'))
                 for a in attrs if isinstance(a, dict) and (a.get('name') or a.get('key'))}
    attrs = dict(attrs)
    for field in ('position', 'position_values', 'positions', 'vehicle_types'):
        value = node.get(field)
        if field == 'vehicle_types' and field in node:
            # Categories have no vehicle_types field; only terms do. An empty
            # array on a term still means non-vehicle.
            attrs[field] = value if present(value) else ['non_vehicle']
        elif present(value):
            attrs['position' if field.startswith('position') else field] = value
    rows = [(label(k), display_value(v, k)) for k, v in attrs.items() if present(v)]
    return fields(rows) if rows else '<p class="detail-empty">No attributes listed.</p>'


def synonym_text(entry):
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        for k in ('text', 'name', 'value', 'synonym'):
            if isinstance(entry.get(k), str) and entry[k].strip():
                return entry[k]
    return ''


def synonym_rank(entry):
    rank = entry.get('rank') if isinstance(entry, dict) else None
    return int(rank) if isinstance(rank, (int, str)) and str(rank).isascii() and str(rank).isdigit() else None



# Display names for the synonym source tags in data/synonym-sources.json.
SOURCE_NAMES = {
    'car-part.com': 'Car-Part.com',
    'wikipedia': 'Wikipedia',
    'laneautomotive.com': 'Lane Automotive',
    'frsport-catalog': 'FR SPORT catalog',
    'turn14-catalog': 'Turn 14 catalog',
    'motorstate-open-wheel': 'Open Wheel catalog',
}
# Editorial batch tags record how a synonym was reviewed, not where people use the name.
INTERNAL_SOURCE_PREFIXES = ('unused-terms',)


def source_label(tag):
    """Visitor-facing name for a synonym source tag, or '' for an internal batch tag."""
    key = tag.strip().lower()
    if key.startswith('brand:'):
        return tag.split(':', 1)[1].strip() or tag
    if key.startswith(INTERNAL_SOURCE_PREFIXES):
        return ''
    return SOURCE_NAMES.get(key, label(tag))


def synonym_sources(entry):
    if not isinstance(entry, dict):
        return []
    return [t for t in as_list(entry.get('tags') or entry.get('sources') or entry.get('source'))
            if isinstance(t, str) and t]


def is_brand_synonym(entry):
    return any(t.lower().startswith('brand:') for t in synonym_sources(entry))


def synonyms_html(entries):
    items = []
    # Stable sorting preserves the published order for tied and unranked entries.
    for entry in sorted(entries, key=lambda item: (synonym_rank(item) is None, synonym_rank(item))):
        text = synonym_text(entry)
        if not text:
            continue
        rank = synonym_rank(entry)
        number = f'<span class="synonym-rank">Rank {rank}</span>' if rank is not None else ''
        tags = []
        if isinstance(entry, dict):
            tags = as_list(entry.get('tags') or entry.get('sources') or entry.get('source'))
        tags = [t for t in tags if isinstance(t, str) and t]
        names = list(dict.fromkeys(name for t in tags if (name := source_label(t))))
        badges = ''.join(f'<span>{escape(name)}</span>' for name in names)
        source_list = f'<span class="synonym-tags">{badges}</span>' if badges else ''
        items.append(f'<li>{number}<span class="synonym-name">{escape(text)}</span>{source_list}</li>')
    if not items:
        return '<p class="detail-empty">No synonyms listed.</p>'
    return '<ul class="detail-synonyms">' + ''.join(items) + '</ul>'


def provider_key(name):
    return str(name).casefold().replace('_', '').replace(' ', '').replace('-', '')


def node_mappings(node, sidecar_mappings):
    """Collect inline values and the provider-keyed records joined from public sidecars."""
    groups = {}

    def add(provider, records):
        key = provider_key(provider)
        for record in as_list(records):
            if present(record) and record not in groups.setdefault(key, []):
                groups[key].append(record)

    for provider in (*MARKETPLACES, *SUPPLIERS):
        add(provider, node.get(provider))
    for key in ('mappings', 'crosswalks', 'crosswalk_hits'):
        payload = node.get(key)
        if isinstance(payload, dict):
            for provider, records in payload.items():
                add(provider, records)
        elif isinstance(payload, list):
            for record in payload:
                if isinstance(record, dict):
                    provider = record.get('supplier') or record.get('marketplace') or record.get('provider')
                    if provider:
                        add(provider, record)
    for provider, records in sidecar_mappings.items():
        add(provider, records)
    return groups


PROVENANCE = ('source', 'source_url', 'url', 'taxonomy_version', 'version', 'source_date', 'date')


def path_segments(path):
    if isinstance(path, list):
        return [str(part).strip() for part in path if present(part)]
    return [part.strip() for part in re.split(r'\s+[>›]\s+', str(path)) if part.strip()]


def safe_url(text):
    try:
        parsed = urlsplit(text)
    except ValueError:
        return None
    if (parsed.scheme in ('http', 'https') and parsed.hostname and not parsed.username
            and not parsed.password and not any(c.isspace() or c == '\\' for c in text)):
        return parsed
    return None


def provenance_html(data):
    items = []
    source, url = data.get('source'), data.get('source_url') or data.get('url')
    parsed = safe_url(url) if isinstance(url, str) else None
    if present(source) and parsed:
        items.append(f'Source: <a href="{escape(url)}">{escape(str(source))}</a>')
    elif present(source):
        items.append(f'Source: {escape(str(source))}')
    elif parsed:
        host = parsed.hostname.removeprefix('www.')
        items.append(f'Source: <a href="{escape(url)}">{escape(host)}</a>')
    # A lone version is the channel's taxonomy version (Shopify and Google keep it in the term file).
    has_taxonomy_version = present(data.get('taxonomy_version'))
    for key in ('taxonomy_version', 'version'):
        if present(data.get(key)):
            name = 'Taxonomy version' if key == 'taxonomy_version' or not has_taxonomy_version else label(key)
            items.append(f'{escape(name)}: {escape(str(data[key]))}')
    for key, name in (('source_date', 'Source date'), ('date', 'Updated')):
        if present(data.get(key)):
            items.append(f'{name}: {escape(str(data[key]))}')
    if not items:
        return ''
    return '<p class="mapping-source">' + ''.join(f'<span>{item}</span>' for item in items) + '</p>'


def mapping_parts(provider, record, metadata):
    """Return the record's placement and, separately, the line that says where it came from."""
    if not isinstance(record, dict):
        record = {'value': record}
    data = {**metadata, **record}
    # The provider is the card heading, and the current FRS node is already identified.
    omit = {'provider', 'marketplace', 'supplier', 'frs_id', 'frs_term_id', 'path', *PROVENANCE}
    parts = []
    segments = path_segments(data['path']) if present(data.get('path')) else []
    if segments:
        # Each segment wraps as a whole, after its separator, as the breadcrumbs do.
        trail = ''.join(f'<span class="path-seg">{escape(part)}<span class="path-sep" aria-hidden="true">&nbsp;›</span></span> '
                        for part in segments[:-1])
        parts.append(f'<p class="mapping-path">{trail}<strong class="path-seg">{escape(segments[-1])}</strong></p>')
    named = {part.casefold() for part in segments}
    rows = []
    for key, value in data.items():
        if key in omit or not present(value):
            continue
        if key == 'category_id' and value == data.get('id'):
            continue
        if key in NAMED_BY_PATH and str(value).casefold() in named:
            continue
        rows.append((label(key), display_value(value, key)))
    if rows:
        parts.append(fields(rows, 'mapping-facts'))
    if provider == 'shopify':
        short_id, release = data.get('id'), data.get('version')
        if (isinstance(short_id, str) and re.fullmatch(r'[a-z]{2}(?:-[0-9]+)*', short_id)
                and isinstance(release, str) and re.fullmatch(r'[0-9]{4}-(?:0[1-9]|1[0-2])', release)):
            url = f'https://shopify.github.io/product-taxonomy/releases/{release}/?categoryId={short_id}'
            parts.append(f'<p class="mapping-link"><a href="{url}">View this category on Shopify</a></p>')
    return ''.join(parts), provenance_html(data)


# A branch, category or name that the path already shows is not repeated beside it.
NAMED_BY_PATH = ('branch', 'category', 'subcategory', 'name', 'category_name')


def mapping_html(provider, record, metadata):
    return ''.join(mapping_parts(provider, record, metadata))


SHARED_FACTS = ('confidence',)


def provider_row(provider, records, metadata):
    """One row per marketplace or supplier. A source or confidence shared by every record is shown once."""
    title = LABELS.get(provider, label(provider))
    records = distinct_records(records)
    shared = {}
    if len(records) > 1 and all(isinstance(r, dict) for r in records):
        for key in SHARED_FACTS:
            if present(records[0].get(key)) and len({repr(r.get(key)) for r in records}) == 1:
                shared[key] = records[0][key]
        records = [{k: v for k, v in r.items() if k not in shared} for r in records]
    parts = [mapping_parts(provider, record, metadata) for record in records]
    facts = ''
    if shared:
        facts = fields([(label(k), display_value(v, k)) for k, v in shared.items()], 'mapping-facts mapping-shared')
    if len({source for _, source in parts}) == 1:
        body = ''.join(f'<div class="mapping-record">{main}</div>' for main, _ in parts) + facts + parts[0][1]
    else:
        body = ''.join(f'<div class="mapping-record">{main}{source}</div>' for main, source in parts) + facts
    return f'<article class="mapping-row"><h3>{escape(title)}</h3><div class="mapping-main">{body}</div></article>'


def distinct_records(records):
    """Show a mapping once when two public files publish the same placement.

    Records match when everything shown but the dates is the same; the first one listed is kept.
    """
    seen, kept = set(), []
    for record in records:
        if isinstance(record, dict):
            path = record.get('path')
            named = {part.casefold() for part in path_segments(path)} if present(path) else set()
            key = repr(sorted((k, repr(v)) for k, v in record.items() if k not in ('date', 'source_date')
                              and not (k in NAMED_BY_PATH and str(v).casefold() in named)))
        else:
            key = repr(record)
        if key not in seen:
            seen.add(key)
            kept.append(record)
    return kept


def mappings_html(node, metadata, sidecar_mappings, term=True):
    """Marketplace and supplier rows. Each section counts the placements it lists, not the providers."""
    marketplaces, suppliers = [], []
    placed = {'marketplaces': 0, 'suppliers': 0}
    for provider, records in node_mappings(node, sidecar_mappings).items():
        group = 'suppliers' if provider in SUPPLIERS else 'marketplaces'
        placed[group] += len(distinct_records(records))
        (suppliers if group == 'suppliers' else marketplaces).append(provider_row(provider, records, metadata.get(provider, {})))
    cards = '<div class="mapping-list">{}</div>'
    body = ''
    if marketplaces:
        body += section('Marketplace mappings', cards.format(''.join(marketplaces)), placed['marketplaces'])
    elif term:
        body += section('Marketplace mappings', '<p class="detail-empty">No marketplace mappings published.</p>')
    if suppliers:
        note = ('<p class="detail-note">Supplier matches are approximate. Check the supplier branch against '
                'the part you are classifying. <a href="/suppliers/">How supplier matching works</a>.</p>')
        body += section('Supplier matches', note + cards.format(''.join(suppliers)), placed['suppliers'])
    elif term:
        body += section('Supplier matches', '<p class="detail-empty">No supplier matches published.</p>')
    return body


def detail_html(node, ancestors, children, *, counts=None, mapping_metadata=None, sidecar_mappings=None):
    counts = counts or {}
    term = node['id'].startswith('FRS-T-')
    kind = 'Part type' if term else ('Subcategory' if ancestors else 'Category')
    meta = f'<code class="detail-id">{escape(node["id"])}</code>'
    if not term:
        meta += f'<span>{quantity(counts.get(node["id"], 0), "part type")}</span>'
    heading = (f'<div class="detail-heading"><p class="detail-kind">{kind}</p><h1>{name_html(node["name"])}</h1>'
               f'<p class="detail-meta">{meta}</p>')
    for key in ('definition', 'description'):
        if present(node.get(key)) and (key == 'definition' or node[key] != node.get('definition')):
            value = node[key]
            # Prose gets typographic apostrophes (driver’s seat); the data keeps its plain ones.
            content = display_value(re.sub(r"(?<=\w)'(?=\w)", '’', value) if isinstance(value, str) else value)
            heading += f'<div class="detail-description">{content}</div>'
    body = breadcrumbs(node, ancestors) + heading + toolbar(node, ancestors, term) + '</div>'
    rest = ''
    entries = node.get('synonyms') or []
    general = [e for e in entries if not is_brand_synonym(e)]
    brand = [e for e in entries if is_brand_synonym(e)]
    if term or general:
        rest += section('Synonyms', synonyms_html(general), len(general))
    if brand:
        rest += section('Brand names', synonyms_html(brand), len(brand))
    attributes = attributes_html(node)
    if term or 'detail-empty' not in attributes:
        rest += section('Attributes', attributes)
    rest += mappings_html(node, mapping_metadata or {}, sidecar_mappings or {}, term)
    if not term:
        title = 'Part types' if ancestors else 'Subcategories'
        skip = None
        after = re.match(r'<section class="detail-section"><h2>([^<]+)', rest)
        if after and len(children) > COMPACT_AFTER:
            # A long list gets a link past it to the next section, which gets an id for it.
            target = re.sub(r'[^a-z0-9]+', '-', after.group(1).lower()).strip('-')
            rest = rest.replace('<section class="detail-section">', f'<section class="detail-section" id="{target}">', 1)
            skip = (after.group(1), target)
        links = child_links(children, counts, title, skip) if children else '<p class="detail-empty">No entries listed.</p>'
        body += section(title, links, len(children))
    return body + rest
