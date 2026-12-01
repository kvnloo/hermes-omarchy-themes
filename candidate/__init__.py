import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from uuid import uuid4

from hermes_constants import get_hermes_home
from hermes_cli.config import load_config_readonly, set_config_value

from . import awesome_palette as awesome


ROOT = Path(__file__).resolve().parent
SLUG = re.compile(r'[a-z0-9][a-z0-9-]{0,95}\Z')
HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')


def name_key(value):
    value = re.sub(r'[- _]+', '-', value.strip().lower())
    if not SLUG.fullmatch(value):
        raise ValueError('expected a theme name with letters, digits, or hyphens')
    return value


def legible(color, background, floor=4.51):
    if awesome.contrast(color, background) >= floor:
        return color
    pole = max(('#000000', '#ffffff'), key=lambda c: awesome.contrast(c, background))
    return next((mixed for step in range(1, 101)
                 if awesome.contrast(mixed := awesome.mix(color, pole, step / 100), background) >= floor), pole)


def skin(slug, palette):
    bg = palette['bg']
    fg, accent, mute = (legible(palette[k], bg) for k in ('fg', 'ac', 'mu'))
    red, green, yellow, _, purple, cyan = (legible(c, bg) for c in palette['n'][1:7])
    border = legible(palette['ib'], bg, 3.01)
    status = palette['bg2']
    completion = palette['sel']
    colors = {
        'background': bg, 'ui_accent': accent, 'banner_accent': accent,
        'banner_title': fg, 'banner_text': fg, 'ui_text': fg, 'ui_label': fg,
        'ui_primary': fg, 'banner_dim': mute, 'banner_border': border, 'ui_border': border,
        'ui_ok': green, 'ui_warn': yellow, 'ui_error': red, 'ui_tool': cyan, 'ui_thinking': mute,
        'prompt': legible(palette['cur'], bg), 'input_rule': accent, 'response_border': border,
        'status_bar_bg': status, 'status_bar_text': legible(fg, status),
        'status_bar_good': legible(green, status), 'status_bar_warn': legible(yellow, status),
        'status_bar_bad': legible(red, status), 'status_bar_critical': legible(red, status),
        'session_label': fg, 'session_border': border,
        'syntax_string': green, 'syntax_number': yellow, 'syntax_keyword': purple, 'syntax_comment': mute,
        'completion_menu_bg': bg, 'completion_menu_current_bg': completion,
        'completion_menu_meta_bg': status, 'completion_menu_meta_current_bg': completion,
        'selection_bg': completion,
    }
    return {'name': f'omarchy-{slug}', 'description': f'Omarchy · {slug}', 'colors': colors}


def read_json(path, limit=32 * 1024 * 1024):
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f'{path.name} exceeds the catalog size limit')
    if path.suffix == '.js':
        _, sep, raw = raw.partition(b'window.GALLERY = ')
        raw = raw.strip()
        if not sep or not raw.endswith(b';'):
            raise ValueError('expected the Awesome gallery data.js JSON assignment')
        raw = raw[:-1]
    return json.loads(raw)


def catalog(path):
    document = read_json(path)
    if not isinstance(document, dict) or not isinstance(document.get('themes'), list) or not document['themes']:
        raise ValueError('expected a nonempty Awesome themes catalog')
    rows = {}
    for row in document['themes']:
        if not isinstance(row, dict) or not isinstance(row.get('slug'), str) or not isinstance(row.get('p'), dict):
            raise ValueError('malformed theme row')
        slug = name_key(row['slug'])
        p = row['p']
        normal = p.get('n')
        required = ('bg', 'fg', 'ac', 'mu', 'ib', 'bg2', 'sel', 'cur')
        if (slug in rows or not isinstance(normal, list) or len(normal) != 8
                or any(not isinstance(c, str) or not HEX.fullmatch(c) for c in [*(p.get(k) for k in required), *normal])):
            raise ValueError(f'invalid or duplicate palette: {slug}')
        rows[slug] = p
    return rows


def pack(palette):
    return {short: palette[long] for short, long in {
        'bg': 'background', 'fg': 'foreground', 'ac': 'accent', 'mu': 'muted',
        'ib': 'border_inactive', 'bg2': 'background_light', 'sel': 'selection',
        'cur': 'cursor', 'n': 'normal',
    }.items()}


def local_palette(directory):
    p, _ = awesome.build_palette(directory)
    if not p['source'] or all(k in p['guessed'] for k in ('background', 'foreground')):
        raise ValueError('the local theme has no readable base palette')
    return pack(p)


def install(home, slug, palette):
    data = skin(slug, palette)
    dest = home / 'skins' / (data['name'] + '.yaml')
    dest.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    header = '# hermes-omarchy-themes sha256: '
    payload = header + hashlib.sha256(body.encode()).hexdigest() + '\n' + body
    if dest.is_symlink():
        raise ValueError(f'refusing to overwrite {dest.name}: it is a symlink')
    if dest.exists():
        old = dest.read_text(encoding='utf-8')
        if old == payload:
            return data['name']
        tag, _, old_body = old.partition('\n')
        if tag != header + hashlib.sha256(old_body.encode()).hexdigest():
            raise ValueError(f'refusing to overwrite {dest.name}: it is not an unedited generated skin')
    temp = dest.with_suffix(f'.{uuid4().hex}.tmp')
    try:
        temp.write_text(payload, encoding='utf-8')
        os.replace(temp, dest)
    finally:
        temp.unlink(missing_ok=True)
    return data['name']


def active_skin():
    return (load_config_readonly().get('display') or {}).get('skin')


def select(name):
    if active_skin() != name:
        set_config_value('display.skin', name)
    if active_skin() != name:
        raise ValueError('Hermes did not change display.skin; check whether the profile configuration is managed')


def apply(home, slug, stock, palette=None):
    target = 'omarchy-' + slug
    if palette is not None:
        install(home, slug, palette)
    elif not (home / 'skins' / (target + '.yaml')).is_file():
        if slug not in stock:
            raise ValueError(f'unknown theme {slug!r}; run `hermes omarchy-themes list`')
        install(home, slug, stock[slug])
    select(target)
    return target


def current_paths():
    config = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    state = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state')
    current = state / 'omarchy/current'
    legacy = config / 'omarchy/current/theme'
    return current / 'theme.name', current / 'theme' if (current / 'theme').exists() or not legacy.exists() else legacy


def current_theme(name_file, directory):
    if name_file.is_file():
        with name_file.open(encoding='utf-8') as stream:
            raw = stream.read(257)
        if len(raw) > 256:
            raise ValueError('the Omarchy theme name is too long')
        return name_key(raw), directory
    if directory.is_symlink() and directory.is_dir():
        return name_key(directory.resolve().name), directory
    raise ValueError('no readable Omarchy theme name or current theme symlink')


def follow(home, stock, name_file, directory, *, interval=0.5):
    last, warned = None, None
    print('Following Omarchy for this Hermes profile. Press Ctrl+C to stop.', flush=True)
    while True:
        try:
            slug, path = current_theme(name_file, directory)
            if slug != last:
                try:
                    palette = local_palette(path.resolve())
                except (OSError, ValueError):
                    palette = None
                target = apply(home, slug, stock, palette)
                print(f'Applied {target}', flush=True)
                last = slug
            warned = None
        except (OSError, ValueError) as exc:
            if str(exc) != warned:
                warned = str(exc)
                print(f'Waiting: {warned}', file=sys.stderr, flush=True)
        time.sleep(interval)


def setup(parser):
    sub = parser.add_subparsers(dest='action', required=True)
    sync = sub.add_parser('sync', help='Generate native skins without changing the active skin')
    source = sync.add_mutually_exclusive_group()
    source.add_argument('--gallery', type=Path, help='Import a built Awesome Omarchy gallery app/data.js')
    source.add_argument('--themes-dir', type=Path, help='Import local Omarchy theme directories')
    sub.add_parser('list', help='List stock and installed Omarchy skins')
    sub.add_parser('apply', help='Switch this profile to an Omarchy skin').add_argument('name')
    watcher = sub.add_parser('follow', help='Follow Omarchy until stopped with Ctrl+C')
    watcher.add_argument('--name-file', type=Path, help='Override the Omarchy theme.name file')
    watcher.add_argument('--theme-dir', type=Path, help='Override the Omarchy current/theme directory')


def command(args):
    try:
        home = get_hermes_home()
        stock = catalog(ROOT / 'stock.json')
        if args.action == 'list':
            installed = {p.stem.removeprefix('omarchy-') for p in (home / 'skins').glob('omarchy-*.yaml')}
            active = active_skin()
            for slug in sorted(stock.keys() | installed):
                print(slug + (' (active)' if active == 'omarchy-' + slug else ''))
        elif args.action == 'apply':
            print(f'Applied {apply(home, name_key(args.name), stock)}')
        elif args.action == 'sync':
            rows = dict(stock)
            if args.gallery:
                rows.update(catalog(args.gallery))
            if args.themes_dir:
                local = {name_key(path.name): local_palette(path.resolve())
                         for path in sorted(args.themes_dir.iterdir()) if path.is_dir()}
                rows.update(local)
            skipped = 0
            for slug, palette in sorted(rows.items()):
                try:
                    install(home, slug, palette)
                except ValueError as exc:
                    print(exc, file=sys.stderr)
                    skipped += 1
            print(f'Synced {len(rows) - skipped} skins; skipped {skipped}. Active skin unchanged.')
            if skipped:
                raise SystemExit(1)
        else:
            name_file, directory = current_paths()
            follow(home, stock, args.name_file or name_file, args.theme_dir or directory)
    except KeyboardInterrupt:
        print('\nStopped following. The last applied skin stays active.')
    except (OSError, ValueError) as exc:
        print(f'omarchy-themes: {exc}', file=sys.stderr)
        raise SystemExit(1) from None


def register(ctx):
    ctx.register_cli_command('omarchy-themes', 'Generate and switch Omarchy skins', setup, command)
