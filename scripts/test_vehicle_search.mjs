// Run after python3 scripts/build_site.py with node --test scripts/test_vehicle_search.mjs.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { runInNewContext } from 'node:vm';

const built = file => readFileSync(new URL('../site/' + file, import.meta.url), 'utf8');
const catalog = JSON.parse(built('vehicles/index.json'));

// Only the controls used by the static picker. Run the site's generated script unchanged.
class Control {
  value = '';
  children = [];
  textContent = '';
  events = {};
  get options() { return this.children; }
  get text() { return [this.textContent, ...this.children.map(c => c.text)].join(' '); }
  append(...nodes) { this.children.push(...nodes); }
  add(option) { this.append(option); }
  replaceChildren(...nodes) { this.children = nodes; this.value = ''; }
  addEventListener(name, handler) { this.events[name] = handler; }
}

async function picker() {
  const controls = new Map();
  const get = id => {
    if (!controls.has(id)) controls.set(id, new Control());
    return controls.get(id);
  };
  runInNewContext(built('vehicles/vehicles.js'), {
    document: { getElementById: get, createElement: () => new Control() },
    location: { search: '' },
    URLSearchParams,
    Option: class { constructor(text, value) { Object.assign(this, { text, value }); } },
    fetch: async path => {
      assert.equal(path, '/vehicles/index.json');
      return { ok: true, json: async () => catalog };
    },
  });
  await new Promise(resolve => setImmediate(resolve));
  assert.match(get('ymm-status').textContent, /matching vehicle model/);
  const change = (id, value, event = 'change') => {
    const c = get('ymm-' + id);
    c.value = value;
    c.events[event]();
  };
  const lookup = (market, query) => {
    change('market', market);
    change('query', query, 'input');
    return get('ymm-results').children.filter(c => c.className === 'card veh-card').map(c => c.text);
  };
  return { lookup, change, get };
}

test('distinguish market, grade and powertrain in generated result cards', async () => {
  const { lookup } = await picker();
  for (const [market, query, label] of [
    ['US', '2013 Toyota Avalon Hybrid XLE Premium', 'Avalon Hybrid XLE Premium'],
    ['US', '2020 Avalon TRD', 'Avalon TRD'],
    ['US', '2016 Toyota Avalon XLE+', 'Avalon XLE Plus'],
    ['US', '2016 Toyota Highlander LE+', 'Highlander LE Plus'],
    ['US', '2021 Toyota Avalon AWD XLE', 'Avalon XLE AWD'],
    ['CA', '2010 Highlander 4WD V6 Sport', 'Highlander 4WD V6 Sport'],
    ['US', '2025 Highlander Hybrid Limited 25th Edition', 'Highlander Hybrid Limited 25th Edition'],
    ['CA', '2013 Kia Soul 4u Luxury', 'Soul 4u Luxury'],
    ['US', '2012 Soul +', 'Soul Plus'],
    ['US', '2017 Soul!', 'Soul Exclaim'],
    ['US', '2016 Cruze Limited 1LT', 'Cruze Limited 1LT'],
    ['US', '2016 Cruze Limited LTZ', 'Cruze Limited LTZ'],
    ['MX', '2018 Chevrolet Cruze Premier', 'Cruze Premier'],
    ['US', '2019 Chevy Cruze Diesel Hatchback', 'Cruze Hatchback Diesel'],
  ]) {
    const results = lookup(market, query);
    assert.equal(results.length, 1, query);
    assert.ok(results[0].includes(label), results[0]);
    assert.ok(results[0].includes('· ' + market), results[0]);
  }
  assert.doesNotMatch(lookup('US', '2021 Avalon XLE AWD')[0], /\bfwd\b/);
  for (const market of ['US', 'CA']) {
    for (const year of [2018, 2019]) {
      const body = lookup(market, year + ' Cruze Hatch')[0];
      assert.match(body, /\bgasoline\b/);
      assert.match(body, /\bdiesel\b/);
      const diesel = lookup(market, year + ' Cruze Hatchback Diesel')[0];
      assert.match(diesel, /\bdiesel\b/);
      assert.doesNotMatch(diesel, /\bgasoline\b/);
    }
  }
  const xle = lookup('US', '2021 Avalon XLE')[0];
  assert.match(xle, /\bawd\b/);
  assert.match(xle, /\bfwd\b/);
});

test('a grade cannot select the wrong model, year, package or market', async () => {
  const { lookup } = await picker();
  for (const [market, query] of [
    ['US', '2013 Avalon Hybrid XLE'], ['CA', '2013 Avalon Hybrid XLE Premium'],
    ['US', '2015 Toyota Avalon TRD'], ['CA', '2020 Avalon TRD'],
    ['CA', '2005 Toyota Avalon'], ['CA', '2001 Highlander'],
    ['US', '2008 Highlander Sport Premium'], ['US', '2013 Soul 4u'],
    ['CA', '2013 Soul+'], ['CA', '2013 Kia Soul !'], ['CA', '2012 Soul 2u'],
    ['US', '2016 Cruze 1LT'], ['US', '2016 Cruze LTZ'], ['US', '2016 Cruze Eco'],
    ['CA', '2012 Cruze LS+'], ['CA', '2012 Cruze LT Turbo+'],
    ['US', '2015 Cruze LTZ+'], ['CA', '2016 Soul LX+'],
    ['CA', '2010 Toyota Highlander TRD'], ['US', '2015 Toyota Avalon XLE+'],
    ['US', '2016 Cruze Hatchback'], ['US', '2017 Cruze Diesel Hatch'],
    ['MX', '2017 Cruze'], ['MX', '2018 Cruze LTZ'], ['MX', '2018 Cruze Hatchback'],
  ]) assert.equal(lookup(market, query).length, 0, market + ' ' + query);
});

test('market picker, ID lookup and vehicle detail pages retain year gaps', async () => {
  const { lookup, change, get } = await picker();
  assert.match(lookup('CA', 'FRS-V-0446')[0], /1995–2004, 2006–2021/);
  assert.match(lookup('MX', 'FRS-V-0449')[0], /Years 2018 · MX/);
  assert.equal(lookup('MX', 'FRS-V-0450').length, 0);
  change('market', 'CA');
  change('year', '2005');
  change('make', 'Toyota');
  assert.ok(!get('ymm-model').options.some(o => o.value === 'FRS-V-0446'));
  change('year', '2006');
  assert.ok(get('ymm-model').options.some(o => o.value === 'FRS-V-0446'));
  assert.match(built('v/FRS-V-0446/index.html'), /1995–2004, 2006–2021 · CA/);
  assert.match(built('v/FRS-V-0449/index.html'), /2014–2015, 2017–2019 · CA/);
  assert.match(built('v/FRS-V-0448/index.html'), /4u Luxury/);
});

test('keep Axxess and Matrix years in their own markets and distinguish the passenger Van', async () => {
  const { lookup } = await picker();
  for (const [market, query, label] of [
    ['US', '1990 Nissan Axxess', 'Axxess'],
    ['CA', '1991 Nissan Axxess', 'Axxess'],
    ['CA', '1995 Nissan Axxess', 'Axxess'],
    ['US', '1987 Nissan Van', 'Nissan Van'],
    ['US', '1988 Nissan Van', 'Nissan Van'],
    ['US', '1988 Nissan Van C22', 'Nissan Van'],
    ['US', '2013 Toyota Matrix', 'Matrix'],
    ['CA', '2014 Toyota Corolla Matrix', 'Matrix'],
    ['CA', '2014 Toyota Matrix', 'Matrix'],
  ]) {
    const cards = lookup(market, query);
    assert.equal(cards.length, 1, query);
    assert.ok(cards[0].includes(label), cards[0]);
  }
  for (const [market, query] of [
    ['US', '1991 Nissan Axxess'], ['CA', '1989 Nissan Axxess'],
    ['CA', '1996 Nissan Axxess'], ['US', '1989 Nissan Van'],
    ['US', '1990 Nissan Van'], ['CA', '1987 Nissan Van'], ['US', '1990 Nissan Van C22'],
    ['US', '2014 Toyota Matrix'], ['CA', '2015 Toyota Matrix'],
  ]) {
    assert.equal(lookup(market, query).length, 0, query);
  }
});
