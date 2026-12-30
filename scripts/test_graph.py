"""Regression tests for the unified vehicle, brand, attribute, and applicability graph.
Run with: python3 scripts/test_graph.py"""
import unittest

from query_graph import evaluate_parts, load_graph, part_summary, resolve_brand, resolve_ymm


class UnifiedGraphTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = load_graph()

    def test_japan_kei_model_names_and_codes(self):
        for model, vid, start, end, generations in [
            ('Daihatsu Mira Gino', 'FRS-V-1631', 1999, 2009, [
                ('L700S', 1999, 2004), ('L710S', 1999, 2004),
                ('L650S', 2004, 2009), ('L660S', 2004, 2009)]),
            ('Suzuki Wagon R Stingray', 'FRS-V-1632', 2007, 2025, [
                ('MH22S', 2007, 2008), ('MH23S', 2008, 2012),
                ('MH34S', 2012, 2015), ('MH44S', 2014, 2017),
                ('MH35S', 2017, 2019), ('MH55S', 2017, 2025),
                ('MH95S', 2020, 2022)]),
        ]:
            with self.subTest(model=model):
                _, hits = resolve_ymm(self.graph, model, market='JP')
                self.assertEqual([h['id'] for h in hits], [vid])
                self.assertEqual(hits[0]['years'], list(range(start, end + 1)))
                for market in ['US', 'CA']:
                    self.assertFalse(resolve_ymm(self.graph, model, market=market)[1])
                for year in [start - 1, end + 1]:
                    self.assertFalse(resolve_ymm(self.graph, f'{year} {model}')[1])
            for code, first, last in generations:
                with self.subTest(model=model, code=code):
                    _, match = resolve_ymm(self.graph, f'{model} {code}', market='JP')
                    self.assertEqual([h['id'] for h in match], [vid])
                    self.assertEqual(match[0]['years'], list(range(first, last + 1)))
                    self.assertEqual([g['code'] for g in match[0]['generations']], [code])
                    for year in [first - 1, last + 1]:
                        self.assertFalse(resolve_ymm(self.graph, f'{year} {model} {code}')[1])
        _, hits = resolve_ymm(self.graph, '2004 Daihatsu Mira Gino', market='JP')
        self.assertEqual({g['code'] for g in hits[0]['generations']},
                         {'L700S', 'L710S', 'L650S', 'L660S'})
        for code, drive in [('L700S', 'fwd'), ('L710S', '4wd'),
                            ('L650S', 'fwd'), ('L660S', '4wd')]:
            _, hits = resolve_ymm(self.graph, f'2004 Mira Gino {code}', market='JP')
            self.assertEqual(hits[0]['generations'][0]['traits'], [drive])
        for model, vid in [('Suzuki Wagon R', 'FRS-V-0316'), ('Daihatsu Mira', 'FRS-V-0329')]:
            self.assertEqual(resolve_ymm(self.graph, model, market='JP')[1][0]['id'], vid)
        self.assertFalse(resolve_ymm(self.graph, 'Daihatsu Mira Gino 1000')[1])

    def test_genesis_coupe_by_market(self):
        for market, first, last_original, first_facelift in [
            ('KR', 2008, 2011, 2011),
            ('US', 2010, 2012, 2013),
            ('CA', 2010, 2012, 2013),
        ]:
            with self.subTest(market=market):
                _, hits = resolve_ymm(self.graph, 'Hyundai Genesis Coupe', market=market)
                # A search without a year also returns the newer Genesis GV80 Coupe.
                self.assertEqual(hits[0]['id'], 'FRS-V-0147')
                self.assertEqual(hits[0]['years'], list(range(first, 2017)))
                for year in range(2007, 2018):
                    for badge, expected in [
                        ('Genesis Coupe', first <= year <= 2016),
                        ('Gen Coupe', first <= year <= 2016),
                        ('BK1', first <= year <= last_original),
                        ('BK2', first_facelift <= year <= 2016),
                        ('200 Turbo', market == 'KR' and first <= year <= 2016),
                        ('380 GT', market == 'KR' and first <= year <= 2016),
                        ('380 Turbo', False),
                        ('200 GT', False),
                    ]:
                        q = f'{year} Hyundai {badge}'
                        _, hits = resolve_ymm(self.graph, q, market=market)
                        self.assertEqual([h['id'] for h in hits], ['FRS-V-0147'] if expected else [], q)
        _, hits = resolve_ymm(self.graph, '2011 Genesis Coupe', market='KR')
        self.assertEqual({g['code'] for g in hits[0]['generations']}, {'BK1', 'BK2'})
        for q, badge in [('2009 BK1 200Turbo', '200 Turbo'), ('2012 BK2 380GT', '380 GT')]:
            _, hits = resolve_ymm(self.graph, q, market='KR')
            self.assertEqual([h['id'] for h in hits], ['FRS-V-0147'])
            self.assertEqual(len(hits[0]['generations']), 1)
            self.assertIn(badge, hits[0]['generations'][0]['aliases'])
        _, hits = resolve_ymm(self.graph, '2009 Genesis Coupe')
        self.assertEqual(hits[0]['markets'], ['KR'])
        _, hits = resolve_ymm(self.graph, '2009 Genesis Coupe', market='JP')
        self.assertFalse(hits)

    def test_datsun_s30_years_and_badges(self):
        for market, model, first, last in [
            ('US', '240Z', 1970, 1973),
            ('AU', '240Z', 1970, 1974),
            ('US', '260Z', 1974, 1974),
            ('AU', '260Z', 1974, 1978),
            ('US', '280Z', 1975, 1978),
        ]:
            with self.subTest(market=market, model=model):
                _, hits = resolve_ymm(self.graph, f'Datsun {model}', market=market)
                self.assertEqual([h['name'] for h in hits], [model])
                self.assertEqual(hits[0]['years'], list(range(first, last + 1)))
                for year in (first - 1, first, last, last + 1):
                    _, hits = resolve_ymm(self.graph, f'{year} {model}', market=market)
                    expected = [model] if first <= year <= last else []
                    self.assertEqual([h['name'] for h in hits], expected)
        for market, query, expected in [
            ('US', '74 S30', {'260Z'}),
            ('AU', '1974 S30', {'240Z', '260Z'}),
            ('AU', '75 Datsun S30', {'260Z'}),
            ('US', '1975 S30', {'280Z'}),
            ('AU', '1975 Datsun 280Z', set()),
            ('US', '1978 280 Z', {'280Z'}),
            ('US', '1978 280ZX', set()),
            ('US', '1979 Datsun 280Z', set()),
            ('US', '1979 S130', {'280ZX'}),
            ('US', '1981 Datsun 280ZX', {'280ZX'}),
            ('CA', '1982 S130', {'280ZX'}),
        ]:
            with self.subTest(market=market, query=query):
                _, hits = resolve_ymm(self.graph, query, market=market)
                self.assertEqual({h['name'] for h in hits}, expected)

    def test_japanese_grades_and_model_boundaries(self):
        for market, query, make, model, first, last in [
            ('JP', 'Alfa Romeo 145 Quadrifoglio E-930A5', 'Alfa Romeo', '145', 1996, 1998),
            ('JP', 'Alfa Romeo 145 GF-930A534', 'Alfa Romeo', '145', 1999, 2001),
            ('JP', 'Alfa Romeo 155 2.5 V6 E-167A1E', 'Alfa Romeo', '155', 1995, 1998),
            ('JP', '155 2.0 Twin Spark 16V 167A2G', 'Alfa Romeo', '155', 1995, 1998),
            ('JP', '156 E-932A2 2.0 Twin Spark', 'Alfa Romeo', '156', 1998, 1999),
            ('JP', '156 GF-932A1 2.5 V6 24V', 'Alfa Romeo', '156', 1999, 2002),
            ('JP', 'GTV E-916C1 3.0 V6 24V', 'Alfa Romeo', 'GTV', 1997, 1999),
            ('JP', 'Mazda Lantis Type R E-CBAEP', 'Mazda', 'Lantis', 1993, 1997),
            ('US', 'Toyota Celica', 'Toyota', 'Celica', 1976, 2005),
            ('CA', 'Toyota Celica', 'Toyota', 'Celica', 1976, 2005),
            ('JP', 'Toyota Celica', 'Toyota', 'Celica', 1976, 2006),
            ('JP', 'ST202 SS-II', 'Toyota', 'Celica', 1993, 1999),
            ('JP', 'Celica GT-Four', 'Toyota', 'Celica', 1986, 1999),
            ('US', 'Celica All-Trac', 'Toyota', 'Celica', 1988, 1993),
            ('CA', 'Celica Turbo 4WD', 'Toyota', 'Celica', 1988, 1993),
            ('JP', 'Toyota Celica ZZT231 SS-II', 'Toyota', 'Celica', 1999, 2006),
            ('US', 'Celica GT ZZT230', 'Toyota', 'Celica', 2000, 2005),
            ('CA', 'Celica GT-S ZZT231', 'Toyota', 'Celica', 2000, 2005),
            ('US', 'ZZT231', 'Toyota', 'Celica', 2000, 2005),
            ('CA', 'ZZT231', 'Toyota', 'Celica', 2000, 2005),
            ('JP', 'Alfa Romeo 156', 'Alfa Romeo', '156', 1998, 2006),
            ('MX', 'Alfa Romeo 156', 'Alfa Romeo', '156', 1997, 2007),
            ('JP', 'Alfa Romeo GTV', 'Alfa Romeo', 'GTV', 1996, 2006),
            ('UK', 'Alfa Romeo GTV', 'Alfa Romeo', 'GTV', 1995, 2005),
            ('US', 'Hino 155', 'Hino', '155', 2012, 2020),
        ]:
            with self.subTest(market=market, query=query):
                _, hits = resolve_ymm(self.graph, query, market=market)
                self.assertTrue(hits)
                self.assertEqual((hits[0]['make']['name'], hits[0]['name']), (make, model))
                self.assertEqual(hits[0]['years'], list(range(first, last + 1)))
        for market, query, model in [
            ('US', '2006 Toyota Celica', 'Celica'),
            ('CA', '2006 Toyota Celica', 'Celica'),
            ('JP', '2006 Celica GT-Four', 'Celica'),
            ('JP', '2006 ST205', 'Celica'),
            ('JP', '1998 Celica ZZT231 SS-II', 'Celica'),
            ('US', '1986 All-Trac', 'Celica'),
            ('US', '1989 ST185', 'Celica'),
            ('JP', '1992 All-Trac', 'Celica'),
            ('JP', '2001 ST202', 'Celica'),
            ('US', '2005 Celica GT-S ZZT230', 'Celica'),
            ('US', '2005 SS-II', 'Celica'),
            ('UK', '2006 Alfa Romeo GTV', 'GTV'),
            ('JP', '1995 GTV', 'GTV'),
            ('JP', '2001 GTV E-916C1', 'GTV'),
            ('JP', '1999 E-930A5', '145'),
            ('JP', '2001 E-932A2', '156'),
            ('JP', '1996 155 2.5 Twin Spark', '155'),
            ('JP', '1998 Lantis', 'Lantis'),
            ('US', '1995 Mazda Lantis', 'Lantis'),
        ]:
            with self.subTest(market=market, query=query):
                _, hits = resolve_ymm(self.graph, query, market=market)
                self.assertNotIn(model, [v['name'] for v in hits])

    def test_japanese_roadster_launch(self):
        for query in ('1998 Miata', '1998 Mazda Roadster NB6C', '1998 MX-5 NB8C'):
            with self.subTest(query=query):
                year, hits = resolve_ymm(self.graph, query)
                self.assertEqual(year, 1998)
                self.assertEqual(hits[0]['id'], 'FRS-V-0004')
                self.assertEqual(hits[0]['markets'], ['JP'])
                self.assertEqual([g['code'] for g in hits[0]['generations']], ['NB'])
                for market in ('US', 'CA', 'MX', 'EU', 'UK'):
                    _, hits = resolve_ymm(self.graph, query, market=market)
                    self.assertNotIn('FRS-V-0004', [v['id'] for v in hits])
        for year, code in [(1997, 'NA'), (1999, 'NB')]:
            _, hits = resolve_ymm(self.graph, f'{year} Miata', market='US')
            self.assertEqual([g['code'] for g in hits[0]['generations']], [code])

    def test_type_r_chassis_by_market(self):
        def matches(market, query):
            _, hits = resolve_ymm(self.graph, query, market=market)
            return [g['code'] for v in hits if v['id'] == 'FRS-V-0060' for g in v['generations']]

        for market, query, codes in [
            ('JP', '2001 Civic Type R', ['EK9', 'EP3']),
            ('UK', '2001 Civic Type R', ['EP3']),
            ('JP', '2005 Honda Civic Type R EP3', ['EP3']),
            ('EU', '2007 Honda Civic Type R', ['FN2']),
            ('JP', '2007 Civic Type R', ['FD2']),
            ('JP', '2009 Civic Type R', ['FD2', 'FN2']),
            ('JP', '2010 Civic Type R Euro', ['FN2']),
            ('UK', '2011 FN2', ['FN2']),
            ('JP', '2015 FK2', ['FK2']),
            ('EU', '2016 Civic Type R', ['FK2']),
            ('US', '2017 FK8', ['FK8']),
            ('US', '2023 FL5', ['FL5']),
        ]:
            with self.subTest(market=market, query=query):
                self.assertEqual(matches(market, query), codes)
        for market, query in [
            ('US', '1999 EK9'), ('US', '2003 EP3'), ('CA', '2009 Civic Type R'),
            ('UK', '2003 EK9'), ('JP', '2006 Civic Type R'), ('JP', '2007 FN2'),
            ('UK', '2009 FD2'), ('UK', '2010 Civic Type R Euro'), ('JP', '2011 FD2'),
            ('JP', '2011 FN2'), ('UK', '2012 FN2'), ('UK', '2015 FK8'),
            ('US', '2016 FK2'), ('CA', '2016 Civic Type R'), ('JP', '2017 FL5'),
        ]:
            with self.subTest(market=market, query=query):
                self.assertFalse(matches(market, query))
        _, hits = resolve_ymm(self.graph, '2003 Civic Si EP3', market='US')
        self.assertEqual(hits[0]['name'], 'Civic Si')

    def test_first_generation_mini_chassis_and_japanese_supra_years(self):
        for market, query, model in [
            ('UK', '2001 Mini One R50', 'One'),
            ('UK', '2001 Mini Cooper R50', 'Cooper'),
            ('UK', '2002 R53', 'Cooper'),
            ('US', '2002 Mini Cooper S', 'Cooper'),
            ('US', '2005 Mini R52', 'Cooper'),
            ('UK', '2004 R52 Cooper S', 'Cooper'),
            ('US', '2012 R56 Cooper S', 'Cooper'),
            ('US', '2015 F56 Cooper S', 'Cooper'),
            ('US', '2025 Mini Cooper S', 'Cooper'),
            ('UK', '1996 JZA80', 'Supra'),
            ('US', '1998 JZA80', 'Supra'),
            ('UK', '2008 R52 One', 'One'),
            ('UK', '2008 R52 Cooper S', 'Cooper'),
            ('JP', '1993 JZA80', 'Supra'),
            ('JP', '2002 MK4 Supra', 'Supra'),
        ]:
            with self.subTest(market=market, query=query):
                _, hits = resolve_ymm(self.graph, query, market=market)
                self.assertTrue(hits)
                self.assertEqual(hits[0]['name'], model)
        for market, query, model in [
            ('UK', '2001 R53', 'Cooper'),
            ('UK', '2001 Mini Cooper S', 'Cooper'),
            ('UK', '2001 Mini R56', 'Cooper'),
            ('UK', '2001 Mini F56', 'Cooper'),
            ('UK', '2003 R50 Cooper S', 'Cooper'),
            ('US', '2001 Mini Cooper', 'Cooper'),
            ('CA', '2001 R50 Cooper', 'Cooper'),
            ('US', '2004 R52 Cooper', 'Cooper'),
            ('UK', '1997 JZA80', 'Supra'),
            ('CA', '1997 Toyota Supra', 'Supra'),
            ('US', '1999 JZA80', 'Supra'),
            ('US', '2002 Toyota Supra', 'Supra'),
            ('UK', '2002 JZA80', 'Supra'),
            ('UK', '2003 R52', 'Cooper'),
            ('UK', '2007 Mini One R50', 'One'),
            ('UK', '2009 R52', 'Cooper'),
            ('US', '2005 Mini One', 'One'),
            ('JP', '1992 A80', 'Supra'),
            ('JP', '2020 MK4 Supra', 'Supra'),
        ]:
            with self.subTest(market=market, query=query):
                _, hits = resolve_ymm(self.graph, query, market=market)
                self.assertNotIn(model, {v['name'] for v in hits})

    def test_first_mini_one_transmissions(self):
        hatch = resolve_ymm(self.graph, '2005 Mini One R50', market='UK')[1][0]
        cabrio = resolve_ymm(self.graph, '2005 Mini One R52', market='UK')[1][0]
        self.assertEqual([g['code'] for g in hatch['generations']], ['R50'])
        self.assertEqual([g['code'] for g in cabrio['generations']], ['R52'])
        self.assertTrue({'cvt', 'automatic'} <= set(hatch['generations'][0]['traits']))
        self.assertNotIn('cvt', cabrio['generations'][0]['traits'])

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

        year, hits = resolve_ymm(self.graph, '1998 miata', market='US')
        self.assertEqual(year, 1998)
        self.assertEqual(hits, [])  # No 1998 US Miata

        year, hits = resolve_ymm(self.graph, '1999 silvia')
        self.assertEqual(year, 1999)
        self.assertEqual(hits[0]['id'], 'FRS-V-0008')

    def test_canonical_brands(self):
        self.assertEqual(resolve_brand(self.graph, 'dorman help')[0]['name'], 'Dorman')
        for line in ('HELP', 'OE Solutions', 'HD Solutions', 'First Stop', 'Autograde',
                     'Champ', 'Conduct-Tite', 'Premium', 'TECHoice'):
            label = 'Dorman - ' + line
            brand = resolve_brand(self.graph, label)[0]
            self.assertEqual(brand['id'], 'FRS-B-0009')
            self.assertIn(label, brand['synonyms'])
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
                        'name': 'Example EV Motors',
                        'official_name': 'Example EV Motors Inc.',
                        'roles': ['vehicle_make', 'part_brand'],
                        'synonyms': ['Example EV Motors OEM'],
                        'sub_brands': [],
                        'notes': 'Electric performance marque.',
                    },
                    {
                        'op': 'add_vehicle',
                        'make_id': '$last_brand',
                        'name': 'Example EV 2',
                        'synonyms': ['EXEV2'],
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

    def test_race_classes_and_kit_cars(self):
        race = [v for v in self.graph['vehicles'] if v['make']['name'] == 'Race Car']
        others = [y for v in self.graph['vehicles'] if v['make']['name'] != 'Race Car' for y in v['years']]
        every_year = list(range(min(others), max(others) + 1))
        self.assertGreaterEqual(len(race), 30)
        for v in race:
            self.assertEqual(v['years'], every_year, v['name'])
            self.assertEqual(v['markets'], ['TRACK'], v['name'])
            self.assertTrue(v['id'] in self.graph['wiki'] or v['id'] in self.graph['maker'], v['name'])

        for query, expected in [
            ('1985 sprint car', ('Race Car', 'Sprint Car')),
            ('2024 imca modified', ('Race Car', 'Dirt Modified')),
            ('big block modified', ('Race Car', 'Northeast Dirt Modified')),
            ('jr dragster', ('Race Car', 'Junior Dragster')),
            ('class 11', ('Race Car', 'Class 11 Beetle')),
            ('exocet', ('Exomotive', 'Exocet')),
            ('2020 caterham 7', ('Caterham', 'Seven')),
            ('1965 lotus seven', ('Lotus', 'Seven')),
            ('ffr 818', ('Factory Five', '818')),
            ('2015 mk4 roadster', ('Factory Five', 'Mk1-Mk5 Roadster')),
            ('df goblin', ('DF Kit Car', 'Goblin')),
            # Street cars keep first place on shared words
            ('2009 gtr', ('Nissan', 'GT-R')),
            ('2015 evolution', ('Mitsubishi', 'Evo')),
            ('2023 gt3 cup', ('Porsche', '911 GT3 Cup')),
        ]:
            _, hits = resolve_ymm(self.graph, query)
            self.assertTrue(hits, f'Missing match for {query!r}')
            self.assertEqual((hits[0]['make']['name'], hits[0]['name']), expected, query)
        self.assertEqual(resolve_ymm(self.graph, '2009 exocet')[1], [])

        sprint = resolve_ymm(self.graph, 'sprint car', market='TRACK')[1][0]
        inc, exc, _, _ = evaluate_parts(self.graph, sprint, 2024)
        self.assertIn('FRS-T-0147', {x['term_id'] for x in inc})   # Roll Cage
        self.assertIn('FRS-T-0156', {x['term_id'] for x in inc})   # Spark Plugs
        self.assertIn('FRS-T-10998', {x['term_id'] for x in exc})  # Passenger Dash Airbags excluded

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
            'data/crosswalks/maker-vehicles.json',
        ):
            doc = json.loads((root / rel).read_text(encoding='utf-8'))
            expected = {
                'data/brands.json': '2026.12.18',
                'data/attributes.json': '2026.12.21',
                'data/term-attributes.json': '2026.12.21',
            }.get(rel, '2026.12.07')
            self.assertEqual(doc.get('version'), expected, rel)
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
