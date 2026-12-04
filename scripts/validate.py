#!/usr/bin/env python3
"""Validate data/terms.json and data/categories.json. Exit 1 on any error. No network."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VT = {'car', 'light_truck', 'hd_truck', 'motorcycle', 'scooter', 'atv_utv',
      'snowmobile', 'pwc', 'marine', 'rv', 'bicycle_ebike', 'non_vehicle'}
POSITIONS = {'Front', 'Rear', 'Left', 'Right', 'Upper', 'Lower', 'Inner', 'Outer'}
TERM_KEYS = {'id', 'name', 'definition', 'synonyms', 'category', 'subcategory', 'vehicle_types'}
CAT_KEYS = {'id', 'level', 'name', 'parent_id', 'description'}
BANNED = re.compile(r'pies|pcdb|aces|vcdb|padb|autocare|auto_care', re.I)
ROOT_KEYS = {'name', 'version', 'license', 'homepage', 'repository', 'term_count', 'category_count',
             'shopify_taxonomy_version', 'google_taxonomy_version', 'google_mapping_source'}


def has_text(value):
    return isinstance(value, str) and bool(value.strip())



def normalized(value):
    return value.strip().casefold()


# Stronger key used only to catch spacing, hyphen, punctuation, &/and and simple
# plural collisions between active term names (e.g. "Mass Air Flow Sensor" vs
# "Mass Airflow Sensor"). Word-order and abbreviation expansions are not part
# of this key; those are reviewed by hand.
_COMPOUNDS = {
    ('air', 'flow'): 'airflow',
    ('air', 'bag'): 'airbag',
    ('tail', 'light'): 'taillight',
    ('tail', 'lamp'): 'taillamp',
    ('head', 'light'): 'headlight',
    ('head', 'lamp'): 'headlamp',
    ('fog', 'light'): 'foglight',
    ('fog', 'lamp'): 'foglamp',
    ('drive', 'shaft'): 'driveshaft',
    ('sub', 'frame'): 'subframe',
    ('trans', 'axle'): 'transaxle',
    ('push', 'rod'): 'pushrod',
    ('seat', 'belt'): 'seatbelt',
}
_IRREGULAR = {
    'chassis': 'chassis', 'glass': 'glass', 'brass': 'brass', 'compass': 'compass',
    'series': 'series', 'species': 'species', 'housings': 'housing',
    'lenses': 'lens', 'hoses': 'hose', 'leaves': 'leaf',
}


def _singularize(tok):
    if tok in _IRREGULAR:
        return _IRREGULAR[tok]
    if len(tok) <= 3:
        return tok
    if tok.endswith(('ss', 'us', 'is')):
        return tok
    if tok.endswith('ies') and len(tok) > 4:
        return tok[:-3] + 'y'
    if tok.endswith(('ches', 'shes', 'xes', 'zes', 'sses')):
        return tok[:-2]
    if tok.endswith('s') and not tok.endswith('ss'):
        return tok[:-1]
    return tok


def collision_key(value):
    if not isinstance(value, str):
        return ''
    s = value.strip().casefold()
    s = s.replace('&', ' and ').replace('+', ' and ')
    s = re.sub(r'a\s*/\s*c', ' ac ', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    raw = [tok for tok in s.split() if tok]
    toks = []
    i = 0
    while i < len(raw):
        if i + 1 < len(raw) and (raw[i], raw[i + 1]) in _COMPOUNDS:
            toks.append(_COMPOUNDS[(raw[i], raw[i + 1])])
            i += 2
            continue
        toks.append(raw[i])
        i += 1
    return ''.join(_singularize(tok) for tok in toks)


def check_fields(record, required, path, errors, optional=()):
    missing = required - record.keys()
    extra = record.keys() - required - set(optional)
    if missing:
        errors.append(f'{path}: missing fields {sorted(missing)}')
    if extra:
        errors.append(f'{path}: unexpected fields {sorted(extra)}')


def walk_keys(value, path, errors):
    if isinstance(value, dict):
        for key, item in value.items():
            if BANNED.search(key):
                errors.append(f'{path}.{key}: licensed-data field name')
            walk_keys(item, f'{path}.{key}', errors)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            walk_keys(item, f'{path}[{index}]', errors)


def records_by_id(root, key, prefix, errors):
    if not isinstance(root, dict):
        errors.append(f'{key}.json: expected an object')
        return {}
    check_fields(root, ROOT_KEYS | {key}, f'{key}.json', errors)
    walk_keys(root, f'{key}.json', errors)
    for field in ROOT_KEYS:
        if field in {'term_count', 'category_count'}:
            if type(root.get(field)) is not int:
                errors.append(f'{key}.json: {field} must be an integer')
        elif not has_text(root.get(field)):
            errors.append(f'{key}.json: {field} must be a nonempty string')
    if root.get('repository') != 'https://github.com/frsport/frsport-parts-taxonomy':
        errors.append(f'{key}.json: repository URL changed')

    rows = root.get(key)
    records = {}
    if not isinstance(rows, list):
        errors.append(f'{key}.json: {key} must be an array')
        return records
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f'{key}[{index}]: expected an object')
            continue
        rid = row.get('id')
        if not isinstance(rid, str) or not re.fullmatch(prefix + r'[0-9]{4,}', rid):
            errors.append(f'{key}[{index}]: invalid id')
            continue
        if rid in records:
            errors.append(f'{key}[{index}]: duplicate id {rid}')
            continue
        if not has_text(row.get('name')):
            errors.append(f'{rid}: name must be a nonempty string')
        records[rid] = row
    for number in range(1, len(rows) + 1):
        rid = f'{prefix}{number:04d}'
        if rid not in records:
            errors.append(f'{key}.json: missing sequential id {rid}')
    return records


def check_redirect(row, records, fields, errors):
    rid = row['id']
    check_fields(row, fields, rid, errors)
    target_id = row['merged_into']
    if not isinstance(target_id, str) or target_id not in records:
        errors.append(f'{rid}: merged_into must reference an existing id of the same kind')
        return
    target = records[target_id]
    if 'merged_into' in target:
        errors.append(f'{rid}: merged_into must point directly to an active record')
        return
    return target


def check_categories(cats, errors):
    names = {}
    for cid, row in cats.items():
        if 'merged_into' in row:
            check_redirect(row, cats, {'id', 'name', 'merged_into'}, errors)
            continue
        check_fields(row, CAT_KEYS, cid, errors)
        if not has_text(row.get('description')):
            errors.append(f'{cid}: description must be a nonempty string')
        level = row.get('level')
        parent = row.get('parent_id')
        if type(level) is not int or level not in (1, 2):
            errors.append(f'{cid}: level must be 1 or 2')
        elif level == 1 and parent is not None:
            errors.append(f'{cid}: a top category must have a null parent_id')
        elif level == 2:
            parent_row = cats.get(parent, {}) if isinstance(parent, str) else {}
            if parent_row.get('level') != 1 or 'merged_into' in parent_row:
                errors.append(f'{cid}: subcategory must have an active top category as its parent')
        if has_text(row.get('name')) and (parent is None or isinstance(parent, str)):
            key = (parent, normalized(row['name']))
            if key in names:
                errors.append(f'{cid}: duplicate sibling name with {names[key]}')
            names[key] = cid


def text_list(row, key, path, errors):
    values = row.get(key)
    if not isinstance(values, list) or not all(has_text(value) for value in values):
        errors.append(f'{path}: {key} must be an array of nonempty strings')
        return []
    if len({normalized(value) for value in values}) != len(values):
        errors.append(f'{path}: duplicate {key}')
    return values


def check_term_path(row, cats, errors):
    refs = {}
    for level, key in enumerate(('category', 'subcategory'), start=1):
        ref = row.get(key)
        if not isinstance(ref, dict) or set(ref) != {'id', 'name'} or not has_text(ref.get('id')):
            errors.append(f'{row["id"]}: {key} requires an id and name')
            continue
        node = cats.get(ref['id'], {})
        if node.get('level') != level or 'merged_into' in node or node.get('name') != ref['name']:
            errors.append(f'{row["id"]}: {key} must match an active level {level} id and name')
            continue
        refs[key] = node
    if len(refs) == 2 and refs['subcategory'].get('parent_id') != refs['category']['id']:
        errors.append(f'{row["id"]}: subcategory belongs to a different category')


def check_attributes(row, errors):
    attrs = row['attributes']
    tid = row['id']
    if not isinstance(attrs, dict) or set(attrs) != {'position'}:
        errors.append(f'{tid}: attributes must contain exactly position')
        return
    positions = text_list(attrs, 'position', f'{tid}.attributes', errors)
    if not positions or set(positions) - POSITIONS:
        errors.append(f'{tid}: position must contain one or more supported position values')


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_weight(row, errors):
    weight = row['weight_lb']
    tid = row['id']
    if not isinstance(weight, dict) or set(weight) != {'min', 'mean', 'max'}:
        errors.append(f'{tid}: weight_lb must contain exactly min, mean and max')
        return
    lo, mid, hi = weight['min'], weight['mean'], weight['max']
    if not (_is_number(lo) and _is_number(mid) and _is_number(hi)):
        errors.append(f'{tid}: weight_lb values must be numbers')
        return
    if not (0 < lo <= mid <= hi <= 5000):
        errors.append(f'{tid}: weight_lb must satisfy 0 < min <= mean <= max <= 5000')


def check_links(row, errors):
    for key, fields in (('shopify', {'id', 'gid', 'path'}), ('google', {'id', 'path'})):
        if key not in row:
            continue
        link = row[key]
        if not isinstance(link, dict) or set(link) != fields or not all(has_text(v) for v in link.values()):
            errors.append(f'{row["id"]}: {key} requires nonempty string fields {sorted(fields)}')
            continue
        if key == 'shopify' and link['gid'] != f'gid://shopify/TaxonomyCategory/{link["id"]}':
            errors.append(f'{row["id"]}: Shopify gid must match its id')
        if key == 'google' and 'shopify' not in row:
            errors.append(f'{row["id"]}: Google link requires a Shopify link')


def check_name_collisions(terms, errors):
    keys = {}
    for tid, row in terms.items():
        if 'merged_into' in row:
            continue
        if not has_text(row.get('name')):
            continue
        key = collision_key(row['name'])
        if not key:
            continue
        if key in keys:
            errors.append(
                f'{tid}: normalized-name collision with {keys[key]} '
                f'({row["name"]!r} ~ {terms[keys[key]]["name"]!r})'
            )
        else:
            keys[key] = tid


SALVAGE_JUNK = re.compile(r'see also|display w/?o? image|\(TPI\)|Rad and Con mtd|\band Misc\.', re.I)


RELATION_RECIPROCALS = {
    'has_part': 'part_of',
    'part_of': 'has_part',
    'paired_with': 'paired_with',
}


def check_related_terms(terms, errors):
    links = {}
    for tid, row in terms.items():
        if 'merged_into' in row or 'related_terms' not in row:
            continue
        items = row['related_terms']
        if not isinstance(items, list) or not items:
            errors.append(f'{tid}: related_terms must be a nonempty array')
            continue
        seen = set()
        for idx, item in enumerate(items):
            if not isinstance(item, dict) or set(item) != {'id', 'name', 'relation'}:
                errors.append(f'{tid}.related_terms[{idx}]: must contain exactly id, name and relation')
                continue
            target_id, target_name, rel = item['id'], item['name'], item['relation']
            if not isinstance(rel, str) or rel not in RELATION_RECIPROCALS:
                errors.append(f'{tid}.related_terms[{idx}]: unsupported relation {rel!r}')
                continue
            if not isinstance(target_id, str) or target_id not in terms:
                errors.append(f'{tid}.related_terms[{idx}]: unknown target id {target_id!r}')
                continue
            if target_id == tid:
                errors.append(f'{tid}.related_terms[{idx}]: cannot link a term to itself')
                continue
            target = terms[target_id]
            if 'merged_into' in target:
                errors.append(f'{tid}.related_terms[{idx}]: target {target_id} is retired')
                continue
            if target_name != target.get('name'):
                errors.append(f'{tid}.related_terms[{idx}]: name {target_name!r} does not match {target_id} ({target.get("name")!r})')
                continue
            if target_id in seen:
                errors.append(f'{tid}.related_terms[{idx}]: duplicate link to {target_id}')
                continue
            seen.add(target_id)
            links[(tid, target_id)] = rel
    for (tid, target_id), rel in links.items():
        expected = RELATION_RECIPROCALS[rel]
        actual = links.get((target_id, tid))
        if actual != expected:
            errors.append(
                f'{tid}: related_terms link {rel} -> {target_id} requires reciprocal {expected} on {target_id}'
            )


BAD_AC_NAME = re.compile(r'\bA\s*/\s*C\b', re.I)
BAD_ACRONYM_CASE = re.compile(r'\b(Def|Cv|Tbi|Nox)\b')
DEF_PLACEHOLDER = re.compile(r'know by that name|\bthat (?:part|system|assembly)\.$', re.I)


def check_terms(terms, cats, errors):
    names = {}
    collision_owners = {}
    defs_seen = {}
    for tid, row in terms.items():
        synonyms = text_list(row, 'synonyms', tid, errors)
        name = normalized(row['name']) if has_text(row.get('name')) else ''
        if name in {normalized(s) for s in synonyms}:
            errors.append(f'{tid}: synonyms repeat the name')
        if 'merged_into' in row:
            target = check_redirect(row, terms, {'id', 'name', 'synonyms', 'merged_into'}, errors)
            if target:
                aliases = target.get('synonyms')
                if isinstance(aliases, list):
                    labels = [target.get('name'), *aliases]
                    if name not in {normalized(label) for label in labels if has_text(label)}:
                        errors.append(f'{tid}: canonical term must preserve the old name')
            continue
        check_fields(row, TERM_KEYS, tid, errors, optional={'shopify', 'google', 'attributes', 'weight_lb', 'related_terms'})
        if name in names:
            errors.append(f'{tid}: duplicate canonical name with {names[name]}')
        names[name] = tid
        ck = collision_key(row['name'])
        if ck and ck not in collision_owners:
            collision_owners[ck] = tid
        if has_text(row.get('name')):
            if BAD_AC_NAME.search(row['name']):
                errors.append(f'{tid}: use "AC" instead of A/C in canonical name ({row["name"]!r})')
            if BAD_ACRONYM_CASE.search(row['name']):
                errors.append(f'{tid}: fix acronym casing in canonical name ({row["name"]!r})')
        definition = row.get('definition')
        if not has_text(definition):
            errors.append(f'{tid}: definition must be a nonempty string')
        else:
            if 'know by that name' in definition:
                errors.append(f'{tid}: circular placeholder definition')
            elif DEF_PLACEHOLDER.search(definition):
                errors.append(f'{tid}: unresolved placeholder definition')
            if 'Filed under ' in definition:
                errors.append(f'{tid}: definition contains redundant "Filed under" suffix')
            if definition in defs_seen:
                errors.append(f'{tid}: duplicate definition with {defs_seen[definition]}')
            else:
                defs_seen[definition] = tid
        for s in synonyms:
            if SALVAGE_JUNK.search(s):
                errors.append(f'{tid}: synonym contains salvage-yard UI text ({s!r})')
        check_term_path(row, cats, errors)
        types = text_list(row, 'vehicle_types', tid, errors)
        unknown = set(types) - VT
        if unknown:
            errors.append(f'{tid}: unknown vehicle types {sorted(unknown)}')
        if 'non_vehicle' in types and len(types) != 1:
            errors.append(f'{tid}: non_vehicle cannot be combined with other vehicle types')
        if 'attributes' in row:
            check_attributes(row, errors)
        if 'weight_lb' in row:
            check_weight(row, errors)
        check_links(row, errors)

    # Ensure active synonyms do not collide with another active term's canonical name
    for tid, row in terms.items():
        if 'merged_into' in row:
            continue
        for s in row.get('synonyms') or []:
            if not has_text(s):
                continue
            sn = normalized(s)
            owner = names.get(sn) or collision_owners.get(collision_key(s))
            if owner and owner != tid:
                errors.append(f'{tid}: synonym {s!r} collides with canonical name of {owner}')


def validate(terms_root, cats_root):
    errors = []
    terms = records_by_id(terms_root, 'terms', 'FRS-T-', errors)
    cats = records_by_id(cats_root, 'categories', 'FRS-C-', errors)
    for root in (terms_root, cats_root):
        if isinstance(root, dict):
            for field, count in [('term_count', len(terms)), ('category_count', len(cats))]:
                if root.get(field) != count:
                    errors.append(f'{field} must equal {count} including redirects')
    check_categories(cats, errors)
    check_terms(terms, cats, errors)
    check_related_terms(terms, errors)
    check_name_collisions(terms, errors)
    return errors


if __name__ == '__main__':
    terms_root = json.loads((ROOT / 'data/terms.json').read_text(encoding='utf-8'))
    cats_root = json.loads((ROOT / 'data/categories.json').read_text(encoding='utf-8'))
    errors = validate(terms_root, cats_root)
    for error in errors[:200]:
        print('ERROR', error)
    term_count = len(terms_root['terms']) if isinstance(terms_root, dict) and isinstance(terms_root.get('terms'), list) else 0
    category_count = len(cats_root['categories']) if isinstance(cats_root, dict) and isinstance(cats_root.get('categories'), list) else 0
    print(f'{term_count} terms, {category_count} categories, {len(errors)} errors')
    sys.exit(1 if errors else 0)
