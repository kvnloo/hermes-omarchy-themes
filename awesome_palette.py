# Palette parser excerpt from awesome-omarchy-themes 6b2ca0e5f1af25beba01de157f6f23cbb4ee47d6; see LICENSE.
import colorsys
import os
import re
import tomllib

NAMES = ['black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white']


def read_text(path, limit=400_000):
    try:
        if os.path.islink(path) or not os.path.isfile(path):
            return None
        with open(path, 'rb') as f:
            return f.read(limit).decode('utf-8', 'replace')
    except OSError:
        return None


def hexc(v):
    """Normalise a colour token to #rrggbb or None."""
    if not isinstance(v, str):
        return None
    v = v.strip().strip('"\'').strip()
    m = re.fullmatch(r'rgba?\(\s*([0-9a-fA-F]{6})([0-9a-fA-F]{2})?\s*\)', v)
    if m:
        return '#' + m.group(1).lower()
    m = re.fullmatch(r'rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})(?:\s*,\s*[\d.]+)?\s*\)', v)
    if m:
        r, g, b = (min(255, int(x)) for x in m.groups())
        return '#%02x%02x%02x' % (r, g, b)
    m = re.fullmatch(r'(?:#|0x)?([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})', v)
    if not m:
        return None
    h = m.group(1).lower()
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return '#' + h[:6]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def lum(h):
    def f(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    if la < lb:
        la, lb = lb, la
    return round((la + 0.05) / (lb + 0.05), 2)


def mix(a, b, t):
    ra, rb = rgb(a), rgb(b)
    return '#%02x%02x%02x' % tuple(round(ra[i] + (rb[i] - ra[i]) * t) for i in range(3))


def hue(h):
    r, g, b = (x / 255 for x in rgb(h))
    hh, s, v = colorsys.rgb_to_hsv(r, g, b)
    return round(hh * 360), round(s, 3)


# ---------- per-source parsers: each returns a partial dict of fields ----------
def flat_toml(text):
    try:
        d = tomllib.loads(text)
    except Exception:
        d = {}
        for m in re.finditer(r'^[ \t]*([A-Za-z0-9_.-]+)[ \t]*=[ \t]*["\']?([^"\'\n#]*#?[0-9A-Fa-fx(),. ]*)["\']?', text, re.M):
            d[m.group(1)] = m.group(2).strip()
    return d


def from_colors_toml(text):
    d = flat_toml(text)
    g = lambda *ks: next((hexc(d[k]) for k in ks if k in d and hexc(d[k])), None)
    out, kind = {}, None
    out['background'] = g('background', 'bg')
    out['foreground'] = g('foreground', 'fg')
    out['accent'] = g('accent')
    out['cursor'] = g('cursor')
    out['selection'] = g('selection_background', 'selection')
    out['selection_fg'] = g('selection_foreground')
    out['muted'] = g('muted')
    out['border_active'] = g('hyprland_active_border', 'active_border_color')
    out['border_inactive'] = g('hyprland_inactive_border')
    out['bg_light'] = g('lighter_background', 'lighter_bg')
    out['bg_dark'] = g('dark_background', 'dark_bg')
    out['fg_bright'] = g('bright_foreground', 'bright_fg')
    out['fg_dim'] = g('dark_foreground', 'dark_fg')
    out['orange'] = g('orange')
    if isinstance(d.get('mode'), str) and d['mode'].lower() in ('light', 'dark'):
        out['mode'] = d['mode'].lower()
    n, b = [None] * 8, [None] * 8
    if any(k in d for k in ('red', 'green', 'blue')):
        # Omarchy 4.x named scheme, mapped exactly as default/themed/alacritty.toml.tpl does
        kind = 'colors.toml (4.x named)'
        named = [out['background'], g('red'), g('green'), g('yellow'), g('blue'), g('magenta'), g('cyan'), out['foreground']]
        bright = [out['muted'], g('bright_red'), g('bright_green'), g('bright_yellow'), g('bright_blue'),
                  g('bright_magenta'), g('bright_cyan'), out['fg_bright']]
        for i in range(8):
            n[i] = n[i] or named[i]
            b[i] = b[i] or bright[i]
        if not out['cursor']:
            out['cursor'] = out['fg_bright']
    if any(('color%d' % i) in d for i in range(16)):
        kind = 'colors.toml (color0-15)' if kind is None else 'colors.toml (4.x named + color0-15)'
        for i in range(8):
            n[i] = n[i] or g('color%d' % i)
            b[i] = b[i] or g('color%d' % (i + 8))
    out['normal'], out['bright'] = n, b
    out['_kind'] = kind or 'colors.toml'
    return out


def from_alacritty(text):
    d = flat_toml(text)
    c = d.get('colors') if isinstance(d.get('colors'), dict) else {}
    def sec(name):
        s = c.get(name)
        return s if isinstance(s, dict) else {}
    out = {'background': hexc(sec('primary').get('background')), 'foreground': hexc(sec('primary').get('foreground')),
           'cursor': hexc(sec('cursor').get('cursor')), 'selection': hexc(sec('selection').get('background')),
           'selection_fg': hexc(sec('selection').get('text'))}
    out['normal'] = [hexc(sec('normal').get(k)) for k in NAMES]
    out['bright'] = [hexc(sec('bright').get(k)) for k in NAMES]
    return out


def from_kitty(text):
    d = {}
    for line in text.splitlines():
        m = re.match(r'^\s*([a-z_0-9]+)\s+(\S+)', line)
        if m and not line.lstrip().startswith('#'):
            d.setdefault(m.group(1), m.group(2))
    g = lambda k: hexc(d.get(k))
    out = {'background': g('background'), 'foreground': g('foreground'), 'cursor': g('cursor'),
           'selection': g('selection_background'), 'selection_fg': g('selection_foreground'),
           'border_active': g('active_border_color'), 'border_inactive': g('inactive_border_color')}
    out['normal'] = [g('color%d' % i) for i in range(8)]
    out['bright'] = [g('color%d' % i) for i in range(8, 16)]
    return out


def from_ghostty(text):
    d, pal = {}, {}
    for line in text.splitlines():
        if line.lstrip().startswith('#'):
            continue
        m = re.match(r'^\s*palette\s*=\s*(\d+)\s*=\s*(\S+)', line)
        if m:
            pal[int(m.group(1))] = hexc(m.group(2))
            continue
        m = re.match(r'^\s*([a-z-]+)\s*=\s*(\S+)', line)
        if m:
            d.setdefault(m.group(1), m.group(2))
    g = lambda k: hexc(d.get(k))
    out = {'background': g('background'), 'foreground': g('foreground'), 'cursor': g('cursor-color'),
           'selection': g('selection-background'), 'selection_fg': g('selection-foreground')}
    out['normal'] = [pal.get(i) for i in range(8)]
    out['bright'] = [pal.get(i) for i in range(8, 16)]
    return out


def from_hyprland(text):
    var = {}
    references = re.compile(r'\$([A-Za-z0-9_]+)')
    self_referencing = set()
    for m in re.finditer(r'^[ \t]*\$([A-Za-z0-9_]+)[ \t]*=[ \t]*(.+?)[ \t]*(?:#.*)?$', text, re.M):
        name, value = m.group(1), m.group(2)
        var[name] = value[:4096]
        self_referencing.discard(name)
        if name in references.findall(value):
            self_referencing.add(name)
    def expand(expr):
        parts, remaining, end = [], 4096, 0
        for m in references.finditer(expr):
            value = m.group(0) if m.group(1) in self_referencing else var.get(m.group(1), '')
            for part in (expr[end:m.start()], value):
                parts.append(part[:remaining])
                remaining -= len(parts[-1])
                if not remaining:
                    return ''.join(parts)
            end = m.end()
        parts.append(expr[end:][:remaining])
        return ''.join(parts)
    def first_colour(expr):
        expr = expr[:4096]
        for _ in range(4):
            expanded = expand(expr)
            if expanded == expr:
                break
            expr = expanded
        for tok in re.findall(r'rgba?\([^)]*\)|0x[0-9a-fA-F]{6,8}|#[0-9a-fA-F]{6}', expr):
            h = hexc(tok)
            if h:
                return h
        return None
    out = {}
    m = re.search(r'^[ \t]*col\.active_border[ \t]*=[ \t]*(.+)$', text, re.M)
    if m:
        out['border_active'] = first_colour(m.group(1))
    m = re.search(r'^[ \t]*col\.inactive_border[ \t]*=[ \t]*(.+)$', text, re.M)
    if m:
        out['border_inactive'] = first_colour(m.group(1))
    return out


SOURCES = [('colors.toml', from_colors_toml), ('alacritty.toml', from_alacritty), ('kitty.conf', from_kitty),
           ('ghostty.conf', from_ghostty), ('hyprland.conf', from_hyprland)]
CORE = ['background', 'foreground'] + ['normal%d' % i for i in range(8)] + ['bright%d' % i for i in range(8)]


def build_palette(tdir):
    merged, origin, used = {}, {}, []
    fmt_kind = None
    for fname, fn in SOURCES:
        text = read_text(os.path.join(tdir, fname))
        if text is None:
            continue
        try:
            part = fn(text)
        except Exception as e:  # malformed third-party file
            part = {}
        if fname == 'colors.toml':
            fmt_kind = part.pop('_kind', None)
        flat = {}
        for k, v in part.items():
            if k in ('normal', 'bright'):
                for i, c in enumerate(v):
                    if c:
                        flat['%s%d' % (k, i)] = c
            elif v:
                flat[k] = v
        got = False
        for k, v in flat.items():
            if k not in merged:
                merged[k] = v
                origin[k] = fname
                got = True
        if got:
            used.append(fname)
    guessed = []
    def need(k, fallback):
        if k not in merged:
            merged[k] = fallback()
            guessed.append(k)
    if 'background' not in merged and 'normal0' in merged:
        merged['background'] = merged['normal0']; guessed.append('background')
    if 'foreground' not in merged and 'normal7' in merged:
        merged['foreground'] = merged['normal7']; guessed.append('foreground')
    # nothing but a border colour (or nothing at all): synthesise a neutral dark scheme
    need('background', lambda: '#101014')
    need('foreground', lambda: '#d8d8d8')
    bg, fg = merged['background'], merged['foreground']
    dark = lum(bg) < 0.4
    generic = ['#000000', '#cc5555', '#55aa55', '#ccaa44', '#5588cc', '#aa66cc', '#55aaaa', '#cccccc']
    for i in range(8):
        def fb(i=i):
            if i == 0:
                return mix(bg, '#000000', 0.3) if dark else mix(bg, '#000000', 0.75)
            if i == 7:
                return fg
            if 'bright%d' % i in merged:
                return mix(merged['bright%d' % i], bg, 0.15)
            return generic[i]
        need('normal%d' % i, fb)
    for i in range(8):
        def fb(i=i):
            base = merged['normal%d' % i]
            if i == 0:
                return mix(bg, fg, 0.35)
            return mix(base, '#ffffff' if dark else '#000000', 0.18)
        need('bright%d' % i, fb)
    derived = []
    def soft(k, fallback):
        if k not in merged:
            merged[k] = fallback()
            derived.append(k)
    soft('border_active', lambda: merged.get('accent') or merged['normal4'])
    soft('accent', lambda: merged['border_active'])
    soft('cursor', lambda: fg)
    soft('selection', lambda: mix(bg, fg, 0.22))
    soft('selection_fg', lambda: fg if contrast(fg, merged['selection']) >= contrast(bg, merged['selection']) else bg)
    soft('muted', lambda: merged['bright0'])
    soft('border_inactive', lambda: mix(bg, fg, 0.28))
    soft('bg_light', lambda: mix(bg, fg, 0.09))
    soft('bg_dark', lambda: mix(bg, '#000000', 0.25))
    soft('fg_bright', lambda: merged['bright7'])
    soft('fg_dim', lambda: mix(fg, bg, 0.45))
    mode = merged.pop('mode', None)
    mode_src = 'colors.toml'
    if not mode:
        if os.path.isfile(os.path.join(tdir, 'light.mode')):
            mode, mode_src = 'light', 'light.mode'
        else:
            mode, mode_src = ('dark' if lum(bg) < 0.4 else 'light'), 'background luminance'
    core_guessed = [k for k in guessed if k in CORE]
    h, s = hue(merged['accent'])
    rec = {
        'background': bg, 'foreground': fg, 'cursor': merged['cursor'],
        'selection': merged['selection'], 'selection_foreground': merged['selection_fg'],
        'accent': merged['accent'],
        'normal': [merged['normal%d' % i] for i in range(8)],
        'bright': [merged['bright%d' % i] for i in range(8)],
        'mode': mode, 'mode_source': mode_src,
        'muted': merged['muted'], 'border_active': merged['border_active'], 'border_inactive': merged['border_inactive'],
        'background_light': merged['bg_light'], 'background_dark': merged['bg_dark'],
        'foreground_bright': merged['fg_bright'], 'foreground_dim': merged['fg_dim'],
        'source': used[0] if used else None, 'sources_used': used,
        'field_source': {k: origin[k] for k in sorted(origin)},
        'guessed': guessed, 'derived': derived, 'guessed_core': bool(core_guessed),
        'contrast_fg_bg': contrast(fg, bg), 'accent_hue': h, 'accent_saturation': s,
    }
    return rec, fmt_kind

