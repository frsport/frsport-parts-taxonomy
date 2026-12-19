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

test('Japanese cards respect the chassis, grade and equipment at production changes', async () => {
  const { lookup } = await picker();
  for (const [query, id, required, absent] of [
    ['2014 WRX S4', '0002', 'cvt', 'manual'],
    ['2015 Subaru WRX STI S207', '0003', 'VAB', 'cvt'],
    ['2024 Mazda Roadster RF NDERE S', '0004', 'automatic', 'ND5RE'],
    ['2024 Mazda Roadster ND5RE S', '0004', 'ND5RE', 'ND5RC'],
    ['1992 Mazda RX-7 GT-X', '0006', 'FC3S', 'FC3C'],
    ['2012 RX-8 Type RS', '0021', 'manual', 'automatic'],
    ['1970 Nissan Skyline GT-R', '0026', 'rwd', 'awd'],
    ['1998 Chaser Tourer V Exciting Package', '0047', 'JZX100', 'JZX90'],
    ['2025 Jimny Nomade', '0175', 'JC74W', 'turbocharged'],
    ['2018 Swift RSt', '0192', 'automatic', 'manual'],
  ]) {
    const results = lookup('JP', query);
    assert.equal(results.length, 1, query);
    assert.ok(results[0].includes('FRS-V-' + id), results[0]);
    assert.ok(results[0].includes(required), results[0]);
    assert.ok(!results[0].includes(absent), results[0]);
    assert.equal(lookup('US', query).length, 0, query);
  }
  for (const query of [
    '2018 Swift+ RSt', '2025 Swift+ Sport', '2025 Eunos Roadster ND5RE S',
    '2018 Subaru WRX Premium VAG S4', '1998 Chaser Tourer V Limited',
    '2017 WRX STI S207', '2021 WRX STI VAB', '2014 WRX S4 STI Sport EyeSight',
    '2015 Roadster RF', '2023 Roadster RF NDERE', '2024 Roadster RF ND5RE S',
    '2025 Mazda Roadster ND5RC', '1991 RX-7 FC3C GT-X', '2007 RX-8 Type RS',
    '1970 Skyline GT-R R32', '1998 Chaser Tourer V Grand Package',
    '2024 Jimny Nomade', '2018 Jimny JB64W JC', '2018 Swift ZC33S RSt',
  ]) assert.equal(lookup('JP', query).length, 0, query);
  for (const code of ['ND5RC', 'ND5RE']) {
    const result = lookup('JP', '2024 Mazda Roadster ' + code)[0];
    assert.match(result, /automatic/);
    assert.doesNotMatch(lookup('JP', '2024 Mazda Roadster ' + code + ' S')[0], /automatic/);
  }
  assert.equal(lookup('JP', '1991 Eunos Roadster').length, 1);
  assert.equal(lookup('CA', '2005 Suzuki Swift+').length, 1);
  assert.equal(lookup('CA', '2012 Suzuki Swift+').length, 0);
});

test('distinguish Canadian model names and equipment years', async () => {
  const { lookup } = await picker();
  for (const [query, id] of [
    ['2008 Pontiac Wave', '0454'], ['2009 Pontiac G3 Wave', '0455'], ['2010 Pontiac G3', '0456'],
    ['1999 Pontiac Trans Sport', '0457'], ['2003 Chrysler Intrepid', '0458'],
    ['2002 Chrysler Neon', '0459'], ['2003 Dodge SX 2.0', '0460'],
    ['2011 Kia Borrego', '0461'], ['2014 Kia Rondo', '0462'],
    ['2024 Chevrolet Trax', '0463'], ['2003 Mazda B2300', '0464'],
    ['2009 Mitsubishi Endeavor', '0465'], ['1999 Volkswagen EuroVan', '0466'],
    ['2020 VW e-Golf', '0467'], ['2020 Mercedes-Benz A 250 4MATIC Hatch', '0468'],
    ['2018 B250 4MATIC', '0469'], ['2007 Mercedes-Benz CLK 63 AMG', '0470'],
    ['2007 SL 600 Turbo', '0471'], ['2016 Mercedes-Benz AMG SL 65', '0471'],
    ['2018 SL65AMG', '0471'], ['2019 Mercedes SL 63 AMG', '0471'],
  ]) {
    const rows = lookup('CA', query);
    assert.equal(rows.length, 1, query);
    assert.ok(rows[0].includes('FRS-V-' + id), rows[0]);
    assert.ok(!lookup('US', query).some(row => row.includes('FRS-V-' + id)), query);
  }
  for (const query of [
    '2008 Pontiac G3 Wave', '2003 Chrysler Neon', '2002 Dodge SX 2.0',
    '2013 Kia Rondo', '2023 Chevy Trax', '2000 Mazda B2300', '2001 Volkswagen EuroVan',
    '2019 B250e', '2017 B250 4MATIC', '2019 A250 4MATIC Hatchback',
    '2012 SL65 AMG', '2003 SL600', '2019 SL 65 AMG', '2020 AMG SL 63', '2017 SL550 AMG',
    '2009 Mercedes 63 AMG', '2019 Mercedes 250', '2018 B 250 4MATIC+',
    '2020 Mercedes 4MATIC', '2015 Mercedes 4MATIC', '2021 4matic hatchback',
  ]) assert.equal(lookup('CA', query).length, 0, query);
  assert.match(lookup('CA', 'SL600')[0], /1995–2002, 2004–2011/);
  assert.match(lookup('CA', 'SL65 AMG')[0], /2005–2011, 2014–2018/);
  assert.match(lookup('CA', 'B250 4MATIC')[0], /2015–2016, 2018–2019/);
});
