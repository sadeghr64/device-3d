"""Generate a DN50 PN16 split-body flanged industrial ball valve showcasing device-3d v2 features."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import geom_helpers as gh

# Palette
BODY_BLUE = '#3f6282'
CAP_BLUE = '#4d7396'
STEEL = '#cad6e2'
DARK_STEEL = '#364656'
PTFE = '#eef3f8'
BRASS = '#d8aa54'
HANDLE_RED = '#c9453e'
GASKET = '#4a5562'

# EN 1092-1 DN50 PN16 & EN 558 Series 27 reference datums (mm)
F2F = 150.0          # Face-to-face length: x in [-75, +75]
FLANGE_OD = 165.0    # Flange outer diameter
FLANGE_T = 18.0      # Flange thickness
RF_OD = 102.0        # Raised face diameter
RF_H = 2.0           # Raised face height
PCD = 125.0          # Bolt circle diameter
BOLT_HOLE_R = 9.0    # 4 x Ø18 mm holes
BORE_R = 25.0        # DN50 full bore radius
BALL_R = 38.5        # Floating ball outer radius
SPLIT_X = 33.0       # Split-body joint plane
STEM_R = 8.5         # Stem shaft radius

parts = []


def add_part(pid, name, info, color, basis, shift, items, **opts):
    p = dict(id=pid, name=name, info=info, basis=basis, color=color, shift=shift, items=items, **opts)
    parts.append(p)
    return p


def ball_profile(r_out, r_in, n=22):
    z_max = math.sqrt(r_out * r_out - r_in * r_in)
    pts = []
    for i in range(n + 1):
        z = -z_max + (2 * z_max) * (i / n)
        r = math.sqrt(max(0.0, r_out * r_out - z * z))
        pts.append([round(r, 4), round(z, 4)])
    pts.append([r_in, round(z_max, 4)])
    pts.append([r_in, round(-z_max, 4)])
    pts.append(pts[0])
    return pts


# 1. Main Valve Body (Left flange + chamber + bonnet neck + ISO 5211 pad)
# Local Z of lathe maps to global +X via rot=[0, 90, 0]
body_outer_profile = [
    [BORE_R, -55.0],
    [43.0, -55.0],
    [44.0, -45.0],
    [53.0, -28.0],
    [55.0, 0.0],
    [53.0, 26.0],
    [60.0, 26.0],
    [60.0, SPLIT_X],
    [41.5, SPLIT_X],
    [41.5, 22.0],
    [42.0, -22.0],
    [38.0, -29.0],
    [38.0, -38.5],
    [BORE_R, -38.5],
    [BORE_R, -55.0],
]
body_items = [
    gh.flange(FLANGE_OD, BORE_R, FLANGE_T, PCD, 4, BOLT_HOLE_R, start_deg=45,
              raised_face_od=RF_OD, raised_face_h=RF_H, bevel=1.5,
              at=[-64.0, 0, 0], rot=[0, -90, 0], color=BODY_BLUE, tag='flange_in'),
    {'type': 'lathe', 'profile': body_outer_profile, 'segments': 56,
     'rot': [0, 90, 0], 'color': BODY_BLUE, 'metal': 0.62, 'rough': 0.36, 'tex': 'painted', 'texScale': [3, 2], 'tag': 'chamber'},
    # Bonnet neck along +Y (rot=[-90, 0, 0] maps local +Z to global +Y)
    {'type': 'ring', 'inner': 11.5, 'r': 22.0, 'h': 34.0, 'at': [0, 61.0, 0],
     'rot': [-90, 0, 0], 'color': BODY_BLUE, 'metal': 0.62, 'rough': 0.40, 'tag': 'bonnet'},
    # ISO 5211 F05 top mounting pad with beveled edges and 4 mounting holes
    {'type': 'plate', 'outline': gh.rounded_rect(54, 54, 7),
     'holes': [[0, 0, 11.5]] + gh.bolt_circle_holes(50.0, 4, 3.4, 45),
     'h': 8.0, 'bevel': 1.2, 'at': [0, 82.0, 0], 'rot': [-90, 0, 0],
     'color': BODY_BLUE, 'metal': 0.68, 'rough': 0.34, 'tag': 'iso_pad'},
    # Bottom support foot
    {'type': 'box', 'size': [42, 8, 56], 'radius': 1.5, 'at': [-4, -55, 0],
     'color': BODY_BLUE, 'metal': 0.6, 'rough': 0.45}
]
add_part('body', 'بدنه اصلی شیر (چدن/فولاد)',
         'بدنه یک‌تکه سمت ورودی همراه با فلنج DN50 PN16 مطابق استاندارد EN 1092-1 و فلنج بالایی ISO 5211 برای نصب عملگر. در حالت شیشه‌ای یا برش سه‌چهارم ساختار داخلی محفظه دیده می‌شود.',
         BODY_BLUE, 'documented', [-42, 0, 0], body_items,
         shell=True, refs=[1, 2], code='BV-101', material='فولاد ریختگی WCB / چدن داکتیل', qty=1,
         callout=[-20, 35, 38])

# 2. Split-Body End Cap (Right flange + tailpiece)
cap_profile = [
    [BORE_R, 38.5],
    [38.0, 38.5],
    [38.0, SPLIT_X],
    [60.0, SPLIT_X],
    [60.0, 42.0],
    [44.0, 44.0],
    [43.0, 55.0],
    [BORE_R, 55.0],
    [BORE_R, 38.5],
]
cap_items = [
    gh.flange(FLANGE_OD, BORE_R, FLANGE_T, PCD, 4, BOLT_HOLE_R, start_deg=45,
              raised_face_od=RF_OD, raised_face_h=RF_H, bevel=1.5,
              at=[64.0, 0, 0], rot=[0, 90, 0], color=CAP_BLUE, tag='flange_out'),
    {'type': 'lathe', 'profile': cap_profile, 'segments': 56,
     'rot': [0, 90, 0], 'color': CAP_BLUE, 'metal': 0.64, 'rough': 0.36, 'tex': 'painted', 'texScale': [3, 2], 'tag': 'tailpiece'}
]
add_part('cap', 'درپوش و فلنج خروجی',
         'قطعه دوم بدنه دوتکه (Split-Body) که پس از جاگذاری توپی و نشیمن‌ها با پیچ‌های بدنه بسته می‌شود. ابعاد فلنج و سوراخ‌های پیچ مطابق EN 1092-1 است.',
         CAP_BLUE, 'documented', [58, 0, 0], cap_items,
         shell=True, refs=[1, 2], code='BV-102', material='فولاد ریختگی WCB', qty=1,
         callout=[55, -20, 40])

# 3. Body Stud Bolts & Gasket
fastener_items = [
    {'type': 'ring', 'inner': 41.5, 'r': 47.0, 'h': 1.5, 'at': [SPLIT_X, 0, 0],
     'rot': [0, 90, 0], 'color': GASKET, 'metal': 0.15, 'rough': 0.72, 'tag': 'body_gasket'}
]
for i in range(6):
    ang = math.radians(30 + 60 * i)
    by, bz = 52.5 * math.cos(ang), 52.5 * math.sin(ang)
    fastener_items.append(
        gh.hex_bolt(4.2, 24.0, at=[42.0, by, bz], rot=[0, 90, 0], color='#b8c7d7')
    )
    fastener_items.append(
        gh.hex_nut(4.2, at=[22.64, by, bz], rot=[0, 90, 0], color='#b8c7d7')
    )
add_part('fasteners', 'پیچ‌های بدنه و واشر آب‌بندی',
         'شش عدد پیچ و مهره اتصال دو نیمه بدنه همراه با واشر گرافیتی/تفلونی بین بدنه اصلی و درپوش خروجی.',
         '#b8c7d7', 'analogous', [34, -30, 0], fastener_items,
         refs=[2], code='BV-103', material='فولاد آلیاژی A193 B7', qty=6)

# 4. PTFE Valve Seats (Upstream & Downstream)
seat_items = [
    {'type': 'ring', 'inner': BORE_R, 'r': 37.5, 'h': 9.0, 'at': [-33.5, 0, 0],
     'rot': [0, 90, 0], 'color': PTFE, 'metal': 0.08, 'rough': 0.45, 'tag': 'seat_in'},
    {'type': 'ring', 'inner': BORE_R, 'r': 37.5, 'h': 9.0, 'at': [33.5, 0, 0],
     'rot': [0, 90, 0], 'color': PTFE, 'metal': 0.08, 'rough': 0.45, 'tag': 'seat_out'}
]
add_part('seats', 'نشیمن‌های آب‌بندی PTFE',
         'دو حلقه نشیمن تفلونی (PTFE) در طرفین توپی که آب‌بندی دوطرفه جریان و کاهش اصطکاک دوران توپی را فراهم می‌کنند.',
         PTFE, 'analogous', [0, -34, 0], seat_items,
         refs=[2], code='BV-201', material='PTFE تقویت‌شده (RPTFE)', qty=2,
         callout=[-33, 0, 35])

# 5. Floating Stainless Steel Ball (with real through-bore along X)
ball_items = [
    {'type': 'lathe', 'profile': ball_profile(BALL_R, BORE_R), 'segments': 56,
     'rot': [0, 90, 0], 'color': STEEL, 'metal': 0.90, 'rough': 0.14, 'tex': 'steel', 'texScale': [3, 2], 'tag': 'ball_body'},
    # Top drive slot collar engaging stem
    {'type': 'box', 'size': [16, 6, 10], 'at': [0, 37.0, 0],
     'color': DARK_STEEL, 'metal': 0.72, 'rough': 0.32, 'tag': 'ball_slot'}
]
add_part('ball', 'توپی تمام‌عبور (Full-Bore Ball)',
         'توپی صیقلی با مجرای تمام‌عبور ۵۰ میلی‌متر. با چرخش ۹۰ درجه‌ای اهرم (لغزنده حرکت)، مجرای عبور کاملاً عمود بر خط لوله شده و جریان قطع می‌شود.',
         STEEL, 'analogous', [0, 0, 0], ball_items,
         motion='turn', refs=[2], code='BV-202', material='استنلس استیل ۳۱۶ (SS316)', qty=1,
         callout=[0, 0, 36])

# 6. Anti-Blowout Stem
stem_profile = [
    [0.0, 35.0],
    [11.2, 35.0],
    [11.2, 46.0],   # Anti-blowout shoulder inside bonnet
    [STEM_R, 47.0],
    [STEM_R, 94.0],
    [6.5, 95.0],
    [6.5, 114.0],
    [0.0, 114.0],
]
stem_items = [
    {'type': 'lathe', 'profile': stem_profile, 'segments': 40,
     'rot': [-90, 0, 0], 'color': STEEL, 'metal': 0.86, 'rough': 0.2, 'tag': 'stem_lathe'},
    # Reference cylinder tag for coaxial fit check inside gland bore
    {'type': 'cylinder', 'r': STEM_R, 'h': 36.0, 'at': [0, 70.0, 0],
     'rot': [-90, 0, 0], 'color': STEEL, 'metal': 0.86, 'rough': 0.2, 'tag': 'stem_cyl'}
]
add_part('stem', 'محور ضدخروج (Anti-Blowout Stem)',
         'محور فولادی با شانه پایینی برای جلوگیری از پرتاب شدن در اثر فشار خط. گشتاور اهرم را از طریق زبانه پایینی به توپی منتقل می‌کند.',
         STEEL, 'analogous', [0, 36, 0], stem_items,
         motion='turn', refs=[2], code='BV-203', material='استنلس استیل ۳۱۶', qty=1,
         callout=[0, 70, 14])

# 7. Stem Packing & Gland Ring
packing_items = [
    {'type': 'ring', 'inner': STEM_R + 0.3, 'r': 11.4, 'h': 4.5, 'at': [0, 56.0, 0],
     'rot': [-90, 0, 0], 'color': PTFE, 'metal': 0.08, 'rough': 0.45},
    {'type': 'ring', 'inner': STEM_R + 0.3, 'r': 11.4, 'h': 4.5, 'at': [0, 61.5, 0],
     'rot': [-90, 0, 0], 'color': PTFE, 'metal': 0.08, 'rough': 0.45},
    {'type': 'ring', 'inner': STEM_R + 0.3, 'r': 11.4, 'h': 4.5, 'at': [0, 67.0, 0],
     'rot': [-90, 0, 0], 'color': PTFE, 'metal': 0.08, 'rough': 0.45},
    {'type': 'ring', 'inner': STEM_R + 0.3, 'r': 14.0, 'h': 10.0, 'at': [0, 75.5, 0],
     'rot': [-90, 0, 0], 'color': BRASS, 'metal': 0.78, 'rough': 0.28, 'tag': 'gland_bore'},
    gh.hex_nut(STEM_R + 0.4, af=28.0, h=8.0, at=[0, 91.0, 0], rot=[-90, 0, 0], color=BRASS)
]
add_part('packing', 'پکینگ و گلند آب‌بندی محور',
         'مجموعه رینگ‌های V شکل PTFE و بوش فشرده‌ساز برنجی برای جلوگیری از نشت سیال از اطراف محور گردان.',
         BRASS, 'analogous', [0, 56, 0], packing_items,
         refs=[2], code='BV-204', material='PTFE + برنج CW617N', qty=1)

# 8. Live-Loading Compression Spring (showcasing helix primitive)
spring_items = [
    gh.spring(coil_r=11.5, height=13.5, turns=4.5, wire_r=1.35,
              at=[0, 84.5, 0], rot=[-90, 0, 0], color='#d4e1ee')
]
add_part('spring', 'فنر جبران‌کننده فشار پکینگ',
         'فنر مارپیچ فشاری (Live-Loading) برای حفظ نیروی پیش‌بار یکنواخت روی رینگ‌های آب‌بندی محور در برابر سیکل‌های حرارتی. فرم هندسی آن مفهومی است.',
         '#d4e1ee', 'concept', [0, 76, 0], spring_items,
         code='BV-205', material='فولاد فنر ضدزنگ', qty=1)

# 9. Quarter-Turn Handle Lever (showcasing plate with bevel & polygonal cutout)
lever_outline = [
    [-20, -14], [12, -14], [150, -9], [162, -6], [162, 6], [150, 9], [12, 14], [-20, 14]
]
handle_items = [
    {'type': 'plate', 'outline': lever_outline,
     'holes': [[0, 0, 6.6]],
     'cutouts': [gh.rect_cutout(38, 0, 26, 8)],
     'h': 7.0, 'bevel': 1.0, 'at': [0, 105.0, 0], 'rot': [-90, 0, 0],
     'color': STEEL, 'metal': 0.78, 'rough': 0.28, 'tag': 'lever_arm'},
    # Red insulated ergonomic grip sleeve
    {'type': 'box', 'size': [96, 11, 20], 'radius': 4.5, 'at': [126, 105.0, 0],
     'color': HANDLE_RED, 'metal': 0.12, 'rough': 0.48},
    # Top retaining cap nut
    gh.hex_nut(3.5, af=17.0, h=6.0, at=[0, 112.0, 0], rot=[-90, 0, 0], color=DARK_STEEL)
]
add_part('handle', 'اهرم دستی ربع‌گرد (۹۰ درجه)',
         'اهرم فولادی با روکش عایق قرمز و شیار قفل‌گذاری. هم‌راستا با لوله به معنای حالت «باز» و عمود بر لوله به معنای حالت «بسته» است.',
         HANDLE_RED, 'concept', [0, 102, 0], handle_items,
         motion='turn', code='BV-301', material='فولاد گالوانیزه + روکش PVC', qty=1,
         callout=[110, 108, 0])

data = {
    'title': 'شیر توپی فلنج‌دار صنعتی DN50 PN16',
    'subtitle': 'بدنه دوتکه تمام‌عبور  ·  فلنج EN 1092-1  ·  پد ISO 5211',
    'note': 'ابعاد فلنج‌ها (قطر بیرونی ۱۶۵، دایره پیچ ۱۲۵، ۴ سوراخ ۱۸ و ضخامت ۱۸ میلی‌متر) و طول روبه‌روی ۱۵۰ میلی‌متر مطابق استاندارد EN 1092-1 و EN 558 Series 27 مستندسازی شده‌اند. چیدمان داخلی توپی، نشیمن‌ها و محور بر اساس کاتالوگ شیرهای توپی دوتکه مشابه (analogous) طراحی شده و جزئیات فنر و اهرم مفهومی است. این مدل جایگزین نقشه ساخت سازنده نیست.',
    'mode': 'glass',
    'theme': 'studio',
    'opacity': 74,
    'spread': 82,
    'view': [1.35, 0.9, 1.55],
    'specs': [
        {'label': 'سایز اسمی (DN)', 'value': 'DN50 (2 inch) - Full Bore'},
        {'label': 'کلاس فشاری', 'value': 'PN16 (16 bar)'},
        {'label': 'استاندارد فلنج', 'value': 'EN 1092-1 Type B1 (OD 165 mm, PCD 125 mm, 4×Ø18)'},
        {'label': 'طول روبه‌رو (F2F)', 'value': '150 mm (EN 558 Series 27)'},
        {'label': 'پد عملگر بالایی', 'value': 'ISO 5211 F05'},
        {'label': 'متریال بدنه / توپی', 'value': 'WCB Carbon Steel / SS316 + PTFE Seats'},
        {'label': 'عملکرد', 'value': 'ربع‌گرد ۹۰ درجه (Quarter-Turn)'}
    ],
    'sources': [
        'EN 1092-1:2018 Flanges and their joints (DN50 PN16: OD=165mm, PCD=125mm, 4×Ø18mm, t=18mm, RF=102×2mm) & EN 558 Series 27 (F2F=150mm)',
        'Standard 2-Piece Split-Body Full-Bore Flanged Ball Valve Catalog Architecture (e.g. Kitz / ARI-Armaturen / Valbia DN50 PN16 ISO 5211 direct-mount cutaway)'
    ],
    'motions': [
        {'id': 'turn', 'name': 'زاویه اهرم و توپی (۰° باز ← ۹۰° بسته)', 'type': 'rotate', 'axis': [0, 1, 0], 'max': 90}
    ],
    'views': [
        {'name': 'نمای کاتالوگی کامل', 'from': [1.35, 0.9, 1.55], 'mode': 'solid'},
        {'name': 'نمای شیشه‌ای (داخل بدنه)', 'from': [1.2, 0.75, 1.4], 'mode': 'glass', 'opacity': 78},
        {'name': 'برش سه‌چهارم صنعتی', 'from': [1.35, 0.85, 1.35], 'mode': 'cut', 'cut': {'style': 'quarter', 'axis': 'X', 'pos': 50, 'flip': False}},
        {'name': 'برش مقطعی طولی', 'from': [0.1, 0.2, 1.0], 'mode': 'cut', 'cut': {'style': 'half', 'axis': 'Z', 'pos': 50, 'flip': False}},
        {'name': 'نمای انفجاری کامل', 'from': [1.4, 0.95, 1.5], 'mode': 'explode', 'spread': 85},
        {'name': 'حالت بسته (۹۰ درجه)', 'from': [1.2, 0.8, 1.4], 'mode': 'glass', 'opacity': 76, 'motions': {'turn': 90}},
        {'name': 'زیرمجموعه توپی و محور', 'from': [1.1, 0.8, 1.3], 'mode': 'solid', 'only': ['ball', 'seats', 'stem', 'packing', 'spring', 'handle']},
        {'name': 'نمای اشعه ایکس', 'from': [1.25, 0.7, 1.35], 'mode': 'xray', 'opacity': 75},
        {'name': 'مدل فنی (سیمی)', 'from': [1.3, 0.85, 1.4], 'mode': 'wire'},
        {'name': 'مدل گچی طراحی صنعتی', 'from': [1.35, 0.9, 1.55], 'mode': 'clay'}
    ],
    'fits': [
        {'name': 'stem inside gland bore', 'bore': 'gland_bore', 'insert': 'stem_cyl', 'minClearance': 0.25, 'minDepth': 10.0},
        {'name': 'stem inside bonnet', 'bore': 'bonnet', 'insert': 'stem_cyl', 'minClearance': 2.5, 'minDepth': 25.0}
    ],
    'joints': [
        {'name': 'inlet flange / seat alignment', 'a': 'flange_in', 'pa': [0, 0, -30.5], 'b': 'seat_in', 'pb': [0, 0, 0]},
        {'name': 'outlet flange / seat alignment', 'a': 'flange_out', 'pa': [0, 0, -30.5], 'b': 'seat_out', 'pb': [0, 0, 0]},
        {'name': 'stem / gland coaxial center', 'a': 'stem_cyl', 'pa': [0, 0, 5.5], 'b': 'gland_bore', 'pb': [0, 0, 0]}
    ],
    'parts': parts
}

if __name__ == '__main__':
    path = Path(sys.argv[1] if len(sys.argv) > 1 else 'valve.json')
    with path.open('w' if '--force' in sys.argv else 'x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print(path)
