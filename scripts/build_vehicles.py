"""Build static /vehicles/, /v/<FRS-V>/, /brands/, and /b/<FRS-B>/ pages plus /vehicles/index.json.
Reads optional unified graph files under data/; safe no-op if vehicles.json or brands.json are absent."""
import collections
from html import escape
import json
from pathlib import Path

from query_graph import evaluate_parts, vehicle_for_market, vehicle_make_aliases
from site_content import layout


VEHICLE_JS = r"""(() => {
  'use strict';
  const kSel = document.getElementById('ymm-market');
  const ySel = document.getElementById('ymm-year');
  const mSel = document.getElementById('ymm-make');
  const dSel = document.getElementById('ymm-model');
  const qInp = document.getElementById('ymm-query');
  const out = document.getElementById('ymm-results');
  const status = document.getElementById('ymm-status');
  if (!ySel || !mSel || !dSel || !qInp || !out) return;

  let catalog = null;
  let vehicles = [];
  const byId = new Map();

  const norm = s => String(s || '').toLowerCase().replace(/ü/g, 'u').replace(/[^a-z0-9]+/g, ' ').trim();
  const expandYear = tok => {
    if (/^(19|20)\d{2}$/.test(tok)) return Number(tok);
    if (/^\d{2}$/.test(tok)) {
      const n = Number(tok);
      return n >= 70 ? 1900 + n : 2000 + n;
    }
    return null;
  };
  function selectMarket() {
    if (!catalog) return;
    const market = kSel ? kSel.value : '';
    byId.clear();
    for (const v of catalog) {
      if (market && !(v.markets || []).includes(market)) continue;
      const view = v.market_views?.[market];
      if (view === null) continue;
      byId.set(v.id, view ? { ...v, ...view } : v);
    }
    vehicles = [...byId.values()];
    populateYears();
    populateMakes();
    populateModels();
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function renderCard(v, selectedYear, matchNote, matched) {
    const card = el('article', 'card veh-card');
    const title = el('h3');
    const link = el('a', '', `${selectedYear ? selectedYear + ' ' : ''}${v.make} ${v.name}`);
    link.href = `/v/${v.id}/`;
    title.append(link);
    const gens = matched || (v.generations || []).filter(g => g.years.includes(selectedYear));
    const markets = kSel?.value ? [kSel.value] :
      (gens.length ? [...new Set(gens.flatMap(g => g.markets || v.markets || []))] : v.markets);
    const mkts = markets?.length ? ` · ${markets.join('/')}` : '';
    const years = selectedYear ? [selectedYear] : v.years.filter(y => !gens.length || gens.some(g => g.years.includes(y)));
    const ranges = [];
    for (const y of years) {
      const last = ranges[ranges.length - 1];
      if (last && y === last[1] + 1) last[1] = y;
      else ranges.push([y, y]);
    }
    const span = ranges.map(([a, b]) => a === b ? a : `${a}–${b}`).join(', ');
    const meta = el('p', 'mut', `${v.id} · ${v.vehicle_type_label} · Years ${span}${mkts}`);
    card.append(title, meta);
    if (matchNote) card.append(el('p', 'mut', matchNote));
    if (gens.length) {
      card.append(el('p', '', `Generation: ${gens.map(g => g.code + (g.aliases.length ? ' (' + g.aliases.join(', ') + ')' : '')).join('; ')}`));
    }
    if (v.synonyms && v.synonyms.length) {
      card.append(el('p', 'mut', `Also searched as: ${v.synonyms.join(', ')}`));
    }
    if (v.fitment_facets && v.fitment_facets.length) {
      card.append(el('p', 'mut', `Conditional part facets: ${v.fitment_facets.join(', ')}`));
    }
    const pills = el('div');
    const traits = new Set([...gens.flatMap(g => g.traits || []), ...v.traits]);
    for (const tr of [...traits].slice(0, 8)) pills.append(el('span', 'pill', tr));
    card.append(pills);
    const foot = el('p');
    const more = el('a', 'text-link', 'View applicable parts & official crosswalks →');
    more.href = `/v/${v.id}/`;
    foot.append(more);
    card.append(foot);
    return card;
  }

  function populateYears() {
    const prev = ySel.value;
    const years = new Set();
    for (const v of vehicles) for (const y of v.years) years.add(y);
    const sorted = [...years].sort((a, b) => b - a);
    ySel.replaceChildren(new Option('All years', ''));
    for (const y of sorted) ySel.add(new Option(String(y), String(y)));
    if (prev && years.has(Number(prev))) ySel.value = prev;
  }

  function populateMakes() {
    const yr = ySel.value ? Number(ySel.value) : null;
    const prev = mSel.value;
    const makes = new Set();
    for (const v of vehicles) {
      if (!yr || v.years.includes(yr)) makes.add(v.make);
    }
    mSel.replaceChildren(new Option('All makes', ''));
    for (const mk of [...makes].sort((a, b) => a.localeCompare(b))) mSel.add(new Option(mk, mk));
    if ([...makes].includes(prev)) mSel.value = prev;
  }

  function populateModels() {
    const yr = ySel.value ? Number(ySel.value) : null;
    const mk = mSel.value;
    const prev = dSel.value;
    dSel.replaceChildren(new Option('Choose model…', ''));
    const models = vehicles.filter(v => (!yr || v.years.includes(yr)) && (!mk || v.make === mk))
      .sort((a, b) => a.name.localeCompare(b.name));
    for (const v of models) dSel.add(new Option(mk ? v.name : `${v.make} ${v.name}`, v.id));
    if (models.some(v => v.id === prev)) dSel.value = prev;
  }

  function showCards(items, render) {
    const step = 24;
    let count = 0;
    const more = el('button', 'ymm-more');
    more.type = 'button';
    function appendBatch() {
      const batch = items.slice(count, count + step).map(render);
      out.append(...batch);
      count += batch.length;
      more.hidden = count >= items.length;
      more.textContent = 'Show ' + Math.min(step, items.length - count) + ' more';
      return batch[0];
    }
    out.replaceChildren();
    appendBatch();
    out.append(more);
    more.onclick = () => {
      more.remove();
      const first = appendBatch();
      out.append(more);
      first.querySelector('a').focus();
    };
  }

  function renderDropdownSelection() {
    const yr = ySel.value ? Number(ySel.value) : null;
    const mk = mSel.value;
    const id = dSel.value;
    if (id && byId.has(id)) {
      const v = byId.get(id);
      status.textContent = `${yr ? yr + ' ' : ''}${v.make} ${v.name}`;
      out.replaceChildren(renderCard(v, yr));
      return;
    }
    const list = vehicles.filter(v => (!yr || v.years.includes(yr)) && (!mk || v.make === mk));
    status.textContent = `${list.length} matching vehicle model${list.length === 1 ? '' : 's'}`;
    showCards(list, v => renderCard(v, yr));
  }

  function runSearch() {
    const raw = qInp.value.trim();
    if (!raw) { renderDropdownSelection(); return; }
    const id = norm(raw).match(/^frs ?v ?(\d{4,})$/);
    if (id) {
      const vehicle = byId.get('FRS-V-' + id[1]);
      const found = Boolean(vehicle);
      status.textContent = found ? '1 matching vehicle model' : 'No matching vehicle in this market.';
      out.replaceChildren();
      if (found) out.append(renderCard(vehicle));
      return;
    }
    const badges = raw
      .replace(/\b[AB][ -]250\b|\bB[ -]2300\b|\bCLK[ -]63\b/gi, s => s.replace(/[ -]/, ''))
      .replace(/\bSL[ -]?([0-9]{2,3})(?:[ -]?(AMG))?\b/gi,
        (_, number, amg) => 'SL-Class ' + number + (amg ? ' AMG' : ''));
    const expanded = /\b(avalon|highlander|soul|cruze|swift|[ab]250|clk63|sl-class)\b/i.test(badges)
      ? badges.replaceAll('+', ' plus ').replaceAll('!', ' exclaim ') : badges;
    const tokens = norm(expanded).split(' ').filter(Boolean);
    let year = null;
    const rem = [];
    tokens.forEach((tok, idx) => {
      const ey = idx === 0 ? expandYear(tok) : (/^(19|20)\d{2}$/.test(tok) ? Number(tok) : null);
      if (year === null && ey !== null) year = ey;
      else rem.push(tok);
    });
    const phrase = rem.join(' ');
    const scored = [];
    for (const v of vehicles) {
      if (year !== null && !v.years.includes(year)) continue;
      const makeTerms = [norm(v.make), ...(v.make_synonyms || []).map(norm)];
      const modelName = norm(v.name);
      const modelSyns = (v.synonyms || []).map(norm);
      const base = new Set([...makeTerms, modelName, ...modelSyns].join(' ').split(' '));
      const extra = rem.filter(t => !base.has(t));
      const matched = [];
      let exactGeneration = false;
      for (const g of v.generations || []) {
        if (year !== null && !g.years.includes(year)) continue;
        const names = [norm(g.code), ...g.aliases.map(norm)];
        if (g.grade_aliases) {
          const chassis = new Set(names.slice(1).join(' ').split(' '));
          const requested = new Set(extra.filter(t => !chassis.has(t)));
          const grades = g.grade_aliases.map(norm);
          const needsModel = modelName.includes(' ') || ['a250', 'b250'].includes(modelName);
          if (requested.size && !g.aliases.length && needsModel &&
              ![modelName, ...modelSyns].some(m => m.split(' ').every(t => rem.includes(t)))) continue;
          if (requested.size && !grades.some(label => {
            const words = new Set(label.split(' '));
            return words.size === requested.size && [...requested].every(t => words.has(t));
          })) continue;
          names.push(...grades);
        }
        const words = new Set(names.join(' ').split(' '));
        if (!extra.every(t => words.has(t))) continue;
        matched.push(g);
        if (names.includes(phrase)) exactGeneration = true;
      }
      if (extra.length && !matched.length) continue;
      let score = 0;
      let note = '';
      if (!phrase) { score = 50; }
      else if (phrase === modelName) { score = 120; }
      else if (modelSyns.includes(phrase)) { score = 95; note = 'Matched synonym'; }
      else if (exactGeneration) { score = 85; note = 'Matched generation / chassis code'; }
      else if (makeTerms.some(mt => phrase === `${mt} ${modelName}`.trim())) { score = 115; }
      else if (makeTerms.some(mt => modelSyns.some(ms => phrase === `${mt} ${ms}`.trim()))) { score = 90; note = 'Matched make + synonym'; }
      else if (rem.length) score = 60 + (rem.includes(modelName) ? 20 : 0);
      if (score) scored.push({ score, v, note, matched: extra.length ? matched : null });
    }
    scored.sort((a, b) => b.score - a.score || a.v.name.localeCompare(b.v.name));
    status.textContent = `${scored.length} match${scored.length === 1 ? '' : 'es'} for “${raw}”`;
    if (!scored.length) {
      out.replaceChildren(el('p', 'mut', 'No matching vehicle found. Try a model name, synonym (like MX-5, WRX STI, GT3 Cup), or chassis code (like S14, GDB, JA11).'));
      return;
    }
    showCards(scored, x => renderCard(x.v, year, x.note, x.matched));
  }

  if (kSel) kSel.addEventListener('change', () => { selectMarket(); qInp.value ? runSearch() : renderDropdownSelection(); });
  ySel.addEventListener('change', () => { qInp.value = ''; populateMakes(); populateModels(); renderDropdownSelection(); });
  mSel.addEventListener('change', () => { qInp.value = ''; populateModels(); renderDropdownSelection(); });
  dSel.addEventListener('change', () => { qInp.value = ''; renderDropdownSelection(); });
  qInp.addEventListener('input', () => { if (catalog) runSearch(); });

  fetch('/vehicles/index.json')
    .then(r => {
      if (!r.ok) throw new Error('Vehicle index unavailable');
      return r.json();
    })
    .then(data => {
      catalog = data.vehicles;
      const params = new URLSearchParams(location.search);
      const mkt = params.get('market');
      if (kSel && mkt && [...kSel.options].some(o => o.value === mkt)) kSel.value = mkt;
      selectMarket();
      const q = qInp.value || params.get('q');
      const mk = params.get('make');
      if (mk && [...mSel.options].some(o => o.value === mk)) { mSel.value = mk; populateModels(); }
      if (q) { qInp.value = q; runSearch(); } else renderDropdownSelection();
    })
    .catch(() => { status.textContent = 'Vehicle search is unavailable. Browse by make below.'; });
})();
"""

VEH_STYLE = """
<style>
.ymm-panel{background:#fff;border:1px solid #d5d7cf;border-radius:10px;padding:18px;margin:16px 0 24px}
.ymm-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:12px}
.ymm-field label{display:block;font-size:.82rem;font-weight:700;margin-bottom:4px;color:#525a50;text-transform:uppercase;letter-spacing:.04em}
.ymm-field select,.ymm-field input{width:100%;padding:10px 12px;font-size:1rem;border:1px solid #858a7f;border-radius:8px;background:#fff;color:#20231f}
.ymm-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr));gap:14px;margin:14px 0}
.ymm-more{grid-column:1/-1;justify-self:center;padding:.6rem 1rem;font:inherit;font-weight:600;color:var(--fr-red);border:1px solid;border-radius:.5rem;background:white;cursor:pointer}
.veh-card p{margin:6px 0;font-size:.93rem}
.badge-ask{display:inline-block;background:#fff3cd;border:1px solid #e6c200;color:#5c4400;border-radius:6px;padding:1px 7px;font-size:.8rem;margin-left:6px}
.split-cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:20px;margin-top:16px}
</style>
"""


def year_runs(years):
    """Show gaps explicitly for records with nonconsecutive model years."""
    runs = []
    for y in sorted(set(years)):
        if runs and runs[-1][1] + 1 == y:
            runs[-1][1] = y
        else:
            runs.append([y, y])
    return ', '.join(str(a) if a == b else f'{a}–{b}' for a, b in runs)


def _load_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def build_vehicles_and_brands(write, data_dir, terms_data, vt_labels):
    data_dir = Path(data_dir)
    brands_doc = _load_json(data_dir / 'brands.json')
    vehicles_doc = _load_json(data_dir / 'vehicles.json')
    if not brands_doc or not vehicles_doc:
        return []

    version = terms_data['version']
    brands = [b for b in brands_doc['brands'] if 'merged_into' not in b]
    brands_by_id = {b['id']: b for b in brands}
    vehicles = [v for v in vehicles_doc['vehicles'] if 'merged_into' not in v]
    vehicles_by_id = {v['id']: v for v in vehicles}

    rules = (_load_json(data_dir / 'part-applicability.json') or {}).get('rules', [])
    edges = (_load_json(data_dir / 'vehicle-part-edges.json') or {}).get('edges', [])
    nhtsa = {r['frs_id']: r['spans'] for r in (_load_json(data_dir / 'crosswalks/nhtsa-vehicles.json') or {}).get('mappings', [])}
    mlit = {r['frs_id']: r['spans'] for r in (_load_json(data_dir / 'crosswalks/mlit-vehicles.json') or {}).get('mappings', [])}
    nrcan = {r['frs_id']: r['spans'] for r in (_load_json(data_dir / 'crosswalks/canada-nrcan-vehicles.json') or {}).get('mappings', [])}
    wiki = {r['frs_id']: r for r in (_load_json(data_dir / 'crosswalks/wikipedia-vehicles.json') or {}).get('mappings', [])}
    src_doc = (_load_json(data_dir / 'synonym-sources.json') or {}).get('sources', {})

    terms = {t['id']: t for t in terms_data['terms'] if 'merged_into' not in t}
    brand_terms = collections.defaultdict(list)
    for tid, entries in src_doc.items():
        if tid not in terms:
            continue
        for ent in entries or []:
            src = str((ent or {}).get('source') or '')
            if src.startswith('brand:'):
                bname = src.split(':', 1)[1].strip().casefold()
                brand_terms[bname].append((tid, terms[tid]['name'], ent.get('synonym')))

    graph_ctx = {'terms': terms, 'rules': rules, 'edges': edges}
    vehicles_by_make = collections.defaultdict(list)
    for v in vehicles:
        vehicles_by_make[v['make']['id']].append(v)

    urls = ['vehicles/', 'brands/']

    # Build lightweight JSON index for /vehicles/ client-side YMM & search
    v_index = []
    for v in vehicles:
        mk = brands_by_id.get(v['make']['id'], {})
        item = {
            'id': v['id'],
            'make': v['make']['name'],
            'make_id': v['make']['id'],
            'make_synonyms': vehicle_make_aliases(v, mk),
            'name': v['name'],
            'synonyms': v['synonyms'],
            'vehicle_type': v['vehicle_type'],
            'vehicle_type_label': vt_labels.get(v['vehicle_type'], v['vehicle_type']),
            'years': v['years'],
            'traits': v['traits'],
        }
        if v.get('markets'):
            item['markets'] = v['markets']
        if v.get('generations'):
            item['generations'] = v['generations']
            # Use the graph resolver for search, ID lookup and every picker.
            for market in v.get('markets', []):
                view = vehicle_for_market(v, market)
                if view is not v:
                    item.setdefault('market_views', {})[market] = (
                        {k: view[k] for k in ('years', 'generations')} if view else None
                    )
        if v.get('fitment_facets'):
            item['fitment_facets'] = v['fitment_facets']
        v_index.append(item)
    write('vehicles/index.json', json.dumps({'vehicles': v_index}, ensure_ascii=False, separators=(',', ':')))
    write('vehicles/vehicles.js', VEHICLE_JS)

    # /vehicles/ landing page
    make_cards = ''.join(
        f'<div class="card"><h3><a href="/b/{escape(b["id"])}/">{escape(b["name"])}</a></h3>'
        f'<div class="mut">{len(vehicles_by_make[b["id"]])} model{"s" if len(vehicles_by_make[b["id"]]) != 1 else ""} · '
        f'<a href="/vehicles/?make={escape(b["name"])}">View models</a></div></div>'
        for b in sorted((b for b in brands if vehicles_by_make[b['id']]), key=lambda x: x['name'].casefold())
    )
    veh_home = (
        f'{VEH_STYLE}'
        '<div class="crumb"><a href="/">Home</a> › Vehicles</div>'
        '<h1>Vehicles</h1>'
        '<p class="mut">Choose a year, make, and model. You can also search by ID, nickname, or chassis code, '
        'such as <code>05 STI</code> or <code>S14</code>.</p>'
        '<section class="ymm-panel" aria-label="Year Make Model finder">'
        '<div class="ymm-grid">'
        '<div class="ymm-field"><label for="ymm-market">Market / Region</label><select id="ymm-market">'
        '<option value="">All markets</option>'
        '<option value="US">US — United States</option>'
        '<option value="CA">CA — Canada</option>'
        '<option value="MX">MX — Mexico</option>'
        '<option value="JP">JP — Japan Domestic &amp; 25-yr JDM</option>'
        '<option value="EU">EU — Europe</option>'
        '<option value="UK">UK — United Kingdom</option>'
        '<option value="TRACK">TRACK — Factory Race Cars</option>'
        '</select></div>'
        '<div class="ymm-field"><label for="ymm-year">1. Year</label><select id="ymm-year"><option value="">Loading…</option></select></div>'
        '<div class="ymm-field"><label for="ymm-make">2. Make</label><select id="ymm-make"><option value="">All makes</option></select></div>'
        '<div class="ymm-field"><label for="ymm-model">3. Model</label><select id="ymm-model"><option value="">Choose model…</option></select></div>'
        '<div class="ymm-field"><label for="ymm-query">Quick search</label><input id="ymm-query" type="search" placeholder="e.g. 05 sti, mx5, acty, gt3 cup"></div>'
        '</div>'
        '<p id="ymm-status" class="mut" role="status" aria-live="polite">Loading vehicles…</p>'
        '<h2 class="visually-hidden">Matching models</h2>'
        '<div id="ymm-results" class="ymm-cards"></div>'
        '</section>'
        '<script defer src="/vehicles/vehicles.js"></script>'
        f'<h2>Browse by make ({sum(1 for b in brands if vehicles_by_make[b["id"]])} makes · {len(vehicles)} models)</h2>'
        f'<div class="grid">{make_cards}</div>'
    )
    write('vehicles/index.html', layout(
        'Vehicles | FR SPORT Parts Taxonomy',
        veh_home,
        'Browse vehicle models by year, make, market, or chassis code.',
        version=version, active='vehicles', main_class='w record-page', browse_url='/explorer/',
    ))

    # /v/FRS-V-####/ pages
    for v in vehicles:
        vid = v['id']
        mk = v['make']
        inc, exc, eff_traits, _ = evaluate_parts(graph_ctx, v, None)
        gens_html = ''
        if v.get('generations'):
            gen_rows = ''.join(
                f'<tr><td><code>{escape(g["code"])}</code></td>'
                f'<td>{year_runs(g["years"])}'
                f'{escape(" · " + "/".join(g["markets"])) if g.get("markets") else ""}</td>'
                f'<td>{escape(", ".join([*g["aliases"], *g.get("grade_aliases", [])])) or "<span class=mut>—</span>"}</td>'
                f'<td>{escape(", ".join(g.get("traits", []))) or "<span class=mut>Inherited</span>"}</td></tr>'
                for g in v['generations']
            )
            gens_html = (
                '<h2 id="generations">Generations, chassis codes and grades</h2>'
                '<div class="wide-table" tabindex="0" role="region" aria-labelledby="generations">'
                '<table><tr><th>Code</th><th>Years</th><th>Aliases and grades</th><th>Additional traits</th></tr>'
                f'{gen_rows}</table></div>'
            )

        prov_rows = []
        for sp in nhtsa.get(vid, []):
            prov_rows.append(
                f'<tr><td>NHTSA vPIC</td><td>{sp["years"][0]}–{sp["years"][1]}</td>'
                f'<td>Make <code>{sp["nhtsa_make_id"]}</code> ({escape(sp["nhtsa_make_name"])}) · '
                f'Model <code>{sp["nhtsa_model_id"]}</code> ({escape(sp["nhtsa_model_name"])})<br>'
                f'<span class="mut">US grades · {escape(", ".join(sp["official_trims"])) or "Model only"}</span></td></tr>'
            )
        for sp in mlit.get(vid, []):
            yrs_label = f'{sp["years"][0]}–{sp["years"][1]}' if sp.get('years') else 'Official'
            kata = ', '.join(f'<code>{escape(k)}</code>' for k in sp.get('kata_shiki', [])[:8])
            engs = f' · Engines: {escape(", ".join(sp["engines"]))}' if sp.get('engines') else ''
            prov_rows.append(
                f'<tr><td>MLIT Japan (PDL 1.0)</td><td>{yrs_label}</td>'
                f'<td><code>{escape(sp["mlit_make_name"])}</code> · <code>{escape(sp["mlit_model_name"])}</code>'
                + (f'<br><span class="mut">Katashiki: {kata}{engs}</span>' if kata or engs else '')
                + '</td></tr>'
            )
        for sp in nrcan.get(vid, []):
            prov_rows.append(
                f'<tr><td>Canada NRCan (OGL-CA)</td><td>{sp["years"][0]}–{sp["years"][1]}</td>'
                f'<td>{escape(sp["nrcan_make"])} · Models: {escape(", ".join(sp["nrcan_models"]))}</td></tr>'
            )
        if vid in wiki:
            w = wiki[vid]
            prov_rows.append(
                f'<tr><td>Wikipedia (CC BY-SA 4.0)</td><td>Lineage</td>'
                f'<td><a href="{escape(w["url"])}">{escape(w["title"])}</a> · '
                f'pageid <code>{w["pageid"]}</code> · revid <code>{w["revid"]}</code></td></tr>'
            )
        prov_html = (
            '<h2 id="sources">Official source crosswalks</h2>'
            '<div class="wide-table" tabindex="0" role="region" aria-labelledby="sources">'
            '<table><tr><th>Source</th><th>Years</th><th>Reference</th></tr>' + ''.join(prov_rows) + '</table></div>'
        ) if prov_rows else ''

        inc_items = ''.join(
            f'<li><a href="/t/{escape(item["term_id"])}/">{escape(item["term_name"])}</a>'
            + (f'<span class="badge-ask">asks: {escape(", ".join(item["fitment_facets"]))}</span>' if item['fitment_facets'] else '')
            + f' <span class="mut">({escape(item["reason"])})</span></li>'
            for item in inc
        )
        exc_items = ''.join(
            f'<li><a href="/t/{escape(item["term_id"])}/">{escape(item["term_name"])}</a> '
            f'<span class="mut">({escape(item["reason"])})</span></li>'
            for item in exc
        )

        rows = [
            ('ID', f'<code>{escape(vid)}</code>'),
            ('Make', f'<a href="/b/{escape(mk["id"])}/">{escape(mk["name"])}</a>'),
            ('Also searched as', ''.join(f'<span class="pill">{escape(s)}</span>' for s in v['synonyms']) or '<span class="mut">None</span>'),
            ('Vehicle type', escape(vt_labels.get(v['vehicle_type'], v['vehicle_type']))),
            ('Model years', f'{year_runs(v["years"])} ({len(v["years"])} model years)'),
        ]
        if v.get('markets'):
            rows.append(('Markets', ''.join(f'<span class="pill">{escape(m)}</span>' for m in v['markets'])))
        rows.append(('Mechanical traits', ''.join(f'<span class="pill">{escape(t)}</span>' for t in eff_traits)))
        if v.get('fitment_facets'):
            rows.append(('Conditional facets', ''.join(f'<span class="pill">{escape(f)}</span>' for f in v['fitment_facets'])))

        body = (
            f'{VEH_STYLE}'
            f'<div class="crumb"><a href="/">Home</a> › <a href="/vehicles/">Vehicles</a> › '
            f'<a href="/b/{escape(mk["id"])}/">{escape(mk["name"])}</a></div>'
            f'<h1>{escape(mk["name"])} {escape(v["name"])}</h1>'
            + (f'<p class="mut">{escape(v["notes"])}</p>' if v.get('notes') else '')
            + '<table>' + ''.join(f'<tr><th>{k}</th><td>{val}</td></tr>' for k, val in rows) + '</table>'
            + gens_html
            + prov_html
            + '<div class="split-cols">'
            + f'<div><h2>Applicable part types ({len(inc)})</h2><ul>{inc_items}</ul></div>'
            + f'<div><h2>Excluded part types ({len(exc)})</h2><ul>{exc_items}</ul></div>'
            + '</div>'
        )
        write(f'v/{vid}/index.html', layout(
            f'{mk["name"]} {v["name"]} | FR SPORT Parts Taxonomy',
            body,
            f'{mk["name"]} {v["name"]} ({year_runs(v["years"])}) in the FR SPORT 3-level vehicle taxonomy.',
            version=version, active='vehicles', main_class='w record-page', browse_url='/explorer/',
        ))
        urls.append(f'v/{vid}/')

    # /brands/ landing page + /b/FRS-B-####/ pages
    make_list = [b for b in brands if 'vehicle_make' in b['roles']]
    part_brand_list = [b for b in brands if 'part_brand' in b['roles'] and 'vehicle_make' not in b['roles']]

    def brand_grid(items):
        return '<div class="grid">' + ''.join(
            f'<div class="card" data-aliases="{escape(json.dumps(b["synonyms"] + b["sub_brands"], ensure_ascii=False))}">'
            f'<h3><a href="/b/{escape(b["id"])}/">{escape(b["name"])}</a></h3>'
            f'<div class="mut">{escape(b["official_name"])}</div>'
            f'<small class="mut">{escape(b["id"])}</small>'
            + (f' <span class="mut">· {len(vehicles_by_make[b["id"]])} model{"s" if len(vehicles_by_make[b["id"]]) != 1 else ""}</span>' if vehicles_by_make[b["id"]] else '')
            + '</div>'
            for b in sorted(items, key=lambda x: x['name'].casefold())
        ) + '</div>'

    brands_home = (
        '<div class="crumb"><a href="/">Home</a> › Brands</div>'
        '<h1>Brands</h1>'
        f'<p class="mut">Browse {len(brands):,} vehicle makes and parts brands. Choose a name to see its aliases and ID.</p>'
        '<div class="brand-search" hidden><label for="brand-filter">Filter by name, alias, or ID</label>'
        '<input id="brand-filter" type="search" placeholder="Try Chevrolet or FRS-B-0005" autocomplete="off">'
        '<p role="status" class="mut" id="brand-status"></p></div>'
        f'<section class="brand-group"><h2>Vehicle makes <span>({len(make_list):,})</span></h2>{brand_grid(make_list)}</section>'
        f'<section class="brand-group"><h2>Parts brands <span>({len(part_brand_list):,})</span></h2>{brand_grid(part_brand_list)}</section>'
        '<p>Missing a brand? <a href="/suggest/?kind=brand">Suggest a change</a>.</p>'
        '<script defer src="/assets/brand-search.js"></script>'
    )
    write('brands/index.html', layout(
        'Brands | FR SPORT Parts Taxonomy',
        brands_home,
        'Canonical vehicle makes and aftermarket parts brands with official names, sub-brands, and search synonyms.',
        version=version, active='brands', main_class='w record-page', browse_url='/explorer/',
    ))

    for b in brands:
        bid = b['id']
        v_list = sorted(vehicles_by_make.get(bid, []), key=lambda x: x['name'].casefold())
        bt_list = brand_terms.get(b['name'].casefold(), [])
        rows = [
            ('ID', f'<code>{escape(bid)}</code>'),
            ('Canonical title', f'<strong>{escape(b["name"])}</strong>'),
            ('Official name', escape(b['official_name'])),
            ('Roles', ''.join(f'<span class="pill">{escape(r)}</span>' for r in b['roles'])),
            ('Search synonyms', ''.join(f'<span class="pill">{escape(s)}</span>' for s in b['synonyms']) or '<span class="mut">None</span>'),
            ('Sub-brands / lines', ''.join(f'<span class="pill">{escape(s)}</span>' for s in b['sub_brands']) or '<span class="mut">None</span>'),
            ('Notes', escape(b['notes'])),
        ]
        models_html = ''
        if v_list:
            models_html = (
                f'<h2>Vehicle models ({len(v_list)})</h2><ul class="terms">'
                + ''.join(f'<li><a href="/v/{escape(v["id"])}/">{escape(v["name"])}</a> '
                          f'<span class="mut">({year_runs(v["years"])})</span></li>' for v in v_list)
                + '</ul>'
            )
        tagged_html = ''
        if bt_list:
            tagged_html = (
                f'<h2>Part terms referencing {escape(b["name"])}</h2><ul>'
                + ''.join(f'<li><a href="/t/{escape(tid)}/">{escape(tname)}</a> '
                          f'<span class="mut">via “{escape(syn)}”</span></li>' for tid, tname, syn in sorted(bt_list))
                + '</ul>'
            )
        body = (
            f'<div class="crumb"><a href="/">Home</a> › <a href="/brands/">Brands</a></div>'
            f'<h1>{escape(b["name"])}</h1>'
            f'<p class="mut">{escape(b["notes"])}</p>'
            '<table>' + ''.join(f'<tr><th>{k}</th><td>{val}</td></tr>' for k, val in rows) + '</table>'
            + models_html + tagged_html
        )
        write(f'b/{bid}/index.html', layout(
            f'{b["name"]} | FR SPORT Canonical Brands',
            body,
            f'{b["name"]} ({b["official_name"]}) in FR SPORT Canonical Brands.',
            version=version, active='brands', main_class='w record-page', browse_url='/explorer/',
        ))
        urls.append(f'b/{bid}/')

    return urls
