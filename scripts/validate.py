#!/usr/bin/env python3
"""Validate data/terms.json and data/categories.json. Exit 1 on any error. No network."""
import json, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
T = json.load(open(ROOT / 'data/terms.json'))
C = json.load(open(ROOT / 'data/categories.json'))
errs = []
VT = {'car', 'light_truck', 'hd_truck', 'motorcycle', 'scooter', 'atv_utv', 'snowmobile', 'pwc', 'marine', 'rv', 'bicycle_ebike'}
TERM_KEYS = {'id', 'name', 'synonyms', 'family', 'group', 'vehicle_types', 'shopify', 'google'}
CAT_KEYS = {'id', 'level', 'name', 'parent_id', 'description'}
BANNED = re.compile(r'pies|pcdb|aces|vcdb|padb|autocare|auto_care', re.I)
ROOT_KEYS = {'name', 'version', 'license', 'homepage', 'repository', 'term_count', 'category_count',
             'shopify_taxonomy_version', 'google_taxonomy_version', 'google_mapping_source'}
if set(T) - ROOT_KEYS - {'terms'}: errs.append(f"terms.json: unexpected root keys {sorted(set(T) - ROOT_KEYS - {'terms'})}")
if set(C) - ROOT_KEYS - {'categories'}: errs.append(f"categories.json: unexpected root keys {sorted(set(C) - ROOT_KEYS - {'categories'})}")
if T.get('repository') != 'https://github.com/frsport/frsport-parts-taxonomy': errs.append('repository URL changed')
def walk_keys(o, path):
    if isinstance(o, dict):
        for k, v in o.items():
            if BANNED.search(k): errs.append(f"{path}.{k}: licensed-data field name")
            walk_keys(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o): walk_keys(v, f"{path}[{i}]")
walk_keys(T, 'terms.json'); walk_keys(C, 'categories.json')
STR = lambda v: isinstance(v, str)
for root in (T, C):
    for k in ROOT_KEYS:
        v = root.get(k)
        if k in ('term_count', 'category_count'):
            if not isinstance(v, int): errs.append(f"root {k} must be an int")
        elif not STR(v): errs.append(f"root {k} must be a string")
cats = {}
for c in C['categories']:
    if not (STR(c.get('id')) and STR(c.get('name')) and STR(c.get('description')) and c.get('level') in (1, 2) and (c.get('parent_id') is None or STR(c.get('parent_id')))):
        errs.append(f"{c.get('id')}: bad category value types")
    if set(c) - CAT_KEYS: errs.append(f"{c.get('id')}: unexpected category keys {sorted(set(c) - CAT_KEYS)}")
    if not re.fullmatch(r'FRS-C-\d{4}', c['id']): errs.append(f"bad category id {c['id']}")
    if c['id'] in cats: errs.append(f"duplicate category id {c['id']}")
    cats[c['id']] = c
for c in cats.values():
    if c['level'] == 1 and c['parent_id']: errs.append(f"{c['id']}: family has a parent")
    if c['level'] == 2 and cats.get(c['parent_id'], {}).get('level') != 1: errs.append(f"{c['id']}: group parent is not a family")
ids, names = set(), {}
for t in T['terms']:
    tid = t.get('id', '?')
    if set(t) - TERM_KEYS: errs.append(f"{tid}: unexpected keys {sorted(set(t) - TERM_KEYS)}")
    if any(BANNED.search(k) for k in t): errs.append(f"{tid}: licensed-data field name")
    if not re.fullmatch(r'FRS-T-\d{4,}', tid): errs.append(f"bad term id {tid}")
    if tid in ids: errs.append(f"duplicate term id {tid}")
    ids.add(tid)
    n = t['name'].strip().lower()
    if not n: errs.append(f"{tid}: empty name")
    if n in names: errs.append(f"{tid}: duplicate name with {names[n]}")
    names[n] = tid
    if len(set(s.lower() for s in t['synonyms'])) != len(t['synonyms']): errs.append(f"{tid}: duplicate synonyms")
    for k in ('family', 'group'):
        if set(t[k]) != {'id', 'name'}: errs.append(f"{tid}: {k} must have only id and name")
    for k, allowed in (('shopify', {'id', 'gid', 'path'}), ('google', {'id', 'path'})):
        if k in t and set(t[k]) != allowed: errs.append(f"{tid}: {k} must have exactly {sorted(allowed)}")
    if not isinstance(t['synonyms'], list) or not all(STR(x) for x in t['synonyms']): errs.append(f"{tid}: synonyms must be a list of strings")
    if not isinstance(t['vehicle_types'], list) or not all(STR(x) for x in t['vehicle_types']): errs.append(f"{tid}: vehicle_types must be a list of strings")
    if not STR(t['name']): errs.append(f"{tid}: name must be a string")
    for k in ('family', 'group', 'shopify', 'google'):
        if k in t and not all(STR(v) for v in t[k].values()): errs.append(f"{tid}: {k} values must be strings")
    f, g = t['family']['id'], t['group']['id']
    if cats.get(f, {}).get('level') != 1: errs.append(f"{tid}: unknown family {f}")
    if cats.get(g, {}).get('parent_id') != f: errs.append(f"{tid}: group {g} not under family {f}")
    if cats.get(g, {}).get('name') != t['group']['name'] or cats.get(f, {}).get('name') != t['family']['name']: errs.append(f"{tid}: family/group name mismatch")
    bad_vt = set(t['vehicle_types']) - VT
    if bad_vt: errs.append(f"{tid}: unknown vehicle types {sorted(bad_vt)}")
    s = t.get('shopify')
    if s and (s['gid'] != f"gid://shopify/TaxonomyCategory/{s['id']}" or not s['path']): errs.append(f"{tid}: bad shopify link")
    if t.get('google') and not s: errs.append(f"{tid}: google link without shopify link")
if T['term_count'] != len(T['terms']): errs.append('term_count does not match')
for e in errs[:200]: print('ERROR', e)
print(f"{len(T['terms'])} terms, {len(cats)} categories, {len(errs)} errors")
sys.exit(1 if errs else 0)
