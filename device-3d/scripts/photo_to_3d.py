#!/usr/bin/env python3
"""Photo-to-3D inspection & automated scene generator for device-3d (v2.5).

Uses Pillow if installed, or Windows built-in .NET System.Drawing (zero pip installs).
Subcommands:
  inspect  - Extract dimensions, real dominant hex palette, bbox, symmetry & optional grid overlay.
  relief   - Convert any image/heightmap into a watertight 3D bas-relief/lithophane mesh (optional full color).
  lathe    - Convert a side silhouette photo of a symmetric object into a 3D revolved lathe scene.
  extrude  - Trace the 2D outer silhouette of a logo/part/gasket into a beveled 3D plate scene.
  layers   - Separate an image/logo/map into multi-level explodable 3D colored layers.
"""
import argparse
import base64
from collections import Counter
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


def load_image_rgb(path: Path, max_dim: int = 128):
    """Return (orig_w, orig_h, gw, gh, rgb_bytes) where rgb_bytes has length gw*gh*3."""
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Image not found: {path}')
    try:
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert('RGB')
            ow, oh = im.size
            if max_dim and max(ow, oh) > max_dim:
                scale = max_dim / max(ow, oh)
                gw, gh = max(2, int(round(ow * scale))), max(2, int(round(oh * scale)))
                im = im.resize((gw, gh), Image.Resampling.BILINEAR)
            else:
                gw, gh = ow, oh
            return ow, oh, gw, gh, im.tobytes()
    except ImportError:
        pass

    if os.name != 'nt':
        raise RuntimeError('Pillow (PIL) is required on non-Windows platforms: pip install pillow')

    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as tf:
        tmp_path = Path(tf.name)
    try:
        ps = r'''
param([string]$InPath, [string]$OutPath, [int]$MaxDim)
Add-Type -AssemblyName System.Drawing
$src = New-Object System.Drawing.Bitmap($InPath)
$ow = $src.Width; $oh = $src.Height
if ($MaxDim -gt 0 -and [Math]::Max($ow, $oh) -gt $MaxDim) {
    $sc = $MaxDim / [double][Math]::Max($ow, $oh)
    $gw = [Math]::Max(2, [int][Math]::Round($ow * $sc))
    $gh = [Math]::Max(2, [int][Math]::Round($oh * $sc))
} else { $gw = $ow; $gh = $oh }
$bmp = New-Object System.Drawing.Bitmap($gw, $gh, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBilinear
$g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$ia = New-Object System.Drawing.Imaging.ImageAttributes
$ia.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)
$dstRect = New-Object System.Drawing.Rectangle(0, 0, $gw, $gh)
$g.DrawImage($src, $dstRect, 0, 0, $ow, $oh, [System.Drawing.GraphicsUnit]::Pixel, $ia)
$ia.Dispose(); $g.Dispose(); $src.Dispose()
$rect = New-Object System.Drawing.Rectangle(0, 0, $gw, $gh)
$bd = $bmp.LockBits($rect, [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
$stride = $bd.Stride
$raw = New-Object byte[] ($stride * $gh)
[System.Runtime.InteropServices.Marshal]::Copy($bd.Scan0, $raw, 0, $raw.Length)
$bmp.UnlockBits($bd); $bmp.Dispose()
$out = New-Object byte[] (16 + $gw * $gh * 3)
[Buffer]::BlockCopy([BitConverter]::GetBytes([int]$ow), 0, $out, 0, 4)
[Buffer]::BlockCopy([BitConverter]::GetBytes([int]$oh), 0, $out, 4, 4)
[Buffer]::BlockCopy([BitConverter]::GetBytes([int]$gw), 0, $out, 8, 4)
[Buffer]::BlockCopy([BitConverter]::GetBytes([int]$gh), 0, $out, 12, 4)
$di = 16
for ($y = 0; $y -lt $gh; $y++) {
    $rowOff = $y * $stride
    for ($x = 0; $x -lt $gw; $x++) {
        $si = $rowOff + $x * 3
        $out[$di] = $raw[$si + 2]
        $out[$di + 1] = $raw[$si + 1]
        $out[$di + 2] = $raw[$si]
        $di += 3
    }
}
[System.IO.File]::WriteAllBytes($OutPath, $out)
'''
        with tempfile.NamedTemporaryFile('w', suffix='.ps1', encoding='utf-8', delete=False) as sf:
            sf.write(ps)
            script_path = Path(sf.name)
        try:
            subprocess.run(
                ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script_path),
                 str(path), str(tmp_path), str(max_dim or 0)],
                check=True, capture_output=True, text=True
            )
        finally:
            script_path.unlink(missing_ok=True)
        blob = tmp_path.read_bytes()
        ow, oh, gw, gh = struct.unpack('<iiii', blob[:16])
        return ow, oh, gw, gh, blob[16:]
    finally:
        tmp_path.unlink(missing_ok=True)


def save_grid_overlay(in_path: Path, out_path: Path):
    """Draw a calibrated 10x10 percentage coordinate grid over an image for proportion reading."""
    in_path, out_path = Path(in_path).resolve(), Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image, ImageDraw
        with Image.open(in_path).convert('RGBA') as im:
            w, h = im.size
            draw = ImageDraw.Draw(im)
            for i in range(1, 10):
                x = int(round(w * i / 10))
                y = int(round(h * i / 10))
                col = (0, 225, 200, 175) if i != 5 else (255, 120, 60, 210)
                draw.line([(x, 0), (x, h)], fill=col, width=2 if i == 5 else 1)
                draw.line([(0, y), (w, y)], fill=col, width=2 if i == 5 else 1)
                draw.text((x + 3, 4), f'{i*10}%', fill=(0, 240, 215, 255))
                draw.text((4, y + 3), f'{i*10}%', fill=(0, 240, 215, 255))
            im.convert('RGB').save(out_path)
            return
    except ImportError:
        pass
    if os.name != 'nt':
        raise RuntimeError('Pillow is required for --grid on non-Windows systems')
    ps = r'''
param([string]$InPath, [string]$OutPath)
Add-Type -AssemblyName System.Drawing
$src = New-Object System.Drawing.Bitmap($InPath)
$bmp = New-Object System.Drawing.Bitmap($src.Width, $src.Height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.DrawImage($src, 0, 0, $src.Width, $src.Height)
$src.Dispose()
$w = $bmp.Width; $h = $bmp.Height
$pen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(170, 0, 225, 200), 1)
$mid = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(215, 255, 110, 50), 2)
$font = New-Object System.Drawing.Font('Arial', [Math]::Max(10, [int]($w / 75)), [System.Drawing.FontStyle]::Bold)
$brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(240, 0, 240, 215))
for ($i = 1; $i -lt 10; $i++) {
    $x = [int][Math]::Round($w * $i / 10.0)
    $y = [int][Math]::Round($h * $i / 10.0)
    $p = if ($i -eq 5) { $mid } else { $pen }
    $g.DrawLine($p, $x, 0, $x, $h)
    $g.DrawLine($p, 0, $y, $w, $y)
    $g.DrawString(($i * 10).ToString() + '%', $font, $brush, $x + 3, 4)
    $g.DrawString(($i * 10).ToString() + '%', $font, $brush, 4, $y + 3)
}
$g.Dispose(); $pen.Dispose(); $mid.Dispose(); $font.Dispose(); $brush.Dispose()
$bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
'''
    with tempfile.NamedTemporaryFile('w', suffix='.ps1', encoding='utf-8', delete=False) as sf:
        sf.write(ps)
        sp = Path(sf.name)
    try:
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(sp),
                        str(in_path), str(out_path)], check=True, capture_output=True, text=True)
    finally:
        sp.unlink(missing_ok=True)


def pixel_rgb(buf, w, x, y):
    i = (y * w + x) * 3
    return buf[i], buf[i + 1], buf[i + 2]


def rgb_hex(r, g, b):
    return f'#{int(r):02x}{int(g):02x}{int(b):02x}'


def luma(r, g, b):
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def estimate_bg(buf, w, h, mode='auto'):
    if mode == 'light':
        return (248, 248, 248)
    if mode == 'dark':
        return (12, 12, 12)
    samples = []
    pad = 1 if min(w, h) > 6 else 0
    for y in range(pad, h - pad):
        for x in (pad, w - 1 - pad):
            samples.append(pixel_rgb(buf, w, x, y))
    for x in range(pad, w - pad):
        for y in (pad, h - 1 - pad):
            samples.append(pixel_rgb(buf, w, x, y))
    # Median per channel across image border
    rs = sorted(c[0] for c in samples)
    gs = sorted(c[1] for c in samples)
    bs = sorted(c[2] for c in samples)
    m = len(samples) // 2
    return (rs[m], gs[m], bs[m])


def foreground_mask(buf, w, h, bg_mode='auto', threshold=28.0):
    br, bg, bb = estimate_bg(buf, w, h, bg_mode)
    t2 = threshold * threshold
    mask = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r, g, b = pixel_rgb(buf, w, x, y)
            d2 = (r - br) ** 2 + (g - bg) ** 2 + (b - bb) ** 2
            if d2 > t2:
                mask[y][x] = True
    return mask, (br, bg, bb)


def dominant_colors(buf, w, h, mask=None, k=6):
    counts = Counter()
    total = 0
    for y in range(h):
        for x in range(w):
            if mask is not None and not mask[y][x]:
                continue
            r, g, b = pixel_rgb(buf, w, x, y)
            qr, qg, qb = (r // 24) * 24 + 12, (g // 24) * 24 + 12, (b // 24) * 24 + 12
            counts[(min(255, qr), min(255, qg), min(255, qb))] += 1
            total += 1
    if total == 0:
        return [{'hex': '#8aa0b8', 'pct': 100.0}]
    out = []
    for (r, g, b), cnt in counts.most_common(k):
        out.append({'hex': rgb_hex(r, g, b), 'pct': round(100.0 * cnt / total, 1)})
    return out


def make_ref_entry(img_path: Path, embed_ref: bool):
    if not embed_ref:
        return []
    ext = img_path.suffix.lower()
    mime = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.bmp': 'image/bmp', '.webp': 'image/webp'}.get(ext, 'image/png')
    b64 = base64.b64encode(img_path.read_bytes()).decode('ascii')
    return [{'name': f'عکس مرجع ({img_path.name})', 'src': f'data:{mime};base64,{b64}', 'opacity': 45}]


def cmd_inspect(args):
    img = Path(args.image)
    ow, oh, gw, gh, buf = load_image_rgb(img, max_dim=120)
    mask, bg = foreground_mask(buf, gw, gh, bg_mode='auto', threshold=28.0)
    xs = [x for y in range(gh) for x in range(gw) if mask[y][x]]
    ys = [y for y in range(gh) for x in range(gw) if mask[y][x]]
    bbox = [round(min(xs) / gw, 3), round(min(ys) / gh, 3),
            round((max(xs) + 1) / gw, 3), round((max(ys) + 1) / gh, 3)] if xs else [0, 0, 1, 1]
    # Horizontal mirror symmetry score (0..1)
    diff_sum = 0.0
    for y in range(gh):
        for x in range(gw // 2):
            c1 = pixel_rgb(buf, gw, x, y)
            c2 = pixel_rgb(buf, gw, gw - 1 - x, y)
            diff_sum += (abs(c1[0] - c2[0]) + abs(c1[1] - c2[1]) + abs(c1[2] - c2[2])) / (3.0 * 255.0)
    sym = round(1.0 - diff_sum / max(1, gh * (gw // 2)), 3)
    report = {
        'file': img.name,
        'width_px': ow, 'height_px': oh,
        'aspect_ratio': round(ow / oh, 4),
        'background_hex': rgb_hex(*bg),
        'background_tone': 'light' if luma(*bg) > 0.5 else 'dark',
        'subject_bbox_norm': bbox,
        'horizontal_symmetry': sym,
        'dominant_colors': dominant_colors(buf, gw, gh, k=args.colors),
        'subject_colors': dominant_colors(buf, gw, gh, mask=mask, k=args.colors),
    }
    if args.grid:
        save_grid_overlay(img, Path(args.grid))
        report['grid_saved'] = str(Path(args.grid))
    print(json.dumps(report, ensure_ascii=False, indent=2))


def cmd_relief(args):
    img = Path(args.image)
    ow, oh, gw, gh, buf = load_image_rgb(img, max_dim=args.grid)
    # Build heightfield [gh][gw]
    hf = [[0.0] * gw for _ in range(gh)]
    for y in range(gh):
        for x in range(gw):
            v = luma(*pixel_rgb(buf, gw, x, y))
            hf[y][x] = (1.0 - v) if args.invert else v
    # Optional box smoothing passes
    for _ in range(max(0, args.smooth)):
        nxt = [[0.0] * gw for _ in range(gh)]
        for y in range(gh):
            for x in range(gw):
                s, c = 0.0, 0
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < gh and 0 <= nx < gw:
                            s += hf[ny][nx]
                            c += 1
                nxt[y][x] = s / c
        hf = nxt

    width_mm = float(args.width)
    height_mm = width_mm * (oh / ow)
    depth_mm = float(args.depth)
    base_mm = float(args.base)

    # Vertices: top grid (gw*gh) + bottom base grid (gw*gh) for a completely watertight solid!
    points = []
    colors = [] if args.color else None
    for y in range(gh):
        py = (0.5 - y / (gh - 1)) * height_mm
        for x in range(gw):
            px = (x / (gw - 1) - 0.5) * width_mm
            pz = base_mm + hf[y][x] * depth_mm
            points.append([round(px, 3), round(py, 3), round(pz, 3)])
            if colors is not None:
                r, g, b = pixel_rgb(buf, gw, x, y)
                colors.append([round(r / 255.0, 3), round(g / 255.0, 3), round(b / 255.0, 3)])

    # Bottom flat plane (4 corners + border rings matching top edge vertices for watertight sidewalls)
    # Store perimeter bottom vertices cleanly
    top_n = gw * gh
    bot_idx = {}
    def get_bot(x, y):
        key = (x, y)
        if key not in bot_idx:
            px = (x / (gw - 1) - 0.5) * width_mm
            py = (0.5 - y / (gh - 1)) * height_mm
            bot_idx[key] = len(points)
            points.append([round(px, 3), round(py, 3), 0.0])
            if colors is not None:
                colors.append([0.45, 0.48, 0.52])
        return bot_idx[key]

    faces = []
    # Top surface triangles (CCW looking from +Z)
    for y in range(gh - 1):
        for x in range(gw - 1):
            a = y * gw + x
            b = a + 1
            c = a + gw
            d = c + 1
            faces.append([a, c, d])
            faces.append([a, d, b])

    # Sidewalls around all 4 edges
    for x in range(gw - 1):
        # Top edge (y=0)
        t0, t1 = x, x + 1
        b0, b1 = get_bot(x, 0), get_bot(x + 1, 0)
        faces.append([t0, t1, b1])
        faces.append([t0, b1, b0])
        # Bottom edge (y=gh-1)
        t0, t1 = (gh - 1) * gw + x, (gh - 1) * gw + x + 1
        b0, b1 = get_bot(x, gh - 1), get_bot(x + 1, gh - 1)
        faces.append([t0, b1, t1])
        faces.append([t0, b0, b1])
    for y in range(gh - 1):
        # Left edge (x=0)
        t0, t1 = y * gw, (y + 1) * gw
        b0, b1 = get_bot(0, y), get_bot(0, y + 1)
        faces.append([t0, b1, t1])
        faces.append([t0, b0, b1])
        # Right edge (x=gw-1)
        t0, t1 = y * gw + (gw - 1), (y + 1) * gw + (gw - 1)
        b0, b1 = get_bot(gw - 1, y), get_bot(gw - 1, y + 1)
        faces.append([t0, t1, b1])
        faces.append([t0, b1, b0])

    # Flat bottom back face (fan from center)
    c_bot = len(points)
    points.append([0.0, 0.0, 0.0])
    if colors is not None:
        colors.append([0.45, 0.48, 0.52])
    perim = ([(x, 0) for x in range(gw - 1)] +
             [(gw - 1, y) for y in range(gh - 1)] +
             [(x, gh - 1) for x in range(gw - 1, 0, -1)] +
             [(0, y) for y in range(gh - 1, 0, -1)])
    for i in range(len(perim)):
        p0 = get_bot(*perim[i])
        p1 = get_bot(*perim[(i + 1) % len(perim)])
        faces.append([c_bot, p0, p1])

    mesh_obj = {'type': 'mesh', 'points': points, 'faces': faces, 'metal': 0.14, 'rough': 0.52}
    if colors is not None:
        mesh_obj['colors'] = colors

    dom = dominant_colors(buf, gw, gh, k=1)[0]['hex']
    scene = {
        'title': args.title or f'مدل برجسته سه‌بعدی ({img.stem})',
        'subtitle': f'تبدیل تصویر به رلیف سه‌بعدی  ·  {round(width_mm,1)} × {round(height_mm,1)} × {round(base_mm+depth_mm,1)} mm',
        'note': f'این مدل برجسته سه‌بعدی به‌صورت خودکار از روشنایی تصویر «{img.name}» با شبکه {gw}×{gh} تولید شده است. در حالت «گچی» فرم خالص برجستگی و در حالت «کامل» رنگ واقعی تصویر دیده می‌شود و خروجی STL آماده پرینت سه‌بعدی/CNC است.',
        'mode': 'solid',
        'view': [0.45, 0.3, 1.4],
        'specs': [
            {'label': 'تصویر منبع', 'value': f'{img.name} ({ow} × {oh} px)'},
            {'label': 'ابعاد مدل', 'value': f'{width_mm:.1f} × {height_mm:.1f} × {base_mm + depth_mm:.1f} mm'},
            {'label': 'نوع تبدیل', 'value': ('رلیف رنگی تمام‌حجم' if args.color else 'رلیف تک‌رنگ / لیتوفان')},
            {'label': 'رزولوشن شبکه', 'value': f'{gw} × {gh} ({len(faces)} مثلث)'}
        ],
        'sources': [f'Source image converted via photo_to_3d.py relief: {img.name} ({ow}x{oh} px)'],
        'views': [
            {'name': 'نمای سه‌رخ رلیف', 'from': [0.45, 0.3, 1.4], 'mode': 'solid'},
            {'name': 'نمای روبه‌رو', 'from': [0, 0, 1], 'mode': 'solid'},
            {'name': 'نمای گچی مجسمه‌سازی', 'from': [0.55, 0.35, 1.3], 'mode': 'clay'},
            {'name': 'برش مقطعی عمق', 'from': [0.85, 0.3, 1.0], 'mode': 'cut', 'cut': {'style': 'half', 'axis': 'X', 'pos': 50, 'flip': False}},
            {'name': 'شبکه فنی سیمی', 'from': [0.5, 0.35, 1.3], 'mode': 'wire'}
        ],
        'parts': [{
            'id': 'relief_body', 'name': 'سطح برجسته سه‌بعدی تصویر',
            'info': 'حجم بسته و یکپارچه تولیدشده از نقشه ارتفاع روشنایی تصویر، مناسب نمایش رنگی/گچی و خروجی STL.',
            'basis': 'inferred', 'refs': [1], 'color': dom, 'items': [mesh_obj]
        }]
    }
    refs = make_ref_entry(img, args.embed_ref)
    if refs:
        scene['refImages'] = refs
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scene, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'OK relief -> {out} ({len(points)} verts, {len(faces)} faces)')


def cmd_lathe(args):
    img = Path(args.image)
    ow, oh, gw, gh, buf = load_image_rgb(img, max_dim=180)
    mask, _ = foreground_mask(buf, gw, gh, bg_mode=args.bg, threshold=args.threshold)
    rows = []
    for y in range(gh):
        xs = [x for x in range(gw) if mask[y][x]]
        if len(xs) >= 2:
            rows.append((y, min(xs), max(xs)))
    if len(rows) < 4:
        raise ValueError('Could not detect a clear silhouette for lathe revolution; try --bg light/dark or adjust --threshold')

    y_min, y_max = rows[0][0], rows[-1][0]
    span_y = max(1, y_max - y_min)
    height_mm = float(args.height)
    mm_per_px = height_mm / span_y

    # Sample smoothed half-width radii from bottom (y_max -> z=0) to top (y_min -> z=height_mm)
    raw_r = []
    for y, x0, x1 in reversed(rows):
        z = (y_max - y) * mm_per_px
        r = max(0.2, ((x1 - x0) / 2.0) * mm_per_px)
        raw_r.append([r, z])

    # Resample to args.samples points with light moving average
    n_s = max(6, min(args.samples, len(raw_r)))
    prof = [[0.0, 0.0]]
    for i in range(n_s):
        idx = int(round(i * (len(raw_r) - 1) / (n_s - 1)))
        lo, hi = max(0, idx - 1), min(len(raw_r), idx + 2)
        avg_r = sum(raw_r[j][0] for j in range(lo, hi)) / (hi - lo)
        prof.append([round(avg_r, 2), round(raw_r[idx][1] - height_mm / 2.0, 2)])
    prof.append([0.0, round(height_mm / 2.0, 2)])
    prof[0][1] = round(-height_mm / 2.0, 2)

    dom = dominant_colors(buf, gw, gh, mask=mask, k=1)[0]['hex']
    max_r = max(p[0] for p in prof)
    scene = {
        'title': args.title or f'مدل دورانی سه‌بعدی ({img.stem})',
        'subtitle': f'استخراج خودکار پروفیل سیلوئت (Lathe)  ·  ارتفاع {height_mm:.1f} × قطر {max_r*2:.1f} mm',
        'note': f'پروفیل دورانی این مدل به‌صورت خودکار از سیلوئت تصویر «{img.name}» استخراج شده است. تقارن محوری فرض مدل‌سازی است.',
        'mode': 'solid',
        'view': [1.2, 0.65, 1.4],
        'specs': [
            {'label': 'تصویر منبع', 'value': f'{img.name} ({ow} × {oh} px)'},
            {'label': 'ابعاد تقریبی', 'value': f'Ø{max_r*2:.1f} × H {height_mm:.1f} mm'},
            {'label': 'تعداد نقاط پروفیل', 'value': str(len(prof))}
        ],
        'sources': [f'Source silhouette image converted via photo_to_3d.py lathe: {img.name}'],
        'views': [
            {'name': 'نمای کامل سه‌رخ', 'from': [1.2, 0.65, 1.4], 'mode': 'solid'},
            {'name': 'نمای روبه‌رو (تطبیق سیلوئت)', 'from': [0, 0, 1], 'mode': 'solid'},
            {'name': 'برش مقطعی سه‌چهارم', 'from': [1.2, 0.6, 1.2], 'mode': 'cut', 'cut': {'style': 'quarter', 'axis': 'Y', 'pos': 50, 'flip': False}},
            {'name': 'مدل گچی طراحی صنعتی', 'from': [1.2, 0.65, 1.4], 'mode': 'clay'},
            {'name': 'مدل فنی سیمی', 'from': [1.2, 0.65, 1.4], 'mode': 'wire'}
        ],
        'parts': [{
            'id': 'revolved_body', 'name': 'بدنه دورانی استخراج‌شده',
            'info': 'جسم دورانی ساخته‌شده با پریمیتیو lathe از پروفیل دوطرفه تصویر مرجع.',
            'basis': 'inferred', 'refs': [1], 'color': dom,
            'items': [{'type': 'lathe', 'profile': prof, 'segments': 64, 'rot': [-90, 0, 0], 'metal': 0.35, 'rough': 0.32}]
        }]
    }
    refs = make_ref_entry(img, args.embed_ref)
    if refs:
        scene['refImages'] = refs
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scene, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'OK lathe -> {out} ({len(prof)} profile points, max OD {max_r*2:.1f} mm)')


def rdp_simplify(pts, eps):
    if len(pts) <= 3:
        return pts
    ax, ay = pts[0]
    bx, by = pts[-1]
    dx, dy = bx - ax, by - ay
    denom = math.hypot(dx, dy)
    best_i, best_d = 0, -1.0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        d = abs(dy * px - dx * py + bx * ay - by * ax) / denom if denom > 1e-9 else math.hypot(px - ax, py - ay)
        if d > best_d:
            best_d, best_i = d, i
    if best_d > eps:
        left = rdp_simplify(pts[:best_i + 1], eps)
        right = rdp_simplify(pts[best_i:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def trace_outer_contour(mask, w, h):
    """Trace outer boundary of largest foreground blob via Moore-Neighbor tracing."""
    # Pad mask by 1 pixel of False
    pw, ph = w + 2, h + 2
    grid = [[False] * pw for _ in range(ph)]
    for y in range(h):
        for x in range(w):
            grid[y + 1][x + 1] = mask[y][x]
    start = None
    for y in range(1, ph - 1):
        for x in range(1, pw - 1):
            if grid[y][x]:
                start = (x, y)
                break
        if start:
            break
    if not start:
        return []
    # Clockwise 8-neighborhood offsets
    nbrs = [(-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1)]
    contour = [start]
    cur = start
    back_idx = 0  # came from west (-1, 0)
    max_steps = pw * ph * 4
    for _ in range(max_steps):
        found = False
        for k in range(8):
            idx = (back_idx + k) % 8
            nx, ny = cur[0] + nbrs[idx][0], cur[1] + nbrs[idx][1]
            if grid[ny][nx]:
                cur = (nx, ny)
                back_idx = (idx + 5) % 8
                found = True
                break
        if not found or cur == start:
            break
        contour.append(cur)
    return [(x - 1, y - 1) for x, y in contour]


def cmd_extrude(args):
    img = Path(args.image)
    ow, oh, gw, gh, buf = load_image_rgb(img, max_dim=160)
    mask, _ = foreground_mask(buf, gw, gh, bg_mode=args.bg, threshold=args.threshold)
    contour = trace_outer_contour(mask, gw, gh)
    if len(contour) < 6:
        raise ValueError('Could not trace a closed 2D silhouette contour; try --bg light/dark or adjust --threshold')
    simp = rdp_simplify(contour + [contour[0]], args.simplify)[:-1]
    if len(simp) < 3:
        simp = contour[::max(1, len(contour) // 24)]
    xs = [p[0] for p in simp]
    ys = [p[1] for p in simp]
    span_x = max(1, max(xs) - min(xs))
    cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    scale = float(args.width) / span_x
    outline = [[round((x - cx) * scale, 2), round((cy - y) * scale, 2)] for x, y in simp]
    # Remove consecutive duplicate points
    clean = [outline[0]]
    for pt in outline[1:]:
        if pt != clean[-1]:
            clean.append(pt)
    if len(clean) > 2 and clean[0] == clean[-1]:
        clean.pop()
    height_mm = (max(ys) - min(ys)) * scale
    dom = dominant_colors(buf, gw, gh, mask=mask, k=1)[0]['hex']
    plate = {'type': 'plate', 'outline': clean, 'h': float(args.thick), 'metal': 0.35, 'rough': 0.32}
    if args.bevel > 0:
        plate['bevel'] = min(float(args.bevel), float(args.thick) / 2.0)

    scene = {
        'title': args.title or f'حجم اکسترود سه‌بعدی ({img.stem})',
        'subtitle': f'ردیابی خودکار کانتور دو‌بعدی  ·  {args.width:.1f} × {height_mm:.1f} × {args.thick:.1f} mm',
        'note': f'کانتور بیرونی این قطعه/لوگو به‌صورت خودکار از تصویر «{img.name}» استخراج و به ضخامت {args.thick} میلی‌متر اکسترود شده است.',
        'mode': 'solid',
        'view': [0.55, 0.35, 1.35],
        'specs': [
            {'label': 'تصویر منبع', 'value': f'{img.name} ({ow} × {oh} px)'},
            {'label': 'ابعاد', 'value': f'{args.width:.1f} × {height_mm:.1f} × {args.thick:.1f} mm'},
            {'label': 'رئوس کانتور', 'value': str(len(clean))}
        ],
        'sources': [f'Source silhouette contour traced via photo_to_3d.py extrude: {img.name}'],
        'views': [
            {'name': 'نمای سه‌رخ', 'from': [0.55, 0.35, 1.35], 'mode': 'solid'},
            {'name': 'نمای روبه‌رو (تطبیق کانتور)', 'from': [0, 0, 1], 'mode': 'solid'},
            {'name': 'مدل گچی', 'from': [0.55, 0.35, 1.35], 'mode': 'clay'},
            {'name': 'شبکه فنی سیمی', 'from': [0.55, 0.35, 1.35], 'mode': 'wire'}
        ],
        'parts': [{
            'id': 'extruded_shape', 'name': 'بدنه اکسترودشده کانتور',
            'info': 'صفحه سه‌بعدی پخ‌خورده ساخته‌شده از کانتور تصویر مرجع.',
            'basis': 'inferred', 'refs': [1], 'color': dom, 'items': [plate]
        }]
    }
    refs = make_ref_entry(img, args.embed_ref)
    if refs:
        scene['refImages'] = refs
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scene, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'OK extrude -> {out} ({len(clean)} vertices)')


def cmd_layers(args):
    img = Path(args.image)
    ow, oh, gw, gh, buf = load_image_rgb(img, max_dim=args.grid)
    mask, _ = foreground_mask(buf, gw, gh, bg_mode=args.bg, threshold=args.threshold)
    width_mm = float(args.width)
    height_mm = width_mm * (oh / ow)
    cell_w = width_mm / gw
    cell_h = height_mm / gh
    levels = max(2, min(8, args.levels))
    step_mm = float(args.step)

    # Group foreground pixels into luminance-quantized stepped layers (merging horizontal runs into boxes!)
    layer_runs = [[] for _ in range(levels)]
    layer_rgb = [[0, 0, 0, 0] for _ in range(levels)]
    for y in range(gh):
        x = 0
        while x < gw:
            if not mask[y][x]:
                x += 1
                continue
            r, g, b = pixel_rgb(buf, gw, x, y)
            lv = min(levels - 1, int(luma(r, g, b) * levels))
            x0 = x
            while x < gw and mask[y][x]:
                r2, g2, b2 = pixel_rgb(buf, gw, x, y)
                if min(levels - 1, int(luma(r2, g2, b2) * levels)) != lv:
                    break
                layer_rgb[lv][0] += r2
                layer_rgb[lv][1] += g2
                layer_rgb[lv][2] += b2
                layer_rgb[lv][3] += 1
                x += 1
            layer_runs[lv].append((y, x0, x))

    parts = []
    for lv in range(levels):
        if not layer_runs[lv]:
            continue
        cr, cg, cb, cnt = layer_rgb[lv]
        col = rgb_hex(cr / cnt, cg / cnt, cb / cnt)
        z_h = (lv + 1) * step_mm
        items = []
        for y, x0, x1 in layer_runs[lv]:
            run_w = (x1 - x0) * cell_w
            cx = ((x0 + x1) / 2.0 / gw - 0.5) * width_mm
            cy = (0.5 - (y + 0.5) / gh) * height_mm
            items.append({'type': 'box', 'size': [round(run_w + 0.05, 2), round(cell_h + 0.05, 2), round(z_h, 2)],
                          'at': [round(cx, 2), round(cy, 2), round(z_h / 2.0, 2)], 'metal': 0.22, 'rough': 0.42})
        parts.append({
            'id': f'layer_{lv+1}', 'name': f'لایه رنگی/ارتفاعی {lv+1}',
            'info': f'لایه تفکیک‌شده شماره {lv+1} به ارتفاع {z_h:.1f} میلی‌متر (قابل تفکیک در حالت انفجاری).',
            'basis': 'inferred', 'refs': [1], 'color': col,
            'shift': [0, 0, round(lv * step_mm * 3.5, 1)], 'items': items
        })
    if not parts:
        raise ValueError('No foreground layers detected; try adjusting --bg or --threshold')

    scene = {
        'title': args.title or f'مدل چندلایه سه‌بعدی ({img.stem})',
        'subtitle': f'{len(parts)} لایه رنگی/ارتفاعی قابل تفکیک  ·  {width_mm:.1f} × {height_mm:.1f} mm',
        'note': f'تصویر «{img.name}» به {len(parts)} لایه ارتفاعی-رنگی مجزا تبدیل شده است. در حالت انفجاری لایه‌ها به‌صورت سه‌بعدی از هم باز می‌شوند.',
        'mode': 'solid',
        'spread': 75,
        'view': [0.65, 0.45, 1.35],
        'sources': [f'Multi-layer 3D conversion via photo_to_3d.py layers: {img.name}'],
        'views': [
            {'name': 'نمای کامل لایه‌ای', 'from': [0.65, 0.45, 1.35], 'mode': 'solid'},
            {'name': 'نمای انفجاری لایه‌ها', 'from': [0.95, 0.55, 1.25], 'mode': 'explode', 'spread': 80},
            {'name': 'نمای روبه‌رو', 'from': [0, 0, 1], 'mode': 'solid'},
            {'name': 'مدل گچی', 'from': [0.65, 0.45, 1.35], 'mode': 'clay'}
        ],
        'parts': parts
    }
    refs = make_ref_entry(img, args.embed_ref)
    if refs:
        scene['refImages'] = refs
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scene, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'OK layers -> {out} ({len(parts)} layers)')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)

    p_ins = sub.add_parser('inspect', help='Inspect image dimensions, dominant colors, symmetry & grid overlay')
    p_ins.add_argument('image')
    p_ins.add_argument('--grid', help='Optional path to save calibrated 10x10 percentage grid overlay PNG')
    p_ins.add_argument('--colors', type=int, default=6)
    p_ins.set_defaults(func=cmd_inspect)

    p_rel = sub.add_parser('relief', help='Convert image to watertight 3D bas-relief/lithophane mesh JSON')
    p_rel.add_argument('image')
    p_rel.add_argument('output')
    p_rel.add_argument('--title', default='')
    p_rel.add_argument('--width', type=float, default=120.0)
    p_rel.add_argument('--depth', type=float, default=10.0)
    p_rel.add_argument('--base', type=float, default=3.0)
    p_rel.add_argument('--grid', type=int, default=64)
    p_rel.add_argument('--smooth', type=int, default=1)
    p_rel.add_argument('--color', action='store_true', help='Embed full per-vertex RGB colors from photo')
    p_rel.add_argument('--invert', action='store_true', help='Invert height (bright=deep, lithophane style)')
    p_rel.add_argument('--embed-ref', action='store_true', help='Embed source photo for viewer comparison')
    p_rel.set_defaults(func=cmd_relief)

    p_lat = sub.add_parser('lathe', help='Convert symmetric side-profile photo to 3D revolved lathe JSON')
    p_lat.add_argument('image')
    p_lat.add_argument('output')
    p_lat.add_argument('--title', default='')
    p_lat.add_argument('--height', type=float, default=180.0)
    p_lat.add_argument('--samples', type=int, default=36)
    p_lat.add_argument('--bg', choices=('auto', 'light', 'dark'), default='auto')
    p_lat.add_argument('--threshold', type=float, default=28.0)
    p_lat.add_argument('--embed-ref', action='store_true')
    p_lat.set_defaults(func=cmd_lathe)

    p_ext = sub.add_parser('extrude', help='Trace 2D outer contour of logo/part into beveled 3D plate JSON')
    p_ext.add_argument('image')
    p_ext.add_argument('output')
    p_ext.add_argument('--title', default='')
    p_ext.add_argument('--width', type=float, default=120.0)
    p_ext.add_argument('--thick', type=float, default=10.0)
    p_ext.add_argument('--bevel', type=float, default=1.5)
    p_ext.add_argument('--bg', choices=('auto', 'light', 'dark'), default='auto')
    p_ext.add_argument('--threshold', type=float, default=28.0)
    p_ext.add_argument('--simplify', type=float, default=1.6)
    p_ext.add_argument('--embed-ref', action='store_true')
    p_ext.set_defaults(func=cmd_extrude)

    p_lay = sub.add_parser('layers', help='Convert multi-color logo/map into explodable 3D stepped layers JSON')
    p_lay.add_argument('image')
    p_lay.add_argument('output')
    p_lay.add_argument('--title', default='')
    p_lay.add_argument('--width', type=float, default=140.0)
    p_lay.add_argument('--levels', type=int, default=4)
    p_lay.add_argument('--step', type=float, default=3.5)
    p_lay.add_argument('--grid', type=int, default=64)
    p_lay.add_argument('--bg', choices=('auto', 'light', 'dark'), default='auto')
    p_lay.add_argument('--threshold', type=float, default=28.0)
    p_lay.add_argument('--embed-ref', action='store_true')
    p_lay.set_defaults(func=cmd_layers)

    args = ap.parse_args()
    try:
        args.func(args)
    except Exception as e:
        sys.exit(f'ERROR: {e}')


if __name__ == '__main__':
    main()
