"""Build a reproducible, portable source distribution; no network required."""
from pathlib import Path
import stat
import zipfile

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'dist' / 'character-catalog-portable-1.0.zip'
FILES = ('catalog.py', 'catalog_gui.py', 'remote_catalog.py', 'portrait_cache.py',
         'requirements.txt', 'Run-Catalog.cmd', 'README.md', 'DESIGN.md',
         'portraits/mira.svg', 'test_catalog.py', 'test_remote_catalog.py',
         'test_portrait_cache.py', 'build_release.py')


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for filename in FILES:
            file = zipfile.ZipInfo(f'character-catalog/{filename}', date_time=(2026, 11, 27, 0, 0, 0))
            file.compress_type = zipfile.ZIP_DEFLATED
            file.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(file, (ROOT / filename).read_bytes())
    print(OUTPUT)


if __name__ == '__main__':
    main()
