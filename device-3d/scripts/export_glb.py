#!/usr/bin/env python3
"""Export any device-3d scene JSON directly to a binary glTF 2.0 (.glb) file with PBR materials.

Python 3.9+ standard library only. Output uses standard glTF units (meters via root 0.001 scale)
and opens directly in Blender, PowerPoint, Windows 3D Viewer, Unity, Unreal, and web viewers.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
import build as scene_build


def hex_to_linear_rgb(h: str):
    r, g, b = int(h[1:3], 16) / 255.0, int(h[3:5], 16) / 255.0, int(h[5:7], 16) / 255.0
    def to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return [round(to_lin(r), 5), round(to_lin(g), 5), round(to_lin(b), 5)]


def sub3(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add3(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def cross3(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def norm3(v):
    l = math.hypot(*v)
    return (v[0] / l, v[1] / l, v[2] / l) if l > 1e-12 else (0.0, 1.0, 0.0)


def poly_area_2d(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def ensure_ccw(pts, ccw=True):
    a = poly_area_2d(pts)
    if (ccw and a < 0) or (not ccw and a > 0):
        return list(reversed(pts))
    return list(pts)


def pt_in_tri_2d(p, a, b, c):
    def sign(u, v, w):
        return (u[0] - w[0]) * (v[1] - w[1]) - (v[0] - w[0]) * (u[1] - w[1])
    d1, d2, d3 = sign(p, a, b), sign(p, b, c), sign(p, c, a)
    has_neg = (d1 < -1e-9) or (d2 < -1e-9) or (d3 < -1e-9)
    has_pos = (d1 > 1e-9) or (d2 > 1e-9) or (d3 > 1e-9)
    return not (has_neg and has_pos)


def merge_hole(outer, hole):
    """Bridge a CW hole polygon into a CCW outer polygon at the rightmost hole vertex."""
    hi = max(range(len(hole)), key=lambda i: hole[i][0])
    hx, hy = hole[hi]
    # Find nearest visible vertex on outer polygon to the right (or closest overall fallback)
    best_oi = None
    best_dist = float('inf')
    for oi, (ox, oy) in enumerate(outer):
        d = math.hypot(ox - hx, oy - hy)
        if ox >= hx - 1e-6 and d < best_dist:
            best_dist = d
            best_oi = oi
    if best_oi is None:
        best_oi = min(range(len(outer)), key=lambda oi: math.hypot(outer[oi][0] - hx, outer[oi][1] - hy))
    hole_rot = hole[hi:] + hole[:hi] + [hole[hi]]
    return outer[:best_oi + 1] + hole_rot + [outer[best_oi]] + outer[best_oi + 1:]


def triangulate_2d(outline, holes=()):
    """Ear-clipping triangulation of a 2D polygon with optional holes. Returns [(p0, p1, p2), ...]."""
    poly = ensure_ccw([(float(x), float(y)) for x, y in outline], ccw=True)
    sorted_holes = sorted(
        [ensure_ccw([(float(x), float(y)) for x, y in h], ccw=False) for h in holes if len(h) >= 3],
        key=lambda h: max(p[0] for p in h),
        reverse=True
    )
    for h in sorted_holes:
        poly = merge_hole(poly, h)

    # Remove consecutive duplicates
    clean = []
    for p in poly:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-8:
            clean.append(p)
    if len(clean) > 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-8:
        clean.pop()

    tris = []
    idxs = list(range(len(clean)))
    guard = len(idxs) * len(idxs) + 50
    while len(idxs) > 3 and guard > 0:
        guard -= 1
        clipped = False
        m = len(idxs)
        for i in range(m):
            ia, ib, ic = idxs[(i - 1) % m], idxs[i], idxs[(i + 1) % m]
            a, b, c = clean[ia], clean[ib], clean[ic]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 1e-9:
                continue
            blocked = False
            for j in range(m):
                ij = idxs[j]
                if ij in (ia, ib, ic):
                    continue
                if pt_in_tri_2d(clean[ij], a, b, c):
                    blocked = True
                    break
            if not blocked:
                tris.append((a, b, c))
                idxs.pop(i)
                clipped = True
                break
        if not clipped:
            # Degenerate fallback: clip smallest positive/non-negative corner
            ia, ib, ic = idxs[0], idxs[1], idxs[2]
            tris.append((clean[ia], clean[ib], clean[ic]))
            idxs.pop(1)
    if len(idxs) == 3:
        tris.append((clean[idxs[0]], clean[idxs[1]], clean[idxs[2]]))
    return tris


def extrude_2d_to_tris(outline, h, holes=()):
    """Extrude 2D polygon + holes symmetrically along Z in [-h/2, +h/2]."""
    hz = h / 2.0
    tris = []
    cap_2d = triangulate_2d(outline, holes)
    for a, b, c in cap_2d:
        tris.append(((a[0], a[1], hz), (b[0], b[1], hz), (c[0], c[1], hz)))
        tris.append(((a[0], a[1], -hz), (c[0], c[1], -hz), (b[0], b[1], -hz)))
    loops = [ensure_ccw([(float(x), float(y)) for x, y in outline], ccw=True)]
    for hl in holes:
        loops.append(ensure_ccw([(float(x), float(y)) for x, y in hl], ccw=False))
    for loop in loops:
        n = len(loop)
        for i in range(n):
            p0, p1 = loop[i], loop[(i + 1) % n]
            b0, b1 = (p0[0], p0[1], -hz), (p1[0], p1[1], -hz)
            t0, t1 = (p0[0], p0[1], hz), (p1[0], p1[1], hz)
            tris.append((b0, b1, t1))
            tris.append((b0, t1, t0))
    return tris


def tessellate_shape(o):
    """Return list of triangles [((x,y,z), (x,y,z), (x,y,z)), ...] and optional per-triangle vertex colors."""
    kind = o['type']
    tris = []
    vcols = None

    if kind == 'box':
        hx, hy, hz = o['size'][0] / 2.0, o['size'][1] / 2.0, o['size'][2] / 2.0
        c = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
             (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        for f in ((4, 5, 6), (4, 6, 7), (1, 0, 3), (1, 3, 2),
                  (0, 4, 7), (0, 7, 3), (5, 1, 2), (5, 2, 6),
                  (3, 7, 6), (3, 6, 2), (0, 1, 5), (0, 5, 4)):
            tris.append((c[f[0]], c[f[1]], c[f[2]]))

    elif kind == 'cylinder':
        rb, rt, hz = float(o['r']), float(o.get('top', o['r'])), float(o['h']) / 2.0
        segs = 36
        for i in range(segs):
            a0, a1 = math.tau * i / segs, math.tau * (i + 1) / segs
            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            b0, b1 = (rb * c0, rb * s0, -hz), (rb * c1, rb * s1, -hz)
            t0, t1 = (rt * c0, rt * s0, hz), (rt * c1, rt * s1, hz)
            if rb > 1e-8:
                tris.append(((0.0, 0.0, -hz), b1, b0))
            if rt > 1e-8:
                tris.append(((0.0, 0.0, hz), t0, t1))
            if rb > 1e-8:
                tris.append((b0, b1, t1))
            if rt > 1e-8:
                tris.append((b0, t1, t0))

    elif kind == 'sphere':
        r = float(o['r'])
        nu, nv = 24, 14
        def sp(iu, iv):
            phi = math.pi * iv / nv
            th = math.tau * iu / nu
            return (r * math.sin(phi) * math.cos(th), r * math.cos(phi), r * math.sin(phi) * math.sin(th))
        for iv in range(nv):
            for iu in range(nu):
                p00, p10 = sp(iu, iv), sp(iu + 1, iv)
                p01, p11 = sp(iu, iv + 1), sp(iu + 1, iv + 1)
                if iv > 0:
                    tris.append((p00, p10, p11))
                if iv < nv - 1:
                    tris.append((p00, p11, p01))

    elif kind == 'torus':
        R, tube = float(o['r']), float(o['tube'])
        arc = math.radians(float(o.get('arc', 360.0)))
        nu = max(12, int(round(48 * arc / math.tau)))
        nv = 14
        def tp(iu, iv):
            u = arc * iu / nu
            v = math.tau * iv / nv
            rr = R + tube * math.cos(v)
            return (rr * math.cos(u), rr * math.sin(u), tube * math.sin(v))
        for iu in range(nu):
            for iv in range(nv):
                p00, p10 = tp(iu, iv), tp(iu + 1, iv)
                p01, p11 = tp(iu, iv + 1), tp(iu + 1, iv + 1)
                tris.append((p00, p10, p11))
                tris.append((p00, p11, p01))

    elif kind == 'ring':
        ri, ro, h = float(o['inner']), float(o['r']), float(o['h'])
        st = math.radians(float(o.get('start', 0.0)))
        arc = math.radians(float(o.get('arc', 360.0)))
        segs = max(8, int(round(36 * arc / math.tau)))
        if arc >= math.tau - 1e-6:
            outer = [(ro * math.cos(st + math.tau * i / segs), ro * math.sin(st + math.tau * i / segs)) for i in range(segs)]
            inner = [(ri * math.cos(st + math.tau * i / segs), ri * math.sin(st + math.tau * i / segs)) for i in range(segs)]
            tris = extrude_2d_to_tris(outer, h, [inner])
        else:
            poly = [(ro * math.cos(st + arc * i / segs), ro * math.sin(st + arc * i / segs)) for i in range(segs + 1)]
            poly += [(ri * math.cos(st + arc * i / segs), ri * math.sin(st + arc * i / segs)) for i in range(segs, -1, -1)]
            tris = extrude_2d_to_tris(poly, h)

    elif kind == 'plate':
        holes = []
        for hx, hy, hr in o.get('holes', []):
            holes.append([(hx + hr * math.cos(math.tau * i / 20), hy + hr * math.sin(math.tau * i / 20)) for i in range(20)])
        for cut in o.get('cutouts', []):
            holes.append(cut)
        tris = extrude_2d_to_tris(o['outline'], float(o['h']), holes)

    elif kind == 'lathe':
        prof = o['profile']
        segs = int(o.get('segments', 40))
        st = math.radians(float(o.get('start', 0.0)))
        arc = math.radians(float(o.get('arc', 360.0)))
        for i in range(len(prof) - 1):
            r0, z0 = float(prof[i][0]), float(prof[i][1])
            r1, z1 = float(prof[i + 1][0]), float(prof[i + 1][1])
            for j in range(segs):
                a0 = st + arc * j / segs
                a1 = st + arc * (j + 1) / segs
                p00 = (r0 * math.cos(a0), r0 * math.sin(a0), z0)
                p10 = (r0 * math.cos(a1), r0 * math.sin(a1), z0)
                p01 = (r1 * math.cos(a0), r1 * math.sin(a0), z1)
                p11 = (r1 * math.cos(a1), r1 * math.sin(a1), z1)
                if r0 > 1e-8:
                    tris.append((p00, p10, p11))
                if r1 > 1e-8:
                    tris.append((p00, p11, p01))

    elif kind in ('path', 'helix'):
        if kind == 'helix':
            r0, r1 = float(o['r']), float(o.get('top', o['r']))
            h, turns, tube = float(o['h']), float(o['turns']), float(o['tube'])
            n = max(24, int(round(turns * 20)))
            pts = []
            for i in range(n + 1):
                t = i / n
                ang = t * turns * math.tau
                rr = r0 + (r1 - r0) * t
                pts.append((rr * math.cos(ang), rr * math.sin(ang), -h / 2.0 + h * t))
            closed = False
        else:
            pts = [tuple(float(v) for v in p) for p in o['points']]
            tube = float(o['r'])
            closed = bool(o.get('closed', False))
        n = len(pts)
        nv = 8
        rings = []
        for i in range(n):
            p_prev = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
            p_next = pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
            tang = norm3(sub3(p_next, p_prev))
            up = (0.0, 0.0, 1.0) if abs(tang[2]) < 0.9 else (1.0, 0.0, 0.0)
            b1 = norm3(cross3(tang, up))
            b2 = norm3(cross3(tang, b1))
            ring = []
            for j in range(nv):
                a = math.tau * j / nv
                ca, sa = math.cos(a) * tube, math.sin(a) * tube
                ring.append((pts[i][0] + b1[0] * ca + b2[0] * sa,
                             pts[i][1] + b1[1] * ca + b2[1] * sa,
                             pts[i][2] + b1[2] * ca + b2[2] * sa))
            rings.append(ring)
        seg_count = n if closed else n - 1
        for i in range(seg_count):
            r_a, r_b = rings[i], rings[(i + 1) % n]
            for j in range(nv):
                jn = (j + 1) % nv
                tris.append((r_a[j], r_b[j], r_b[jn]))
                tris.append((r_a[j], r_b[jn], r_a[jn]))

    elif kind == 'loft':
        secs = [[tuple(float(x) for x in p) for p in sec] for sec in o['sections']]
        m, n = len(secs), len(secs[0])
        for s in range(m - 1):
            for j in range(n):
                jn = (j + 1) % n
                tris.append((secs[s][j], secs[s][jn], secs[s + 1][jn]))
                tris.append((secs[s][j], secs[s + 1][jn], secs[s + 1][j]))
        if o.get('cap', True):
            for ring_idx, flip in ((0, True), (m - 1, False)):
                sec = secs[ring_idx]
                ctr = (sum(p[0] for p in sec) / n, sum(p[1] for p in sec) / n, sum(p[2] for p in sec) / n)
                for j in range(n):
                    jn = (j + 1) % n
                    tris.append((ctr, sec[jn], sec[j]) if flip else (ctr, sec[j], sec[jn]))

    elif kind == 'mesh':
        pts = [tuple(float(x) for x in p) for p in o['points']]
        cols = o.get('colors')
        if cols:
            vcols = []
        for i0, i1, i2 in o['faces']:
            tris.append((pts[i0], pts[i1], pts[i2]))
            if vcols is not None:
                vcols.append((tuple(cols[i0]), tuple(cols[i1]), tuple(cols[i2])))

    return tris, vcols


def export_glb_bytes(d) -> bytes:
    """Convert a validated scene dict into binary glTF 2.0 (.glb) bytes."""
    gltf_mats = []
    mat_map = {}
    gltf_meshes = []
    gltf_nodes = [{'name': 'device_root', 'scale': [0.001, 0.001, 0.001], 'children': []}]
    buffer_views = []
    accessors = []
    bin_chunks = []
    byte_offset = 0

    def push_f32(vals, target, vtype, min_max=None):
        nonlocal byte_offset
        raw = struct.pack(f'<{len(vals)}f', *vals)
        bv_idx = len(buffer_views)
        buffer_views.append({'buffer': 0, 'byteOffset': byte_offset, 'byteLength': len(raw), 'target': target})
        bin_chunks.append(raw)
        byte_offset += len(raw)
        acc = {'bufferView': bv_idx, 'componentType': 5126, 'count': len(vals) // 3, 'type': vtype}
        if min_max:
            acc['min'], acc['max'] = min_max
        idx = len(accessors)
        accessors.append(acc)
        return idx

    def get_mat(col_hex, metal, rough, alpha, has_vc):
        key = (col_hex if not has_vc else '#ffffff', round(metal, 3), round(rough, 3), round(alpha, 3))
        if key in mat_map:
            return mat_map[key]
        rgb = hex_to_linear_rgb(key[0])
        gm = {
            'pbrMetallicRoughness': {
                'baseColorFactor': [rgb[0], rgb[1], rgb[2], key[3]],
                'metallicFactor': key[1],
                'roughnessFactor': key[2]
            },
            'doubleSided': True
        }
        if key[3] < 0.999:
            gm['alphaMode'] = 'BLEND'
        idx = len(gltf_mats)
        gltf_mats.append(gm)
        mat_map[key] = idx
        return idx

    def walk(items, part, chain, buckets):
        for o in items:
            ch = chain + (o,)
            if o['type'] == 'group':
                walk(o['items'], part, ch, buckets)
                continue
            tris, vcols = tessellate_shape(o)
            if not tris:
                continue
            has_vc = vcols is not None
            mi = get_mat(o.get('color', part['color']), float(o.get('metal', 0.25)),
                         float(o.get('rough', 0.38)), float(o.get('alpha', 1.0)), has_vc)
            bkey = (mi, has_vc)
            bk = buckets.setdefault(bkey, {'mi': mi, 'pos': [], 'norm': [], 'col': [] if has_vc else None})
            for ti, (p0, p1, p2) in enumerate(tris):
                w0 = scene_build.world(p0, ch)
                w1 = scene_build.world(p1, ch)
                w2 = scene_build.world(p2, ch)
                n = norm3(cross3(sub3(w1, w0), sub3(w2, w0)))
                bk['pos'].extend((*w0, *w1, *w2))
                bk['norm'].extend((*n, *n, *n))
                if has_vc:
                    c0, c1, c2 = vcols[ti]
                    bk['col'].extend((*c0, *c1, *c2))

    for part in d['parts']:
        if part.get('hidden'):
            continue
        buckets = {}
        walk(part['items'], part, (), buckets)
        prims = []
        for bk in buckets.values():
            pos = bk['pos']
            if not pos:
                continue
            xs, ys, zs = pos[0::3], pos[1::3], pos[2::3]
            mm = ([min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)])
            attrs = {
                'POSITION': push_f32(pos, 34962, 'VEC3', mm),
                'NORMAL': push_f32(bk['norm'], 34962, 'VEC3')
            }
            if bk['col'] is not None:
                attrs['COLOR_0'] = push_f32(bk['col'], 34962, 'VEC3')
            prims.append({'attributes': attrs, 'material': bk['mi']})
        if prims:
            m_idx = len(gltf_meshes)
            gltf_meshes.append({'name': part['id'], 'primitives': prims})
            n_idx = len(gltf_nodes)
            gltf_nodes.append({'name': part['id'], 'mesh': m_idx})
            gltf_nodes[0]['children'].append(n_idx)

    bin_pad = (4 - (byte_offset % 4)) % 4
    bin_total = byte_offset + bin_pad
    gltf = {
        'asset': {'version': '2.0', 'generator': 'device-3d export_glb.py v4.0'},
        'scene': 0,
        'scenes': [{'name': d['title'], 'nodes': [0]}],
        'nodes': gltf_nodes,
        'meshes': gltf_meshes,
        'materials': gltf_mats,
        'bufferViews': buffer_views,
        'accessors': accessors,
        'buffers': [{'byteLength': bin_total}]
    }
    json_bytes = json.dumps(gltf, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    json_pad = (4 - (len(json_bytes) % 4)) % 4
    json_len = len(json_bytes) + json_pad
    total_len = 12 + 8 + json_len + 8 + bin_total

    header = struct.pack('<III', 0x46546C67, 2, total_len)
    json_hdr = struct.pack('<II', json_len, 0x4E4F534A)
    bin_hdr = struct.pack('<II', bin_total, 0x004E4942)
    return b''.join([header, json_hdr, json_bytes, b' ' * json_pad, bin_hdr, *bin_chunks, b'\x00' * bin_pad])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('scene', type=Path, help='input device-3d scene JSON')
    ap.add_argument('output', type=Path, help='output .glb file')
    ap.add_argument('--force', action='store_true', help='overwrite existing output')
    args = ap.parse_args()
    try:
        d = json.loads(args.scene.read_text(encoding='utf-8-sig'))
        scene_build.validate(d, base_dir=args.scene.resolve().parent)
        scene_build.check(args.output.suffix.lower() == '.glb', 'output must end with .glb')
        glb = export_glb_bytes(d)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        mode = 'wb' if args.force else 'xb'
        with args.output.open(mode) as f:
            f.write(glb)
        print(f'OK GLB -> {args.output} ({len(glb):,} bytes)')
    except (ValueError, OSError) as e:
        sys.exit(f'ERROR: {e}')


if __name__ == '__main__':
    main()
