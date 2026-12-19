"""Regression tests for the unified vehicle, brand, attribute, and applicability graph.
Run with: python3 scripts/test_graph.py"""
import unittest

from query_graph import evaluate_parts, load_graph, part_summary, resolve_brand, resolve_ymm


class UnifiedGraphTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = load_graph()

    def test_japanese_grade_chassis_and_market(self):
        for number, query in (
            (2, '2014 Subaru WRX S4'),
            (2, '2020 Subaru WRX VAG S4'),
            (2, '2019 WRX S4 STI Sport EyeSight'),
            (2, '2014 WRX S4 2.0GT EyeSight'),
            (3, '2014 WRX STI VAB Type S'),
            (3, '2015 VAB S207'),
            (3, '2015 Subaru WRX STI S207 NBR Challenge Package Yellow Edition'),
            (3, '2017 VAB S208 NBR Challenge Package Carbon Trunk Lip'),
            (3, '2018 WRX STI Type RA-R'),
            (3, '2019 Subaru WRX STI EJ20 Final Edition Full Package'),
            (4, '2016 Roadster RF NDERC S'),
            (4, '2024 Roadster RF NDERE S'),
            (4, '2015 Mazda Roadster ND5RC S'),
            (4, '2024 Mazda Roadster ND5RE S'),
            (4, '2024 Roadster ND5RC S'),
            (6, '1992 Mazda RX-7 FC3S GT Limited'),
            (6, '1990 Mazda RX-7 GT Limited Special Edition'),
            (6, '1989 RX-7 GT-X'),
            (6, '1992 Mazda RX-7 FC3S GT-R'),
            (21, '2012 Mazda RX-8 Type RS'),
            (21, '2008 RX-8 SE3P Type RS'),
            (26, '1970 Skyline GT-R KPGC10'),
            (26, '1972 Nissan Skyline Hardtop 2000GT-R'),
            (26, '1970 Hakosuka'),
            (26, '1992 R32 GT-R'),
            (47, '1998 Toyota Chaser JZX100 Tourer V Exciting Package'),
            (47, '1999 Chaser Tourer V Grand Package'),
            (47, '2000 Toyota Chaser Tourer V Limited'),
            (175, '2018 Jimny JB64W XG'),
            (175, '2025 Jimny Sierra JB74W JL'),
            (175, '2025 Suzuki Jimny Nomade FC'),
            (175, '2026 Suzuki Jimny JC74W FC'),
            (192, '2004 Swift ZC21S 1.5XS'),
            (192, '2005 Swift ZC31S Sport'),
            (192, '2011 Suzuki Swift Sport ZC32S'),
            (192, '2017 Swift ZC13S RSt'),
            (192, '2018 Swift ZC33S Sport'),
            (192, '2025 Suzuki Swift Sport Final Edition'),
        ):
            with self.subTest(query=query):
                year, hits = resolve_ymm(self.graph, query, market='JP')
                self.assertEqual([v['id'] for v in hits], [f'FRS-V-{number:04d}'])
                self.assertEqual(hits[0]['years'], [year])
                self.assertEqual(hits[0]['markets'], ['JP'])
                self.assertEqual(resolve_ymm(self.graph, query, market='US')[1], [])

    def test_japanese_grade_boundary_rejections(self):
        for query in (
            '2015 Roadster RF', '2025 Roadster RF NDERC',
            '2023 Roadster RF NDERE', '2024 Roadster RF ND5RE S',
            '2018 Swift+ RSt', '2025 Swift+ Sport',
            '2025 Eunos Roadster ND5RE S', '2021 Swift+',
            '2025 Swift ZCEDS Sport', '2017 Swift ZCEDS ZC33S',
            '2026 Jimny Samurai JB64W', '2018 Subaru WRX Premium VAG S4',
            '2018 Subaru WRX TR S4', '2018 Subaru Impreza WRX STI VAB Type RA-R',
            '2013 WRX S4', '2018 WRX VAB S4',
            '2014 WRX STI S207', '2015 VAB S208',
            '2017 S208 NBR Challenge Package Yellow Edition', '2019 Subaru WRX STI S207',
            '2021 WRX STI VAB', '2025 Mazda Roadster ND5RC',
            '2023 Mazda Roadster ND5RE', '1988 Mazda RX-7 FC3S GT-X',
            '1991 Mazda RX-7 FC3C GT-R', '1993 RX-7 FC3S',
            '2013 RX-8 Type RS', '2007 RX-8 Type RS',
            '1969 Skyline GT-R KPGC10', '1970 R32 GT-R',
            '1993 Skyline GT-R KPGC10', '1993 Chaser JZX100',
            '1998 Chaser JZX90', '1998 Chaser Tourer V Grand Package',
            '1999 Chaser Tourer V Exciting Package', '2024 Jimny Nomade',
            '2025 Jimny Sierra JC74W', '2025 Jimny JB74W FC',
            '2017 Jimny JB64W', '2016 Swift Sport ZC33S',
            '2018 Swift Sport ZC32S', '2018 Swift ZC33S RSt',
            '2021 Swift RSt', '2024 Swift Sport Final Edition',
        ):
            with self.subTest(query=query):
                self.assertEqual(resolve_ymm(self.graph, query, market='JP')[1], [])

    def test_japanese_grade_traits_and_transition_months(self):
        for market, query, required, absent in (
            ('JP', '2014 Subaru WRX S4', {'cvt'}, {'manual'}),
            ('JP', '2014 Subaru WRX STI VAB', {'manual'}, {'cvt'}),
            ('US', '2015 Subaru WRX', {'manual', 'cvt'}, set()),
            ('US', '2021 Subaru WRX STI VAB', {'manual'}, {'cvt'}),
            ('JP', '2016 Roadster RF NDERC S', {'manual', 'automatic'}, set()),
            ('JP', '2016 Mazda Roadster ND5RC', {'automatic', 'manual'}, set()),
            ('JP', '2024 Mazda Roadster ND5RE', {'automatic', 'manual'}, set()),
            ('CA', '2005 Suzuki Swift+', {'manual', 'automatic'}, {'hybrid', 'turbocharged'}),
            ('JP', '2024 Mazda Roadster ND5RE S', {'manual'}, {'automatic'}),
            ('JP', '1992 Mazda RX-7 GT-X', {'manual', 'automatic', 'turbocharged'}, set()),
            ('JP', '2012 Mazda RX-8 Type RS', {'manual'}, {'automatic'}),
            ('JP', '1970 Nissan Skyline GT-R', {'rear_drum', 'rwd'}, {'awd', 'rear_disc', 'turbocharged'}),
            ('JP', '1992 Nissan Skyline GT-R', {'rear_disc', 'awd', 'turbocharged'}, {'rwd', 'rear_drum'}),
            ('JP', '1998 Chaser Tourer V Exciting Package', {'turbocharged', 'manual', 'automatic'}, {'naturally_aspirated'}),
            ('JP', '2001 Chaser Tourer V Limited', {'turbocharged', 'automatic'}, {'naturally_aspirated', 'manual'}),
            ('JP', '2025 Suzuki Jimny Nomade', {'naturally_aspirated'}, {'turbocharged', 'leaf_spring'}),
            ('JP', '2025 Jimny JB64W', {'turbocharged'}, {'naturally_aspirated', 'leaf_spring'}),
            ('JP', '2016 Suzuki Swift Sport', {'cvt', 'manual'}, {'turbocharged'}),
            ('JP', '2018 Swift RSt', {'automatic', 'turbocharged'}, {'manual', 'cvt', 'hybrid'}),
        ):
            with self.subTest(market=market, query=query):
                year, hits = resolve_ymm(self.graph, query, market=market)
                _, _, traits, _ = evaluate_parts(self.graph, hits[0], year)
                self.assertTrue(required <= set(traits))
                self.assertFalse(absent & set(traits))
        self.assertTrue(resolve_ymm(self.graph, '1991 Eunos Roadster', market='JP')[1])
        for year in (2004, 2012):
            self.assertEqual(resolve_ymm(self.graph, f'{year} Swift+', market='CA')[1], [])
        for query in ('2024 Roadster ND5RC S', '2024 Roadster ND5RE S',
                      '1996 Chaser JZX90 Tourer V', '1996 Chaser JZX100 Tourer V'):
            with self.subTest(query=query):
                self.assertTrue(resolve_ymm(self.graph, query, market='JP')[1])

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

    def test_stealth_drivetrains_and_trim_dates(self):
        _, fwd = resolve_ymm(self.graph, '1994 Dodge Stealth RT Luxury', market='US')
        _, turbo = resolve_ymm(self.graph, '95 Stealth R/T Turbo AWD', market='US')
        self.assertEqual([v['name'] for v in fwd], ['Stealth'])
        self.assertEqual([v['name'] for v in turbo], ['Stealth R/T Turbo'])
        self.assertIn(1994, fwd[0]['years'])
        for row, required, forbidden in [
            (fwd[0], {'fwd', 'naturally_aspirated'}, {'awd', 'turbocharged'}),
            (turbo[0], {'awd', 'turbocharged', 'manual'}, {'fwd', 'naturally_aspirated', 'automatic'}),
        ]:
            full = self.graph['vehicles_by_id'][row['id']]
            self.assertEqual(full['years'], list(range(1991, 1997)))
            self.assertTrue(required.issubset(row['traits']))
            self.assertTrue(forbidden.isdisjoint(row['traits']))
        for query in ('1993 Stealth RT Luxury', '1995 Stealth RT Luxury', '1994 Stealth ES',
                      '1990 Stealth', '1997 Stealth'):
            self.assertEqual(resolve_ymm(self.graph, query, market='US')[1], [], query)

    def test_pt_cruiser_engines_and_body_dates(self):
        self.assertEqual(resolve_brand(self.graph, 'Chrysler')[0]['name'], 'Chrysler')
        self.assertEqual(resolve_brand(self.graph, 'Mopar')[0]['name'], 'Mopar')
        _, rows = resolve_ymm(self.graph, '2004 Chrysler PT Cruiser', market='US')
        models = {v['name']: self.graph['vehicles_by_id'][v['id']] for v in rows}
        self.assertEqual(set(models), {'PT Cruiser', 'PT Cruiser GT', 'PT Cruiser Turbo'})
        ordinary, gt, turbo = (models[k] for k in ('PT Cruiser', 'PT Cruiser GT', 'PT Cruiser Turbo'))
        self.assertEqual(gt['years'], list(range(2003, 2008)))
        self.assertEqual(turbo['years'], list(range(2004, 2010)))
        for model in (gt, turbo):
            self.assertIn('turbocharged', model['traits'])
            self.assertNotIn('naturally_aspirated', model['traits'])
        self.assertIn('manual', gt['traits'])
        self.assertNotIn('manual', turbo['traits'])
        self.assertIn('automatic', turbo['traits'])
        for year in range(2001, 2011):
            traits = evaluate_parts(self.graph, ordinary, year)[2]
            self.assertNotIn('turbocharged', traits)
            self.assertEqual('manual' in traits, year < 2010, year)
        for query in ('2002 PT Cruiser GT', '2008 PT Cruiser GT', '2010 PT Cruiser Turbo',
                      '2004 PT Cruiser Convertible', '2009 PT Cruiser Convertible',
                      '2004 PT Cruiser 180 hp manual', '2010 PT Cruiser manual'):
            self.assertEqual(resolve_ymm(self.graph, query, market='US')[1], [], query)
        for query, model in [('05 PT GT Convertible', gt), ('2008 PT Cruiser Convertible 180 hp', turbo),
                             ('2010 PT Cruiser Classic', ordinary)]:
            _, hits = resolve_ymm(self.graph, query, market='US')
            self.assertEqual([v['id'] for v in hits], [model['id']])

    def test_solara_name_and_regional_boundaries(self):
        for market in ('US', 'CA'):
            for query in ('1999 Toyota Solara', '2008 Toyota Camry Solara'):
                _, rows = resolve_ymm(self.graph, query, market=market)
                self.assertEqual(rows[0]['name'], 'Solara')
                coupe = self.graph['vehicles_by_id'][rows[0]['id']]
                self.assertEqual(coupe['years'], list(range(1999, 2009)))
                self.assertIn('fwd', coupe['traits'])
            for year in range(2000, 2009):
                _, rows = resolve_ymm(self.graph, f'{year} Toyota Camry Solara Convertible', market=market)
                self.assertEqual([v['name'] for v in rows], ['Solara Convertible'])
                self.assertIn('automatic', rows[0]['traits'])
                self.assertNotIn('manual', rows[0]['traits'])
            for query in ('1998 Solara', '1999 Solara Convertible', '2009 Solara'):
                self.assertEqual(resolve_ymm(self.graph, query, market=market)[1], [])
        for query in ('1996 Stealth', '2008 Solara', '2001 PT Cruiser'):
            self.assertEqual(resolve_ymm(self.graph, query, market='JP')[1], [])

    def test_japan_model_years_and_markets(self):
        for make, name, start, end in [
            ('Honda', 'Domani', 1992, 2000),
            ('Honda', 'Orthia', 1996, 2002),
            ('Honda', 'Edix', 2004, 2009),
            ('Honda', 'Torneo', 1997, 2002),
            ('Honda', 'Torneo Euro R', 2000, 2002),
            ('Honda', 'Stream', 2000, 2014),
            ('Nissan', 'Skyline Crossover', 2009, 2016),
            ('Mitsubishi', 'Proudia', 2000, 2016),
        ]:
            query = f'{make} {name}'
            _, hits = resolve_ymm(self.graph, query, market='JP')
            row = hits[0]
            self.assertEqual((row['make']['name'], row['name']), (make, name))
            self.assertEqual(row['markets'], ['JP'])
            years = set(range(start, end + 1))
            if name == 'Proudia':
                years.difference_update(range(2002, 2012))
            self.assertEqual(row['years'], sorted(years))
            for year in range(start - 1, end + 2):
                _, rows = resolve_ymm(self.graph, f'{year} {query}', market='JP')
                if year in years:
                    self.assertEqual(rows[0]['id'], row['id'], (query, year))
                else:
                    self.assertEqual(rows, [], (query, year))

    def test_honda_model_changes_and_shared_codes(self):
        for query, expected in [
            ('1994 Domani MA7', 'Domani'), ('1997 Honda MB4', 'Domani'),
            ('1999 Orthia EL1', 'Orthia'), ('02 Orthia EL3', 'Orthia'),
            ('06 Edix 17X', 'Edix'), ('06 Edix 24S', 'Edix'),
            ('1999 Torneo CF4 SiRT', 'Torneo'), ('00 Torneo CL3', 'Torneo'),
            ('2000 Honda CL1', 'Torneo Euro R'), ('2002 Torneo H22A', 'Torneo Euro R'),
            ('2001 Honda RN4', 'Stream'), ('03 Stream K20B', 'Stream'),
            ('2006 Honda RN1', 'Stream'), ('2006 Subaru RN1', 'Stella'),
            ('06 Honda RN6', 'Stream'), ('14 Honda RN9', 'Stream'),
        ]:
            _, hits = resolve_ymm(self.graph, query, market='JP')
            self.assertEqual([r['name'] for r in hits], [expected], query)
        _, both = resolve_ymm(self.graph, '2006 RN1', market='JP')
        self.assertEqual({r['name'] for r in both}, {'Stella', 'Stream'})
        self.assertEqual(resolve_ymm(self.graph, '1999 MB4', market='CA')[1][0]['name'], 'EL')
        for query in ('1993 Domani MA7', '1996 Honda MB4', '1998 Domani MA5', '00 Orthia EL1',
                      '2005 Edix 24S', '2007 Edix 17X', '1999 Torneo CL3', '1999 Torneo CL1',
                      '2001 Torneo SiRT', '1999 Honda Torneo CF4 SiR manual', '2000 Stream RN4', '2002 Stream RN5', '2005 Honda RN6',
                      '2007 Stream RN1'):
            self.assertEqual(resolve_ymm(self.graph, query, market='JP')[1], [], query)

    def test_japan_drivetrains_and_body_types(self):
        for query, name, required, forbidden in [
            ('2001 Torneo Euro R', 'Torneo Euro R', {'manual', 'fwd'}, {'automatic', 'awd'}),
            ('2001 Proudia S33A', 'Proudia', {'fwd'}, {'rwd', 'awd'}),
            ('2012 Mitsubishi Proudia', 'Proudia', {'rwd', 'awd'}, {'fwd'}),
            ('2016 Proudia 370 4WD', 'Proudia', {'awd'}, {'fwd'}),
            ('2010 Nissan NJ50', 'Skyline Crossover', {'light_truck', 'awd'}, {'car'}),
        ]:
            year, hits = resolve_ymm(self.graph, query, market='JP')
            self.assertEqual([v['name'] for v in hits], [name], query)
            traits = evaluate_parts(self.graph, hits[0], year)[2]
            self.assertTrue(required.issubset(traits), query)
            self.assertTrue(forbidden.isdisjoint(traits), query)
        self.assertEqual(resolve_ymm(self.graph, '2010 Nissan Skyline', market='JP')[1][0]['name'], 'Skyline')
        for query in ('2000 Proudia 370VIP', '2014 Proudia S32A', '2008 Skyline Crossover',
                      '2017 Skyline Crossover NJ50', '2010 Skyline 370GT', '2010 Skyline FOUR'):
            self.assertEqual(resolve_ymm(self.graph, query, market='JP')[1], [], query)

    def test_japan_chassis_traits(self):
        for query, code, required, forbidden in [
            ('1999 Honda Domani 16X', 'MB4 16X', {'fwd', 'cvt'}, {'awd', 'manual'}),
            ('2001 Orthia EL3 5MT', 'EL3 5MT', {'manual', 'awd'}, {'automatic', 'fwd'}),
            ('2006 Edix 24S', 'BE8', {'automatic', 'fwd'}, {'awd'}),
            ('1999 Torneo SiR', 'CF4', {'automatic', 'fwd'}, {'manual', 'awd'}),
            ('1999 Torneo SiRT', 'CF4 SiRT', {'manual', 'fwd'}, {'automatic', 'awd'}),
            ('2001 Torneo CF5', 'CF5', {'automatic', 'awd'}, {'manual', 'fwd'}),
            ('2003 Stream K20B', 'RN5', {'cvt', 'fwd'}, {'awd'}),
            ('2007 Stream RN9', 'RN9', {'automatic', 'awd'}, {'cvt', 'fwd'}),
            ('2012 Mitsubishi BY51', 'BY51', {'rwd'}, {'fwd', 'awd'}),
            ('2012 Proudia 370 VIP', 'BKY51', {'rwd'}, {'fwd', 'awd'}),
            ('2016 Proudia 370 4WD', 'BKNY51', {'awd'}, {'rwd', 'fwd'}),
            ('2010 Nissan J50', 'J50', {'rwd'}, {'awd'}),
            ('2010 Nissan NJ50', 'NJ50', {'awd'}, {'rwd'}),
        ]:
            year, hits = resolve_ymm(self.graph, query, market='JP')
            self.assertEqual(len(hits), 1, query)
            car = hits[0]
            group, = [g for g in car['generations'] if g['code'] == code and year in g['years']]
            traits = set(car['traits']) | set(group['traits'])
            self.assertTrue(required.issubset(traits), query)
            self.assertTrue(forbidden.isdisjoint(traits), query)

    def test_classic_models_by_year_and_market(self):
        for i, (make, name, market, start, end) in enumerate([
            ('Jeep', 'CJ-2A', 'US', 1945, 1949),
            ('Jeep', 'CJ-3A', 'US', 1949, 1953),
            ('Jeep', 'CJ-3B', 'US', 1953, 1968),
            ('MG', 'MGA Twin Cam', 'UK', 1958, 1960),
            ('Jaguar', 'Mark 2', 'UK', 1959, 1967),
            ('Jaguar', 'Mark X', 'UK', 1961, 1966),
            ('Triumph', 'GT6', 'UK', 1966, 1973),
            ('Fiat', '124 Sport Spider', 'EU', 1966, 1974),
            ('BMW', '3.0 S', 'EU', 1971, 1977),
            ('BMW', '3.0 Si', 'EU', 1971, 1977),
            ('BMW', '3.0 CS', 'EU', 1971, 1975),
            ('BMW', '3.0 CSi', 'EU', 1971, 1975),
            ('Lotus', 'Elite', 'UK', 1974, 1982),
            ('Ford', 'Fiesta Mk1', 'EU', 1976, 1983),
        ], start=430):
            vid = f'FRS-V-{i:04d}'
            for yr in range(start, end + 1):
                q = f'{yr} {make} {name}'
                year, hits = resolve_ymm(self.graph, q, market=market)
                self.assertEqual(year, yr, q)
                self.assertEqual([v['id'] for v in hits], [vid], q)
            for yr in [start - 1, end + 1]:
                q = f'{yr} {make} {name}'
                self.assertEqual(resolve_ymm(self.graph, q, market=market)[1], [], q)
            outside = 'JP' if market == 'US' else 'US'
            self.assertEqual(resolve_ymm(self.graph, f'{start} {make} {name}', market=outside)[1], [], name)

    def test_classic_series_and_similar_names(self):
        for q, name, traits in [
            ('1949 Willys CJ2A', 'CJ-2A', {'4wd', 'light_truck'}),
            ('1949 Jeep CJ3A', 'CJ-3A', {'4wd', 'light_truck'}),
            ('1953 Jeep CJ3B', 'CJ-3B', {'4wd', 'light_truck'}),
            ('1958 MGA DOHC', 'MGA Twin Cam', {'rear_disc'}),
            ('1959 Jaguar Mk II', 'Mark 2', {'rear_disc'}),
            ('1961 Jaguar Mk X', 'Mark X', {'rear_disc'}),
            ('1968 Triumph GT 6', 'GT6', {'manual'}),
            ('1967 Fiat 124 Spider', '124 Sport Spider', {'rear_disc'}),
            ('1977 BMW 3.0S', '3.0 S', {'rwd'}),
            ('1977 BMW 3.0Si', '3.0 Si', {'rwd'}),
            ('1975 BMW E9 3.0CS', '3.0 CS', {'rwd'}),
            ('1975 BMW E9 3.0CSi', '3.0 CSi', {'rwd'}),
            ('1981 Lotus Type 83', 'Elite', {'rwd'}),
            ('1977 Ford Fiesta', 'Fiesta Mk1', {'fwd'}),
        ]:
            year, hits = resolve_ymm(self.graph, q)
            self.assertEqual([v['name'] for v in hits], [name], q)
            self.assertTrue(traits.issubset(evaluate_parts(self.graph, hits[0], year)[2]), q)
        for query in ['1978 Lotus Type 83', '1981 Lotus Type 75', '1966 GT6 Mk2',
                      '1969 Triumph GT6 Mk3', '1972 GT6 Mk1', '1975 BMW E3 3.0CSi',
                      '1977 BMW E9 3.0Si', '1958 MG MGA Twin Cam Turbo']:
            self.assertEqual(resolve_ymm(self.graph, query)[1], [], query)
        self.assertEqual(resolve_ymm(self.graph, '2005 Mark X', market='JP')[1][0]['make']['name'], 'Toyota')

    def test_japanese_carina_engines(self):
        for vid, name, chassis, grade, first, last in [
            ('FRS-V-0444', 'Carina G Limited', 'AT171', 'Carina G Ltd', 1988, 1992),
            ('FRS-V-0445', 'Carina GT', 'AT210', 'Carina 1.6 GT', 1996, 2001),
        ]:
            for yr in range(first, last + 1):
                for term in (name, chassis, grade):
                    q = f'{yr} Toyota {term}'
                    year, cars = resolve_ymm(self.graph, q, market='JP')
                    self.assertEqual(year, yr, q)
                    self.assertEqual([c['id'] for c in cars], [vid], q)
                    self.assertEqual(cars[0]['markets'], ['JP'])
                    self.assertEqual(cars[0]['generations'][0]['code'], chassis)
                    self.assertTrue({'naturally_aspirated', 'fwd'} <= set(cars[0]['traits']))
                    self.assertEqual(resolve_ymm(self.graph, q, market='US')[1], [], q)
            for yr in (first - 1, last + 1):
                self.assertEqual(resolve_ymm(self.graph, f'{yr} {chassis}', market='JP')[1], [])
        for q in ('1990 Carina GT', '2000 Carina G Limited', '1995 Carina',
                  '1998 Carina AT171', '1990 Carina AT210', '1989 AT171 4A-FE',
                  '1990 Carina SE', '1996 AT210 16V'):
            self.assertEqual(resolve_ymm(self.graph, q, market='JP')[1], [], q)

    def test_canadian_model_years_match_the_public_ratings(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        source = json.loads((root / 'references/canada-nrcan-2026-12-07.json').read_text())
        ratings = {(r['make'], r['model']): set(r['years']) for r in source['models']}
        cross = json.loads((root / 'data/crosswalks/canada-nrcan-vehicles.json').read_text())
        links = {r['frs_id']: r['spans'] for r in cross['mappings']}
        for number in range(454, 472):
            vid = f'FRS-V-{number:04d}'
            vehicle = self.graph['vehicles_by_id'][vid]
            with self.subTest(vid=vid):
                self.assertEqual(vehicle['markets'], ['CA'])
                matched = set()
                for span in links[vid]:
                    start, end = span['years']
                    years = set(range(start, end + 1))
                    for model in span['nrcan_models']:
                        self.assertLessEqual(years, ratings[span['nrcan_make'], model])
                    matched.update(years)
                self.assertEqual(vehicle['years'], sorted(matched))
                for year in vehicle['years']:
                    query = f"{year} {vehicle['make']['name']} {vehicle['name']}"
                    _, hits = resolve_ymm(self.graph, query, market='CA')
                    self.assertEqual([v['id'] for v in hits], [vid], query)
                    _, hits = resolve_ymm(self.graph, query, market='US')
                    self.assertNotIn(vid, [v['id'] for v in hits], query)

    def test_canadian_badge_intervals(self):
        for query, years in [
            ('SL600', [*range(1995, 2003), *range(2004, 2012)]),
            ('Mercedes-Benz SL 600', [*range(1995, 2003), *range(2004, 2012)]),
            ('SL 600 Turbo', [2006, 2007, 2008]),
            ('SL 65 AMG', [*range(2005, 2012), *range(2014, 2019)]),
            ('SL65AMG', [*range(2005, 2012), *range(2014, 2019)]),
            ('AMG SL 65', [*range(2005, 2012), *range(2014, 2019)]),
            ('AMG SL 63', list(range(2009, 2020))),
            ('SL63 AMG', list(range(2009, 2020))),
            ('Mercedes SL 550', list(range(2007, 2021))),
            ('B250 4MATIC', [2015, 2016, 2018, 2019]),
            ('A 250 4MATIC Hatchback', [2020, 2021, 2022]),
        ]:
            with self.subTest(query=query):
                _, hits = resolve_ymm(self.graph, query, market='CA')
                self.assertEqual(len(hits), 1)
                self.assertEqual(hits[0]['years'], years)

    def test_canadian_gaps_and_equipment(self):
        for query in ['2023 Chevrolet Trax', '2013 Kia Rondo', '2000 Mazda B2300',
                      '2001 VW EuroVan', '2003 Chrysler Neon', '2019 Mercedes B250e',
                      '2008 Pontiac G3 Wave', '2013 SL65 AMG', '2010 SL 65 AMG 600',
                      '2003 SL600', '2014 B250 4MATIC', '2017 B250 4MATIC', '2019 A250 4MATIC Hatchback',
                      '2020 AMG SL 63', '2019 Mercedes AMG SL 65', '2023 AMG SL 63 4MATIC+ Roadster',
                      '2009 Mercedes 63 AMG', '2019 Mercedes 250', '2018 B 250 4MATIC+',
                      '2020 Mercedes 4MATIC', '2015 Mercedes 4MATIC', '2021 4matic hatchback']:
            with self.subTest(query=query):
                self.assertEqual(resolve_ymm(self.graph, query, market='CA')[1], [])
        self.assertEqual(self.graph['vehicles_by_id']['FRS-V-0467']['traits'], ['ev'])
        self.assertEqual(self.graph['vehicles_by_id']['FRS-V-0466']['traits'], ['piston'])

    def test_north_american_model_years(self):
        from query_graph import vehicle_for_market

        for number, name, first, last, excluded_ca, nhtsa in [
            (446, 'Avalon', 1995, 2022, {2005, 2022}, (448, 2465)),
            (447, 'Highlander', 2001, 2026, {2001}, (448, 2213)),
            (448, 'Soul', 2010, 2025, set(), (499, 2460)),
            (449, 'Cruze', 2011, 2019, set(), (467, 1832)),
            (450, 'Cruze Limited', 2016, 2016, set(), (467, 34069)),
        ]:
            vid = f'FRS-V-{number:04d}'
            v = self.graph['vehicles_by_id'][vid]
            self.assertEqual(v['name'], name)
            self.assertEqual(v['years'], list(range(first, last + 1)))
            self.assertEqual(vehicle_for_market(v, 'US')['years'], v['years'])
            self.assertEqual(vehicle_for_market(v, 'CA')['years'], [y for y in v['years'] if y not in excluded_ca])
            mx = vehicle_for_market(v, 'MX')
            self.assertEqual(mx and mx['years'], [2018] if name == 'Cruze' else None)
            spans = self.graph['nhtsa'][vid]
            self.assertEqual({(s['nhtsa_make_id'], s['nhtsa_model_id']) for s in spans}, {nhtsa})
            self.assertEqual([y for s in spans for y in range(s['years'][0], s['years'][1]+1)], v['years'])
            ca = {y for s in self.graph['nrcan'][vid] for y in range(s['years'][0], s['years'][1]+1)}
            self.assertEqual(ca, set(v['years']) - excluded_ca)

    def test_passenger_vans_and_matrix_by_market(self):
        from query_graph import vehicle_for_market

        for number, name, public_id, us, ca, ratings in [
            (451, 'Axxess', (478, 11509), [1990], list(range(1990, 1996)), [1995]),
            (452, 'Van', (478, 14272), [1987, 1988], [], []),
            (453, 'Matrix', (448, 2466), list(range(2003, 2014)), list(range(2003, 2015)), list(range(2003, 2015))),
        ]:
            vid = f'FRS-V-{number:04d}'
            v = self.graph['vehicles_by_id'][vid]
            self.assertEqual(v['name'], name)
            self.assertEqual(v['years'], sorted(set(us + ca)))
            for market, expected in [('US', us), ('CA', ca), ('MX', [])]:
                local = vehicle_for_market(v, market)
                self.assertEqual(local['years'] if local else [], expected)
            spans = self.graph['nhtsa'][vid]
            self.assertEqual({(s['nhtsa_make_id'], s['nhtsa_model_id']) for s in spans}, {public_id})
            self.assertEqual([y for s in spans for y in range(s['years'][0], s['years'][1] + 1)], us)
            ca_spans = self.graph['nrcan'].get(vid, [])
            self.assertEqual([y for s in ca_spans for y in range(s['years'][0], s['years'][1] + 1)], ratings)

    def test_grade_aliases_recover_their_year_and_market(self):
        for i in range(446, 451):
            vehicle = self.graph['vehicles_by_id'][f'FRS-V-{i:04d}']
            for g in vehicle['generations']:
                for label in g.get('grade_aliases', []):
                    for market in g['markets']:
                        for year in g['years']:
                            q = f"{year} {vehicle['make']['name']} {vehicle['name']} {label}"
                            with self.subTest(q=q, market=market):
                                _, hits = resolve_ymm(self.graph, q, market=market)
                                self.assertEqual([v['id'] for v in hits], [vehicle['id']])
                                self.assertIn(g, hits[0]['generations'])

    def test_verified_grades_and_body_styles(self):
        for market, query, vid in [
            ('US', '2013 Toyota Avalon Hybrid XLE Touring', 446),
            ('US', '2025 Toyota Highlander Hybrid Limited 25th Edition', 447),
            ('US', '2019 Soul+', 448),
            ('CA', '2018 Kia Soul SX Turbo', 448),
            ('CA', '2014 Cruze 2LS', 449),
            ('US', '14 Hybrid XLE Premium Avalon', 446),
            ('US', '2015 Avalon XLE Touring Sport Edition', 446),
            ('US', '2016 Avalon Hybrid XLE Plus', 446),
            ('US', '2016 Toyota Avalon XLE+', 446),
            ('US', '2016 Toyota Highlander LE+', 447),
            ('US', '2020 Toyota Avalon TRD', 446),
            ('CA', '2013 Avalon Limited', 446),
            ('CA', '2010 Toyota Highlander Sport 4WD V6', 447),
            ('US', '2008 Highlander Hybrid Limited', 447),
            ('US', '2007 Highlander Sport', 447),
            ('US', '2007 Highlander Limited', 447),
            ('US', '2013 Kia Soul +', 448),
            ('US', '2012 Soul!', 448),
            ('CA', '2013 Kia Soul 2u ECO', 448),
            ('CA', '2013 Kia Soul 4u Luxury', 448),
            ('US', '2016 Chevrolet Cruze LT', 449),
            ('US', '2015 Cruze L', 449),
            ('US', '2018 Chevy Cruze Diesel Hatchback', 449),
            ('CA', '2012 Chevy Cruze LT Turbo', 449),
            ('MX', '2018 Chevrolet Cruze Premier', 449),
            ('US', '2016 Chevy Cruze Limited LTZ', 450),
            ('CA', '2016 Chevrolet Cruze Limited Eco', 450),
        ]:
            with self.subTest(query=query, market=market):
                year, hits = resolve_ymm(self.graph, query, market=market)
                self.assertEqual([v['id'] for v in hits], [f'FRS-V-{vid:04d}'])
                self.assertEqual(hits[0]['years'], [year])
                self.assertEqual(hits[0]['markets'], [market])
                self.assertEqual(len(hits[0]['generations']), 1)

        for market, query in [
            ('US', '2015 Avalon TRD'), ('CA', '2020 Avalon TRD'),
            ('US', '2013 Avalon Hybrid XLE'), ('CA', '2013 Avalon Hybrid XLE Touring'),
            ('US', '2016 Avalon Hybrid XLE Touring'), ('US', '2015 Avalon XLE Plus'),
            ('CA', '2005 Avalon'), ('CA', '2022 Avalon'), ('CA', '2001 Highlander'),
            ('US', '2010 Highlander Sport Premium'), ('US', '2025 Grand Highlander'),
            ('US', '2012 Soul 2u'), ('US', '2013 Soul 4u'),
            ('US', '2018 Soul SX Turbo'), ('US', '2014 Cruze 2LS'),
            ('US', '2013 Highlander LE Plus'), ('US', '2016 Highlander Hybrid XLE'),
            ('CA', '2013 Soul +'), ('CA', '2013 Soul!'), ('US', '2013 Soul EV'),
            ('CA', '2012 Cruze LS+'), ('CA', '2012 Cruze LT Turbo+'),
            ('US', '2015 Cruze LTZ+'), ('CA', '2016 Soul LX+'),
            ('CA', '2010 Toyota Highlander TRD'), ('US', '2015 Toyota Avalon XLE+'),
            ('US', '2016 Cruze 1LT'), ('US', '2016 Cruze Eco'), ('US', '2016 Cruze LTZ'),
            ('US', '2017 Cruze Limited'), ('US', '2017 Cruze Hatch Diesel'),
            ('US', '2016 Cruze Hatchback'), ('MX', '2018 Cruze LTZ'),
            ('MX', '2018 Cruze Hatchback'), ('MX', '2017 Cruze'),
        ]:
            with self.subTest(query=query, market=market):
                self.assertEqual(resolve_ymm(self.graph, query, market=market)[1], [])

    def test_grade_drivetrains_and_fuel(self):
        from query_graph import effective_traits
        for market, query, requires, excludes in [
            ('US', '2013 Avalon XLE Premium', {'fwd'}, {'hybrid', 'awd'}),
            ('US', '2013 Avalon Hybrid XLE Touring', {'hybrid', 'fwd'}, {'awd'}),
            ('US', '2021 Avalon XLE AWD', {'awd'}, {'fwd', 'hybrid'}),
            ('US', '2021 Avalon XLE', {'awd', 'fwd'}, {'hybrid'}),
            ('US', '2018 Cruze Hatch', {'gasoline', 'diesel'}, set()),
            ('CA', '2019 Cruze Hatchback', {'gasoline', 'diesel'}, set()),
            ('US', '2012 Cruze', {'gasoline', 'turbocharged'}, {'diesel'}),
            ('US', '2025 Highlander XLE', {'turbocharged'}, {'hybrid'}),
            ('US', '2025 Highlander Hybrid XLE', {'hybrid', 'awd'}, {'turbocharged', 'cvt'}),
            ('US', '2025 Highlander Hybrid Limited AWD', {'hybrid', 'awd'}, {'turbocharged', 'cvt'}),
            ('US', '2017 Soul !', {'turbocharged'}, {'diesel'}),
            ('US', '2016 Soul !', {'gasoline'}, {'turbocharged'}),
            ('US', '2016 Cruze Limited Eco', {'gasoline', 'turbocharged'}, {'diesel'}),
            ('US', '2017 Cruze', {'gasoline'}, {'diesel'}),
            ('CA', '2017 Cruze Diesel', {'diesel'}, {'gasoline'}),
            ('US', '2018 Cruze Diesel Hatchback', {'diesel'}, {'gasoline'}),
            ('US', '2019 Cruze LS Hatchback', {'gasoline'}, {'diesel'}),
        ]:
            with self.subTest(query=query):
                year, hits = resolve_ymm(self.graph, query, market=market)
                traits, _ = effective_traits(hits[0], year)
                self.assertTrue(requires <= traits)
                self.assertFalse(excludes & traits)

    def test_year_ranges_keep_gaps(self):
        from build_vehicles import year_runs
        self.assertEqual(year_runs([2002, 2003, 2005, 2008, 2009]), '2002–2003, 2005, 2008–2009')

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
