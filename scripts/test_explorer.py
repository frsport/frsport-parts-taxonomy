"""Regression tests for explorer links and optional release data. Run with python3 scripts/test_explorer.py."""
import csv
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build_explorer import build_explorer, explorer_tree, spec_sheet
from explorer_details import mapping_html
from site_content import homepage, release_context


class ExplorerBuildTest(unittest.TestCase):
    def test_category_spec_sheet(self):
        root = Path(__file__).resolve().parents[1] / 'data'
        pages = {}
        terms = json.loads((root / 'terms.json').read_text())
        fluid = next(t for t in terms['terms'] if t['id'] == 'FRS-T-0176')
        categories = json.loads((root / 'categories.json').read_text())
        build_explorer(pages.__setitem__, {**terms, 'terms': [fluid]}, categories, root)
        page = pages['t/FRS-T-0176/index.html']
        self.assertIn('href="/t/FRS-T-0176/spec-sheet.csv"', page)
        self.assertIn('download="FRS-T-0176-spec-sheet.csv"', page)
        self.assertIn('eBay item specifics', page)
        self.assertIn('category 175551', page)
        sheet = pages['t/FRS-T-0176/spec-sheet.csv']
        rows = list(csv.DictReader(io.StringIO(sheet.lstrip('\ufeff'))))
        self.assertEqual({r['Part type ID'] for r in rows}, {'FRS-T-0176'})
        self.assertEqual({r['Key']: r['Unit'] for r in rows}, {
            'fluid_name': '', 'bottle_volume': 'mL', 'dry_boiling_point': '°C', 'wet_boiling_point': '°C',
            'fluid_base': '', 'brake_fluid_grade': '', 'intended_use': '',
        })
        self.assertTrue(all(r['Value'] == r['Source'] == '' and r['Field ID'] in page for r in rows))
        self.assertNotIn('175551', sheet)

    def test_worksheet_separates_fitment_and_escapes_cells(self):
        a = dict(scope='product_spec', handle='paint', name='  =1+1', multi=True, id='FRS-A-0001',
                 description='test, "quote"', value_type='enum', values=['Blue', 'Red'])
        sheet = spec_sheet('FRS-T-0001', [a, {'scope': 'fitment_facet'}])
        rows = list(csv.DictReader(io.StringIO(sheet.lstrip('\ufeff'))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['Specification'], "'  =1+1")
        self.assertEqual(rows[0]['Options'], 'Blue | Red')
        self.assertEqual(rows[0]['Guidance'], a['description'])

    def test_ebay_parent_has_no_listing_checklist(self):
        for number in ('33683', '33726', '262215', '33579'):
            self.assertIn('under this parent', mapping_html('ebay', {'category_id': number}, {}))
        self.assertNotIn('eBay item specifics', mapping_html('ebay', {'category_id': '123-abc'}, {}))
        self.assertNotIn('eBay item specifics', mapping_html('amazon', {'category_id': '175551'}, {}))

    def test_homepage_lists_active_categories_and_contributor_paths(self):
        categories = [
            {'id': 'FRS-C-0001', 'name': 'Intake & Boost', 'level': 1},
            {'id': 'FRS-C-0002', 'name': 'Hardware', 'level': 2},
            {'id': 'FRS-C-0003', 'name': 'Old name', 'level': 1, 'merged_into': 'FRS-C-0001'},
            {'id': 'FRS-C-0004', 'name': 'Brakes', 'level': 1},
        ]
        terms = [
            {'id': 'FRS-T-0019', 'name': 'Retired title', 'merged_into': 'FRS-T-0020'},
            {'id': 'FRS-T-0020', 'name': 'Turbocharger', 'category': categories[0], 'synonyms': []},
            {'id': 'FRS-T-0021', 'name': 'Bolt', 'category': categories[0], 'synonyms': []},
            {'id': 'FRS-T-0022', 'name': 'Pads', 'category': categories[3], 'synonyms': []},
        ]
        context = release_context({'version': 'test', 'license': 'CC BY 4.0'}, terms, categories)
        page = homepage(context, terms, categories)
        self.assertEqual(page.count('href="/c/'), 2)
        self.assertIn('Intake &amp; Boost</strong><small>2 terms', page)
        self.assertIn('Brakes</strong><small>1 term</small>', page)
        self.assertIn('3 part types', page)
        self.assertIn('href="/t/FRS-T-0020/"', page)
        self.assertNotIn('FRS-T-0019', page)
        self.assertIn('action="/search/" method="get"', page)
        self.assertIn('name="q"', page)
        for link in ('/contribute/', '/releases/#downloads', '/license/', '/guide/', '/explorer/'):
            self.assertIn(f'href="{link}"', page)
        self.assertIn('href="/suggest/"', page)
        self.assertIn('No GitHub account needed', page)

    def test_email_form_is_built_once_and_only_loaded_at_suggest(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            widget = Path(__file__).resolve().parents[1] / 'contrib' / 'widget'
            dest = root / 'contrib' / 'widget'
            shutil.copytree(widget, dest)
            site = root / 'site'
            (site / 'about').mkdir(parents=True)
            about = site / 'about' / 'index.html'
            about.write_text('<html><head><title>About</title></head><body><main>About</main></body></html>')
            for _ in range(2):
                subprocess.run([sys.executable, '-X', 'utf8', str(dest / 'inject.py')], check=True, capture_output=True)
            page = (site / 'suggest' / 'index.html').read_text(encoding='utf-8')
            self.assertEqual(about.read_text().count('src="/suggest.js"'), 1)
            self.assertNotIn('suggest-form.js', about.read_text())
            self.assertIn('No GitHub account needed', page)
            self.assertIn('autocomplete="one-time-code"', page)
            self.assertIn('href="/license/"', page)
            for asset in ('suggest.js', 'assets/suggest-form.js', 'assets/suggest.css'):
                self.assertEqual(page.count(f'"/{asset}"'), 1)
                self.assertEqual((site / asset).read_bytes(), (widget / Path(asset).name).read_bytes())
            ids = re.findall(r'\bid="([^"]+)"', page)
            self.assertEqual(len(ids), len(set(ids)))
            script = (site / 'assets' / 'suggest-form.js').read_text(encoding='utf-8')
            for control in re.findall(r"byId\('([^']+)'\)", script):
                self.assertIn(control, ids)

    def test_merged_nodes_and_supplemental_mappings(self):
        categories = [
            {'id': 'FRS-C-0001', 'name': 'Brakes', 'level': 1, 'parent_id': None},
            {'id': 'FRS-C-0002', 'name': 'Brake hardware', 'level': 2, 'parent_id': 'FRS-C-0001'},
            {'id': 'FRS-C-0003', 'name': 'Old section', 'merged_into': 'FRS-C-0002'},
        ]
        terms = [
            {'id': 'FRS-T-0001', 'name': 'Brake Pads', 'definition': 'Pads that press against the rotor.',
             'category': categories[0], 'subcategory': categories[1], 'attributes': {'position': ['Front', 'Rear']},
             'synonyms': [{'text': 'Disc pads', 'rank': 1, 'tags': ['common']}], 'vehicle_types': ['car']},
            {'id': 'FRS-T-0002', 'name': 'Rear Brake Pads', 'merged_into': 'FRS-T-0001', 'synonyms': ['Rear pads']},
        ]
        pages = {}
        with TemporaryDirectory() as directory:
            data = Path(directory)
            (data / 'crosswalks').mkdir()
            (data / 'crosswalks/turn14.json').write_text(json.dumps({
                'version': 'example release',
                'mappings': [{'frs_id': terms[0]['id'], 'name_pattern': 'rear pad set', 'confidence': 'example'}],
            }))
            build_explorer(pages.__setitem__, {'version': 'test', 'terms': terms}, {'categories': categories}, data)
        detail = pages['t/FRS-T-0001/index.html']
        for value in ('Brake hardware', 'Pads that press against the rotor.', 'Front', 'Rear', 'Disc pads',
                      'Rank 1', 'Common', 'Turn 14', 'rear pad set', 'example release'):
            self.assertIn(value, detail)
        for old, new in [('c/FRS-C-0003', 'c/FRS-C-0002'), ('t/FRS-T-0002', 't/FRS-T-0001')]:
            self.assertIn(f'content="0;url=/{new}/"', pages[f'{old}/index.html'])
        index = {n['id']: n for n in json.loads(pages['explorer/index.json'])['nodes']}
        legacy = json.loads(pages['search-index.json'])
        self.assertEqual(legacy[0][2], ['Disc pads', 'Rear Brake Pads', 'Rear pads'])
        self.assertEqual(index['FRS-T-0002']['synonyms'], ['Rear pads'])
        self.assertEqual(index['FRS-C-0003']['merged_into'], 'FRS-C-0002')
        self.assertEqual(index['FRS-T-0001']['synonyms'], ['Disc pads'])
        self.assertNotIn('Rear Brake Pads', pages['c/FRS-C-0002/index.html'])
        self.assertIn('1 part type', pages['explorer/index.html'])
        search = pages['search/index.html']
        self.assertEqual(search.count('id="explorer-search"'), 1)
        self.assertIn('href="/c/FRS-C-0001/"', search)
        self.assertIn('href="/suggest/"', search)
        self.assertIn('<div class="browser-body"><div class="browser-head">', detail)
        self.assertNotIn('id="explorer-sidebar"', search)
        self.assertIn('id="explorer-sidebar"', detail)

    def test_brand_synonyms_are_listed_separately(self):
        cats = [{'id': 'FRS-C-0001', 'name': 'Air Intake & Boost', 'level': 1, 'parent_id': None},
                {'id': 'FRS-C-0002', 'name': 'Intake Kits', 'level': 2, 'parent_id': 'FRS-C-0001'}]
        term = {'id': 'FRS-T-0001', 'name': 'Cold Air Intake',
                'category': cats[0], 'subcategory': cats[1],
                'synonyms': ['CAI', 'HPS Cold Air Intake']}
        pages = {}
        with TemporaryDirectory() as directory:
            data = Path(directory)
            (data / 'synonym-sources.json').write_text(json.dumps({
                'sources': {'FRS-T-0001': [{'synonym': 'HPS Cold Air Intake', 'source': 'brand:HPS'}]},
            }))
            build_explorer(pages.__setitem__, {'version': 'test', 'terms': [term]}, {'categories': cats}, data)
        detail = pages['t/FRS-T-0001/index.html']
        self.assertIn('Brand names', detail)
        self.assertIn('HPS Cold Air Intake', detail)
        self.assertIn('>HPS</span>', detail)
        # brand entry should not also appear in the general synonym list
        syn, _, brand = detail.partition('Brand names')
        self.assertIn('CAI', syn)
        self.assertNotIn('HPS Cold Air Intake', syn)
        self.assertIn('HPS Cold Air Intake', brand)

    def test_legacy_release(self):
        cats = [{'id': 'FRS-C-0001', 'name': 'Brakes', 'level': 1, 'parent_id': None},
                {'id': 'FRS-C-0002', 'name': 'Pads', 'level': 2, 'parent_id': 'FRS-C-0001'}]
        term = {'id': 'FRS-T-0001', 'name': 'Brake Pads', 'family': cats[0], 'group': cats[1],
                'synonyms': ['Disc pads']}
        pages = {}
        with TemporaryDirectory() as directory:
            build_explorer(pages.__setitem__, {'version': 'test', 'terms': [term]}, {'categories': cats}, directory)
        self.assertEqual(json.loads(pages['search-index.json']),
                         [['FRS-T-0001', 'Brake Pads', ['Disc pads'], 'Pads', 'Brakes']])
        self.assertIn('No marketplace mappings published', pages['t/FRS-T-0001/index.html'])

    def test_broken_redirect(self):
        with self.assertRaisesRegex(ValueError, 'Invalid redirect target'):
            explorer_tree([{'id': 'FRS-T-0001', 'name': 'Pads', 'merged_into': 'FRS-T-0002'}], [])

    def test_non_vehicle_label(self):
        cats = [{'id': 'FRS-C-0141', 'name': 'Apparel & Shop Merchandise', 'level': 1, 'parent_id': None},
                {'id': 'FRS-C-0152', 'name': 'Clothing', 'level': 2, 'parent_id': 'FRS-C-0141'}]
        term = {'id': 'FRS-T-2470', 'name': 'Sweatshirts', 'definition': 'A casual sweatshirt.',
                'category': cats[0], 'subcategory': cats[1], 'synonyms': [],
                'vehicle_types': ['non_vehicle']}
        pages = {}
        with TemporaryDirectory() as directory:
            build_explorer(pages.__setitem__, {'version': 'test', 'terms': [term]}, {'categories': cats}, directory)
        detail = pages['t/FRS-T-2470/index.html']
        self.assertIn('Non-vehicle', detail)
        self.assertNotIn('Light truck', detail)
        self.assertNotIn('Not set', detail)

    def test_empty_vehicle_types_display_as_non_vehicle(self):
        cats = [{'id': 'FRS-C-0141', 'name': 'Apparel & Shop Merchandise', 'level': 1, 'parent_id': None},
                {'id': 'FRS-C-0152', 'name': 'Clothing', 'level': 2, 'parent_id': 'FRS-C-0141'}]
        term = {'id': 'FRS-T-2470', 'name': 'Sweatshirts', 'definition': 'A casual sweatshirt.',
                'category': cats[0], 'subcategory': cats[1], 'synonyms': [],
                'vehicle_types': []}
        pages = {}
        with TemporaryDirectory() as directory:
            build_explorer(pages.__setitem__, {'version': 'test', 'terms': [term]}, {'categories': cats}, directory)
        detail = pages['t/FRS-T-2470/index.html']
        self.assertIn('Non-vehicle', detail)
        self.assertNotIn('No attributes listed', detail)

    def test_category_pages_do_not_get_non_vehicle_fallback(self):
        cats = [{'id': 'FRS-C-0001', 'name': 'Air Intake & Boost', 'level': 1, 'parent_id': None},
                {'id': 'FRS-C-0002', 'name': 'Intake Kits', 'level': 2, 'parent_id': 'FRS-C-0001'}]
        term = {'id': 'FRS-T-0001', 'name': 'Cold Air Intake', 'definition': 'An intake kit.',
                'category': cats[0], 'subcategory': cats[1], 'synonyms': [],
                'vehicle_types': ['car']}
        pages = {}
        with TemporaryDirectory() as directory:
            build_explorer(pages.__setitem__, {'version': 'test', 'terms': [term]}, {'categories': cats}, directory)
        for path in ('c/FRS-C-0001/index.html', 'c/FRS-C-0002/index.html'):
            self.assertNotIn('Non-vehicle', pages[path])
            self.assertNotIn('Vehicle types', pages[path])
        self.assertIn('Car', pages['t/FRS-T-0001/index.html'])
        self.assertNotIn('Non-vehicle', pages['t/FRS-T-0001/index.html'])


if __name__ == '__main__':
    unittest.main()
