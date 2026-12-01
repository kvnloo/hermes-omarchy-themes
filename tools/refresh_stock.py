"""Regenerate the pinned MIT stock catalog and the Awesome parser excerpt."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
AWESOME = '6b2ca0e5f1af25beba01de157f6f23cbb4ee47d6'
OMARCHY = '5b024bd9a1ccf20cfaa444e2c357f014ac14732e'


def fetch(url, limit=2_000_000):
    with urlopen(url, timeout=20) as response:
        raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f'oversized data: {url}')
    return raw.decode()


def main():
    raw = 'https://raw.githubusercontent.com/'
    awesome = f'{raw}kvnloo/awesome-omarchy-themes/{AWESOME}/'
    omarchy = f'{raw}omacom/omarchy/{OMARCHY}/'
    source = fetch(awesome + 'tools/build.py').split('\nNAMES = ', 1)[1].split('\ndef img_list(', 1)[0]
    vendor = ROOT / 'awesome_palette.py'
    vendor.write_text(f'# Palette parser excerpt from awesome-omarchy-themes {AWESOME}; see LICENSE.\n'
                      'import colorsys\nimport os\nimport re\nimport tomllib\n\nNAMES = ' + source)
    (ROOT / 'LICENSE').write_text(fetch(awesome + 'LICENSE'))
    (ROOT / 'OMARCHY-LICENSE').write_text(fetch(omarchy + 'LICENSE'))
    spec = importlib.util.spec_from_file_location('awesome_palette', vendor)
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    tree = json.loads(fetch(f'https://api.github.com/repos/omacom/omarchy/git/trees/{OMARCHY}?recursive=1'))
    if tree['truncated']:
        raise ValueError('incomplete upstream tree')
    paths = [entry['path'] for entry in tree['tree']
             if entry['type'] == 'blob' and re.fullmatch(r'themes/[a-z0-9-]+/colors\.toml', entry['path'])]
    dirs = {entry['path'] for entry in tree['tree'] if entry['type'] == 'tree'
            and re.fullmatch(r'themes/[a-z0-9-]+', entry['path'])}
    if not paths or {str(Path(path).parent) for path in paths} != dirs:
        raise ValueError('one or more stock themes have no colors.toml')

    def parse(path):
        slug = Path(path).parent.name
        with TemporaryDirectory() as temporary:
            (Path(temporary) / 'colors.toml').write_text(fetch(omarchy + path, 64_000))
            p, _ = parser.build_palette(temporary)
        if p['source'] != 'colors.toml' or any(key in p['guessed'] for key in ('background', 'foreground')):
            raise ValueError(f'invalid stock palette: {slug}')
        fields = 'bg:background fg:foreground ac:accent mu:muted ib:border_inactive bg2:background_light sel:selection cur:cursor n:normal'
        return {'slug': slug, 'p': {key: p[value] for key, value in (x.split(':') for x in fields.split())}}

    with ThreadPoolExecutor(max_workers=6) as pool:
        themes = list(pool.map(parse, sorted(paths)))
    (ROOT / 'stock.json').write_text(json.dumps({'source': OMARCHY, 'themes': themes}, indent=2) + '\n')
    print(f'{len(themes)} stock palettes at {OMARCHY}')


if __name__ == '__main__':
    main()
