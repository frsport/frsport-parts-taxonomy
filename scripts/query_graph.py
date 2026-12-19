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
    return re.sub(r'[^a-z0-9]+', ' ', text.casefold().replace('ü', 'u')).strip()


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
        years = [year] if year is not None else vehicle['years']
        if yr and not any(yr[0] <= y <= yr[1] for y in years):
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


def vehicle_for_market(vehicle, market):
    """Show matching generations and retain years with no generation detail."""
    if not market:
        return vehicle
    if market not in vehicle.get('markets', []):
        return None
    generations = vehicle.get('generations', [])
    visible = [g for g in generations if 'markets' not in g or market in g['markets']]
    if len(visible) == len(generations):
        return vehicle
    covered = {y for g in generations for y in g['years']}
    allowed = {y for g in visible for y in g['years']}
    years = [y for y in vehicle['years'] if y not in covered or y in allowed]
    return dict(vehicle, years=years, generations=visible) if years else None


def vehicle_make_aliases(vehicle, make):
    """Reserve a grade like TRD before filtering years or markets."""
    grades = {_norm(a) for g in vehicle.get('generations', []) for a in g.get('grade_aliases', [])}
    if grades and make.get('name') == 'Toyota':
        # A trim-sensitive Toyota lookup must not discard an unsupported TRD badge.
        grades.add('trd')
    # A make synonym can identify one generation of a model (Eunos Roadster).
    # Reserve its meaning before year and market filtering, as in the NC vehicle proposal.
    names = {_norm(n) for n in [vehicle['name'], *vehicle['synonyms']]}
    scoped = {_norm(n) for g in vehicle.get('generations', []) for n in g['aliases']}
    aliases = [make.get('official_name', ''), *make.get('synonyms', [])]
    return [s for s in aliases if _norm(s) not in grades
            and not any(f'{_norm(s)} {model}' in scoped for model in names)]


def resolve_ymm(graph, query, market=None):
    # Keep the family letters attached to a numeric badge. Otherwise "250"
    # on its own can select either an A250 or a B250.
    query = re.sub(r'\b[AB][ -]250\b|\bB[ -]2300\b|\bCLK[ -]63\b',
                   lambda m: re.sub('[ -]', '', m[0]), query, flags=re.I)
    # A roadster badge includes the model. Keep its number and AMG suffix
    # together for the year-specific grade check below.
    query = re.sub(r'\bSL[ -]?([0-9]{2,3})(?:[ -]?(AMG))?\b',
                   lambda m: 'SL-Class ' + m[1] + (' AMG' if m[2] else ''), query, flags=re.I)
    # Keep badge and equipment suffixes in the query even when that grade is unavailable.
    if re.search(r'\b(avalon|highlander|soul|cruze|swift|[ab]250|clk63|sl-class)\b', query, re.I):
        query = query.replace('+', ' plus ').replace('!', ' exclaim ')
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
    results = []
    for vehicle in graph['vehicles']:
        v = vehicle_for_market(vehicle, market)
        if v is None:
            continue
        if year is not None and year not in v['years']:
            continue
        make = graph['brands_by_id'][v['make']['id']]
        make_terms = [_norm(make['name']), *map(_norm, vehicle_make_aliases(vehicle, make))]
        model_name = _norm(v['name'])
        model_syns = [_norm(s) for s in v['synonyms']]
        # All words beyond make and model must agree on one generation.
        extra = set(rem_tokens) - set(' '.join([*make_terms, model_name, *model_syns]).split())
        matched = []
        exact_generation = False
        for g in v.get('generations', []):
            if year is not None and year not in g['years']:
                continue
            names = [_norm(g['code']), *(_norm(a) for a in g['aliases'])]
            if g.get('grade_aliases'):
                # V-Spec N1 and V-Spec II N1 can share a chassis and a year.
                grades = [_norm(label) for label in g['grade_aliases']]
                requested = extra - set(' '.join(names[1:]).split())
                # A grade alone cannot choose a multi-word model such as Cruze Limited.
                # Keep explicit chassis and model aliases available for lookup.
                models = [model_name, *model_syns]
                # A 4MATIC or hatchback request alone cannot select the model.
                if requested and not g['aliases'] and (len(model_name.split()) > 1
                                                        or model_name in ('a250', 'b250')):
                    if not any(set(m.split()) <= set(rem_tokens) for m in models):
                        continue
                if requested and not any(requested == set(label.split()) for label in grades):
                    continue
                names.extend(grades)
            if extra and not extra.issubset(' '.join(names).split()):
                continue
            matched.append(g)
            exact_generation |= phrase in names
        if extra and not matched:
            continue
        if matched and (extra or year is not None):
            covered = {y for g in matched for y in g['years']}
            years = [year] if year is not None else [y for y in v['years'] if y in covered]
            markets = [m for m in v.get('markets', []) if any(m in g.get('markets', v['markets']) for g in matched)]
            v = dict(v, years=years, markets=markets, generations=matched)

        if market:
            v = dict(v, markets=[market])

        score = 0
        if phrase == model_name:
            score += 120
        elif phrase in model_syns:
            score += 95
        elif exact_generation:
            score += 85
        elif any(phrase == f'{mt} {model_name}'.strip() for mt in make_terms if mt):
            score += 115
        elif any(phrase == f'{mt} {ms}'.strip() for mt in make_terms for ms in model_syns if mt and ms):
            score += 90
        elif rem_tokens:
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
        match_years = [year] if year is not None else top['years']
        year_label = year or ', '.join(map(str, match_years))
        print(f'Match: {year_label} {top["make"]["name"]} {top["name"]} ({top["id"]})')
        if top.get('markets'):
            print('Markets:', ', '.join(top['markets']))
        if gens:
            print('Generation:', ', '.join(gens))
        print('Synonyms:', ', '.join(top['synonyms']))
        if top.get('fitment_facets'):
            print('Conditional fitment facets:', ', '.join(top['fitment_facets']))
        print('Traits:', ', '.join(traits))
        markets = top.get('markets') or ['US', 'CA', 'JP']
        if 'US' in markets and top['id'] in graph['nhtsa']:
            spans = [s for s in graph['nhtsa'][top['id']] if any(s['years'][0] <= y <= s['years'][1] for y in match_years)]
            for s in spans:
                print(f'NHTSA ref: Make {s["nhtsa_make_id"]} ({s["nhtsa_make_name"]}) / Model {s["nhtsa_model_id"]} ({s["nhtsa_model_name"]}) trims={s["official_trims"]}')
        if 'JP' in markets and top['id'] in graph['mlit']:
            for s in graph['mlit'][top['id']]:
                print(f'MLIT Japan ref: {s["mlit_make_name"]} {s["mlit_model_name"]} katashiki={s["kata_shiki"][:6]}')
        if 'CA' in markets and top['id'] in graph['nrcan']:
            spans = [s for s in graph['nrcan'][top['id']] if any(s['years'][0] <= y <= s['years'][1] for y in match_years)]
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
