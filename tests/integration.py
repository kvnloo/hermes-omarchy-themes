"""Exercise the installed plugin through stock Hermes, without provider credentials."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[1]


def run(env, *args, code=0):
    result = subprocess.run(['hermes', *args], env=env, text=True, capture_output=True, timeout=90)
    assert result.returncode == code, (args, result.returncode, result.stdout, result.stderr)
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--ref', required=True)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='omarchy-integration-') as temporary:
        check(Path(temporary), args.source, args.ref)


def check(root, source, ref):
    home = root / 'hermes-test'
    home.mkdir()
    second = root / 'hermes-control'
    second.mkdir()
    env = {**os.environ, 'HERMES_HOME': str(home), 'XDG_STATE_HOME': str(root / 'state'),
           'XDG_CONFIG_HOME': str(root / 'config'), 'NO_COLOR': '1'}
    control = {**env, 'HERMES_HOME': str(second)}
    cli = 'omarchy-themes'
    print(run(env, '--version').splitlines()[0], flush=True)
    run(env, cli, '--help', code=2)
    print(run(env, 'plugins', 'install', source, '--ref', ref, '--enable').strip(), flush=True)
    assert 'tokyo-night' in run(env, cli, 'list').splitlines()
    run(control, 'config', 'set', 'display.skin', 'default')
    assert 'Applied omarchy-tokyo-night' in run(env, cli, 'apply', 'tokyo-night')
    assert run(env, 'config', 'get', 'display.skin').strip() == 'omarchy-tokyo-night'
    assert 'tokyo-night (active)' in run(env, cli, 'list').splitlines()
    print('Validated omarchy-themes list and apply in the installed profile', flush=True)
    stock = json.loads((ROOT / 'stock.json').read_text())['themes']
    fixture = root / 'data.js'
    community = [{**stock[0], 'slug': 'sample-blue'}, {**stock[-1], 'slug': 'sample-light'}]
    fixture.write_text('/* generated file */\nwindow.GALLERY = ' + json.dumps({'themes': community}) + ';\n')
    rows = stock + community
    assert f'Synced {len(rows)} skins; skipped 0' in run(env, cli, 'sync', '--gallery', str(fixture))
    listed = run(env, 'skin', 'list')
    for row in rows:
        slug, bg = row['slug'], row['p']['bg']
        path = home / 'skins' / f'omarchy-{slug}.yaml'
        doc = json.loads(path.read_text().split('\n', 1)[1])
        assert doc['colors']['background'] == bg and doc['name'] in listed
    print(f'Validated {len(stock)} stock and {len(community)} fixture skins through Hermes skin list', flush=True)
    assert run(env, 'config', 'get', 'display.skin').strip() == 'omarchy-tokyo-night'
    original = home / 'skins/omarchy-tokyo-night.yaml'
    original.write_text(original.read_text() + '# personal edit\n')
    assert 'skipped 1' in run(env, cli, 'sync', code=1)
    assert original.read_text().endswith('# personal edit\n')
    run(env, cli, 'apply', '../outside', code=1)
    current = root / 'state/omarchy/current'
    theme = current / 'theme'
    theme.mkdir(parents=True)
    name_file = current / 'theme.name'
    name_file.write_text('nord\n')
    (theme / 'colors.toml').write_text('background = "#1b253a"\nforeground = "#d6e5fa"\n')
    assert run(env, 'config', 'get', 'display.skin').strip() == 'omarchy-tokyo-night'
    with (root / 'follow.log').open('w+') as log:
        watcher = subprocess.Popen(['hermes', cli, 'follow'], env=env, stdout=log, stderr=log)
        try:
            wait_for(env, watcher, 'omarchy-nord')
            (theme / 'colors.toml').write_text('background = "#e6dac8"\nforeground = "#18222a"\n')
            name_file.write_text('Fixture Warm\n')
            wait_for(env, watcher, 'omarchy-fixture-warm')
            assert '#e6dac8' in (home / 'skins/omarchy-fixture-warm.yaml').read_text()
            assert run(control, 'config', 'get', 'display.skin').strip() == 'default'
            assert not (second / 'skins').exists()
        finally:
            if watcher.poll() is None:
                watcher.send_signal(signal.SIGINT)
            watcher.wait(timeout=10)
            log.seek(0)
            print(log.read(), end='', flush=True)
    assert watcher.returncode == 0
    name_file.write_text('white\n')
    assert run(env, 'config', 'get', 'display.skin').strip() == 'omarchy-fixture-warm'
    print('PASS: install, fresh apply, complete stock sync, gallery import, edited skin protection, follow, and profile isolation.', flush=True)


def wait_for(env, watcher, expected):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline and watcher.poll() is None:
        if run(env, 'config', 'get', 'display.skin').strip() == expected:
            return
        time.sleep(0.2)
    raise AssertionError(f'follow did not apply {expected}')


if __name__ == '__main__':
    main()
