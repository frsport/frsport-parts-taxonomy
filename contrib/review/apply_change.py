#!/usr/bin/env python3
"""Apply ONE change or an atomic batch of changes across the FR SPORT taxonomy graph.
Usage: apply_change.py <repo_dir> <change.json>     exit 0 = applied, 1 = refused (message on stderr)

Supported ops (all validated afterwards by scripts/validate.py):
  batch                {changes: [<op_obj>, ...]}  (supports $last_term, $last_brand, $last_vehicle)
  add_synonym          {term_id, synonym}
  rename               {term_id, new_name, keep_old_as_synonym?: true}
  add_term             {name, definition, synonyms[], group_id, vehicle_types[], copy_mapping_from?: term_id}
  move                 {term_id, group_id}
  mapping_fix          {term_id, copy_mapping_from}
  add_brand            {name, official_name, roles[], synonyms?[], sub_brands?[], notes}
  add_brand_synonym    {brand_id, synonym}
  add_vehicle          {make_id, name, synonyms?[], vehicle_type, years[], traits[], generations?[], fitment_facets?[], notes?}
  add_vehicle_synonym  {vehicle_id, synonym}
  set_vehicle_traits   {vehicle_id, add_traits?[], remove_traits?[]}
  add_attribute        {handle, name, value_type, scope?: 'product_spec'|'fitment_facet', multi?: false, unit?, values?[], description}
  attach_term_attributes {term_id, attribute_ids[]}
  link_part_vehicle    {vehicle_id, term_id, relation: 'include'|'exclude', years?: [start, end], note?}
"""
import json, pathlib, re, sys


def load(path):
    raw = path.read_text(encoding='utf-8')
    d = json.loads(raw)
    for kw in ({'indent': 1}, {'indent': 2}, {'indent': 1, 'ensure_ascii': False}, {'indent': 2, 'ensure_ascii': False}):
        for nl in ('', '\n'):
            if json.dumps(d, **kw) + nl == raw:
                return d, kw, nl
    return d, {'indent': 2, 'ensure_ascii': False}, '\n'


def fail(msg):
    print('REFUSED: ' + msg, file=sys.stderr)
    sys.exit(1)


def clean(s):
    return re.sub(r'\s+', ' ', str(s)).strip()


def apply_one(ch, state, refs):
    op = ch.get('op')
    T, C = state['terms'][0], state['cats'][0]
    terms, byid = T['terms'], {t['id']: t for t in T['terms']}
    cats = {c['id']: c for c in C['categories']}
    names = {t['name'].strip().lower(): t['id'] for t in terms if 'merged_into' not in t}

    def res(val, kind):
        if isinstance(val, str) and val in refs:
            return refs[val]
        if kind == 'term' and val == '$last_term' and 'term' in refs:
            return refs['term']
        if kind == 'brand' and val == '$last_brand' and 'brand' in refs:
            return refs['brand']
        if kind == 'vehicle' and val == '$last_vehicle' and 'vehicle' in refs:
            return refs['vehicle']
        if kind == 'attr' and val == '$last_attr' and 'attr' in refs:
            return refs['attr']
        return val

    if op == 'add_synonym':
        tid = res(ch.get('term_id'), 'term')
        t = byid.get(tid) or fail('unknown term_id')
        s = clean(ch.get('synonym', ''))
        if not s or len(s) > 80:
            fail('bad synonym')
        if s.lower() == t['name'].lower() or s.lower() in (x.lower() for x in t['synonyms']):
            fail('synonym already present')
        t['synonyms'].append(s)
        state['dirty'].add('terms')

    elif op == 'rename':
        tid = res(ch.get('term_id'), 'term')
        t = byid.get(tid) or fail('unknown term_id')
        n = clean(ch.get('new_name', ''))
        if not n or len(n) > 80:
            fail('bad name')
        if n.lower() in names and names[n.lower()] != t['id']:
            fail(f'name already used by {names[n.lower()]}')
        old = t['name']
        t['name'] = n
        t['synonyms'] = [s for s in t['synonyms'] if s.lower() != n.lower()]
        if ch.get('keep_old_as_synonym', True) and old.lower() not in (s.lower() for s in t['synonyms']):
            t['synonyms'].append(old)
        state['dirty'].add('terms')

    elif op == 'add_term':
        n = clean(ch.get('name', ''))
        if not n or len(n) > 80:
            fail('bad name')
        if n.lower() in names:
            fail(f'name already used by {names[n.lower()]}')
        g = cats.get(ch.get('group_id'))
        if not g or g['level'] != 2:
            fail('unknown group_id')
        f = cats[g['parent_id']]
        syn, seen = [], {n.lower()}
        for s in ch.get('synonyms', []):
            s = clean(s)
            if s and s.lower() not in seen and len(s) <= 80:
                seen.add(s.lower())
                syn.append(s)
        nxt = max(int(t['id'].split('-')[-1]) for t in terms) + 1
        definition = clean(ch.get('definition', ''))
        if not definition:
            fail('definition required')
        new_id = f'FRS-T-{nxt:04d}'
        new = {
            'id': new_id, 'name': n, 'definition': definition, 'synonyms': syn,
            'category': {'id': f['id'], 'name': f['name']},
            'subcategory': {'id': g['id'], 'name': g['name']},
            'vehicle_types': list(ch.get('vehicle_types') or []),
        }
        src = byid.get(ch.get('copy_mapping_from'))
        if src:
            for k in ('shopify', 'google'):
                if k in src:
                    new[k] = dict(src[k])
        terms.append(new)
        T['term_count'] = len(terms)
        if 'term_count' in C:
            C['term_count'] = len(terms)
            state['dirty'].add('cats')
        refs['term'] = new_id
        if ch.get('as'):
            refs[ch['as']] = new_id
        state['dirty'].add('terms')

    elif op == 'move':
        tid = res(ch.get('term_id'), 'term')
        t = byid.get(tid) or fail('unknown term_id')
        g = cats.get(ch.get('group_id'))
        if not g or g['level'] != 2:
            fail('unknown group_id')
        f = cats[g['parent_id']]
        t['category'] = {'id': f['id'], 'name': f['name']}
        t['subcategory'] = {'id': g['id'], 'name': g['name']}
        state['dirty'].add('terms')

    elif op == 'mapping_fix':
        tid = res(ch.get('term_id'), 'term')
        t = byid.get(tid) or fail('unknown term_id')
        src = byid.get(ch.get('copy_mapping_from')) or fail('copy_mapping_from must be an existing term id')
        if 'shopify' not in src:
            fail('source term has no mapping')
        for k in ('shopify', 'google'):
            if k in src:
                t[k] = dict(src[k])
            else:
                t.pop(k, None)
        state['dirty'].add('terms')

    elif op == 'add_brand':
        B = state['brands'][0]
        brands = B['brands']
        n = clean(ch.get('name', ''))
        if not n or len(n) > 60:
            fail('bad brand name')
        if any(b['name'].strip().lower() == n.lower() for b in brands if 'merged_into' not in b):
            fail('brand name already exists')
        nxt = max((int(b['id'].split('-')[-1]) for b in brands), default=0) + 1
        bid = f'FRS-B-{nxt:04d}'
        new = {
            'id': bid,
            'name': n,
            'official_name': clean(ch.get('official_name') or n),
            'roles': list(ch.get('roles') or ['part_brand']),
            'synonyms': [clean(s) for s in ch.get('synonyms', []) if clean(s) and clean(s).lower() != n.lower()],
            'sub_brands': [clean(s) for s in ch.get('sub_brands', []) if clean(s)],
            'notes': clean(ch.get('notes', '')) or fail('notes required for add_brand'),
        }
        brands.append(new)
        B['brand_count'] = len(brands)
        refs['brand'] = bid
        if ch.get('as'):
            refs[ch['as']] = bid
        state['dirty'].add('brands')

    elif op == 'add_brand_synonym':
        B = state['brands'][0]
        bid = res(ch.get('brand_id'), 'brand')
        b = next((x for x in B['brands'] if x['id'] == bid and 'merged_into' not in x), None) or fail('unknown brand_id')
        s = clean(ch.get('synonym', ''))
        if not s or s.lower() == b['name'].lower() or s.lower() in (x.lower() for x in b['synonyms']):
            fail('bad or duplicate brand synonym')
        b['synonyms'].append(s)
        state['dirty'].add('brands')

    elif op == 'add_vehicle':
        B, V = state['brands'][0], state['vehicles'][0]
        mid = res(ch.get('make_id'), 'brand')
        mk = next((x for x in B['brands'] if x['id'] == mid and 'merged_into' not in x and 'vehicle_make' in x['roles']), None)
        if not mk:
            fail('unknown vehicle_make brand_id')
        n = clean(ch.get('name', ''))
        if not n or len(n) > 80:
            fail('bad vehicle model name')
        years = sorted({int(y) for y in (ch.get('years') or [])})
        if not years:
            fail('years required for add_vehicle')
        for existing in V['vehicles']:
            if 'merged_into' in existing:
                continue
            if existing['make']['id'] == mid and existing['name'].strip().lower() == n.lower():
                if set(existing['years']) & set(years):
                    fail(f'collides with {existing["id"]} on overlapping years')
        nxt = max((int(v['id'].split('-')[-1]) for v in V['vehicles']), default=0) + 1
        vid = f'FRS-V-{nxt:04d}'
        new = {
            'id': vid,
            'make': {'id': mk['id'], 'name': mk['name']},
            'name': n,
            'synonyms': [clean(s) for s in ch.get('synonyms', []) if clean(s) and clean(s).lower() != n.lower()],
            'vehicle_type': ch.get('vehicle_type') or 'car',
            'years': years,
            'traits': list(ch.get('traits') or []),
        }
        if ch.get('generations'):
            new['generations'] = ch['generations']
        if ch.get('fitment_facets'):
            new['fitment_facets'] = list(ch['fitment_facets'])
        if ch.get('markets'):
            new['markets'] = list(ch['markets'])
        if ch.get('notes'):
            new['notes'] = clean(ch['notes'])
        V['vehicles'].append(new)
        V['vehicle_count'] = len(V['vehicles'])
        refs['vehicle'] = vid
        if ch.get('as'):
            refs[ch['as']] = vid
        state['dirty'].add('vehicles')

    elif op == 'add_vehicle_synonym':
        V = state['vehicles'][0]
        vid = res(ch.get('vehicle_id'), 'vehicle')
        v = next((x for x in V['vehicles'] if x['id'] == vid and 'merged_into' not in x), None) or fail('unknown vehicle_id')
        s = clean(ch.get('synonym', ''))
        if not s or s.lower() == v['name'].lower() or s.lower() in (x.lower() for x in v['synonyms']):
            fail('bad or duplicate vehicle synonym')
        v['synonyms'].append(s)
        state['dirty'].add('vehicles')

    elif op == 'set_vehicle_traits':
        V = state['vehicles'][0]
        vid = res(ch.get('vehicle_id'), 'vehicle')
        v = next((x for x in V['vehicles'] if x['id'] == vid and 'merged_into' not in x), None) or fail('unknown vehicle_id')
        traits = list(v.get('traits', []))
        for tr in ch.get('add_traits', []):
            if tr not in traits:
                traits.append(tr)
        rem = set(ch.get('remove_traits', []))
        v['traits'] = [tr for tr in traits if tr not in rem]
        state['dirty'].add('vehicles')

    elif op == 'add_attribute':
        A = state['attributes'][0]
        attrs = A['attributes']
        handle = clean(ch.get('handle', '')).lower()
        name = clean(ch.get('name', ''))
        vtype = ch.get('value_type')
        scope = ch.get('scope') or 'product_spec'
        desc = clean(ch.get('description', ''))
        if not re.fullmatch(r'[a-z][a-z0-9_]*', handle):
            fail('bad attribute handle')
        if not name or len(name) > 80 or not desc:
            fail('bad attribute name or description')
        if vtype not in ('enum', 'boolean', 'number', 'text'):
            fail('bad attribute value_type')
        if scope not in ('product_spec', 'fitment_facet'):
            fail('bad attribute scope')
        if any(a['handle'] == handle and 'merged_into' not in a for a in attrs):
            fail('attribute handle already exists')
        nxt = max((int(a['id'].split('-')[-1]) for a in attrs), default=0) + 1
        aid = f'FRS-A-{nxt:04d}'
        new = {
            'id': aid,
            'handle': handle,
            'name': name,
            'value_type': vtype,
            'multi': bool(ch.get('multi', False)),
            'scope': scope,
            'description': desc,
        }
        if ch.get('unit'):
            new['unit'] = clean(ch['unit'])
        if vtype == 'enum':
            vals = [clean(v) for v in (ch.get('values') or []) if clean(v)]
            if not vals:
                fail('enum attribute requires values')
            new['values'] = vals
        attrs.append(new)
        A['attribute_count'] = len(attrs)
        refs['attr'] = aid
        if ch.get('as'):
            refs[ch['as']] = aid
        state['dirty'].add('attributes')

    elif op == 'attach_term_attributes':
        TA = state['term_attrs'][0]
        tid = res(ch.get('term_id'), 'term')
        t = byid.get(tid) or fail('unknown term_id')
        aids = [res(a, 'attr') for a in (ch.get('attribute_ids') or [])]
        if not aids:
            fail('attribute_ids required')
        row = next((r for r in TA['terms'] if r['term_id'] == tid), None)
        if row:
            for aid in aids:
                if aid not in row['attribute_ids']:
                    row['attribute_ids'].append(aid)
        else:
            TA['terms'].append({'term_id': tid, 'term_name': t['name'], 'attribute_ids': aids})
        state['dirty'].add('term_attrs')

    elif op == 'link_part_vehicle':
        E = state['edges'][0]
        V = state['vehicles'][0]
        vid = res(ch.get('vehicle_id'), 'vehicle')
        tid = res(ch.get('term_id'), 'term')
        if not any(x['id'] == vid and 'merged_into' not in x for x in V['vehicles']):
            fail('unknown vehicle_id')
        if tid not in byid or 'merged_into' in byid[tid]:
            fail('unknown term_id')
        rel = ch.get('relation')
        if rel not in ('include', 'exclude'):
            fail('relation must be include or exclude')
        edge = {'vehicle_id': vid, 'term_id': tid, 'relation': rel}
        if ch.get('years'):
            edge['years'] = list(ch['years'])
        if ch.get('note'):
            edge['note'] = clean(ch['note'])
        E['edges'].append(edge)
        state['dirty'].add('edges')

    else:
        fail(f'unsupported op {op!r}')


def main(repo, change_path):
    repo = pathlib.Path(repo)
    ch = json.loads(pathlib.Path(change_path).read_text(encoding='utf-8'))
    paths = {
        'terms': repo / 'data/terms.json',
        'cats': repo / 'data/categories.json',
        'brands': repo / 'data/brands.json',
        'vehicles': repo / 'data/vehicles.json',
        'attributes': repo / 'data/attributes.json',
        'term_attrs': repo / 'data/term-attributes.json',
        'edges': repo / 'data/vehicle-part-edges.json',
    }
    state = {'dirty': set()}
    for k, p in paths.items():
        if p.is_file():
            state[k] = load(p)
        else:
            state[k] = None

    refs = {}
    if ch.get('op') == 'batch':
        changes = ch.get('changes') or []
        if not isinstance(changes, list) or not changes:
            fail('batch requires non-empty changes array')
        for step in changes:
            apply_one(step, state, refs)
    else:
        apply_one(ch, state, refs)

    for k in state['dirty']:
        doc, kw, nl = state[k]
        paths[k].write_text(json.dumps(doc, **kw) + nl, encoding='utf-8')
    print('applied', ch.get('op'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
