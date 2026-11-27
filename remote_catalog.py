"""Підготовка даних каталогу з Genshin API; без залежностей від GUI."""
from dataclasses import dataclass
import json
import re
from urllib.request import Request, urlopen

API = 'https://genshin.jmp.blue'
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
DEMO = {
    'mira': dict(name='Міра', nation='Вигаданий світ', vision='Вітер',
                 description='Мандрівниця. Навчальний приклад, не персонаж Genshin.'),
    'orest': dict(name='Орест', nation='Вигаданий світ', vision='Земля',
                  description='Картограф. Навчальний приклад.'),
    'iva': dict(name='Іва', nation='Вигаданий світ', vision='Вода',
                description='Майстриня. Навчальний приклад.'),
    'dana': dict(name='Дана', nation='Вигаданий світ', vision='Вогонь',
                 description='Дослідниця. Навчальний приклад.'),
}


@dataclass(frozen=True)
class Card:
    slug: str
    name: str
    region: str
    element: str
    description: str
    portrait_url: str | None

    @property
    def subtitle(self):
        return f'{self.region} • {self.element}'


def read_bytes(url, limit=2_000_000):
    with urlopen(Request(url, headers={'User-Agent': 'OptimaCharacterCatalog/1.0'}),
                 timeout=5) as response:
        body = response.read(limit + 1)
    if len(body) > limit:
        raise ValueError('Розмір відповіді перевищує ліміт.')
    return body


def valid_slug(value):
    return isinstance(value, str) and len(value) <= 64 and bool(SLUG.fullmatch(value))


def parse_index(value):
    if not isinstance(value, list):
        raise ValueError('Очікується JSON-список ідентифікаторів.')
    return list(dict.fromkeys(slug for slug in value if valid_slug(slug)))


def parse_card(slug, value, portrait_url=None):
    if not valid_slug(slug) or not isinstance(value, dict):
        raise ValueError('Некоректний ідентифікатор або об’єкт персонажа.')

    def clean(field, fallback='', length=400):
        raw = value.get(field)
        return ' '.join(raw.split())[:length] if isinstance(raw, str) and raw.strip() else fallback

    name = clean('name', length=100)
    if not name:
        raise ValueError(f'У картці {slug} немає імені.')
    return Card(slug, name, clean('nation', 'Регіон невідомий', 80),
                clean('vision', 'Елемент невідомий', 80), clean('description'),
                portrait_url)


class GenshinSource:
    def __init__(self, read=read_bytes):
        self.read = read

    def load(self, limit=8):
        if not isinstance(limit, int) or not 1 <= limit <= 20:
            raise ValueError('Кількість карток має бути від 1 до 20.')
        slugs = parse_index(json.loads(self.read(f'{API}/characters')))
        cards, errors = [], []
        for slug in slugs[:limit]:
            endpoint = f'{API}/characters/{slug}'
            try:
                cards.append(parse_card(slug, json.loads(self.read(endpoint)),
                                        endpoint + '/icon'))
            except (OSError, ValueError) as exc:
                errors.append(f'{slug}: {exc}')
        if not cards:
            raise ValueError('API не повернув жодної придатної картки.')
        return cards, errors


def demo_cards():
    return [parse_card(slug, row) for slug, row in DEMO.items()]
