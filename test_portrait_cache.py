import tempfile
import unittest
from pathlib import Path
from portrait_cache import PortraitCache
from remote_catalog import API, parse_card


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.card = parse_card('amber', {'name': 'Amber'}, f'{API}/characters/amber/icon')

    def test_miss_fallback_then_hit_across_instances(self):
        calls = []
        def read(url, limit):
            calls.append(url)
            if url.endswith('/portrait'):
                raise OSError('unavailable')
            return b'sample'
        first = PortraitCache(self.tmp.name, read, bytes).portrait(self.card)
        second = PortraitCache(self.tmp.name, read, bytes).portrait(self.card)
        self.assertEqual(first, second)
        self.assertEqual(first.read_bytes(), b'sample')
        self.assertEqual(len(calls), 2)

    def test_invalid_image_does_not_poison_cache(self):
        def invalid(data):
            raise ValueError('invalid image')
        with self.assertRaises(ValueError):
            PortraitCache(self.tmp.name, lambda url, limit: b'not an image', invalid).portrait(self.card)
        self.assertEqual(list(Path(self.tmp.name).iterdir()), [])

    def test_real_image_is_downsampled_and_saved_as_png(self):
        import io
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Pillow not installed')
        source = io.BytesIO()
        Image.new('RGB', (360, 240), '#a04040').save(source, 'JPEG')
        path = PortraitCache(self.tmp.name, lambda url, limit: source.getvalue()).portrait(self.card)
        with Image.open(path) as image:
            self.assertEqual((image.format, image.size, image.mode), ('PNG', (180, 120), 'RGBA'))
