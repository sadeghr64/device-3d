#!/usr/bin/env python3
"""Check a device scene (v1/v2/v2.5) and emit an offline HTML viewer. Python 3.9+; standard library only."""
import argparse
import base64
import copy
import html
import json
import math
from pathlib import Path
import re
import sys

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
ZERO = (0, 0, 0)
ONE = (1, 1, 1)
MODES = ('solid', 'glass', 'xray', 'explode', 'cut', 'wire', 'clay')
CUT_STYLES = ('half', 'quarter', 'slice')
BASES = ('documented', 'analogous', 'inferred', 'concept')
TEXTURES = ('concrete', 'tile', 'raised', 'plaster', 'metal', 'rack', 'foliage', 'asphalt', 'wood',
            'steel', 'painted', 'insulation', 'grating', 'ceramic')
THEMES = ('dark', 'light', 'studio')
IMG_MIMES = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.webp': 'image/webp', '.gif': 'image/gif', '.bmp': 'image/bmp'
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(obj, required, optional=''):
    check(isinstance(obj, dict), 'expected an object')
    missing = set(required.split()) - obj.keys()
    extra = obj.keys() - set((required + ' ' + optional).split())
    check(not missing, f'missing keys: {sorted(missing)}')
    check(not extra, f'unknown keys: {sorted(extra)}')


def seq(a, n=1):
    check(isinstance(a, list) and len(a) >= n, f'expected a list with at least {n} elements')
    return a


def text(s):
    check(isinstance(s, str) and s.strip(), 'expected non-empty text')


def number(x, low=-1e8, high=1e8):
    check(type(x) in (int, float) and math.isfinite(x) and low <= x <= high, f'expected number in [{low},{high}], got {x!r}')
    return x


def integer(x, low=0, high=100000):
    check(type(x) is int and low <= x <= high, f'expected integer in [{low},{high}], got {x!r}')
    return x


def vec(v, n=3, positive=False, direction=False):
    check(isinstance(v, (list, tuple)) and len(v) == n, f'expected a {n}-vector: {v!r}')
    for x in v:
        number(x, 1e-8 if positive else -1e8)
    if direction:
        check(math.hypot(*v) > 1e-8, 'direction cannot be zero')
    return v


def color(s):
    check(isinstance(s, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', s), f'expected #RRGGBB, got {s!r}')


def unique(name, ids):
    text(name)
    check(re.fullmatch('[A-Za-z][A-Za-z0-9_-]*', name) and name not in ids, f'invalid/duplicate identifier {name!r}')
    return name


def world(point, chain):
    # Three.js Object3D order on column vectors: local scale, then Euler XYZ (Z, Y, X), then translate; parent last.
    x, y, z = vec(point)
    for item in reversed(chain):
        sx, sy, sz = item.get('scale', ONE)
        x, y, z = x * sx, y * sy, z * sz
        a, b, c = map(math.radians, item.get('rot', ZERO))
        co, si = math.cos, math.sin
        x, y = co(c)*x - si(c)*y, si(c)*x + co(c)*y
        x, z = co(b)*x + si(b)*z, -si(b)*x + co(b)*z
        y, z = co(a)*y - si(a)*z, si(a)*y + co(a)*z
        dx, dy, dz = item.get('at', ZERO)
        x, y, z = x+dx, y+dy, z+dz
    return x, y, z


def point_in_poly(x, y, outline):
    inside = False
    min_dist = float('inf')
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        dx, dy = bx-ax, by-ay
        if dx == dy == 0:
            continue
        if (ay > y) != (by > y) and x < ax + dx*(y-ay)/dy:
            inside = not inside
        t = min(1, max(0, ((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
        min_dist = min(min_dist, math.hypot(x-ax-t*dx, y-ay-t*dy))
    return inside, min_dist


def check_holes(outline, holes):
    # Simple polygons only. Test the center and the nearest point on every edge.
    for i, (x, y, r) in enumerate(holes):
        inside, min_dist = point_in_poly(x, y, outline)
        check(min_dist > r, f'hole {i} touches or crosses plate edge')
        check(inside, f'hole {i} outside plate')
        for j, (u, v, s) in enumerate(holes[:i]):
            check(math.hypot(x-u, y-v) > r+s, f'plate holes {i} and {j} touch or overlap')


def check_cutouts(outline, cutouts):
    for ci, poly in enumerate(cutouts):
        pts = seq(poly, 3)
        for p in pts:
            x, y = vec(p, 2)
            inside, min_dist = point_in_poly(x, y, outline)
            check(inside and min_dist > 1e-8, f'cutout {ci} vertex outside or on plate edge')


def coaxial(f, tags):
    """Check ideal circular envelopes in reference pose, not faceted render meshes."""
    fields(f, 'name bore insert', 'hole axisTol minClearance minDepth')
    text(f['name'])
    name = f['name']
    for k in ('bore', 'insert'):
        text(f[k])
        check(f[k] in tags, f'{name}: unknown tag {f[k]}')
    check(f['bore'] != f['insert'], f'{name}: same shape twice')
    outer, inner = tags[f['bore']], tags[f['insert']]
    for ch in (outer, inner):
        for node in ch:
            check(tuple(node.get('scale', ONE)) == ONE, f'{name}: coaxial fits do not support scaled shapes')
    b, p = outer[-1], inner[-1]
    check(p['type'] in ('ring', 'cylinder') and p.get('arc', 360) == 360, f'{name}: insert must be a full ring or cylinder')
    if b['type'] == 'plate':
        i = f.get('hole')
        check(type(i) is int and 0 <= i < len(b.get('holes', [])), f'{name}: expected a zero-based hole index')
        x, y, radius = b['holes'][i]
    else:
        check(b['type'] == 'ring' and b.get('arc', 360) == 360 and 'hole' not in f, f'{name}: expected a full ring or plate with a hole')
        x, y, radius = 0, 0, b['inner']
    center = world([x, y, 0], outer)
    unit = [v-c for v, c in zip(world([x, y, 1], outer), center)]
    length = math.hypot(*unit)
    check(length > 0, f'{name}: invalid axis')
    unit = [u/length for u in unit]
    along, offsets = [], []
    for z in (-p['h']/2, p['h']/2):
        delta = [v-c for v, c in zip(world([0, 0, z], inner), center)]
        s = sum(v*u for v, u in zip(delta, unit))
        along.append(s)
        offsets.append([v-s*u for v, u in zip(delta, unit)])
    check(math.dist(*offsets) <= 1e-7*p['h'] + 1e-9, f'{name}: axes are not parallel')
    error = max(math.hypot(*d) for d in offsets)
    clearance = radius - max(p['r'], p.get('top', 0)) - error
    depth = min(max(along), b['h']/2) - max(min(along), -b['h']/2)
    check(error <= number(f.get('axisTol', .01), 0)+1e-9, f'{name}: axis offset {error:.6g} mm')
    check(clearance+1e-9 >= number(f.get('minClearance', 0), 0), f'{name}: radial clearance {clearance:.6g} mm')
    check(depth > 1e-9 and depth+1e-9 >= number(f.get('minDepth', 0), 0), f'{name}: insufficient engagement ({max(0, depth):.6g} mm)')
    print(f'PASS {name}: axis offset {error:.6g}, radial clearance {clearance:.6g}, engagement {depth:.6g} mm')


SHAPES = {
    'group': ('items', ''), 'box': ('size', 'radius'), 'sphere': ('r', ''),
    'cylinder': ('r h', 'top'), 'ring': ('inner r h', 'start arc'),
    'torus': ('r tube', 'arc'), 'path': ('points r', 'closed'),
    'plate': ('outline h', 'holes cutouts bevel'),
    'lathe': ('profile', 'start arc segments'),
    'helix': ('r h turns tube', 'top segments'),
    'loft': ('sections', 'cap'),
    'mesh': ('points faces', 'colors')
}


def shapes(items, tags, parent=()):
    check(len(parent) < 20, 'group nesting limit exceeded')
    for o in seq(items):
        check(isinstance(o, dict) and isinstance(o.get('type'), str) and o['type'] in SHAPES, 'unknown or missing shape type')
        kind = o['type']
        req, opt = SHAPES[kind]
        fields(o, 'type '+req, 'at rot scale tag '+opt+(' color metal rough alpha tex texScale' if kind != 'group' else ''))
        for k in ('at', 'rot'):
            vec(o.get(k, ZERO))
        if 'scale' in o:
            vec(o['scale'], positive=True)
        if 'tex' in o:
            check(o['tex'] in TEXTURES, f'unknown texture preset {o["tex"]!r}')
        if 'texScale' in o:
            vec(o['texScale'], n=2, positive=True)
        chain = parent + (o,)
        if 'tag' in o:
            tags[unique(o['tag'], tags)] = chain
        if 'color' in o:
            color(o['color'])
        for k in ('metal', 'rough', 'alpha'):
            if k in o:
                number(o[k], 0, 1)
        for k in ('r', 'inner', 'h', 'tube', 'arc'):
            if k in o:
                number(o[k], 1e-8, 360 if k == 'arc' else 1e8)
        if 'start' in o:
            number(o['start'])
        if kind == 'group':
            shapes(o['items'], tags, chain)
        elif kind == 'box':
            size = vec(o['size'], positive=True)
            number(o.get('radius', 0), 0, min(size)/2)
        elif kind == 'cylinder':
            number(o.get('top', 0), 0)
        elif kind == 'ring':
            check(o['inner'] < o['r'], 'ring inner radius >= outer radius')
        elif kind == 'plate':
            for p in seq(o['outline'], 3):
                vec(p, 2)
            for p in seq(o.get('holes', []), 0):
                vec(p)
                number(p[2], 1e-8)
            check_holes(o['outline'], o.get('holes', []))
            if 'cutouts' in o:
                check_cutouts(o['outline'], seq(o['cutouts'], 0))
            if 'bevel' in o:
                number(o['bevel'], 0, o['h'] / 2)
        elif kind == 'lathe':
            prof = seq(o['profile'], 2)
            max_r = 0.0
            for pt in prof:
                pr, pz = vec(pt, 2)
                number(pr, 0)
                max_r = max(max_r, pr)
            check(max_r > 1e-8, 'lathe profile must have positive radius')
            if 'segments' in o:
                integer(o['segments'], 6, 128)
        elif kind == 'helix':
            number(o['turns'], 1e-4, 200)
            if 'top' in o:
                number(o['top'], 1e-8)
            if 'segments' in o:
                integer(o['segments'], 16, 640)
        elif kind == 'loft':
            secs = seq(o['sections'], 2)
            n_ring = len(seq(secs[0], 3))
            for sec in secs:
                pts_s = seq(sec, 3)
                check(len(pts_s) == n_ring, 'loft sections must all have the same number of points')
                for p in pts_s:
                    vec(p)
            if 'cap' in o:
                check(isinstance(o['cap'], bool), 'loft cap must be Boolean')
        elif kind in ('mesh', 'path'):
            pts = seq(o['points'], 3 if kind == 'mesh' or o.get('closed') else 2)
            for p in pts:
                vec(p)
            if kind == 'mesh':
                for face in seq(o['faces']):
                    vec(face)
                    check(all(type(i) is int and 0 <= i < len(pts) for i in face) and len(set(face)) == 3, 'invalid triangle indices')
                if 'colors' in o:
                    cols = seq(o['colors'], 1)
                    check(len(cols) == len(pts), 'mesh colors length must match points length')
                    for c in cols:
                        rgb = vec(c, 3)
                        for ch in rgb:
                            number(ch, 0, 1)
            else:
                check(isinstance(o.get('closed', False), bool), 'closed must be Boolean')
                check(all(a != b for a, b in zip(pts, pts[1:])), 'duplicate path point')
                check(not o.get('closed') or pts[0] != pts[-1], 'do not repeat first point of closed path')


def validate(d, base_dir=None):
    fields(d, 'title note parts', 'subtitle mode theme view spread opacity sources specs refImages views motions joints fits')
    for k in ('title', 'note', 'subtitle'):
        if k in d:
            text(d[k])
    check(d.get('mode', 'glass') in MODES, 'invalid mode')
    check(d.get('theme', 'dark') in THEMES, 'invalid theme')
    number(d.get('spread', 80), 0, 100)
    number(d.get('opacity', 75), 0, 100)
    if 'view' in d:
        vec(d['view'], direction=True)
    sources = seq(d.get('sources', []), 0)
    for s in sources:
        text(s)
    for sp in seq(d.get('specs', []), 0):
        fields(sp, 'label value')
        text(sp['label'])
        text(sp['value'])
    for ri in seq(d.get('refImages', []), 0):
        fields(ri, 'name', 'src file opacity')
        text(ri['name'])
        check(('src' in ri) ^ ('file' in ri), 'refImage needs exactly one of src or file')
        if 'src' in ri:
            text(ri['src'])
            check(ri['src'].startswith('data:image/'), 'refImage src must be an offline data:image/ URI')
        if 'file' in ri:
            text(ri['file'])
            if base_dir is not None:
                p = (Path(base_dir) / ri['file']).resolve()
                check(p.is_file() and p.suffix.lower() in IMG_MIMES, f'refImage file not found or unsupported: {ri["file"]}')
        if 'opacity' in ri:
            number(ri['opacity'], 0, 100)
    motions_map, ids, tags = {}, set(), {}
    for m in seq(d.get('motions', []), 0):
        fields(m, 'id name type axis max', 'pivot min initial')
        mid = unique(m['id'], motions_map)
        text(m['name'])
        check(m['type'] in ('rotate', 'slide'), 'invalid motion type')
        vec(m['axis'], direction=True)
        vec(m.get('pivot', ZERO))
        lo, hi = number(m.get('min', 0)), number(m['max'])
        check(lo < hi and lo <= 0 <= hi, 'motion interval must contain zero')
        number(m.get('initial', 0), lo, hi)
        motions_map[mid] = (lo, hi)
    for p in seq(d['parts']):
        fields(p, 'id name info basis color items', 'shell hidden shift motion refs material code qty callout')
        ids.add(unique(p['id'], ids))
        text(p['name'])
        text(p['info'])
        color(p['color'])
        check(isinstance(p.get('shell', False), bool), 'shell must be Boolean')
        check(isinstance(p.get('hidden', False), bool), 'hidden must be Boolean')
        vec(p.get('shift', ZERO))
        if 'motion' in p:
            check(isinstance(p['motion'], str) and p['motion'] in motions_map, 'undefined motion')
        if 'material' in p:
            text(p['material'])
        if 'code' in p:
            text(p['code'])
        if 'qty' in p:
            integer(p['qty'], 1, 100000)
        if 'callout' in p:
            vec(p['callout'])
        check(p['basis'] in BASES, 'unknown evidence basis')
        need_ref = 1 if p['basis'] in ('documented', 'analogous') else 0
        refs = seq(p.get('refs', []), need_ref)
        check(all(type(i) is int and 1 <= i <= len(sources) for i in refs), 'invalid source index')
        try:
            shapes(p['items'], tags)
        except ValueError as e:
            raise ValueError(f"part {p['id']}: {e}") from e
    check(not set(motions_map).difference(p.get('motion') for p in d['parts']), 'unused motion')
    for v in seq(d.get('views', []), 0):
        fields(v, 'name from', 'at radius mode spread opacity cut only hide motions')
        text(v['name'])
        vec(v['from'], direction=True)
        vec(v.get('at', ZERO))
        number(v.get('radius', 1), 1e-8)
        check(v.get('mode', 'solid') in MODES, 'invalid view mode')
        if 'spread' in v:
            number(v['spread'], 0, 100)
        if 'opacity' in v:
            number(v['opacity'], 0, 100)
        if 'cut' in v:
            fields(v['cut'], '', 'axis pos flip style')
            if 'axis' in v['cut']:
                check(v['cut']['axis'] in ('X', 'Y', 'Z'), 'invalid cut axis')
            if 'pos' in v['cut']:
                number(v['cut']['pos'], 0, 100)
            if 'flip' in v['cut']:
                check(isinstance(v['cut']['flip'], bool), 'cut flip must be Boolean')
            if 'style' in v['cut']:
                check(v['cut']['style'] in CUT_STYLES, 'invalid cut style')
        check(not ('only' in v and 'hide' in v), 'view cannot specify both only and hide')
        for vk in ('only', 'hide'):
            if vk in v:
                plist = seq(v[vk], 1)
                for pid in plist:
                    check(isinstance(pid, str) and pid in ids, f'view {v["name"]}: unknown part {pid!r}')
        if 'motions' in v:
            check(isinstance(v['motions'], dict), 'view motions must be an object')
            for mid, val in v['motions'].items():
                check(mid in motions_map, f'view {v["name"]}: unknown motion {mid!r}')
                lo, hi = motions_map[mid]
                number(val, lo, hi)
    modes = {d.get('mode')} | {v.get('mode') for v in d.get('views', [])}
    check('glass' not in modes or any(p.get('shell') for p in d['parts']), 'glass mode needs a shell')
    check('explode' not in modes or any(any(p.get('shift', ZERO)) for p in d['parts']), 'explode mode needs a nonzero shift')
    eff_init_mode = d.get('mode') or ('glass' if any(p.get('shell') for p in d['parts']) else 'solid')
    if eff_init_mode == 'glass':
        check(any(p.get('shell') and not p.get('hidden') for p in d['parts']),
              'initial glass mode needs at least one visible (non-hidden) shell')
    for v in d.get('views', []):
        if v.get('mode') == 'glass':
            if 'only' in v:
                vis = [p for p in d['parts'] if p['id'] in v['only']]
            elif 'hide' in v:
                vis = [p for p in d['parts'] if p['id'] not in v['hide']]
            else:
                vis = d['parts']
            check(any(p.get('shell') for p in vis), f'view {v["name"]}: glass view hides all shell parts')
    for f in seq(d.get('fits', []), 0):
        coaxial(f, tags)
    for j in seq(d.get('joints', []), 0):
        fields(j, 'name a b', 'pa pb tolerance')
        text(j['name'])
        for key in ('a', 'b'):
            text(j[key])
            check(j[key] in tags, f"unknown tag {j[key]}")
        a = world(j.get('pa', ZERO), tags[j['a']])
        b = world(j.get('pb', ZERO), tags[j['b']])
        gap = math.dist(a, b)
        check(gap <= number(j.get('tolerance', 0.01), 0) + 1e-9, f"{j['name']}: anchors miss by {gap:.6g} mm")
        print(f"PASS {j['name']}: {gap:.6g} mm")


def resolve_ref_images(d, base_dir=None):
    """Return a copy of scene dict with local refImages[].file embedded as base64 data URIs."""
    if not d.get('refImages'):
        return d
    out = copy.deepcopy(d)
    for ri in out['refImages']:
        if 'file' in ri:
            check(base_dir is not None, 'base_dir required to embed refImage file')
            p = (Path(base_dir) / ri.pop('file')).resolve()
            mime = IMG_MIMES.get(p.suffix.lower())
            check(p.is_file() and mime, f'refImage file not found or unsupported: {p.name}')
            b64 = base64.b64encode(p.read_bytes()).decode('ascii')
            ri['src'] = f'data:{mime};base64,{b64}'
    return out


def build(d, base_dir=None):
    def asset(name):
        return (ASSETS / name).read_text(encoding='utf-8')
    payload = resolve_ref_images(d, base_dir)
    # Store scene as JSON text, not browser code. Insert it last.
    scene = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace('<', r'\u003c')
    values = {
        'FONT': base64.b64encode((ASSETS / 'Vazirmatn.ttf').read_bytes()).decode('ascii'),
        'ENGINE': asset('engine.js'), 'APP': asset('viewer.js'),
        'LICENSES': asset('THREE-LICENSE.txt')+'\n'+asset('VAZIR-LICENSE.txt'),
        'TITLE': html.escape(d['title']), 'SCENE': scene
    }
    return re.sub(r'@@([A-Z]+)@@', lambda m: values[m[1]], asset('viewer.html'))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('scene', type=Path)
    ap.add_argument('output', type=Path, nargs='?', help='output .html file; omit to check only')
    ap.add_argument('--force', action='store_true', help='replace an existing HTML file')
    args = ap.parse_args()
    try:
        d = json.loads(args.scene.read_text(encoding='utf-8-sig'))
        base_dir = args.scene.resolve().parent
        validate(d, base_dir=base_dir)
        print(f"OK: {len(d['parts'])} parts, {len(d.get('joints', []))} anchor checks, {len(d.get('fits', []))} coaxial checks")
        if args.output:
            check(args.output.suffix.lower() == '.html' and args.output.resolve() != args.scene.resolve(), 'use a distinct .html output')
            content = build(d, base_dir=base_dir)
            args.output.parent.mkdir(exist_ok=True, parents=True)
            with args.output.open('w' if args.force else 'x', encoding='utf-8', newline='\n') as f:
                f.write(content)
            print(args.output)
    except (ValueError, OSError, RecursionError) as e:
        sys.exit(f'ERROR: {e}')


if __name__ == '__main__':
    main()
