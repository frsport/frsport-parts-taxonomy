#!/usr/bin/env python3
"""Apply ONE structured change to data/terms.json, deterministically (no AI writes files).
Usage: apply_change.py <repo_dir> <change.json>     exit 0 = applied, 1 = refused (message on stderr)
Ops (all values come from the repo data itself; nothing is invented):
  add_synonym  {term_id, synonym}
  rename       {term_id, new_name, keep_old_as_synonym: true}
  add_term     {name, definition, synonyms[], group_id, vehicle_types[], copy_mapping_from?: term_id}   (next free FRS-T id; group_id is the subcategory)
  move         {term_id, group_id}   (group_id is the subcategory)
  mapping_fix  {term_id, copy_mapping_from: term_id}  (copies the shopify/google objects of an existing term)
Keep this file small; if the data format grows (positions, definitions), add ops here and in rubric.md."""
import json, pathlib, re, sys

def load(path):
    raw = path.read_text()
    d = json.loads(raw)
    for kw in ({'indent': 1}, {'indent': 2}, {'indent': 1, 'ensure_ascii': False}, {'indent': 2, 'ensure_ascii': False}):
        for nl in ('', '\n'):
            if json.dumps(d, **kw) + nl == raw:
                return d, kw, nl
    return d, {'indent': 1}, ''

def fail(msg):
    print('REFUSED: ' + msg, file=sys.stderr); sys.exit(1)

def main(repo, change_path):
    repo = pathlib.Path(repo); ch = json.load(open(change_path))
    tp, cp = repo / 'data/terms.json', repo / 'data/categories.json'
    T, kw, nl = load(tp); C = json.load(open(cp))
    terms = T['terms']; byid = {t['id']: t for t in terms}
    cats = {c['id']: c for c in C['categories']}
    names = {t['name'].strip().lower(): t['id'] for t in terms}
    op = ch.get('op')
    clean = lambda s: re.sub(r'\s+', ' ', str(s)).strip()
    if op == 'add_synonym':
        t = byid.get(ch.get('term_id')) or fail('unknown term_id')
        s = clean(ch.get('synonym', ''))
        if not s or len(s) > 80: fail('bad synonym')
        if s.lower() == t['name'].lower() or s.lower() in (x.lower() for x in t['synonyms']): fail('synonym already present')
        t['synonyms'].append(s)
    elif op == 'rename':
        t = byid.get(ch.get('term_id')) or fail('unknown term_id')
        n = clean(ch.get('new_name', ''))
        if not n or len(n) > 80: fail('bad name')
        if n.lower() in names and names[n.lower()] != t['id']: fail(f'name already used by {names[n.lower()]}')
        old = t['name']; t['name'] = n
        t['synonyms'] = [s for s in t['synonyms'] if s.lower() != n.lower()]
        if ch.get('keep_old_as_synonym', True) and old.lower() not in (s.lower() for s in t['synonyms']): t['synonyms'].append(old)
        for other in terms:
            for ref in other.get('related_terms') or ():
                if ref.get('id') == t['id']:
                    ref['name'] = n
    elif op == 'add_term':
        n = clean(ch.get('name', ''))
        if not n or len(n) > 80: fail('bad name')
        if n.lower() in names: fail(f'name already used by {names[n.lower()]}')
        g = cats.get(ch.get('group_id'))
        if not g or g['level'] != 2: fail('unknown group_id')
        f = cats[g['parent_id']]
        syn, seen = [], {n.lower()}
        for s in ch.get('synonyms', []):
            s = clean(s)
            if s and s.lower() not in seen and len(s) <= 80: seen.add(s.lower()); syn.append(s)
        nxt = max(int(t['id'].split('-')[-1]) for t in terms) + 1
        definition = clean(ch.get('definition', ''))
        if not definition: fail('definition required')
        new = {'id': f'FRS-T-{nxt:04d}', 'name': n, 'definition': definition, 'synonyms': syn,
               'category': {'id': f['id'], 'name': f['name']},
               'subcategory': {'id': g['id'], 'name': g['name']},
               'vehicle_types': list(ch.get('vehicle_types') or [])}
        src = byid.get(ch.get('copy_mapping_from'))
        if src:
            for k in ('shopify', 'google'):
                if k in src: new[k] = dict(src[k])
        terms.append(new); T['term_count'] = len(terms)
        if 'term_count' in C: C['term_count'] = len(terms)
    elif op == 'move':
        t = byid.get(ch.get('term_id')) or fail('unknown term_id')
        g = cats.get(ch.get('group_id'))
        if not g or g['level'] != 2: fail('unknown group_id')
        f = cats[g['parent_id']]
        t['category'] = {'id': f['id'], 'name': f['name']}; t['subcategory'] = {'id': g['id'], 'name': g['name']}
    elif op == 'mapping_fix':
        t = byid.get(ch.get('term_id')) or fail('unknown term_id')
        src = byid.get(ch.get('copy_mapping_from')) or fail('copy_mapping_from must be an existing term id')
        if 'shopify' not in src: fail('source term has no mapping')
        for k in ('shopify', 'google'):
            if k in src: t[k] = dict(src[k])
            else: t.pop(k, None)
    else:
        fail(f'unsupported op {op!r}')
    tp.write_text(json.dumps(T, **kw) + nl)
    cp.write_text(json.dumps(C, indent=2, ensure_ascii=False) + '\n')
    print('applied', op)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
