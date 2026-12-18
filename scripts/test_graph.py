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

    def test_international_jdm_canada_mexico_eu_and_race_cars(self):
        self.assertGreaterEqual(len(self.graph['vehicles']), 220)
        self.assertGreaterEqual(len(self.graph['brands']), 80)

        # JDM / 25-year imports & MLIT Japan crosswalk
        y, hits = resolve_ymm(self.graph, '1994 acty', market='JP')
        self.assertEqual(y, 1994)
        self.assertEqual((hits[0]['make']['name'], hits[0]['name']), ('Honda', 'Acty'))
        self.assertIn('kei', hits[0]['traits'])

        _, us_hits = resolve_ymm(self.graph, '1995 cappuccino', market='US')
        self.assertEqual(us_hits, [])

        _, gy_hits = resolve_ymm(self.graph, '2022 gr yaris', market='JP')
        self.assertEqual((gy_hits[0]['make']['name'], gy_hits[0]['name']), ('Toyota', 'GR Yaris'))
        self.assertIn(gy_hits[0]['id'], self.graph['mlit'])
        self.assertIn('4BA-GXPA16', self.graph['mlit'][gy_hits[0]['id']][0]['kata_shiki'])

        # Canada NRCan
        y, ca_hits = resolve_ymm(self.graph, '2007 csx', market='CA')
        self.assertEqual(y, 2007)
        self.assertEqual((ca_hits[0]['make']['name'], ca_hits[0]['name']), ('Acura', 'CSX'))
        self.assertIn(ca_hits[0]['id'], self.graph['nrcan'])

        # Mexico & EU/UK
        _, mx_hits = resolve_ymm(self.graph, '1999 vocho', market='MX')
        self.assertEqual((mx_hits[0]['make']['name'], mx_hits[0]['name']), ('VW', 'Vocho'))

        _, eu_hits = resolve_ymm(self.graph, '1994 rs2', market='EU')
        self.assertEqual((eu_hits[0]['make']['name'], eu_hits[0]['name']), ('Audi', 'RS2 Avant'))

        # Factory race car applicability vs street vehicle
        y, cup_hits = resolve_ymm(self.graph, '2023 gt3 cup', market='TRACK')
        self.assertEqual(y, 2023)
        cup = cup_hits[0]
        self.assertEqual((cup['make']['name'], cup['name']), ('Porsche', '911 GT3 Cup'))
        cup_inc, cup_exc, _, _ = evaluate_parts(self.graph, cup, 2023)
        self.assertIn('FRS-T-0147', {x['term_id'] for x in cup_inc})   # Roll Cage
        self.assertIn('FRS-T-0148', {x['term_id'] for x in cup_inc})   # Racing Harness
        self.assertIn('FRS-T-5729', {x['term_id'] for x in cup_inc})   # Engine Kill Switch
        self.assertIn('FRS-T-10998', {x['term_id'] for x in cup_exc})  # Passenger Dash Airbags excluded

        sti = self.graph['vehicles_by_id']['FRS-V-0003']
        sti_inc, _, _, _ = evaluate_parts(self.graph, sti, 2005)
        self.assertIn('FRS-T-10998', {x['term_id'] for x in sti_inc})  # Street car keeps Passenger Dash Airbags

    def test_japanese_evo_years_and_chassis(self):
        from query_graph import effective_traits

        evo_id = 'FRS-V-0075'
        for query in ('92 evo 1', '1994 Evo II', '1996 Evolution III', '96 ce9a',
                      '1996 CN9A', '1998 evo v', '2000 cp9a', '2001 Evo VII',
                      '2002 Evo 7 GT-A'):
            with self.subTest(query=query):
                _, hits = resolve_ymm(self.graph, query, market='JP')
                self.assertEqual(hits[0]['id'], evo_id)
                for market in ('US', 'CA', 'UK', 'EU'):
                    _, hits = resolve_ymm(self.graph, query, market=market)
                    self.assertNotIn(evo_id, [v['id'] for v in hits])
        for query in ('1995 CN9A', '1997 CE9A', '1996 Evo VIII', '2001 Evo VII GT-A', '2005 Evo III'):
            _, hits = resolve_ymm(self.graph, query)
            self.assertNotIn(evo_id, [v['id'] for v in hits])
        _, hits = resolve_ymm(self.graph, 'Evo VIII', market='US')
        self.assertEqual(hits[0]['id'], evo_id)
        self.assertNotIn(1996, hits[0]['years'])
        self.assertFalse(resolve_ymm(self.graph, 'CE9A', market='US')[1])
        evo = self.graph['vehicles_by_id'][evo_id]
        self.assertEqual(set(effective_traits(evo, 1996)[1]), {'CE9A (Evo III)', 'CN9A (Evo IV)'})
        self.assertNotIn('automatic', effective_traits(evo, 2001)[0])
        self.assertIn('automatic', effective_traits(evo, 2002)[0])

    def test_evo_queries_require_one_matching_generation(self):
        for bad in ('1996 CE9A Evo IV', 'CN9A Evo III', '2002 CE9A', 'Evo III GT-A'):
            self.assertFalse(resolve_ymm(self.graph, bad)[1])
        for query, years, count in [
            ('1996 Evo', [1996], 2), ('1996 CN9A', [1996], 1),
            ('Evo III', [1995, 1996], 1), ('2002 CT9A', [2002], 2),
        ]:
            with self.subTest(query=query):
                _, hits = resolve_ymm(self.graph, query)
                self.assertEqual(hits[0]['years'], years)
                self.assertEqual(hits[0]['markets'], ['JP'])
                self.assertEqual(len(hits[0]['generations']), count)
        year, hits = resolve_ymm(self.graph, 'Evo III')
        parts, _, traits, codes = evaluate_parts(self.graph, hits[0], year)
        self.assertEqual(codes, ['CE9A (Evo III)'])
        self.assertFalse({'automatic', 'dct'} & set(traits))
        self.assertNotIn('FRS-T-2674', {p['term_id'] for p in parts})
        year, hits = resolve_ymm(self.graph, '2002 Evo VII GT-A')
        parts, _, traits, codes = evaluate_parts(self.graph, hits[0], year)
        self.assertEqual(codes, ['CT9A (Evo VII GT-A)'])
        self.assertIn('automatic', traits)
        self.assertNotIn('manual', traits)
        self.assertNotIn('FRS-T-0089', {p['term_id'] for p in parts})

    def test_overlapping_markets_and_years(self):
        from query_graph import vehicle_for_market

        jp = dict(years=[1995, 1996], markets=['JP'])
        shared = dict(years=[1996])
        v = dict(years=[1995, 1996, 1997], markets=['JP', 'US'], generations=[jp, shared])
        self.assertIs(vehicle_for_market(v, None), v)
        self.assertIs(vehicle_for_market(v, 'JP'), v)
        self.assertIsNone(vehicle_for_market(v, 'CA'))
        us = vehicle_for_market(v, 'US')
        self.assertEqual(us['years'], [1996, 1997])
        self.assertEqual(us['generations'], [shared])
        self.assertIsNone(vehicle_for_market(dict(v, years=[1995], generations=[jp]), 'US'))
        self.assertEqual(v['years'], [1995, 1996, 1997])

    def test_generation_markets_must_be_valid(self):
        from validate_graph import _check_vehicles

        evo = self.graph['vehicles_by_id']['FRS-V-0075']
        for scope in ([], ['JP', 'JP'], ['MX'], 'JP', ['JP']):
            with self.subTest(scope=scope):
                v = dict(evo, generations=[dict(evo['generations'][0], markets=scope)])
                errors = []
                _check_vehicles({evo['id']: v}, self.graph['brands_by_id'], {}, {'car'}, errors)
                self.assertEqual(bool(errors), scope != ['JP'], errors)

    def test_s2000_by_market_and_build_year(self):
        car = 'FRS-V-0063'
        for market, query, codes in [
            ('JP', '99 S2000', ['AP1 (Japan)']),
            ('JP', '2000 AP1 TypeV', ['AP1 (Type V)']),
            ('JP', '2005 S2000 Type V', ['AP1 (Type V)', 'AP2 (Type V)']),
            ('JP', '2005 AP1 VGS', ['AP1 (Type V)']),
            ('JP', '06 F22C S2K Type V', ['AP2 (Type V)']),
            ('JP', '2007 Type S S2000', ['AP2 (Type S)']),
            ('JP', '2009 AP2 TypeS', ['AP2 (Type S)']),
            ('US', '2003 S2K F20C1', ['AP1']),
            ('US', '04 S2000 AP2', ['AP2']),
            ('CA', '2009 Honda S2000 F22C1', ['AP2']),
            ('US', '2008 AP2 CR', ['AP2 (CR)']),
            ('US', '09 S2000 Club Racer', ['AP2 (CR)']),
            ('EU', '2009 S2000 Ultimate Edition', ['AP1 (Ultimate Edition)']),
            ('UK', 'AP1 GT Edition 100 2009', ['AP1 (GT Edition 100)']),
            ('UK', '08 S2000 F20C2', ['AP1 (Europe)']),
        ]:
            with self.subTest(market=market, query=query):
                year, hits = resolve_ymm(self.graph, query, market=market)
                self.assertEqual(hits[0]['id'], car)
                self.assertEqual(hits[0]['years'], [year])
                self.assertEqual([g['code'] for g in hits[0]['generations']], codes)
        for market, query in [
            ('JP', '99 S2000 Type V'), ('JP', '2004 AP2'), ('JP', '2006 AP1'),
            ('JP', '2006 AP2 Type S'), ('JP', '08 Type V S2000'), ('JP', '2008 AP2 CR'),
            ('US', '99 Honda S2000'), ('US', '2004 AP1 F22C'), ('US', '2007 S2000 CR'),
            ('US', '2008 S2000 Type S'), ('US', '01 S2K Type V'), ('CA', '08 S2K CR'),
            ('EU', '2009 S2000 AP2'), ('UK', '09 S2000 Ultimate Edition'),
            ('EU', '09 S2000 GT Edition 100'), ('UK', '08 S2000 GT Edition 100'),
        ]:
            with self.subTest(market=market, query=query):
                _, hits = resolve_ymm(self.graph, query, market=market)
                self.assertNotIn(car, [h['id'] for h in hits])

    def test_miata_nc_grades(self):
        from query_graph import effective_traits

        car = 'FRS-V-0004'
        for market, query, code, has_auto in [
            ('US', '2006 Miata 3rd Generation Limited', '3rd Generation Limited', False),
            ('CA', '06 MX5 Third Generation Limited', '3rd Generation Limited', False),
            ('CA', '2007 NC GS', 'GS 6MT', False),
            ('CA', '09 MX-5 GS', 'GS', True),
            ('CA', '2011 GX MX-5', 'GX', True),
            ('CA', '2012 Miata GX', 'GX', True),
            ('CA', '08 Mazda MX-5 Special Version', 'GT Special Version', False),
            ('US', '08 MX5 SV', 'SV', False),
            ('CA', '12 Miata SV', 'SV Special Version', True),
            ('CA', '15 MX-5 GT 25th Anniversary Edition', 'GT 25th Anniversary Edition', True),
            ('US', '2015 NC 25th Anniversary', '25th Anniversary Edition', True),
        ]:
            with self.subTest(market=market, query=query):
                year, hits = resolve_ymm(self.graph, query, market=market)
                self.assertEqual(hits[0]['id'], car)
                self.assertEqual([g['code'] for g in hits[0]['generations']], [f'NC ({code})'])
                traits, _ = effective_traits(hits[0], year)
                self.assertTrue({'manual', 'hydraulic_ps'} <= traits)
                self.assertEqual('automatic' in traits, has_auto)
        for market, query in [
            ('US', '2007 MX-5 3rd Generation Limited'), ('US', '2012 MX5 SV'),
            ('CA', '2008 NC SV'), ('CA', '2009 NC GT Special Version'),
            ('CA', '2015 NC SV'), ('CA', '16 MX-5 GX'), ('US', '15 MX5 GT 25th Anniversary'),
            ('CA', '2012 Eunos Roadster SV'), ('US', '08 Eunos Roadster SV'),
            ('JP', '2000 Eunos Roadster'), ('JP', 'Eunos Roadster ND'),
            ('JP', '2009 MX5 GS'), ('US', '08 NC GX'), ('UK', '07 Miata GT'),
        ]:
            with self.subTest(market=market, query=query):
                _, hits = resolve_ymm(self.graph, query, market=market)
                self.assertNotIn(car, [h['id'] for h in hits])
        model = self.graph['vehicles_by_id'][car]
        _, roadsters = resolve_ymm(self.graph, 'Eunos Roadster', market='JP')
        self.assertEqual(roadsters[0]['id'], car)
        self.assertEqual([g['code'] for g in roadsters[0]['generations']], ['NA'])
        self.assertEqual(resolve_brand(self.graph, 'Eunos')[0]['name'], 'Mazda')
        self.assertEqual(resolve_ymm(self.graph, '12 Roadster SV', market='CA')[1][0]['id'], car)
        for year in model['years']:
            self.assertTrue({'manual', 'automatic'} <= effective_traits(model, year)[0])

    def test_skyline_gt_r_year_and_grade(self):
        skyline = 'FRS-V-0026'
        cases = {
            '1990 Nissan Skyline GT-R Nismo': 'BNR32 (Nismo)',
            '93 R32 Vspec': 'BNR32 (V-Spec)',
            '94 BNR32 V-Spec II': 'BNR32 (V-Spec II)',
            '96 R33 LM Limited': 'BCNR33 (LM Limited)',
            '1996 BCNR33 Vspec LM Limited': 'BCNR33 (V-Spec LM Limited)',
            '1998 R33 Autech 40th Anniversary': 'BCNR33 (Autech 40th Anniversary)',
            '1999 BNR34 V-Spec N1': 'BNR34 (V-Spec N1)',
            '00 R34 Vspec N1': 'BNR34 (V-Spec N1)',
            '2000 V-Spec II N1 Nissan Skyline': 'BNR34 (V-Spec II N1)',
            '2001 VspecII N1 R34': 'BNR34 (V-Spec II N1)',
            '2001 BNR34 M-Spec': 'BNR34 (M-Spec)',
            '2002 M-Spec Nür': 'BNR34 (M-Spec Nür)',
            '2002 R34 Vspec II Nur': 'BNR34 (V-Spec II Nür)',
        }
        for query, code in cases.items():
            with self.subTest(query=query):
                _, hits = resolve_ymm(self.graph, query, market='JP')
                self.assertEqual(hits[0]['id'], skyline)
                self.assertEqual([g['code'] for g in hits[0]['generations']], [code])
        for query in ('1995 R32 GT-R', '1993 R33 GT-R', '1998 R34 GT-R',
                      '1991 R32 Nismo', '1995 LM Limited', '1997 R33 Autech',
                      '1999 V-Spec II N1', '2001 V-Spec N1', '2001 M-Spec Nur',
                      '2002 R34 M-Spec II', '1996 BNR32 GT-R LM Limited'):
            with self.subTest(query=query):
                _, hits = resolve_ymm(self.graph, query)
                self.assertNotIn(skyline, [v['id'] for v in hits])
        _, hits = resolve_ymm(self.graph, '2000 R34 N1', market='JP')
        self.assertEqual([g['code'] for g in hits[0]['generations']],
                         ['BNR34 (V-Spec N1)', 'BNR34 (V-Spec II N1)'])
        _, hits = resolve_ymm(self.graph, 'R34 V-Spec N1', market='UK')
        self.assertNotIn(skyline, [v['id'] for v in hits])
        _, hits = resolve_ymm(self.graph, 'R34 V-Spec', market='UK')
        self.assertEqual(hits[0]['years'], [1999, 2000])
        _, hits = resolve_ymm(self.graph, 'R33 GT-R')
        self.assertEqual(hits[0]['years'], list(range(1995, 1999)))

    def test_japan_only_r35_years(self):
        r35 = 'FRS-V-0027'
        for y in (2007, 2008, 2025):
            _, hits = resolve_ymm(self.graph, f'{y} R35 GT-R')
            self.assertEqual(hits[0]['id'], r35)
            self.assertEqual(hits[0]['markets'], ['JP'])
            for market in ('US', 'CA', 'UK', 'EU'):
                _, hits = resolve_ymm(self.graph, f'{y} Nissan GT-R', market=market)
                self.assertNotIn(r35, [v['id'] for v in hits])
        _, hits = resolve_ymm(self.graph, 'R35', market='JP')
        self.assertEqual(hits[0]['id'], r35)
        self.assertEqual(hits[0]['years'], list(range(2007, 2026)))
        for market in ('US', 'CA', 'UK', 'EU'):
            _, hits = resolve_ymm(self.graph, 'R35', market=market)
            self.assertEqual(hits[0]['id'], r35)
            self.assertFalse({2007, 2008, 2025}.intersection(hits[0]['years']))

    def test_grade_alias_validation(self):
        from validate_graph import _check_vehicles

        v = self.graph['vehicles_by_id']['FRS-V-0026']
        for terms in ([], 'Autech', [' '], ['N1', 'N1'], ['Autech']):
            with self.subTest(terms=terms):
                row = dict(v, generations=[dict(v['generations'][0], grade_aliases=terms)])
                errors = []
                _check_vehicles({v['id']: row}, self.graph['brands_by_id'], {}, {'car'}, errors)
                self.assertEqual(bool(errors), terms != ['Autech'], errors)

    def test_full_japan_mlit_catalog_coverage(self):
        import json
        from pathlib import Path

        self.assertGreaterEqual(len(self.graph['vehicles']), 340)

        for query, expected in [
            ('2024 n-box', ('Honda', 'N-BOX')),
            ('2022 crown', ('Toyota', 'Crown')),
            ('2023 hustler', ('Suzuki', 'Hustler')),
            ('2022 note aura', ('Nissan', 'Note')),
            ('2021 levorg', ('Subaru', 'Levorg')),
            ('2024 rx500h', ('Lexus', 'RX')),
            ('2024 delica mini', ('Mitsubishi', 'Delica Mini')),
            ('2024 elf mio', ('Isuzu', 'Elf')),
        ]:
            _, hits = resolve_ymm(self.graph, query, market='JP')
            self.assertTrue(hits, f'Missing JP match for {query!r}')
            self.assertEqual((hits[0]['make']['name'], hits[0]['name']), expected)
            self.assertIn(hits[0]['id'], self.graph['mlit'])

        mlit_snap_path = Path(__file__).resolve().parent.parent / 'references/mlit-japan-2026-12-07.json'
        if mlit_snap_path.is_file():
            mlit_recs = json.loads(mlit_snap_path.read_text(encoding='utf-8'))['records']
            mapped_pairs = {
                (sp['mlit_make_name'], sp['mlit_model_name'])
                for spans in self.graph['mlit'].values()
                for sp in spans
            }
            jp_makes = {
                'トヨタ', 'レクサス', 'ニッサン', 'ニッサンMT', 'ホンダ', 'マツダ',
                'スバル', 'スズキ', 'ダイハツ', '三菱', 'いすゞ', 'TMT', '国瑞',
            }
            unmapped = [
                (r['make_jp'], r['model_jp'])
                for r in mlit_recs
                if r['make_jp'] in jp_makes and (r['make_jp'], r['model_jp']) not in mapped_pairs
            ]
            self.assertEqual(unmapped, [])

    def test_cc_by_4_data_licensing(self):
        import json
        from pathlib import Path
        from content_pages import attribution

        root = Path(__file__).resolve().parent.parent
        for rel in (
            'data/terms.json',
            'data/categories.json',
            'data/vehicles.json',
            'data/brands.json',
            'data/attributes.json',
            'data/term-attributes.json',
            'data/part-applicability.json',
            'data/vehicle-part-edges.json',
        ):
            doc = json.loads((root / rel).read_text(encoding='utf-8'))
            self.assertEqual(doc.get('license'), 'CC BY 4.0', rel)

        self.assertIn('Attribution 4.0 International', (root / 'LICENSE').read_text(encoding='utf-8'))
        self.assertIn('MIT License', (root / 'LICENSE-CODE').read_text(encoding='utf-8'))
        self.assertIn('CC-BY-4.0', (root / 'CITATION.cff').read_text(encoding='utf-8'))

        html = attribution('2026.12.07', 'CC BY 4.0')
        self.assertIn('Creative Commons', html)
        self.assertIn('https://taxonomy.frsport.com', html)
        self.assertIn('/data/LICENSE.txt', html)
        self.assertIn('/data/CODE-LICENSE.txt', html)

    def test_graduated_graph_expansion_and_bidirectional_links(self):
        import json
        from pathlib import Path
        from build_explorer import optional_graph_sidecars
        from explorer_details import detail_html
        from site_content import homepage, release_context

        root = Path(__file__).resolve().parent.parent
        data_dir = root / 'data'
        for rel in (
            'data/vehicles.json',
            'data/brands.json',
            'data/attributes.json',
            'data/term-attributes.json',
            'data/part-applicability.json',
            'data/vehicle-part-edges.json',
            'data/crosswalks/nhtsa-vehicles.json',
            'data/crosswalks/mlit-vehicles.json',
            'data/crosswalks/canada-nrcan-vehicles.json',
            'data/crosswalks/wikipedia-vehicles.json',
        ):
            doc = json.loads((root / rel).read_text(encoding='utf-8'))
            self.assertEqual(doc.get('version'), '2026.12.07', rel)
            self.assertNotIn('proto', str(doc.get('version')), rel)

        self.assertGreaterEqual(len(self.graph['attrs']), 30)
        self.assertGreaterEqual(len(self.graph['term_attrs']), 200)
        self.assertGreaterEqual(len(self.graph['rules']), 200)
        self.assertGreaterEqual(len(self.graph['edges']), 30)

        # Vocho (air-cooled) must not receive Radiator; Evo VIII includes Intercooler Sprayers
        from query_graph import evaluate_parts
        vocho_fits, vocho_exc, _, _ = evaluate_parts(self.graph, self.graph['vehicles_by_id']['FRS-V-0195'], year=1998)
        self.assertNotIn('FRS-T-0081', {p['term_id'] for p in vocho_fits})
        self.assertIn('FRS-T-0081', {p['term_id'] for p in vocho_exc})
        evo_fits, _, _, _ = evaluate_parts(self.graph, self.graph['vehicles_by_id']['FRS-V-0075'], year=2005)
        self.assertIn('FRS-T-2674', {p['term_id'] for p in evo_fits})

        # Bidirectional rendering helpers (/t/ -> /b/ and /t/ -> /v/, plus homepage / -> /vehicles/, /brands/)
        term_attrs, app_rules, brand_links, term_edges = optional_graph_sidecars(data_dir)
        self.assertEqual(brand_links.get('hps'), 'FRS-B-0011')
        self.assertIn('FRS-T-2674', term_edges)

        cats_data = json.loads((data_dir / 'categories.json').read_text(encoding='utf-8'))['categories']
        terms_meta = json.loads((data_dir / 'terms.json').read_text(encoding='utf-8'))
        by_tid = {t['id']: t for t in terms_meta['terms']}
        cat_anc = {'id': 'FRS-C-0001', 'name': 'Air Intake & Boost'}
        sub_anc = {'id': 'FRS-C-0011', 'name': 'Intercoolers & Charge Pipes'}

        ic_node = dict(by_tid['FRS-T-2674'])
        ic_node['vehicle_edges'] = term_edges['FRS-T-2674']
        ic_html = detail_html(ic_node, [cat_anc, sub_anc], [], brand_links=brand_links)
        self.assertIn('href="/v/FRS-V-0003/"', ic_html)
        self.assertIn('href="/v/FRS-V-0075/"', ic_html)
        self.assertIn('Subaru STI', ic_html)

        cai_node = dict(by_tid['FRS-T-0001'])
        cai_node['synonyms'] = [{'name': 'HPS Cold Air Intake', 'tags': ['brand:HPS']}]
        cai_node['metafields'] = term_attrs['FRS-T-0001']
        cai_html = detail_html(cai_node, [cat_anc, {'id': 'FRS-C-0002', 'name': 'Intake Kits'}], [], brand_links=brand_links)
        self.assertIn('href="/b/FRS-B-0011/"', cai_html)
        self.assertIn('Product metafields', cai_html)

        ctx = release_context(terms_meta, terms_meta['terms'], cats_data, data_dir=data_dir)
        self.assertGreaterEqual(ctx['vehicles'], 350)
        self.assertGreaterEqual(ctx['brands'], 80)
        self.assertGreaterEqual(ctx['attributes'], 30)
        home_html = homepage(ctx, terms_meta['terms'], cats_data)
        self.assertIn('href="/vehicles/"', home_html)
        self.assertIn('href="/brands/"', home_html)

        # Multi-powertrain trucks/cars (F-150 gas+diesel, Charger gas+ev, Cooper gas+ev) keep ICE parts;
        # pure EVs (Model 3) and pure rotaries (RX-7) exclude them cleanly.
        for vid, yr in (('FRS-V-0009', 2020), ('FRS-V-0111', 2018), ('FRS-V-0146', 2006)):
            inc, _, _, _ = evaluate_parts(self.graph, self.graph['vehicles_by_id'][vid], year=yr)
            inc_ids = {p['term_id'] for p in inc}
            self.assertIn('FRS-T-0066', inc_ids, f'{vid} should include Pistons')
            self.assertIn('FRS-T-0157', inc_ids, f'{vid} should include Spark Plug Wires')
        m3_inc, _, _, _ = evaluate_parts(self.graph, self.graph['vehicles_by_id']['FRS-V-0013'], year=2022)
        m3_ids = {p['term_id'] for p in m3_inc}
        self.assertNotIn('FRS-T-0066', m3_ids)
        self.assertNotIn('FRS-T-0157', m3_ids)
        rx7_inc, _, _, _ = evaluate_parts(self.graph, self.graph['vehicles_by_id']['FRS-V-0006'], year=1993)
        rx7_ids = {p['term_id'] for p in rx7_inc}
        self.assertNotIn('FRS-T-0066', rx7_ids)
        self.assertNotIn('FRS-T-0068', rx7_ids)

        # /releases/ exposes download links for every graph JSON artifact
        from content_pages import release_downloads
        graph_files = ('terms.json', 'categories.json', 'vehicles.json', 'brands.json', 'attributes.json',
                       'term-attributes.json', 'part-applicability.json', 'vehicle-part-edges.json')
        ctx['download_bytes'] = {name: (data_dir / name).stat().st_size for name in graph_files}
        dl_html = release_downloads(ctx)
        for name in graph_files:
            self.assertIn(f'/data/{name}', dl_html)

    def test_imc_canonical_brands(self):
        import json
        from pathlib import Path
        from query_graph import resolve_brand

        self.assertGreaterEqual(len(self.graph['brands']), 300)

        rules_path = Path(__file__).resolve().parent.parent / 'references' / 'vehicle-curation-rules.json'
        locked = json.loads(rules_path.read_text(encoding='utf-8'))['locked_brand_ids']
        self.assertGreaterEqual(len(locked), 316)
        self.assertEqual(self.graph['brands_by_id']['FRS-B-0001']['name'], 'Subaru')
        self.assertEqual(self.graph['brands_by_id']['FRS-B-0044']['name'], 'Koyorad')
        self.assertEqual(self.graph['brands_by_id']['FRS-B-0048']['name'], 'BorgWarner')
        self.assertEqual(self.graph['brands_by_id']['FRS-B-0049']['name'], 'Exedy')
        self.assertEqual(self.graph['brands_by_id']['FRS-B-0065']['name'], 'MagnaFlow')
        self.assertEqual(self.graph['brands_by_id']['FRS-B-0081']['name'], 'Isuzu')
        for bname, bid in locked.items():
            self.assertIn(bid, self.graph['brands_by_id'])
            self.assertEqual(self.graph['brands_by_id'][bid]['name'], bname)

        checks = [
            ('Mann-Filter', 'Mann'),
            ('Löbro/GKN', 'GKN'),
            ('Cohnen', 'Cohline'),
            ('Car Sound', 'MagnaFlow'),
            ('Daikin/Exedy', 'Exedy'),
            ('Osram/Sylvania', 'Osram'),
            ('Siemens/VDO', 'VDO'),
            ('Pyung Hwa Oil Seal(POS)', 'POS'),
            ('BorgWarner (KKK)', 'BorgWarner'),
            ('Koyo', 'Koyo'),
            ('Koyo Radiator', 'Koyorad'),
            ('Lemförder', 'Lemforder'),
            ('Lesjöfors', 'Lesjofors'),
            ('Flösser', 'Flosser'),
            ('Eberspächer', 'Eberspacher'),
        ]
        for query, expected in checks:
            hits = resolve_brand(self.graph, query)
            self.assertTrue(hits, f'Expected brand match for {query!r}')
            self.assertEqual(hits[0]['name'], expected, f'{query!r} resolved to {hits[0]["name"]!r}')

        behr_hella = {b['name'] for b in resolve_brand(self.graph, 'Behr/Hella')}
        self.assertTrue({'Behr', 'Hella'}.issubset(behr_hella))
        trw_hits = {b['name'] for b in resolve_brand(self.graph, 'TRW/Lucas/Girling')}
        self.assertIn('TRW', trw_hits)
        self.assertIn('Lucas', {b['name'] for b in resolve_brand(self.graph, 'Lucas')})

    def test_summit_canonical_brands(self):
        import re
        from query_graph import resolve_brand

        self.assertGreaterEqual(len(self.graph['brands']), 1800)

        compact_seen = {}
        for b in self.graph['brands']:
            key = re.sub(r'[^a-z0-9]', '', b['name'].casefold())
            self.assertNotIn(key, compact_seen, f'Canonical brand collision: {b["name"]!r} vs {compact_seen.get(key)!r}')
            compact_seen[key] = b['name']

        checks = [
            ('Airflow Research (AFR)', 'AFR'),
            ('Design Engineering DEI', 'DEI'),
            ('Nitrous Oxide Systems (NOS)', 'NOS'),
            ('Nitrous Express (NX)', 'NX'),
            ('kano Labs/Kroil', 'Kroil'),
            ('MAX PAPIS INNOVATIONS', 'MPI'),
            ('Dana Spicer Drivetrain Products', 'Spicer'),
            ('Spicer Select', 'Spicer'),
            ('Clay Smith Engineering', 'Clay Smith'),
            ('Mr. Horsepower', 'Clay Smith'),
            ('Nic Woods Racing', 'Clay Smith'),
            ('Borne Off-Road by Mishimoto', 'Mishimoto'),
            ('Goodyear Racing Tires', 'Goodyear'),
            ('Goodyear Street Tires', 'Goodyear'),
            ('Auto gage', 'AutoMeter'),
            ('Auto Meter Marine', 'AutoMeter'),
            ('AEM Electronics', 'AEM'),
            ('AEM Induction', 'AEM'),
            ('Standard Motor Products', 'Standard'),
            ('Blue Streak', 'Standard'),
            ('Disc Brakes Australia USA LLC', 'DBA'),
            ('The Driveshaft Shop', 'Driveshaft Shop'),
            ('DSS Racing', 'DSS Racing'),
            ('ICON', 'ICON Pistons'),
            ('ICON Alloys', 'ICON Vehicle Dynamics'),
            ('Wagner Lighting', 'Wagner'),
            ('Wagner Tuning USA', 'Wagner Tuning'),
            ('Walker Exhaust', 'Walker'),
            ('Walker Radiator Works, Inc.', 'Walker Radiator'),
            ('Mopar Performance', 'Mopar'),
            ('KB', 'Keith Black'),
            ('KB V-Twin', 'Keith Black'),
            ('ACL Race Series Performance Engine Bearings', 'ACL'),
            ('NTK Oxygen Sensors', 'NGK'),
            ('Silverline Exhaust', 'Ansa'),
            ('Zerex', 'Valvoline'),
        ]
        for query, expected in checks:
            hits = resolve_brand(self.graph, query)
            self.assertTrue(hits, f'Expected brand match for {query!r}')
            self.assertEqual(hits[0]['name'], expected, f'{query!r} resolved to {hits[0]["name"]!r}')

    def test_asap_canonical_brands(self):
        from query_graph import resolve_brand

        self.assertGreaterEqual(len(self.graph['brands']), 1950)

        checks = [
            ('Falcon Shocks', 'TeraFlex'),
            ('C & R Racing', 'PWR'),
            ('eTop', 'Bestop'),
            ('Brawler', 'Holley'),
            ('PROConnect', 'Holley'),
            ('Retrobright', 'Holley'),
            ('Holley Sniper EFI', 'Holley'),
            ('BDS Performance Towing', 'BDS'),
            ('Aussie Locker', 'Torq-Masters'),
            ('TORQ Locker', 'Torq-Masters'),
            ('Torq-Masters Axles', 'Torq-Masters'),
            ('Interco', 'Super Swamper'),
            ('Pacific Performance Engineering', 'PPE'),
            ('Derive Systems', 'SCT'),
            ('Quick Time', 'QTP'),
            ('ADS Racing Shocks', 'ADS'),
            ('OLM Outside Line Motoring', 'OLM'),
            ('PRL Motorsports', 'PRL'),
            ('XDP Xtreme Diesel Performance', 'XDP'),
            ('SS Diesel Motorsport', 'S&S Diesel'),
            ('Reel Driveline', 'J.E. Reel'),
            ('GrimmSpeed', 'GrimmSpeed'),
            ('TruHart', 'TruHart'),
            ('M7 Speed', 'M7 Speed'),
            ('APEX Chassis', 'APEX Chassis'),
            ('Apex', 'Apex'),
            ('Axiom Supply', 'Axiom Supply'),
            ('Axiom', 'Axiom'),
            ('Trail Gear Oasis', 'Trail Gear Oasis'),
            ('Trail Gear', 'Trail Gear'),
            ('Tuff Trail Gear', 'Tuff Trail Gear'),
            ('Quadratec Wholesale', 'Quadratec'),
            ('RealTruck', 'RealTruck'),
        ]
        for query, expected in checks:
            hits = resolve_brand(self.graph, query)
            self.assertTrue(hits, f'Expected brand match for {query!r}')
            self.assertEqual(hits[0]['name'], expected, f'{query!r} resolved to {hits[0]["name"]!r}')


if __name__ == '__main__':
    unittest.main()
