#!/usr/bin/env python3
"""Query the unified graph (YMM search, canonical brands, part attributes, applicability).

Examples:
  python3 scripts/query_graph.py ymm "05 sti"
  python3 scripts/query_graph.py ymm "2001 mx5"
  python3 scripts/query_graph.py ymm "2020 f-150"
  python3 scripts/query_graph.py brand "dorman help"
  python3 scripts/query_graph.py part FRS-T-4481
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', text.casefold()).strip()


def _expand_year(token):
    if re.fullmatch(r'(19|20)[0-9]{2}', token):
        return int(token)
    if re.fullmatch(r'[0-9]{2}', token):
        val = int(token)
        return 1900 + val if val >= 70 else 2000 + val
    return None


def load_graph(data_dir=ROOT / 'data'):
    data_dir = Path(data_dir)
    terms_raw = json.loads((data_dir / 'terms.json').read_text(encoding='utf-8'))['terms']
    terms = {t['id']: t for t in terms_raw if 'merged_into' not in t}
    brands = [b for b in json.loads((data_dir / 'brands.json').read_text(encoding='utf-8'))['brands'] if 'merged_into' not in b]
    vehicles = [v for v in json.loads((data_dir / 'vehicles.json').read_text(encoding='utf-8'))['vehicles'] if 'merged_into' not in v]
    attrs = {a['id']: a for a in json.loads((data_dir / 'attributes.json').read_text(encoding='utf-8'))['attributes'] if 'merged_into' not in a}
    term_attrs = {r['term_id']: r['attribute_ids'] for r in json.loads((data_dir / 'term-attributes.json').read_text(encoding='utf-8'))['terms']}
    rules = json.loads((data_dir / 'part-applicability.json').read_text(encoding='utf-8'))['rules']
    edges = json.loads((data_dir / 'vehicle-part-edges.json').read_text(encoding='utf-8'))['edges']
    nhtsa_p = data_dir / 'crosswalks/nhtsa-vehicles.json'
    nhtsa = {r['frs_id']: r['spans'] for r in json.loads(nhtsa_p.read_text(encoding='utf-8'))['mappings']} if nhtsa_p.is_file() else {}
    wiki_p = data_dir / 'crosswalks/wikipedia-vehicles.json'
    wiki = {r['frs_id']: r for r in json.loads(wiki_p.read_text(encoding='utf-8'))['mappings']} if wiki_p.is_file() else {}
    mlit_p = data_dir / 'crosswalks/mlit-vehicles.json'
    mlit = {r['frs_id']: r['spans'] for r in json.loads(mlit_p.read_text(encoding='utf-8'))['mappings']} if mlit_p.is_file() else {}
    nrcan_p = data_dir / 'crosswalks/canada-nrcan-vehicles.json'
    nrcan = {r['frs_id']: r['spans'] for r in json.loads(nrcan_p.read_text(encoding='utf-8'))['mappings']} if nrcan_p.is_file() else {}
    return {
        'terms': terms,
        'brands': brands,
        'brands_by_id': {b['id']: b for b in brands},
        'vehicles': vehicles,
        'vehicles_by_id': {v['id']: v for v in vehicles},
        'attrs': attrs,
        'term_attrs': term_attrs,
        'rules': rules,
        'edges': edges,
        'nhtsa': nhtsa,
        'wiki': wiki,
        'mlit': mlit,
        'nrcan': nrcan,
    }


def resolve_brand(graph, query):
    q = _norm(query)
    hits = []
    for b in graph['brands']:
        score = 0
        if _norm(b['name']) == q:
            score = 100
        elif _norm(b['official_name']) == q:
            score = 90
        elif any(_norm(s) == q for s in b['synonyms']):
            score = 85
        elif any(_norm(s) == q for s in b['sub_brands']):
            score = 80
        else:
            hay = ' '.join([b['name'], b['official_name'], *b['synonyms'], *b['sub_brands']])
            nhay = _norm(hay)
            if q and all(tok in nhay.split() for tok in q.split()):
                score = 60
        if score:
            hits.append((score, b))
    hits.sort(key=lambda x: (-x[0], x[1]['id']))
    return [b for _, b in hits]


def effective_traits(vehicle, year):
    traits = set(vehicle.get('traits', [])) | {vehicle['vehicle_type']}
    gen_codes = []
    for g in vehicle.get('generations', []):
        if year is None or year in g['years']:
            traits.update(g.get('traits', []))
            gen_codes.append(g['code'])
    return traits, gen_codes


def evaluate_parts(graph, vehicle, year):
    traits, gen_codes = effective_traits(vehicle, year)
    edges = {}
    for e in graph['edges']:
        if e['vehicle_id'] != vehicle['id']:
            continue
        yr = e.get('years')
        if yr and year is not None and not (yr[0] <= year <= yr[1]):
            continue
        edges[e['term_id']] = e

    included, excluded = [], []
    seen = set()
    for rule in graph['rules']:
        tid = rule['term_id']
        seen.add(tid)
        edge = edges.get(tid)
        if edge:
            ok = edge['relation'] == 'include'
            reason = edge.get('note') or f'explicit {edge["relation"]}'
        else:
            req_all = set(rule.get('requires_all', []))
            req_any = set(rule.get('requires_any', []))
            exc = set(rule.get('excludes', []))
            ok = req_all.issubset(traits) and (not req_any or bool(req_any & traits)) and not (exc & traits)
            reason = 'trait match' if ok else 'trait mismatch'
        entry = {
            'term_id': tid,
            'term_name': rule['term_name'],
            'reason': reason,
            'fitment_facets': rule.get('fitment_facets', []),
        }
        (included if ok else excluded).append(entry)
    for tid, edge in edges.items():
        if tid in seen:
            continue
        term = graph['terms'].get(tid, {})
        ok = edge['relation'] == 'include'
        entry = {
            'term_id': tid,
            'term_name': term.get('name', tid),
            'reason': edge.get('note') or f'explicit {edge["relation"]}',
            'fitment_facets': [],
        }
        (included if ok else excluded).append(entry)
    return included, excluded, sorted(traits), gen_codes


def resolve_ymm(graph, query, market=None):
    # These regional badges would otherwise become an exact match for the hatchback.
    query = re.sub(r'\bprius\s*α\b', 'Prius Alpha', query, flags=re.I)
    query = re.sub(r'\bprius\+(?![a-z0-9])', 'Prius Plus', query, flags=re.I)
    tokens = _norm(query).split()
    year = None
    rem_tokens = []
    for idx, tok in enumerate(tokens):
        if idx == 0 and (y := _expand_year(tok)) is not None:
            year = y
        else:
            rem_tokens.append(tok)
    if year is None:
        # Also allow year anywhere in query when 4 digits
        for tok in list(rem_tokens):
            if re.fullmatch(r'(19|20)[0-9]{2}', tok):
                year = int(tok)
                rem_tokens.remove(tok)
                break
    phrase = ' '.join(rem_tokens)
    # A year or market filter can remove the exact badge. Do not replace it
    # with a partial match from another model, such as 280ZX for 280Z.
    filtered_badge = any(
        ((year is not None and year not in v['years']) or (market and market not in v.get('markets', [])))
        and (phrase in (_norm(v['name']), _norm(v['make']['name'] + ' ' + v['name']))
             or any(phrase == _norm(s) for s in v['synonyms']))
        for v in graph['vehicles']
    )
    results = []
    for v in graph['vehicles']:
        if market and market not in (v.get('markets') or []):
            continue
        if year is not None and year not in v['years']:
            continue
        make = graph['brands_by_id'][v['make']['id']]
        make_terms = [_norm(make['name']), _norm(make['official_name']), *(_norm(s) for s in make['synonyms'])]
        model_name = _norm(v['name'])
        model_syns = [_norm(s) for s in v['synonyms']]
        gen_aliases, other_years = [], []
        for g in v.get('generations', []):
            target = gen_aliases if year is None or year in g['years'] else other_years
            target.extend([_norm(g['code']), *(_norm(a) for a in g['aliases'])])

        score = 0
        if phrase == model_name:
            score += 120
        elif phrase in model_syns:
            score += 95
        elif phrase in gen_aliases:
            score += 85
        elif any(phrase == f'{mt} {model_name}'.strip() for mt in make_terms if mt):
            score += 115
        elif any(phrase == f'{mt} {ms}'.strip() for mt in make_terms for ms in model_syns if mt and ms):
            score += 90
        else:
            if filtered_badge:
                continue
            # Mixing words from different trims can recreate an out-of-year badge.
            if any(a not in gen_aliases and (phrase == a or any(phrase == f'{m} {a}' for m in make_terms))
                   for a in other_years):
                continue
            all_words = set(' '.join([*make_terms, model_name, *model_syns, *gen_aliases]).split())
            if rem_tokens and all(t in all_words for t in rem_tokens):
                score += 60
                if model_name in rem_tokens:
                    score += 20
        if score:
            results.append((score, v))
    results.sort(key=lambda x: (-x[0], x[1]['id']))
    return year, [v for _, v in results]


def part_summary(graph, term_id):
    term = graph['terms'].get(term_id)
    if not term:
        return None
    attrs = [graph['attrs'][aid] for aid in graph['term_attrs'].get(term_id, []) if aid in graph['attrs']]
    rule = next((r for r in graph['rules'] if r['term_id'] == term_id), None)
    return {'term': term, 'attributes': attrs, 'applicability': rule}


def main():
    p = argparse.ArgumentParser(description='Query the FR SPORT unified taxonomy graph.')
    sub = p.add_subparsers(dest='cmd', required=True)
    p_ymm = sub.add_parser('ymm', help='Resolve a Year/Make/Model query and inspect applicable parts.')
    p_ymm.add_argument('query')
    p_ymm.add_argument('--market', help='Optional market filter (US, CA, MX, JP, EU, UK, TRACK)')
    p_brand = sub.add_parser('brand', help='Resolve a canonical brand.')
    p_brand.add_argument('query')
    p_part = sub.add_parser('part', help='Inspect a part term, its metafields, and applicability rules.')
    p_part.add_argument('term_id')
    args = p.parse_args()

    graph = load_graph()
    if args.cmd == 'ymm':
        year, hits = resolve_ymm(graph, args.query, market=args.market)
        if not hits:
            print(f'No vehicle match for {args.query!r}')
            return
        top = hits[0]
        inc, exc, traits, gens = evaluate_parts(graph, top, year)
        print(f'Match: {year or "All years"} {top["make"]["name"]} {top["name"]} ({top["id"]})')
        if top.get('markets'):
            print('Markets:', ', '.join(top['markets']))
        if gens:
            print('Generation:', ', '.join(gens))
        print('Synonyms:', ', '.join(top['synonyms']))
        if top.get('fitment_facets'):
            print('Conditional fitment facets:', ', '.join(top['fitment_facets']))
        print('Traits:', ', '.join(traits))
        if top['id'] in graph['nhtsa']:
            spans = [s for s in graph['nhtsa'][top['id']] if year is None or s['years'][0] <= year <= s['years'][1]]
            for s in spans:
                print(f'NHTSA ref: Make {s["nhtsa_make_id"]} ({s["nhtsa_make_name"]}) / Model {s["nhtsa_model_id"]} ({s["nhtsa_model_name"]}) trims={s["official_trims"]}')
        if top['id'] in graph['mlit']:
            for s in graph['mlit'][top['id']]:
                print(f'MLIT Japan ref: {s["mlit_make_name"]} {s["mlit_model_name"]} katashiki={s["kata_shiki"][:6]}')
        if top['id'] in graph['nrcan']:
            spans = [s for s in graph['nrcan'][top['id']] if year is None or s['years'][0] <= year <= s['years'][1]]
            for s in spans:
                print(f'Canada NRCan ref: {s["nrcan_make"]} {s["nrcan_models"]} ({s["years"][0]}-{s["years"][1]})')
        if top['id'] in graph['wiki']:
            w = graph['wiki'][top['id']]
            print(f'Wikipedia ref: {w["url"]} (revid {w["revid"]})')
        print(f'Applicable ({len(inc)}):', ', '.join(x['term_name'] + (f' [asks: {",".join(x["fitment_facets"])}]' if x['fitment_facets'] else '') for x in inc))
        print(f'Excluded ({len(exc)}):', ', '.join(x['term_name'] for x in exc))
        if len(hits) > 1:
            print('Other matches:', ', '.join(f'{h["make"]["name"]} {h["name"]} ({h["id"]})' for h in hits[1:]))
    elif args.cmd == 'brand':
        hits = resolve_brand(graph, args.query)
        for b in hits:
            print(f'{b["id"]}: {b["name"]} (official: {b["official_name"]}) roles={b["roles"]}')
            print(f'  synonyms: {", ".join(b["synonyms"])}')
            print(f'  notes: {b["notes"]}')
        if not hits:
            print(f'No brand match for {args.query!r}')
    elif args.cmd == 'part':
        info = part_summary(graph, args.term_id)
        if not info:
            print(f'Unknown term {args.term_id}')
            return
        t = info['term']
        print(f'{t["id"]}: {t["name"]} [{t["category"]["name"]} > {t["subcategory"]["name"]}]')
        if info['attributes']:
            print('Attributes (metafields):')
            for a in info['attributes']:
                vals = f' values={a["values"]}' if 'values' in a else ''
                print(f'  - {a["id"]} {a["handle"]} ({a["value_type"]}, {a["scope"]}){vals}')
        if info['applicability']:
            print('Applicability rule:', json.dumps(info['applicability']))


if __name__ == '__main__':
    main()
