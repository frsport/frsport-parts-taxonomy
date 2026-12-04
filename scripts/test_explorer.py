"""Regression tests for explorer links and optional release data. Run with python3 scripts/test_explorer.py."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build_explorer import build_explorer, explorer_tree


class ExplorerBuildTest(unittest.TestCase):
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

    def test_weight_lb_renders_on_term_pages_only(self):
        cats = [{'id': 'FRS-C-0001', 'name': 'Brakes', 'level': 1, 'parent_id': None},
                {'id': 'FRS-C-0002', 'name': 'Pads & Rotors', 'level': 2, 'parent_id': 'FRS-C-0001'}]
        term = {'id': 'FRS-T-0001', 'name': 'Brake Pads', 'definition': 'Friction pads that grip the brake rotor.',
                'category': cats[0], 'subcategory': cats[1], 'synonyms': [],
                'vehicle_types': ['car'], 'weight_lb': {'min': 2, 'mean': 4.5, 'max': 8.5}}
        pages = {}
        with TemporaryDirectory() as directory:
            build_explorer(pages.__setitem__, {'version': 'test', 'terms': [term]}, {'categories': cats}, directory)
        detail = pages['t/FRS-T-0001/index.html']
        self.assertIn('Normal weight', detail)
        self.assertIn('4.5 lb (normal range 2–8.5 lb)', detail)
        self.assertNotIn('Normal weight', pages['c/FRS-C-0001/index.html'])

    def test_validate_weight_and_quality_checks(self):
        import validate
        cats_root = {
            'name': 'FR SPORT Parts Taxonomy', 'version': 'test', 'license': 'MIT',
            'homepage': 'https://taxonomy.frsport.com',
            'repository': 'https://github.com/frsport/frsport-parts-taxonomy',
            'term_count': 2, 'category_count': 2,
            'shopify_taxonomy_version': '2026-08', 'google_taxonomy_version': '2021-09-21',
            'google_mapping_source': 'Shopify',
            'categories': [
                {'id': 'FRS-C-0001', 'level': 1, 'name': 'Brakes', 'parent_id': None, 'description': 'Brakes.'},
                {'id': 'FRS-C-0002', 'level': 2, 'name': 'Pads', 'parent_id': 'FRS-C-0001', 'description': 'Pads.'},
            ],
        }
        terms_root = {
            **{k: v for k, v in cats_root.items() if k != 'categories'},
            'terms': [
                {'id': 'FRS-T-0001', 'name': 'Brake Pads', 'definition': 'Friction pads.',
                 'synonyms': ['Brake Rotors'], 'category': {'id': 'FRS-C-0001', 'name': 'Brakes'},
                 'subcategory': {'id': 'FRS-C-0002', 'name': 'Pads'}, 'vehicle_types': ['car'],
                 'weight_lb': {'min': 10, 'mean': 5, 'max': 8}},
                {'id': 'FRS-T-0002', 'name': 'Brake Rotors',
                 'definition': 'A Brake Rotors is the part shoppers and mechanics know by that name.',
                 'synonyms': ['Rotor (see also Hub)'], 'category': {'id': 'FRS-C-0001', 'name': 'Brakes'},
                 'subcategory': {'id': 'FRS-C-0002', 'name': 'Pads'}, 'vehicle_types': ['car']},
            ],
        }
        errors = validate.validate(terms_root, cats_root)
        joined = '\n'.join(errors)
        self.assertIn('weight_lb must satisfy', joined)
        self.assertIn('circular placeholder definition', joined)
        self.assertIn('salvage-yard UI text', joined)
        self.assertIn('collides with canonical name', joined)


if __name__ == '__main__':
    unittest.main()
