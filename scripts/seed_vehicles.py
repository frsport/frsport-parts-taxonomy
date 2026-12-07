#!/usr/bin/env python3
"""Generate curated data/brands.json, data/vehicles.json, and vehicle crosswalks
from references/vehicle-curation-rules.json + cached NHTSA vPIC and Wikipedia snapshots.

Preserves all existing permanent FRS-B-#### and FRS-V-#### IDs. No network calls.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
REFS = ROOT / 'references'
DATA = ROOT / 'data'
VERSION = '2026.12.07-proto'
META = {
    'version': VERSION,
    'license': 'MIT',
    'homepage': 'https://taxonomy.frsport.com',
    'repository': 'https://github.com/frsport/frsport-parts-taxonomy',
}


def expand_ranges(ranges):
    years = []
    seen = set()
    for start, end in ranges:
        for y in range(start, end + 1):
            if y not in seen:
                years.append(y)
                seen.add(y)
    return years


def load_existing_ids(path, key_fn):
    if not path.is_file():
        return {}
    doc = json.loads(path.read_text(encoding='utf-8'))
    rows = doc.get('brands') or doc.get('vehicles') or []
    return {key_fn(r): r['id'] for r in rows if 'merged_into' not in r}


def next_id_assigner(existing_map, prefix):
    used_nums = {int(v.split('-')[-1]) for v in existing_map.values()}
    cur = 1
    def alloc(key):
        nonlocal cur
        if key in existing_map:
            return existing_map[key]
        while cur in used_nums:
            cur += 1
        used_nums.add(cur)
        return f'{prefix}{cur:04d}'
    return alloc


def main():
    rules = json.loads((REFS / 'vehicle-curation-rules.json').read_text(encoding='utf-8'))
    nhtsa_snap = json.loads((REFS / 'nhtsa-vpic-makes-models-2026-12-07.json').read_text(encoding='utf-8'))
    wiki_snap = json.loads((REFS / 'wikipedia-vehicles-2026-12-07.json').read_text(encoding='utf-8'))['pages']

    # Build NHTSA lookup: (make_key, model_name_lower) -> {make_id, make_name, model_id, model_name}
    nhtsa_lookup = {}
    for mk, payload in nhtsa_snap['makes'].items():
        make_id = payload['make_id']
        for m in payload['models']:
            nhtsa_lookup[(mk.lower(), m['model_name'].lower())] = {
                'make_id': make_id,
                'make_name': m['make_name'],
                'model_id': m['model_id'],
                'model_name': m['model_name'],
            }

    # Brands
    existing_brands = dict(rules.get('locked_brand_ids', {}))
    existing_brands.update(load_existing_ids(DATA / 'brands.json', lambda r: r['name']))
    alloc_brand = next_id_assigner(existing_brands, 'FRS-B-')

    brands_out = []
    brands_by_name = {}
    for b in rules['brands']:
        bid = alloc_brand(b['name'])
        rec = {
            'id': bid,
            'name': b['name'],
            'official_name': b['official_name'],
            'roles': list(b['roles']),
            'synonyms': list(b['synonyms']),
            'sub_brands': list(b['sub_brands']),
            'notes': b['notes'],
        }
        brands_out.append(rec)
        brands_by_name[b['name']] = rec
    brands_out.sort(key=lambda r: int(r['id'].split('-')[-1]))

    # Vehicles + Crosswalks
    existing_vehicles = dict(rules.get('locked_vehicle_ids', {}))
    existing_vehicles.update(load_existing_ids(DATA / 'vehicles.json', lambda r: f"{r['make']['name']}|{r['name']}"))
    alloc_vehicle = next_id_assigner(existing_vehicles, 'FRS-V-')

    vehicles_out = []
    nhtsa_mappings = []
    wiki_mappings = []

    for v in rules['vehicles']:
        make_brand = brands_by_name.get(v['make'])
        if not make_brand or 'vehicle_make' not in make_brand['roles']:
            sys.exit(f'ERROR: unknown or non-make brand {v["make"]!r} for {v["name"]!r}')
        vid = alloc_vehicle(f'{v["make"]}|{v["name"]}')
        years = expand_ranges(v['year_ranges'])
        rec = {
            'id': vid,
            'make': {'id': make_brand['id'], 'name': make_brand['name']},
            'name': v['name'],
            'synonyms': list(v['synonyms']),
            'vehicle_type': v['vehicle_type'],
            'years': years,
            'traits': list(v['traits']),
        }
        if 'generations' in v:
            gens = []
            for g in v['generations']:
                gr = {
                    'code': g['code'],
                    'years': expand_ranges(g['year_ranges']),
                    'aliases': list(g['aliases']),
                }
                if g.get('traits'):
                    gr['traits'] = list(g['traits'])
                gens.append(gr)
            rec['generations'] = gens
        if v.get('fitment_facets'):
            rec['fitment_facets'] = list(v['fitment_facets'])
        if v.get('notes'):
            rec['notes'] = v['notes']
        vehicles_out.append(rec)

        if v.get('nhtsa'):
            spans = []
            for sp in v['nhtsa']:
                hit = nhtsa_lookup.get((sp['make'].lower(), sp['model'].lower()))
                if not hit:
                    sys.exit(f'ERROR: NHTSA snapshot missing ({sp["make"]}, {sp["model"]}) for {vid}')
                span_rec = {
                    'years': list(sp['years']),
                    'nhtsa_make_id': hit['make_id'],
                    'nhtsa_make_name': hit['make_name'],
                    'nhtsa_model_id': hit['model_id'],
                    'nhtsa_model_name': hit['model_name'],
                    'official_trims': list(sp['trims']),
                }
                if sp.get('notes'):
                    span_rec['notes'] = sp['notes']
                spans.append(span_rec)
            nhtsa_mappings.append({'frs_id': vid, 'spans': spans})

        if v.get('wikipedia'):
            w = wiki_snap.get(v['wikipedia'])
            if not w:
                sys.exit(f'ERROR: Wikipedia snapshot missing {v["wikipedia"]!r} for {vid}')
            w_rec = {'frs_id': vid, **w}
            if v.get('notes'):
                w_rec['note'] = v['notes']
            wiki_mappings.append(w_rec)

    vehicles_out.sort(key=lambda r: int(r['id'].split('-')[-1]))
    nhtsa_mappings.sort(key=lambda r: int(r['frs_id'].split('-')[-1]))
    wiki_mappings.sort(key=lambda r: int(r['frs_id'].split('-')[-1]))

    (DATA / 'brands.json').write_text(json.dumps({
        'name': 'FR SPORT Canonical Brands', **META, 'brand_count': len(brands_out), 'brands': brands_out,
    }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    (DATA / 'vehicles.json').write_text(json.dumps({
        'name': 'FR SPORT Vehicle Taxonomy', **META, 'vehicle_count': len(vehicles_out), 'vehicles': vehicles_out,
    }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    (DATA / 'crosswalks/nhtsa-vehicles.json').write_text(json.dumps({
        'name': 'NHTSA vPIC Vehicle Crosswalk',
        'version': VERSION,
        'source': 'NHTSA vPIC API (https://vpic.nhtsa.dot.gov/api/)',
        'license': 'Public Domain (U.S. Government Work)',
        'mappings': nhtsa_mappings,
    }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    (DATA / 'crosswalks/wikipedia-vehicles.json').write_text(json.dumps({
        'name': 'Wikipedia Vehicle Crosswalk',
        'version': VERSION,
        'license': 'CC BY-SA 4.0',
        'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/',
        'attribution': 'Model lineages, chassis codes, and non-US vehicle records were checked against the Wikipedia articles listed below under CC BY-SA 4.0.',
        'mappings': wiki_mappings,
    }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    print(f'Seeded {len(brands_out)} brands, {len(vehicles_out)} vehicles, {len(nhtsa_mappings)} NHTSA links, {len(wiki_mappings)} Wikipedia links')


if __name__ == '__main__':
    main()
