import json
import unittest
from remote_catalog import API, GenshinSource, parse_card, parse_index


class ParserTests(unittest.TestCase):
    def test_shapes_and_ids(self):
        self.assertEqual(parse_index(['amber', 'amber', '../x', 1, 'hu-tao']), ['amber', 'hu-tao'])
        for wrong in ({}, None, 'amber'):
            with self.assertRaises(ValueError):
                parse_index(wrong)
        with self.assertRaises(ValueError):
            parse_card('amber', {'name': ' '})

    def test_title_and_fallback(self):
        card = parse_card('amber', {'name': ' Amber ', 'vision': 'Pyro', 'nation': 'Mondstadt'})
        self.assertEqual((card.name, card.subtitle, card.description),
                         ('Amber', 'Mondstadt • Pyro', ''))
        self.assertEqual(parse_card('amber', {'name': 'Amber'}).region, 'Регіон невідомий')

    def test_transport_real_shape_and_partial_failure(self):
        mapping = {
            f'{API}/characters': ['amber', 'bad'],
            f'{API}/characters/amber': {'name': 'Amber', 'vision': 'Pyro', 'nation': 'Mondstadt'},
        }
        calls = []
        def read(url):
            calls.append(url)
            if url not in mapping:
                raise OSError('bad network')
            return json.dumps(mapping[url]).encode()
        cards, errors = GenshinSource(read).load()
        self.assertEqual(cards[0].portrait_url, f'{API}/characters/amber/icon')
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(errors), 1)
