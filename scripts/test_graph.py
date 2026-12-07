"""Regression tests for the unified vehicle, brand, attribute, and applicability graph.
Run with: python3 scripts/test_graph.py"""
import unittest

from query_graph import evaluate_parts, load_graph, part_summary, resolve_brand, resolve_ymm


class UnifiedGraphTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = load_graph()

    def test_colloquial_ymm_resolution(self):
        year, hits = resolve_ymm(self.graph, '05 sti')
        self.assertEqual(year, 2005)
        self.assertEqual(hits[0]['id'], 'FRS-V-0003')
        self.assertEqual(hits[0]['name'], 'STI')

        year, hits = resolve_ymm(self.graph, '2005 wrx sti')
        self.assertEqual(year, 2005)
        self.assertEqual(hits[0]['id'], 'FRS-V-0003')

        year, hits = resolve_ymm(self.graph, '2001 mx5')
        self.assertEqual(year, 2001)
        self.assertEqual(hits[0]['id'], 'FRS-V-0004')
        self.assertEqual(hits[0]['name'], 'Miata')

        year, hits = resolve_ymm(self.graph, '1998 miata')
        self.assertEqual(year, 1998)
        self.assertEqual(hits, [])  # No 1998 US Miata

        year, hits = resolve_ymm(self.graph, '1999 silvia')
        self.assertEqual(year, 1999)
        self.assertEqual(hits[0]['id'], 'FRS-V-0008')

    def test_canonical_brands(self):
        self.assertEqual(resolve_brand(self.graph, 'dorman help')[0]['name'], 'Dorman')
        self.assertEqual(resolve_brand(self.graph, 'chevrolet')[0]['name'], 'Chevy')
        self.assertEqual(resolve_brand(self.graph, 'volkswagen')[0]['name'], 'VW')
        self.assertEqual(resolve_brand(self.graph, 'whiteline performance')[0]['name'], 'Whiteline')

    def test_car_part_applicability_and_overrides(self):
        sti = self.graph['vehicles_by_id']['FRS-V-0003']
        inc, exc, _, _ = evaluate_parts(self.graph, sti, 2005)
        inc_ids = {x['term_id'] for x in inc}
        exc_ids = {x['term_id'] for x in exc}
        self.assertIn('FRS-T-0019', inc_ids)  # Turbocharger
        self.assertIn('FRS-T-2674', inc_ids)  # Intercooler Sprayers (2004-2007 STI)
        self.assertIn('FRS-T-1073', exc_ids)  # Torque Converter (manual-only)
        self.assertIn('FRS-T-5696', exc_ids)  # Rotary Engine Rotor

        wrx = self.graph['vehicles_by_id']['FRS-V-0002']
        wrx_inc, wrx_exc, _, _ = evaluate_parts(self.graph, wrx, 2005)
        self.assertIn('FRS-T-2674', {x['term_id'] for x in wrx_exc})  # No IC sprayer on WRX
        wrx_16_inc, wrx_16_exc, _, _ = evaluate_parts(self.graph, wrx, 2016)
        self.assertIn('FRS-T-7398', {x['term_id'] for x in wrx_16_exc})  # FA20 timing chain

        model3 = self.graph['vehicles_by_id']['FRS-V-0013']
        m3_inc, m3_exc, _, _ = evaluate_parts(self.graph, model3, 2023)
        self.assertIn('FRS-T-4485', {x['term_id'] for x in m3_inc})  # HV Battery Pack
        self.assertIn('FRS-T-0156', {x['term_id'] for x in m3_exc})  # Spark Plugs excluded

    def test_part_attributes_and_truck_facets(self):
        stud = part_summary(self.graph, 'FRS-T-4481')
        self.assertIn('thread_size', [a['handle'] for a in stud['attributes']])
        tonneau = part_summary(self.graph, 'FRS-T-0185')
        self.assertIn('bed_length', [a['handle'] for a in tonneau['attributes']])
        f150 = self.graph['vehicles_by_id']['FRS-V-0009']
        f_inc, _, _, _ = evaluate_parts(self.graph, f150, 2020)
        f_inc_ids = {x['term_id'] for x in f_inc}
        self.assertIn('FRS-T-0156', f_inc_ids)  # Spark Plugs apply on gas/hybrid F-150s
        tonneau_row = next(x for x in f_inc if x['term_id'] == 'FRS-T-0185')
        self.assertEqual(tonneau_row['fitment_facets'], ['bed_length'])

    def test_expanded_seed_coverage(self):
        self.assertGreaterEqual(len(self.graph['vehicles']), 150)
        self.assertGreaterEqual(len(self.graph['brands']), 60)

        y, hits = resolve_ymm(self.graph, '2013 fr-s')
        self.assertEqual(y, 2013)
        self.assertEqual((hits[0]['make']['name'], hits[0]['name']), ('Scion', 'FR-S'))

        _, hits = resolve_ymm(self.graph, 'e46 m3')
        self.assertEqual((hits[0]['make']['name'], hits[0]['name']), ('BMW', 'M3'))

        _, hits = resolve_ymm(self.graph, 'evo viii')
        self.assertEqual((hits[0]['make']['name'], hits[0]['name']), ('Mitsubishi', 'Evo'))

        self.assertEqual(resolve_brand(self.graph, 'mercedes-benz')[0]['name'], 'Mercedes')
        self.assertEqual(resolve_brand(self.graph, 'rays')[0]['name'], 'Volk Racing')

    def test_batch_apply_change_across_part_vehicle_brand_and_edge(self):
        import json
        from pathlib import Path
        import shutil
        import subprocess
        import sys
        from tempfile import TemporaryDirectory

        root = Path(__file__).resolve().parent.parent
        apply_script = root / 'contrib/review/apply_change.py'
        with TemporaryDirectory() as tmp:
            repo = Path(tmp)
            shutil.copytree(root / 'data', repo / 'data')
            batch = {
                'op': 'batch',
                'changes': [
                    {
                        'op': 'add_brand',
                        'name': 'Polestar',
                        'official_name': 'Polestar Automotive',
                        'roles': ['vehicle_make', 'part_brand'],
                        'synonyms': ['Polestar OEM'],
                        'sub_brands': [],
                        'notes': 'Electric performance marque.',
                    },
                    {
                        'op': 'add_vehicle',
                        'make_id': '$last_brand',
                        'name': 'Polestar 2',
                        'synonyms': ['PS2'],
                        'vehicle_type': 'car',
                        'years': [2021, 2022, 2023, 2024, 2025],
                        'traits': ['ev', 'fwd', 'awd', 'rear_disc', 'eps', 'coil_spring'],
                    },
                    {
                        'op': 'add_term',
                        'name': 'Charge Port Door Actuator',
                        'definition': 'An electric latch actuator that opens and locks an EV charge port flap.',
                        'synonyms': ['EV Charge Door Latch'],
                        'group_id': 'FRS-C-0002',
                        'vehicle_types': ['car', 'light_truck'],
                    },
                    {
                        'op': 'attach_term_attributes',
                        'term_id': '$last_term',
                        'attribute_ids': ['FRS-A-0002', 'FRS-A-0004'],
                    },
                    {
                        'op': 'link_part_vehicle',
                        'vehicle_id': '$last_vehicle',
                        'term_id': '$last_term',
                        'relation': 'include',
                        'years': [2021, 2025],
                        'note': 'EV-specific motorized charge port latch.',
                    },
                ],
            }
            ch_file = repo / 'change.json'
            ch_file.write_text(json.dumps(batch), encoding='utf-8')
            res = subprocess.run([sys.executable, str(apply_script), str(repo), str(ch_file)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)

            from validate import VT, validate, walk_keys
            from validate_graph import validate_graph

            terms_root = json.loads((repo / 'data/terms.json').read_text(encoding='utf-8'))
            cats_root = json.loads((repo / 'data/categories.json').read_text(encoding='utf-8'))
            errs = validate(terms_root, cats_root)
            terms_by_id = {r['id']: r for r in terms_root['terms']}
            validate_graph(repo / 'data', terms_by_id, VT, walk_keys, errs)
            self.assertEqual(errs, [])


if __name__ == '__main__':
    unittest.main()
