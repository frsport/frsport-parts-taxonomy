"""Render the explorer's node details as static, linkable HTML."""
from html import escape
import re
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


def section(title, content):
    return f'<section class="detail-section"><h2>{escape(title)}</h2>{content}</section>'


def breadcrumbs(node, ancestors):
    parts = ['<li><a href="/explorer/">Explorer</a></li>']
    for parent in ancestors:
        parts.append(f'<li><a href="{node_href(parent)}">{escape(parent["name"])}</a></li>')
    parts.append(f'<li><span aria-current="page">{escape(node["name"])}</span></li>')
    return '<nav aria-label="Breadcrumb" class="detail-crumbs"><ol>' + ''.join(parts) + '</ol></nav>'


def copy_actions(node, ancestors):
    path = ' > '.join(item['name'] for item in [*ancestors, node])
    actions = [('id', 'Copy ID', node['id']), ('path', 'Copy path', path), ('link', 'Copy link', node_href(node))]
    buttons = ''.join(f'<button type="button" data-copy="{kind}" value="{escape(value)}">{title}</button>'
                      for kind, title, value in actions)
    return (f'<div class="detail-actions" role="group" aria-label="Copy entry details" hidden>{buttons}'
            '<span class="copy-status" role="status" aria-live="polite"></span></div>')


def child_links(children, counts):
    items = []
    for child in children:
        term = child['id'].startswith('FRS-T-')
        meta = child['id'] if term else quantity(counts.get(child['id'], 0), 'part type')
        items.append(f'<li><a href="{node_href(child)}"><span class="child-name">{escape(child["name"])}</span>'
                     f'<span class="child-meta">{escape(meta)}</span></a></li>')
    return '<ul class="detail-children">' + ''.join(items) + '</ul>'


def landing_html(roots, counts):
    n_terms = sum(counts.get(root['id'], 0) for root in roots)
    return (
        '<div class="detail-heading"><h1>Parts explorer</h1>'
        f'<p class="detail-meta">{quantity(len(roots), "category", "categories")} · '
        f'{quantity(n_terms, "part type")}</p>'
        '<p class="detail-description">Choose a category to browse its part types, '
        'or search for a part by name or synonym.</p></div>'
        + section('Categories', child_links(roots, counts))
    )


def fields(rows):
    items = ''.join(f'<div><dt>{escape(name)}</dt><dd>{value}</dd></div>' for name, value in rows)
    return f'<dl class="detail-fields">{items}</dl>'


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
        return f'<code>{escape(text)}</code>'
    elif key == 'url' or key.endswith('_url') or text.startswith(('https://', 'http://')):
        try:
            parsed = urlsplit(text)
            if (parsed.scheme in ('http', 'https') and parsed.hostname and not parsed.username
                    and not parsed.password and not any(c.isspace() or c == '\\' for c in text)):
                return f'<a href="{escape(text)}">{escape(text)}</a>'
        except ValueError:
            pass
    return escape(text)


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



def source_label(tag):
    if tag.lower().startswith('brand:'):
        return tag.split(':', 1)[1].strip() or tag
    return label(tag)


def synonym_sources(entry):
    if not isinstance(entry, dict):
        return []
    return [t for t in as_list(entry.get('tags') or entry.get('sources') or entry.get('source'))
            if isinstance(t, str) and t]


def is_brand_synonym(entry):
    return any(t.lower().startswith('brand:') for t in synonym_sources(entry))


def synonyms_html(entries, *, brand_links=None):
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
        tag_spans = []
        for t in tags:
            lbl = source_label(t)
            bid = brand_links.get(lbl.casefold()) if (brand_links and t.lower().startswith('brand:')) else None
            if bid:
                tag_spans.append(f'<span><a href="/b/{escape(bid)}/">{escape(lbl)}</a></span>')
            else:
                tag_spans.append(f'<span>{escape(lbl)}</span>')
        badges = ''.join(tag_spans)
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


def mapping_html(provider, record, metadata):
    if not isinstance(record, dict):
        record = {'value': record}
    data = {**metadata, **record}
    # The provider is the card heading, and the current FRS node is already identified.
    omit = {'provider', 'marketplace', 'supplier', 'frs_id', 'frs_term_id'}
    path = data.get('path')
    parts = []
    if present(path):
        path_text = ' › '.join(map(str, path)) if isinstance(path, list) else str(path)
        parts.append(f'<p class="mapping-path">{escape(path_text)}</p>')
        omit.add('path')
    if provider == 'shopify':
        short_id, release = data.get('id'), data.get('version')
        if (isinstance(short_id, str) and re.fullmatch(r'[a-z]{2}(?:-[0-9]+)*', short_id)
                and isinstance(release, str) and re.fullmatch(r'[0-9]{4}-(?:0[1-9]|1[0-2])', release)):
            url = f'https://shopify.github.io/product-taxonomy/releases/{release}/?categoryId={short_id}'
            parts.append(f'<p class="mapping-link"><a href="{url}">View this category on Shopify</a></p>')
    if provider == 'ebay' and re.fullmatch('[0-9]+', str(data.get('category_id', ''))):
        category_id = str(data['category_id'])
        # Parent nodes in the public US June 2026 crosswalk have no listing form.
        if category_id in {'33683', '33726', '262215', '33579'}:
            hint = 'Choose a listing category under this parent before checking item specifics.'
        else:
            hint = (f'Check category {category_id} in the current eBay tree before listing. '
                    'eBay sets the required, recommended and optional fields.')
        parts.append('<p class="detail-note"><strong>eBay item specifics</strong> · ' + hint + ' '
                     '<a href="https://developer.ebay.com/api-docs/user-guides/static/trading-user-guide/item-specifics-requirements.html">'
                     'How to check requirements</a></p>')
    rows = [(label(k), display_value(v, k)) for k, v in data.items() if k not in omit and present(v)]
    if rows:
        parts.append(fields(rows))
    return ''.join(parts)


def mappings_html(node, metadata, sidecar_mappings):
    marketplaces, suppliers = [], []
    for provider, records in node_mappings(node, sidecar_mappings).items():
        title = LABELS.get(provider, label(provider))
        values = ''.join(f'<div class="mapping-record">{mapping_html(provider, record, metadata.get(provider, {}))}</div>'
                         for record in records)
        card = f'<article class="detail-mapping"><h3>{escape(title)}</h3>{values}</article>'
        (suppliers if provider in SUPPLIERS else marketplaces).append(card)
    cards = '<div class="detail-mappings">{}</div>'
    marketplace_content = (cards.format(''.join(marketplaces)) if marketplaces else
                           '<p class="detail-empty">No marketplace mappings published.</p>')
    body = section('Marketplace mappings', marketplace_content)
    if suppliers:
        note = ('<p class="detail-note">Supplier matches are approximate. Check the branch '
                'and name pattern against the part you are classifying.</p>')
        body += section('Supplier matches', note + cards.format(''.join(suppliers)))
    return body


def metafields_html(metafields):
    rows = []
    for attr in metafields or []:
        meta = f'<code>{escape(attr["handle"])}</code> · {escape(attr["value_type"])}'
        if attr.get('unit'):
            meta += f' ({escape(attr["unit"])})'
        if attr.get('multi'):
            meta += ' · multiple values'
        if attr.get('scope') == 'fitment_facet':
            meta += ' · <strong>fitment clarifier</strong>'
        desc = escape(attr.get('description', ''))
        vals = ''
        if attr.get('values'):
            vals = '<ul class="detail-pills">' + ''.join(f'<li>{escape(v)}</li>' for v in attr['values']) + '</ul>'
        rows.append((f'{attr["name"]} ({attr["id"]})', f'<div>{meta}</div><p class="mut">{desc}</p>{vals}'))
    return fields(rows)


def applicability_html(rule=None, *, edges=None):
    rule = rule or {}
    rows = []
    for key, title in (('requires_all', 'Requires all'), ('requires_any', 'Requires any'), ('excludes', 'Excludes'), ('fitment_facets', 'Asks vehicle facet')):
        vals = rule.get(key)
        if vals:
            rows.append((title, display_value(vals)))
    if rule.get('notes'):
        rows.append(('Notes', escape(rule['notes'])))
    for rel, heading in (('include', 'Included vehicles'), ('exclude', 'Excluded vehicles')):
        group = [e for e in (edges or []) if e.get('relation') == rel]
        if group:
            items = []
            for e in group:
                yrs = e.get('years')
                yr_txt = f' ({yrs[0]}\u2013{yrs[1]})' if yrs and len(yrs) == 2 else ''
                note_txt = f' \u2014 {escape(e["note"])}' if e.get('note') else ''
                items.append(
                    f'<li><a href="/v/{escape(e["vehicle_id"])}/">{escape(e["vehicle_label"])}</a>'
                    f'{escape(yr_txt)}{note_txt}</li>'
                )
            rows.append((heading, '<ul class="detail-edges">' + ''.join(items) + '</ul>'))
    return fields(rows)


def detail_html(node, ancestors, children, *, counts=None, mapping_metadata=None, sidecar_mappings=None, brand_links=None):
    counts = counts or {}
    term = node['id'].startswith('FRS-T-')
    kind = 'Part type' if term else ('Subcategory' if ancestors else 'Category')
    heading = (f'<div class="detail-heading"><p class="detail-kind">{kind}</p><h1>{escape(node["name"])}</h1>'
               f'<p class="detail-meta"><code class="detail-id">{escape(node["id"])}</code></p>')
    for key in ('definition', 'description'):
        if present(node.get(key)) and (key == 'definition' or node[key] != node.get('definition')):
            content = display_value(node[key])
            heading += f'<div class="detail-description">{content}</div>'
    body = breadcrumbs(node, ancestors) + heading + copy_actions(node, ancestors) + '</div>'
    if not term:
        title = 'Part types' if ancestors else 'Subcategories'
        links = child_links(children, counts) if children else '<p class="detail-empty">No entries listed.</p>'
        body += section(f'{title} ({len(children):,})', links)
    entries = node.get('synonyms') or []
    general = [e for e in entries if not is_brand_synonym(e)]
    brand = [e for e in entries if is_brand_synonym(e)]
    if term or general:
        body += section('Synonyms', synonyms_html(general, brand_links=brand_links))
    if brand:
        body += section('Brand names', synonyms_html(brand, brand_links=brand_links))
    body += section('Attributes', attributes_html(node))
    if term and node.get('metafields'):
        sheet = ''
        if node.get('spec_sheet'):
            sheet = (f'<p class="detail-note"><a href="{escape(node["spec_sheet"])}" '
                     f'download="{escape(node["id"])}-spec-sheet.csv">Download blank spec sheet (CSV)</a>'
                     ' · Use verified values for one product variant. Leave unknowns blank.</p>')
        body += section('Product metafields', sheet + metafields_html(node['metafields']))
    if term and (node.get('applicability') or node.get('vehicle_edges')):
        body += section('Vehicle applicability', applicability_html(node.get('applicability'), edges=node.get('vehicle_edges')))
    return body + mappings_html(node, mapping_metadata or {}, sidecar_mappings or {})
