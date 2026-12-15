// Run with Node 22.12+ using node --test scripts/test_search.mjs.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createIndex } from './site_assets/search-index.js';

const index = createIndex([
  { id: 'FRS-C-0005', name: 'Brakes' },
  { id: 'FRS-C-0006', name: 'Friction parts', parent_id: 'FRS-C-0005' },
  { id: 'FRS-T-0005', name: 'Brake Pads', parent_id: 'FRS-C-0006', synonyms: ['Brake pad', 'Disc pads', 'Plaquettes de frein'] },
  { id: 'FRS-T-10005', name: 'Brake Pad Clips', parent_id: 'FRS-C-0006' },
  { id: 'FRS-T-0007', name: 'Rear Pads', merged_into: 'FRS-T-0005', synonyms: ['Disk pads', 'Disc pads'] },
  { id: 'FRS-T-0008', name: 'Radiateur', synonyms: ['Échangeur'] },
]);
const ids = text => index.findMatches(text).map(match => match.entry.node.id);

test('a complete ID does not match other record types or longer IDs', () => {
  assert.deepEqual(ids('frs t 0005'), ['FRS-T-0005']);
  assert.deepEqual(ids('FRS-C-0005'), ['FRS-C-0005']);
  assert.deepEqual(ids('frst10005'), ['FRS-T-10005']);
  assert.deepEqual(ids('FRS-T-9999'), []);
  assert.deepEqual(ids('FRS-A-0005'), []);
});

test('vehicle and brand IDs belong in their own directories', () => {
  assert.deepEqual(ids('FRS-B-0005'), []);
  assert.deepEqual(ids('FRS-V-0005'), []);
  assert.equal(index.directoryFor('frs-b-0005').href, '/brands/?q=FRS-B-0005');
  assert.equal(index.directoryFor('frsv0005').href, '/vehicles/?q=FRS-V-0005');
  assert.equal(index.directoryFor('FRS-T-0005'), null);
});

test('retired IDs, names and aliases yield one active result with its canonical path', () => {
  for (const query of ['FRS-T-0007', 'rear pads', 'Disc Pads', 'disk-pads']) {
    assert.deepEqual(ids(query), ['FRS-T-0005']);
  }
  const [{ entry, alias }] = index.findMatches('FRS-T-0007');
  assert.equal(alias, 'FRS-T-0007');
  assert.equal(entry.path, 'Brakes › Friction parts');
  assert.equal(index.urlFor(entry.node), '/t/FRS-T-0005/');
  assert.equal(index.urlFor(index.canonical('FRS-C-0006')), '/c/FRS-C-0006/');
});

test('exact synonyms rank above prefixes and accents and paths remain searchable', () => {
  assert.deepEqual(ids('brake pad'), ['FRS-T-0005', 'FRS-T-10005']);
  assert.deepEqual(ids('frein'), ['FRS-T-0005']);
  assert.deepEqual(ids('FRICTION clips'), ['FRS-T-10005']);
  assert.deepEqual(ids('echangeur'), ['FRS-T-0008']);
  assert.deepEqual(ids('  - '), []);
});
