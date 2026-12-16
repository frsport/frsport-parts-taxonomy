#!/usr/bin/env python3
"""Validate optional unified graph files (brands, vehicles, attributes, crosswalks, applicability)."""
import json
import re
import unicodedata
from pathlib import Path

GRAPH_META_KEYS = {'name', 'version', 'license', 'homepage', 'repository'}
BRAND_ROLES = {'vehicle_make', 'part_brand'}
ATTR_TYPES = {'enum', 'boolean', 'number', 'text'}
ATTR_SCOPES = {'product_spec', 'fitment_facet'}
VEHICLE_TRAITS = {
    # Powertrain & fuel
    'gasoline', 'diesel', 'hybrid', 'ev',
    # Engine layout
    'piston', 'rotary', 'boxer',
    # Aspiration
    'naturally_aspirated', 'turbocharged', 'supercharged',
    # Drivetrain
    'fwd', 'rwd', 'awd', '4wd',
    # Transmission
    'manual', 'automatic', 'dct', 'cvt', 'sequential',
    # Brakes, steering & suspension
    'rear_disc', 'rear_drum', 'hydraulic_ps', 'eps', 'coil_spring', 'leaf_spring', 'air_suspension',
    # Market configuration & platform class
    'rhd', 'lhd', 'kei', 'factory_race_car',
}
VEHICLE_MARKETS = {'US', 'CA', 'MX', 'JP', 'EU', 'UK', 'TRACK'}
REPO_URL = 'https://github.com/frsport/frsport-parts-taxonomy'


def _has_text(value):
    return isinstance(value, str) and bool(value.strip())


def _norm(value):
    return value.strip().casefold()


def _check_fields(record, required, path, errors, optional=()):
    missing = required - record.keys()
    extra = record.keys() - required - set(optional)
    if missing:
        errors.append(f'{path}: missing fields {sorted(missing)}')
    if extra:
        errors.append(f'{path}: unexpected fields {sorted(extra)}')


def _text_list(row, key, path, errors, allow_empty=True):
    values = row.get(key)
    if not isinstance(values, list) or not all(_has_text(v) for v in values):
        errors.append(f'{path}: {key} must be an array of nonempty strings')
        return []
    if not allow_empty and not values:
        errors.append(f'{path}: {key} must not be empty')
    if len({_norm(v) for v in values}) != len(values):
        errors.append(f'{path}: duplicate entries in {key}')
    return values


def _check_meta_and_records(root, filename, array_key, count_key, prefix, errors, walk_keys):
    if not isinstance(root, dict):
        errors.append(f'{filename}: expected an object')
        return {}
    _check_fields(root, GRAPH_META_KEYS | {array_key, count_key}, filename, errors)
    walk_keys(root, filename, errors)
    for k in GRAPH_META_KEYS:
        if not _has_text(root.get(k)):
            errors.append(f'{filename}: {k} must be a nonempty string')
    if root.get('repository') != REPO_URL:
        errors.append(f'{filename}: repository URL changed')
    rows = root.get(array_key)
    records = {}
    if not isinstance(rows, list):
        errors.append(f'{filename}: {array_key} must be an array')
        return records
    if root.get(count_key) != len(rows):
        errors.append(f'{filename}: {count_key} must equal {len(rows)} including redirects')
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f'{filename}[{idx}]: expected an object')
            continue
        rid = row.get('id')
        if not isinstance(rid, str) or not re.fullmatch(prefix + r'[0-9]{4,}', rid):
            errors.append(f'{filename}[{idx}]: invalid id {rid!r}')
            continue
        if rid in records:
            errors.append(f'{filename}[{idx}]: duplicate id {rid}')
            continue
        if not _has_text(row.get('name')):
            errors.append(f'{rid}: name must be a nonempty string')
        records[rid] = row
    for n in range(1, len(rows) + 1):
        rid = f'{prefix}{n:04d}'
        if rid not in records:
            errors.append(f'{filename}: missing sequential id {rid}')
    return records


def _check_redirect(row, records, errors):
    rid = row['id']
    _check_fields(row, {'id', 'name', 'synonyms', 'merged_into'}, rid, errors)
    target_id = row.get('merged_into')
    if not isinstance(target_id, str) or target_id not in records:
        errors.append(f'{rid}: merged_into must reference an existing id of the same kind')
        return None
    target = records[target_id]
    if 'merged_into' in target:
        errors.append(f'{rid}: merged_into must point directly to an active record')
        return None
    return target


def _shopper_words(name):
    return tuple(re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', name).lower()))


def check_shopper_names(search, record_id, known, owners, errors, optional=()):
    if not isinstance(search, dict):
        errors.append(f'{record_id}: shopper_search must be an object')
        return None
    _check_fields(search, {'names'}, record_id, errors, optional=optional)
    names = _text_list(search, 'names', record_id, errors, allow_empty=False)
    for name in names:
        words = _shopper_words(name)
        if not words or name not in known:
            errors.append(f'{record_id}: unrecognized shopper name {name!r}')
        if words in owners:
            errors.append(f'{record_id}: shopper name {name!r} overlaps {owners[words]}')
        owners[words] = record_id
    return names


def _check_shopper_search(row, synonyms, roles, owners, errors):
    bid = row['id']
    search = row['shopper_search']
    if 'part_brand' not in roles:
        errors.append(f'{bid}: shopper_search requires a part brand')
    known = {row.get('name'), row.get('official_name'), *synonyms}
    names = check_shopper_names(search, bid, known, owners, errors, optional={'exclude_with', 'parent'})
    if names is None:
        return
    exclusions = search.get('exclude_with', {})
    if not isinstance(exclusions, dict):
        errors.append(f'{bid}: exclude_with must be an object')
        return
    for name in exclusions:
        if name not in names:
            errors.append(f'{bid}: exclusion needs a reviewed name {name!r}')
        phrases = _text_list(exclusions, name, bid, errors, allow_empty=False)
        words = [_shopper_words(phrase) for phrase in phrases]
        if not all(words) or len(set(words)) != len(words):
            errors.append(f'{bid}: invalid or repeated exclusion for {name!r}')


def _check_brands(brands, errors):
    names, shopper_owners = {}, {}
    for bid, row in brands.items():
        syns = _text_list(row, 'synonyms', bid, errors)
        if 'merged_into' in row:
            _check_redirect(row, brands, errors)
            continue
        _check_fields(row, {'id', 'name', 'official_name', 'roles', 'synonyms', 'sub_brands', 'notes'}, bid, errors, optional={'shopper_search'})
        if not _has_text(row.get('official_name')):
            errors.append(f'{bid}: official_name must be a nonempty string')
        if not _has_text(row.get('notes')):
            errors.append(f'{bid}: notes must be a nonempty string')
        roles = _text_list(row, 'roles', bid, errors, allow_empty=False)
        if 'shopper_search' in row:
            _check_shopper_search(row, syns, roles, shopper_owners, errors)
        if set(roles) - BRAND_ROLES:
            errors.append(f'{bid}: unsupported brand roles {sorted(set(roles) - BRAND_ROLES)}')
        _text_list(row, 'sub_brands', bid, errors)
        name = _norm(row['name']) if _has_text(row.get('name')) else ''
        if name in {_norm(s) for s in syns}:
            errors.append(f'{bid}: synonyms repeat canonical name')
        if name in names:
            errors.append(f'{bid}: duplicate canonical brand name with {names[name]}')
        names[name] = bid
    _check_shared_shopper_names(brands, errors)


def _brand_spellings(row, lines=True):
    for value in (row.get('name'), row.get('official_name'), *row.get('synonyms', []),
                  *(row.get('sub_brands', []) if lines else [])):
        if isinstance(value, str) and _shopper_words(value):
            yield _shopper_words(value)


# A shopper name selects one brand's filter, so it is valid only while no other brand, vendor or product line
# (sub_brand) uses the same words. "HPS" is HPS Performance and also Hawk's HPS pad line, so it cannot select
# either brand. The one allowed exception is a declared parent that lists this brand as its own product line
# (Ford lists Motorcraft): searching that name still means this brand.
def _check_shared_shopper_names(brands, errors):
    active = {bid: row for bid, row in brands.items() if 'merged_into' not in row}
    users = {}
    for bid, row in active.items():
        for words in _brand_spellings(row):
            users.setdefault(words, set()).add(bid)
    for bid, row in active.items():
        search = row.get('shopper_search')
        if not isinstance(search, dict):
            continue
        parent = search.get('parent')
        own = set(_brand_spellings(row))
        if parent is not None and (parent == bid or parent not in active or
                                   not own & {_shopper_words(s) for s in active[parent].get('sub_brands', [])}):
            errors.append(f'{bid}: shopper_search parent must be another brand that lists this brand as a sub_brand')
            parent = None
        for name in search.get('names', []):
            if not isinstance(name, str):
                continue
            words = _shopper_words(name)
            shared = users.get(words, set()) - {bid}
            # Only the parent's own product line is excused, never its name, official name or synonyms.
            if parent in shared and words not in set(_brand_spellings(active[parent], lines=False)) and \
                    words in {_shopper_words(s) for s in active[parent].get('sub_brands', [])}:
                shared.discard(parent)
            if shared:
                errors.append(f'{bid}: shopper name {name!r} is shared with {sorted(shared)}')


def _check_attributes(attrs, errors):
    handles, names = {}, {}
    for aid, row in attrs.items():
        if 'merged_into' in row:
            _check_redirect(row, attrs, errors)
            continue
        _check_fields(
            row,
            {'id', 'handle', 'name', 'value_type', 'multi', 'scope', 'description'},
            aid,
            errors,
            optional={'values', 'unit'},
        )
        handle = row.get('handle')
        if not isinstance(handle, str) or not re.fullmatch(r'[a-z][a-z0-9_]*', handle):
            errors.append(f'{aid}: handle must be snake_case')
        elif handle in handles:
            errors.append(f'{aid}: duplicate handle with {handles[handle]}')
        else:
            handles[handle] = aid
        name = _norm(row['name']) if _has_text(row.get('name')) else ''
        if name in names:
            errors.append(f'{aid}: duplicate attribute name with {names[name]}')
        names[name] = aid
        vtype = row.get('value_type')
        if vtype not in ATTR_TYPES:
            errors.append(f'{aid}: unsupported value_type {vtype!r}')
        if type(row.get('multi')) is not bool:
            errors.append(f'{aid}: multi must be a boolean')
        if row.get('scope') not in ATTR_SCOPES:
            errors.append(f'{aid}: unsupported scope {row.get("scope")!r}')
        if not _has_text(row.get('description')):
            errors.append(f'{aid}: description must be a nonempty string')
        if vtype == 'enum':
            _text_list(row, 'values', aid, errors, allow_empty=False)
        elif 'values' in row:
            errors.append(f'{aid}: values is only valid for enum attributes')
    return {row['handle']: row for row in attrs.values() if 'merged_into' not in row and _has_text(row.get('handle'))}


def _check_vehicles(vehicles, brands, attr_by_handle, vt_set, errors):
    ymm_seen = {}
    for vid, row in vehicles.items():
        syns = _text_list(row, 'synonyms', vid, errors)
        if 'merged_into' in row:
            _check_redirect(row, vehicles, errors)
            continue
        _check_fields(
            row,
            {'id', 'make', 'name', 'synonyms', 'vehicle_type', 'years', 'traits'},
            vid,
            errors,
            optional={'generations', 'fitment_facets', 'markets', 'notes'},
        )
        make = row.get('make')
        if not isinstance(make, dict) or set(make) != {'id', 'name'}:
            errors.append(f'{vid}: make requires id and name')
        else:
            brand = brands.get(make.get('id'), {})
            if 'merged_into' in brand or brand.get('name') != make.get('name') or 'vehicle_make' not in brand.get('roles', []):
                errors.append(f'{vid}: make must match an active vehicle_make in brands.json')
        vt = row.get('vehicle_type')
        if vt not in vt_set or vt == 'non_vehicle':
            errors.append(f'{vid}: invalid vehicle_type {vt!r}')
        years = row.get('years')
        if not isinstance(years, list) or not years or not all(type(y) is int and 1900 <= y <= 2035 for y in years):
            errors.append(f'{vid}: years must be a nonempty list of valid integer model years')
            year_set = set()
        else:
            if len(set(years)) != len(years):
                errors.append(f'{vid}: duplicate years')
            year_set = set(years)
        traits = _text_list(row, 'traits', vid, errors, allow_empty=False)
        bad_traits = set(traits) - VEHICLE_TRAITS
        if bad_traits:
            errors.append(f'{vid}: unknown traits {sorted(bad_traits)}')
        if 'markets' in row:
            markets = _text_list(row, 'markets', vid, errors, allow_empty=False)
            bad_markets = set(markets) - VEHICLE_MARKETS
            if bad_markets:
                errors.append(f'{vid}: unknown markets {sorted(bad_markets)}')
        if _has_text(row.get('name')) and _norm(row['name']) in {_norm(s) for s in syns}:
            errors.append(f'{vid}: synonyms repeat model name')
        if isinstance(make, dict) and _has_text(make.get('id')) and _has_text(row.get('name')):
            for y in year_set:
                key = (make['id'], y, _norm(row['name']))
                if key in ymm_seen:
                    errors.append(f'{vid}: collides with {ymm_seen[key]} on ({make["id"]}, {y}, {row["name"]!r})')
                else:
                    ymm_seen[key] = vid
        if 'generations' in row:
            gens = row['generations']
            if not isinstance(gens, list):
                errors.append(f'{vid}: generations must be a list')
            else:
                for idx, g in enumerate(gens):
                    if not isinstance(g, dict):
                        errors.append(f'{vid}.generations[{idx}]: expected object')
                        continue
                    _check_fields(g, {'code', 'years', 'aliases'}, f'{vid}.generations[{idx}]', errors, optional={'traits'})
                    if not _has_text(g.get('code')):
                        errors.append(f'{vid}.generations[{idx}]: code required')
                    gy = g.get('years')
                    if not isinstance(gy, list) or not gy or not all(type(y) is int for y in gy) or set(gy) - year_set:
                        errors.append(f'{vid}.generations[{idx}]: generation years must be a nonempty subset of vehicle years')
                    _text_list(g, 'aliases', f'{vid}.generations[{idx}]', errors)
                    if 'traits' in g:
                        gt = _text_list(g, 'traits', f'{vid}.generations[{idx}]', errors)
                        if set(gt) - VEHICLE_TRAITS:
                            errors.append(f'{vid}.generations[{idx}]: unknown traits {sorted(set(gt) - VEHICLE_TRAITS)}')
        if 'fitment_facets' in row:
            facets = _text_list(row, 'fitment_facets', vid, errors)
            for f in facets:
                attr = attr_by_handle.get(f)
                if not attr or attr.get('scope') != 'fitment_facet':
                    errors.append(f'{vid}: fitment_facet {f!r} must exist in attributes.json with scope fitment_facet')


def _check_term_attributes(root, terms, attrs, errors, walk_keys):
    if not isinstance(root, dict):
        errors.append('term-attributes.json: expected an object')
        return
    _check_fields(root, GRAPH_META_KEYS | {'terms'}, 'term-attributes.json', errors)
    walk_keys(root, 'term-attributes.json', errors)
    rows = root.get('terms')
    if not isinstance(rows, list):
        errors.append('term-attributes.json: terms must be an array')
        return
    seen = set()
    for idx, row in enumerate(rows):
        path = f'term-attributes.json[{idx}]'
        if not isinstance(row, dict):
            errors.append(f'{path}: expected an object')
            continue
        _check_fields(row, {'term_id', 'term_name', 'attribute_ids'}, path, errors)
        tid = row.get('term_id')
        term = terms.get(tid, {})
        if not term or 'merged_into' in term or term.get('name') != row.get('term_name'):
            errors.append(f'{path}: term_id/term_name must match an active term')
        if tid in seen:
            errors.append(f'{path}: duplicate term_id {tid}')
        seen.add(tid)
        aids = _text_list(row, 'attribute_ids', path, errors, allow_empty=False)
        for aid in aids:
            attr = attrs.get(aid, {})
            if not attr or 'merged_into' in attr:
                errors.append(f'{path}: unknown or retired attribute_id {aid}')


def _check_applicability(root, terms, attr_by_handle, vt_set, errors, walk_keys):
    allowed_traits = VEHICLE_TRAITS | (vt_set - {'non_vehicle'})
    if not isinstance(root, dict):
        errors.append('part-applicability.json: expected an object')
        return
    _check_fields(root, GRAPH_META_KEYS | {'rules'}, 'part-applicability.json', errors)
    walk_keys(root, 'part-applicability.json', errors)
    rows = root.get('rules')
    if not isinstance(rows, list):
        errors.append('part-applicability.json: rules must be an array')
        return
    seen = set()
    for idx, row in enumerate(rows):
        path = f'part-applicability.json[{idx}]'
        if not isinstance(row, dict):
            errors.append(f'{path}: expected an object')
            continue
        _check_fields(
            row, {'term_id', 'term_name'}, path, errors,
            optional={'requires_all', 'requires_any', 'excludes', 'fitment_facets', 'notes'},
        )
        tid = row.get('term_id')
        term = terms.get(tid, {})
        if not term or 'merged_into' in term or term.get('name') != row.get('term_name'):
            errors.append(f'{path}: term_id/term_name must match an active term')
        if tid in seen:
            errors.append(f'{path}: duplicate rule for {tid}')
        seen.add(tid)
        if not any(k in row for k in ('requires_all', 'requires_any', 'excludes')):
            errors.append(f'{path}: rule must declare requires_all, requires_any, or excludes')
        for k in ('requires_all', 'requires_any', 'excludes'):
            if k in row:
                vals = _text_list(row, k, path, errors, allow_empty=False)
                if set(vals) - allowed_traits:
                    errors.append(f'{path}: unknown {k} traits {sorted(set(vals) - allowed_traits)}')
        if 'fitment_facets' in row:
            for f in _text_list(row, 'fitment_facets', path, errors, allow_empty=False):
                attr = attr_by_handle.get(f)
                if not attr or attr.get('scope') != 'fitment_facet':
                    errors.append(f'{path}: fitment_facet {f!r} must exist in attributes.json')


def _check_edges(root, vehicles, terms, errors, walk_keys):
    if not isinstance(root, dict):
        errors.append('vehicle-part-edges.json: expected an object')
        return
    _check_fields(root, GRAPH_META_KEYS | {'edges'}, 'vehicle-part-edges.json', errors)
    walk_keys(root, 'vehicle-part-edges.json', errors)
    rows = root.get('edges')
    if not isinstance(rows, list):
        errors.append('vehicle-part-edges.json: edges must be an array')
        return
    for idx, row in enumerate(rows):
        path = f'vehicle-part-edges.json[{idx}]'
        if not isinstance(row, dict):
            errors.append(f'{path}: expected an object')
            continue
        _check_fields(row, {'vehicle_id', 'term_id', 'relation'}, path, errors, optional={'years', 'note'})
        vid, tid = row.get('vehicle_id'), row.get('term_id')
        veh = vehicles.get(vid, {})
        term = terms.get(tid, {})
        if not veh or 'merged_into' in veh:
            errors.append(f'{path}: unknown or retired vehicle_id {vid}')
        if not term or 'merged_into' in term:
            errors.append(f'{path}: unknown or retired term_id {tid}')
        if row.get('relation') not in ('include', 'exclude'):
            errors.append(f'{path}: relation must be include or exclude')
        if 'years' in row:
            yr = row['years']
            if not isinstance(yr, list) or len(yr) != 2 or not all(type(y) is int for y in yr) or yr[0] > yr[1]:
                errors.append(f'{path}: years must be [start_year, end_year]')
            elif veh and not any(yr[0] <= y <= yr[1] for y in veh.get('years', [])):
                errors.append(f'{path}: years {yr} do not overlap vehicle years')


def _check_vehicle_crosswalks(data_dir, vehicles, errors, walk_keys):
    nhtsa_path = data_dir / 'crosswalks/nhtsa-vehicles.json'
    if nhtsa_path.is_file():
        nhtsa = json.loads(nhtsa_path.read_text(encoding='utf-8'))
        walk_keys(nhtsa, 'nhtsa-vehicles.json', errors)
        for idx, row in enumerate(nhtsa.get('mappings', [])):
            path = f'nhtsa-vehicles.json[{idx}]'
            fid = row.get('frs_id')
            veh = vehicles.get(fid, {})
            if not veh or 'merged_into' in veh:
                errors.append(f'{path}: unknown or retired frs_id {fid}')
            for sidx, sp in enumerate(row.get('spans', [])):
                spath = f'{path}.spans[{sidx}]'
                _check_fields(
                    sp,
                    {'years', 'nhtsa_make_id', 'nhtsa_make_name', 'nhtsa_model_id', 'nhtsa_model_name', 'official_trims'},
                    spath,
                    errors,
                    optional={'notes'},
                )
                if type(sp.get('nhtsa_make_id')) is not int or type(sp.get('nhtsa_model_id')) is not int:
                    errors.append(f'{spath}: nhtsa_make_id and nhtsa_model_id must be integers')
                if not _has_text(sp.get('nhtsa_make_name')) or not _has_text(sp.get('nhtsa_model_name')):
                    errors.append(f'{spath}: nhtsa_make_name and nhtsa_model_name required')
                _text_list(sp, 'official_trims', spath, errors)

    wiki_path = data_dir / 'crosswalks/wikipedia-vehicles.json'
    if wiki_path.is_file():
        wiki = json.loads(wiki_path.read_text(encoding='utf-8'))
        walk_keys(wiki, 'wikipedia-vehicles.json', errors)
        for idx, row in enumerate(wiki.get('mappings', [])):
            path = f'wikipedia-vehicles.json[{idx}]'
            fid = row.get('frs_id')
            veh = vehicles.get(fid, {})
            if not veh or 'merged_into' in veh:
                errors.append(f'{path}: unknown or retired frs_id {fid}')
            _check_fields(row, {'frs_id', 'title', 'url', 'pageid', 'revid', 'revision_timestamp'}, path, errors, optional={'note'})
            if type(row.get('pageid')) is not int or type(row.get('revid')) is not int:
                errors.append(f'{path}: pageid and revid must be integers')
            if not isinstance(row.get('url'), str) or not row['url'].startswith('https://en.wikipedia.org/wiki/'):
                errors.append(f'{path}: url must point to en.wikipedia.org')

    mlit_path = data_dir / 'crosswalks/mlit-vehicles.json'
    if mlit_path.is_file():
        mlit = json.loads(mlit_path.read_text(encoding='utf-8'))
        walk_keys(mlit, 'mlit-vehicles.json', errors)
        for idx, row in enumerate(mlit.get('mappings', [])):
            path = f'mlit-vehicles.json[{idx}]'
            fid = row.get('frs_id')
            veh = vehicles.get(fid, {})
            if not veh or 'merged_into' in veh:
                errors.append(f'{path}: unknown or retired frs_id {fid}')
            for sidx, sp in enumerate(row.get('spans', [])):
                spath = f'{path}.spans[{sidx}]'
                _check_fields(
                    sp,
                    {'mlit_make_name', 'mlit_model_name', 'kata_shiki'},
                    spath,
                    errors,
                    optional={'years', 'engines', 'notes'},
                )
                if not _has_text(sp.get('mlit_make_name')) or not _has_text(sp.get('mlit_model_name')):
                    errors.append(f'{spath}: mlit_make_name and mlit_model_name required')
                _text_list(sp, 'kata_shiki', spath, errors)
                if 'engines' in sp:
                    _text_list(sp, 'engines', spath, errors)

    ca_path = data_dir / 'crosswalks/canada-nrcan-vehicles.json'
    if ca_path.is_file():
        ca = json.loads(ca_path.read_text(encoding='utf-8'))
        walk_keys(ca, 'canada-nrcan-vehicles.json', errors)
        for idx, row in enumerate(ca.get('mappings', [])):
            path = f'canada-nrcan-vehicles.json[{idx}]'
            fid = row.get('frs_id')
            veh = vehicles.get(fid, {})
            if not veh or 'merged_into' in veh:
                errors.append(f'{path}: unknown or retired frs_id {fid}')
            for sidx, sp in enumerate(row.get('spans', [])):
                spath = f'{path}.spans[{sidx}]'
                _check_fields(
                    sp,
                    {'years', 'nrcan_make', 'nrcan_models'},
                    spath,
                    errors,
                    optional={'notes'},
                )
                if not _has_text(sp.get('nrcan_make')):
                    errors.append(f'{spath}: nrcan_make required')
                _text_list(sp, 'nrcan_models', spath, errors, allow_empty=False)


def validate_graph(data_dir, terms, vt_set, walk_keys, errors):
    """Validate unified vehicle/brand/attribute/graph files when present. Returns summary counts."""
    data_dir = Path(data_dir)
    counts = {'brands': 0, 'vehicles': 0, 'attributes': 0, 'applicability_rules': 0, 'edges': 0}

    brands = {}
    if (data_dir / 'brands.json').is_file():
        brands_root = json.loads((data_dir / 'brands.json').read_text(encoding='utf-8'))
        brands = _check_meta_and_records(brands_root, 'brands.json', 'brands', 'brand_count', 'FRS-B-', errors, walk_keys)
        _check_brands(brands, errors)
        counts['brands'] = len(brands)

    attrs = {}
    attr_by_handle = {}
    if (data_dir / 'attributes.json').is_file():
        attrs_root = json.loads((data_dir / 'attributes.json').read_text(encoding='utf-8'))
        attrs = _check_meta_and_records(attrs_root, 'attributes.json', 'attributes', 'attribute_count', 'FRS-A-', errors, walk_keys)
        attr_by_handle = _check_attributes(attrs, errors)
        counts['attributes'] = len(attrs)

    vehicles = {}
    if (data_dir / 'vehicles.json').is_file():
        vehicles_root = json.loads((data_dir / 'vehicles.json').read_text(encoding='utf-8'))
        vehicles = _check_meta_and_records(vehicles_root, 'vehicles.json', 'vehicles', 'vehicle_count', 'FRS-V-', errors, walk_keys)
        _check_vehicles(vehicles, brands, attr_by_handle, vt_set, errors)
        counts['vehicles'] = len(vehicles)

    if (data_dir / 'term-attributes.json').is_file():
        ta_root = json.loads((data_dir / 'term-attributes.json').read_text(encoding='utf-8'))
        _check_term_attributes(ta_root, terms, attrs, errors, walk_keys)

    if (data_dir / 'part-applicability.json').is_file():
        app_root = json.loads((data_dir / 'part-applicability.json').read_text(encoding='utf-8'))
        _check_applicability(app_root, terms, attr_by_handle, vt_set, errors, walk_keys)
        counts['applicability_rules'] = len(app_root.get('rules', [])) if isinstance(app_root, dict) else 0

    if (data_dir / 'vehicle-part-edges.json').is_file():
        edges_root = json.loads((data_dir / 'vehicle-part-edges.json').read_text(encoding='utf-8'))
        _check_edges(edges_root, vehicles, terms, errors, walk_keys)
        counts['edges'] = len(edges_root.get('edges', [])) if isinstance(edges_root, dict) else 0

    if vehicles:
        _check_vehicle_crosswalks(data_dir, vehicles, errors, walk_keys)

    return counts
