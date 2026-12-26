"""Reusable parametric geometry builders for device-3d JSON scenes. Python 3.9+ stdlib only."""
import math


def regular_polygon(r, n, phase_deg=0.0):
    """Return [[x, y], ...] for an n-sided regular polygon of circumradius r."""
    p0 = math.radians(phase_deg)
    return [[round(r * math.cos(p0 + math.tau * i / n), 4),
             round(r * math.sin(p0 + math.tau * i / n), 4)] for i in range(n)]


def rounded_rect(w, h, r=0.0, segs=4):
    """Return [[x, y], ...] outline for a centered w x h rectangle with corner radius r."""
    r = max(0.0, min(r, min(w, h) / 2 - 1e-4))
    hw, hh = w / 2, h / 2
    if r <= 1e-6:
        return [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]]
    pts = []
    corners = [(hw - r, -hh + r, -math.pi / 2),
               (hw - r, hh - r, 0.0),
               (-hw + r, hh - r, math.pi / 2),
               (-hw + r, -hh + r, math.pi)]
    for cx, cy, a0 in corners:
        for i in range(segs + 1):
            a = a0 + (math.pi / 2) * (i / segs)
            pts.append([round(cx + r * math.cos(a), 4), round(cy + r * math.sin(a), 4)])
    return pts


def rect_cutout(cx, cy, w, h):
    """Return a polygonal cutout [[x, y], ...] for plate.cutouts centered at (cx, cy)."""
    hw, hh = w / 2, h / 2
    return [[cx - hw, cy - hh], [cx + hw, cy - hh], [cx + hw, cy + hh], [cx - hw, cy + hh]]


def radial_array(items, count, start_deg=0.0, axis='z'):
    """Replicate a list of shapes evenly around X, Y, or Z axis."""
    idx = {'x': 0, 'y': 1, 'z': 2}[axis.lower()]
    out = []
    for i in range(count):
        rot = [0.0, 0.0, 0.0]
        rot[idx] = round(start_deg + 360.0 * i / count, 4)
        out.append({'type': 'group', 'rot': rot, 'items': items})
    return out


def linear_array(items, count, step):
    """Replicate items linearly with step=[dx, dy, dz], centered around origin."""
    sx, sy, sz = step
    off = (count - 1) / 2
    out = []
    for i in range(count):
        k = i - off
        out.append({'type': 'group', 'at': [round(k * sx, 4), round(k * sy, 4), round(k * sz, 4)], 'items': items})
    return out


def bolt_circle_holes(pcd, count, hole_r, start_deg=0.0):
    """Return [[x, y, r], ...] for circular holes arranged on pitch circle diameter pcd."""
    rad_p = pcd / 2
    p0 = math.radians(start_deg)
    return [[round(rad_p * math.cos(p0 + math.tau * i / count), 4),
             round(rad_p * math.sin(p0 + math.tau * i / count), 4),
             hole_r] for i in range(count)]


def hex_bolt(shank_r, shank_len, head_af=None, head_h=None, at=(0, 0, 0), rot=(0, 0, 0),
             color='#b9c8d8', metal=0.82, rough=0.28):
    """Hex-head bolt aligned along local Z: head at +Z, shank extending toward -Z from z=0."""
    head_af = head_af if head_af is not None else shank_r * 3.2
    head_h = head_h if head_h is not None else shank_r * 1.4
    head_r = head_af / math.sqrt(3)
    return {
        'type': 'group', 'at': list(at), 'rot': list(rot), 'items': [
            {'type': 'plate', 'outline': regular_polygon(head_r, 6), 'h': head_h,
             'bevel': min(head_h * 0.14, shank_r * 0.25), 'at': [0, 0, head_h / 2],
             'color': color, 'metal': metal, 'rough': rough},
            {'type': 'cylinder', 'r': shank_r, 'h': shank_len, 'at': [0, 0, -shank_len / 2],
             'color': color, 'metal': metal, 'rough': min(1.0, rough + 0.08)}
        ]
    }


def hex_nut(bore_r, af=None, h=None, at=(0, 0, 0), rot=(0, 0, 0),
            color='#b9c8d8', metal=0.82, rough=0.28):
    """Hex nut centered at local origin along Z."""
    af = af if af is not None else bore_r * 3.2
    h = h if h is not None else bore_r * 1.6
    outer_r = af / math.sqrt(3)
    return {
        'type': 'plate', 'outline': regular_polygon(outer_r, 6), 'holes': [[0, 0, bore_r]],
        'h': h, 'bevel': min(h * 0.14, bore_r * 0.2), 'at': list(at), 'rot': list(rot),
        'color': color, 'metal': metal, 'rough': rough
    }


def flange(od, bore_r, thickness, pcd, bolt_count, bolt_hole_r, start_deg=0.0,
           raised_face_od=None, raised_face_h=0.0, bevel=0.0, at=(0, 0, 0), rot=(0, 0, 0),
           color='#5d7892', metal=0.68, rough=0.35, tag=None):
    """Standard circular flange along local Z with bolt circle holes and optional raised face."""
    outline = regular_polygon(od / 2, 48)
    holes = [[0, 0, bore_r]] + bolt_circle_holes(pcd, bolt_count, bolt_hole_r, start_deg)
    plate_obj = {'type': 'plate', 'outline': outline, 'holes': holes, 'h': thickness,
                 'color': color, 'metal': metal, 'rough': rough}
    if bevel > 0:
        plate_obj['bevel'] = min(bevel, thickness * 0.25)
    if tag:
        plate_obj['tag'] = tag
    items = [plate_obj]
    if raised_face_od and raised_face_h > 0:
        items.append({'type': 'ring', 'inner': bore_r, 'r': raised_face_od / 2, 'h': raised_face_h,
                      'at': [0, 0, (thickness + raised_face_h) / 2],
                      'color': color, 'metal': min(1.0, metal + 0.1), 'rough': max(0.05, rough - 0.1)})
    return {'type': 'group', 'at': list(at), 'rot': list(rot), 'items': items}


def bearing(inner_r, outer_r, width, balls=10, at=(0, 0, 0), rot=(0, 0, 0),
            race_color='#b6c7d9', shield_color='#35495d', tag=None):
    """Deep-groove ball bearing centered at local origin along Z."""
    mid_r = (inner_r + outer_r) / 2
    wall = (outer_r - inner_r) * 0.27
    ball_r = (outer_r - inner_r) * 0.22
    outer_ring = {'type': 'ring', 'inner': outer_r - wall, 'r': outer_r, 'h': width,
                  'color': race_color, 'metal': 0.82, 'rough': 0.22}
    if tag:
        outer_ring['tag'] = tag
    items = [
        {'type': 'ring', 'inner': inner_r, 'r': inner_r + wall, 'h': width,
         'color': race_color, 'metal': 0.82, 'rough': 0.22},
        outer_ring,
        {'type': 'ring', 'inner': inner_r + wall, 'r': outer_r - wall, 'h': width * 0.12,
         'at': [0, 0, -width * 0.36], 'color': shield_color, 'metal': 0.45, 'rough': 0.45}
    ]
    for i in range(balls):
        a = math.tau * i / balls
        items.append({'type': 'sphere', 'r': round(ball_r, 4),
                      'at': [round(mid_r * math.cos(a), 4), round(mid_r * math.sin(a), 4), 0],
                      'color': '#d7e3ee', 'metal': 0.9, 'rough': 0.15})
    return {'type': 'group', 'at': list(at), 'rot': list(rot), 'items': items}


def spur_gear(pitch_r, teeth, thickness, bore_r=0.0, at=(0, 0, 0), rot=(0, 0, 0),
              color='#9fb4c8', metal=0.75, rough=0.3, tag=None):
    """Spur gear plate along local Z with approximate involute tooth profile."""
    mod = (2 * pitch_r) / teeth
    add_r = pitch_r + 0.9 * mod
    ded_r = max(bore_r + 0.5, pitch_r - 1.15 * mod)
    pts = []
    step = math.tau / teeth
    for i in range(teeth):
        a = i * step
        for frac, rr in [(0.0, ded_r), (0.18, ded_r), (0.30, add_r), (0.56, add_r), (0.68, ded_r)]:
            ang = a + frac * step
            pts.append([round(rr * math.cos(ang), 4), round(rr * math.sin(ang), 4)])
    obj = {'type': 'plate', 'outline': pts, 'h': thickness, 'at': list(at), 'rot': list(rot),
           'color': color, 'metal': metal, 'rough': rough}
    if bore_r > 0:
        obj['holes'] = [[0, 0, bore_r]]
    if tag:
        obj['tag'] = tag
    return obj


def spring(coil_r, height, turns, wire_r, top_r=None, at=(0, 0, 0), rot=(0, 0, 0),
           color='#cedae6', metal=0.84, rough=0.24):
    """Helical compression/conical spring along local Z."""
    obj = {'type': 'helix', 'r': coil_r, 'h': height, 'turns': turns, 'tube': wire_r,
           'at': list(at), 'rot': list(rot), 'color': color, 'metal': metal, 'rough': rough}
    if top_r is not None:
        obj['top'] = top_r
    return obj


def cooling_fins(inner_r, outer_r, length, count, fin_thick=1.6, at=(0, 0, 0), rot=(0, 0, 0),
                 color='#546e87', metal=0.62, rough=0.4):
    """Radial cooling fins arranged around a cylindrical body along local Z."""
    fin_h = outer_r - inner_r
    fin = {'type': 'box', 'size': [fin_h, fin_thick, length], 'at': [inner_r + fin_h / 2, 0, 0],
           'color': color, 'metal': metal, 'rough': rough}
    return {'type': 'group', 'at': list(at), 'rot': list(rot), 'items': radial_array([fin], count, axis='z')}


def ellipse_ring(rx, ry, z, n=32, cx=0.0, cy=0.0, twist_deg=0.0):
    """Return an n-point 3D elliptical ring at plane z for use with the loft primitive."""
    tw = math.radians(twist_deg)
    ct, st = math.cos(tw), math.sin(tw)
    pts = []
    for i in range(n):
        a = math.tau * i / n
        lx, ly = rx * math.cos(a), ry * math.sin(a)
        pts.append([round(cx + lx * ct - ly * st, 4),
                    round(cy + lx * st + ly * ct, 4),
                    round(z, 4)])
    return pts


def rounded_rect_ring(w, h, r, z, n=32, cx=0.0, cy=0.0, twist_deg=0.0):
    """Return an n-point 3D rounded-rectangle ring at plane z (same angular parameterization as ellipse_ring)."""
    hw, hh = w / 2.0, h / 2.0
    r = max(0.0, min(r, min(hw, hh) - 1e-4))
    tw = math.radians(twist_deg)
    ct, st = math.cos(tw), math.sin(tw)
    pts = []
    for i in range(n):
        a = math.tau * i / n
        ca, sa = math.cos(a), math.sin(a)
        # Ray from origin to rounded rectangle boundary
        tx = hw / abs(ca) if abs(ca) > 1e-9 else 1e9
        ty = hh / abs(sa) if abs(sa) > 1e-9 else 1e9
        t = min(tx, ty)
        lx, ly = ca * t, sa * t
        if r > 1e-4:
            ix, iy = hw - r, hh - r
            if abs(lx) > ix and abs(ly) > iy:
                sx, sy = math.copysign(1.0, lx), math.copysign(1.0, ly)
                dx, dy = lx - sx * ix, ly - sy * iy
                d = math.hypot(dx, dy)
                if d > r:
                    lx = sx * ix + dx * (r / d)
                    ly = sy * iy + dy * (r / d)
        pts.append([round(cx + lx * ct - ly * st, 4),
                    round(cy + lx * st + ly * ct, 4),
                    round(z, 4)])
    return pts


def loft_rect_to_circle(w, h, r_end, length, corner_r=4.0, steps=5, segs=32, cap=True,
                        at=(0, 0, 0), rot=(0, 0, 0), color='#7c9cb8', metal=0.5, rough=0.35, tag=None):
    """Smooth lofted transition along local Z from rounded rectangle (-length/2) to circle (+length/2)."""
    r0 = rounded_rect_ring(w, h, corner_r, -length / 2.0, n=segs)
    r1 = ellipse_ring(r_end, r_end, length / 2.0, n=segs)
    sections = []
    for s in range(steps + 1):
        t = s / steps
        # Smoothstep interpolation
        ts = t * t * (3 - 2 * t)
        sec = [[round(a[0] + (b[0] - a[0]) * ts, 3),
                round(a[1] + (b[1] - a[1]) * ts, 3),
                round(-length / 2.0 + length * t, 3)] for a, b in zip(r0, r1)]
        sections.append(sec)
    obj = {'type': 'loft', 'sections': sections, 'cap': cap, 'at': list(at), 'rot': list(rot),
           'color': color, 'metal': metal, 'rough': rough}
    if tag:
        obj['tag'] = tag
    return obj


def wall_with_openings(length, height, thick, openings=(), at=(0, 0, 0), rot=(0, 0, 0),
                       color='#dad4c8', metal=0.06, rough=0.78):
    """Architectural wall along local X in [-length/2, +length/2], Y in [0, height], Z in [-thick/2, +thick/2].
    openings: list of (x_center, width, sill_y, top_y) where sill_y=0 for doors and sill_y>0 for windows.
    """
    items = []
    cur = -length / 2.0
    end = length / 2.0
    for xc, ow, sy, ty in sorted(openings, key=lambda o: o[0]):
        x0, x1 = max(cur, xc - ow / 2.0), min(end, xc + ow / 2.0)
        if x0 > cur + 1e-3:
            w_seg = x0 - cur
            items.append({'type': 'box', 'size': [round(w_seg, 2), height, thick],
                          'at': [round(cur + w_seg / 2.0, 2), height / 2.0, 0],
                          'color': color, 'metal': metal, 'rough': rough})
        if x1 > x0 + 1e-3:
            w_op = x1 - x0
            cx = (x0 + x1) / 2.0
            if sy > 1e-3:
                items.append({'type': 'box', 'size': [round(w_op, 2), round(sy, 2), thick],
                              'at': [round(cx, 2), round(sy / 2.0, 2), 0],
                              'color': color, 'metal': metal, 'rough': rough})
            if height - ty > 1e-3:
                lh = height - ty
                items.append({'type': 'box', 'size': [round(w_op, 2), round(lh, 2), thick],
                              'at': [round(cx, 2), round(ty + lh / 2.0, 2), 0],
                              'color': color, 'metal': metal, 'rough': rough})
        cur = max(cur, x1)
    if end > cur + 1e-3:
        w_seg = end - cur
        items.append({'type': 'box', 'size': [round(w_seg, 2), height, thick],
                      'at': [round(cur + w_seg / 2.0, 2), height / 2.0, 0],
                      'color': color, 'metal': metal, 'rough': rough})
    return {'type': 'group', 'at': list(at), 'rot': list(rot), 'items': items}
