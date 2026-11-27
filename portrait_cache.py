"""Local image cache; files are verified and written atomically."""
import io
import os
from pathlib import Path
import re
import tempfile

from remote_catalog import API, read_bytes, valid_slug

MAX_BYTES = 2_000_000


def default_cache():
    base = os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_CACHE_HOME')
    return (Path(base) if base else Path.home() / '.cache') / 'OptimaCharacterCatalog'


def normalize_image(raw):
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError('Для портретів API встановіть Pillow.') from exc
    try:
        with Image.open(io.BytesIO(raw)) as source:
            if source.width * source.height > 16_000_000:
                raise ValueError('Зображення завелике.')
            image = source.convert('RGBA')
            image.thumbnail((180, 180))
            out = io.BytesIO()
            image.save(out, format='PNG')
            return out.getvalue()
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValueError('Зображення завелике.') from exc


class PortraitCache:
    def __init__(self, directory=None, read=read_bytes, normalize=normalize_image):
        self.directory = Path(directory) if directory is not None else default_cache()
        self.read = read
        self.normalize = normalize

    def portrait(self, card):
        if not valid_slug(card.slug) or not card.portrait_url:
            return None
        root = f'{API}/characters/{card.slug}/'
        if not re.fullmatch(re.escape(root) + r'(?:portrait|icon|icon-big)', card.portrait_url):
            raise ValueError('Невідоме джерело портрета.')
        path = self.directory / (card.slug + '.png')
        if path.is_file():
            return path
        self.directory.mkdir(parents=True, exist_ok=True)
        last_error = None
        for url in dict.fromkeys((root + 'portrait', root + 'icon-big', card.portrait_url)):
            try:
                content = self.normalize(self.read(url, MAX_BYTES))
                break
            except (OSError, ValueError, SyntaxError) as exc:
                last_error = exc
        else:
            raise ValueError(f'Портрет {card.slug} недоступний.') from last_error
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.directory, delete=False) as stream:
                tmp = Path(stream.name)
                stream.write(content)
            tmp.replace(path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        return path
