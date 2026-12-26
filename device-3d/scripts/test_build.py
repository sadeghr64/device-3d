"""Regression tests for the offline scene builder (v1 + v2). No dependencies outside Python."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import build
import geom_helpers as gh


class SceneTests(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1]
        self.base = base
        self.scene = json.loads((base / 'examples/module.json').read_text(encoding='utf-8'))
        self.shapes = {o['tag']: o for p in self.scene['parts'] for o in p['items'] if 'tag' in o}

    def validate(self, scene=None):
        with redirect_stdout(StringIO()):
            build.validate(self.scene if scene is None else scene)

    def test_example(self):
        self.validate()

    def test_instructions_example(self):
        ref = self.base / 'references/scene.md'
        self.scene = json.loads(ref.read_text(encoding='utf-8').split('```json\n')[1].split('```')[0])
        self.validate()

    def test_moving_hole_only(self):
        self.shapes['panel']['holes'][0][0] += 1
        with self.assertRaisesRegex(ValueError, 'axis offset'):
            self.validate()

    def test_hole_hits_edge(self):
        self.shapes['panel']['holes'][0][0] = 30
        with self.assertRaisesRegex(ValueError, 'plate edge'):
            self.validate()

    def test_holes_overlap(self):
        self.shapes['panel']['holes'].append([16, 0, 1])
        with self.assertRaisesRegex(ValueError, 'overlap'):
            self.validate()

    def test_insert_tilted(self):
        self.shapes['plug']['rot'] = [2, 0, 0]
        with self.assertRaisesRegex(ValueError, 'not parallel'):
            self.validate()

    def test_insert_too_thick(self):
        self.shapes['plug']['r'] = 2.7
        with self.assertRaisesRegex(ValueError, 'clearance'):
            self.validate()

    def test_insert_not_engaged(self):
        self.shapes['plug']['at'][2] += 15
        with self.assertRaisesRegex(ValueError, 'engagement'):
            self.validate()

    def test_group_transforms(self):
        for part in self.scene['parts']:
            part['items'] = [dict(type='group', at=[11, -31, 2], rot=[-47, 91, 33], items=part['items'])]
        self.validate()

    def test_board_shift(self):
        self.shapes['pcb']['at'][1] += .5
        with self.assertRaisesRegex(ValueError, 'anchors miss'):
            self.validate()

    def test_source_required(self):
        p = self.scene['parts'][0]
        p['basis'] = 'documented'
        with self.assertRaises(ValueError):
            self.validate()
        p['basis'] = 'analogous'
        with self.assertRaises(ValueError):
            self.validate()
        self.scene['sources'] = ['Test reference']
        p['refs'] = [1]
        self.validate()

    def test_scene_text_cannot_end_script(self):
        s = '</script><b>@@APP@@</b>'
        self.scene['title'] = s
        self.scene['parts'][0]['info'] = s
        result = build.build(self.scene)
        self.assertNotIn(s, result)
        payload = result.split('id="data" type="application/json">')[1].split('</script>')[0]
        self.assertEqual(json.loads(payload), self.scene)

    def test_v2_shapes_and_modes(self):
        v2 = {
            'title': 'آزمون نسخه دو',
            'note': 'تست پریمیتیوهای جدید و حالت‌های نمایشی',
            'mode': 'xray',
            'opacity': 70,
            'specs': [{'label': 'فشار', 'value': '16 bar'}],
            'sources': ['Catalog Analog Model X'],
            'motions': [{'id': 'm1', 'name': 'چرخش', 'type': 'rotate', 'axis': [0, 1, 0], 'max': 90}],
            'views': [
                {'name': 'برش سه‌چهارم', 'from': [1, 1, 1], 'mode': 'cut',
                 'cut': {'style': 'quarter', 'axis': 'X', 'pos': 50, 'flip': True}},
                {'name': 'سیمی', 'from': [1, 0, 1], 'mode': 'wire', 'only': ['p1'], 'motions': {'m1': 45}},
                {'name': 'گچی', 'from': [1, 1, 0], 'mode': 'clay', 'hide': ['p2']}
            ],
            'parts': [
                {'id': 'p1', 'name': 'پوسته دورانی', 'info': 'تست lathe و helix', 'basis': 'analogous',
                 'refs': [1], 'color': '#446688', 'material': 'SS316', 'code': 'P-01', 'qty': 1,
                 'callout': [0, 10, 0], 'motion': 'm1', 'items': [
                     {'type': 'lathe', 'profile': [[5, -10], [12, 0], [8, 10]], 'segments': 32},
                     {'type': 'helix', 'r': 10, 'top': 8, 'h': 15, 'turns': 3.5, 'tube': 1.2, 'segments': 64}
                 ]},
                {'id': 'p2', 'name': 'صفحه شیاردار', 'info': 'تست plate cutouts و bevel', 'basis': 'concept',
                 'color': '#99aabb', 'items': [
                     {'type': 'plate', 'outline': gh.rounded_rect(40, 30, 4),
                      'holes': [[12, 0, 3]], 'cutouts': [gh.rect_cutout(-6, 0, 10, 6)], 'h': 6, 'bevel': 1}
                 ]}
            ]
        }
        self.validate(v2)
        out = build.build(v2)
        self.assertIn('data-mode="xray"', out)
        self.assertIn('data-mode="wire"', out)
        self.assertIn('data-mode="clay"', out)
        self.assertIn('exportOBJ', out)
        self.assertIn('exportSTL', out)

    def test_v2_invalid_cutout_and_lathe(self):
        bad_cutout = {
            'title': 't', 'note': 'n', 'parts': [{
                'id': 'p', 'name': 'p', 'info': 'i', 'basis': 'concept', 'color': '#112233',
                'items': [{'type': 'plate', 'outline': [[-10, -10], [10, -10], [10, 10], [-10, 10]],
                           'cutouts': [[[0, 0], [12, 0], [12, 2], [0, 2]]], 'h': 2}]
            }]
        }
        with self.assertRaisesRegex(ValueError, 'cutout'):
            self.validate(bad_cutout)

        bad_lathe = {
            'title': 't', 'note': 'n', 'parts': [{
                'id': 'p', 'name': 'p', 'info': 'i', 'basis': 'concept', 'color': '#112233',
                'items': [{'type': 'lathe', 'profile': [[0, 0], [0, 10]]}]
            }]
        }
        with self.assertRaisesRegex(ValueError, 'positive radius'):
            self.validate(bad_lathe)

    def test_view_only_and_hide_conflict(self):
        self.scene['views'] = [{'name': 'bad', 'from': [1, 1, 1], 'only': ['case'], 'hide': ['base']}]
        with self.assertRaisesRegex(ValueError, 'both only and hide'):
            self.validate()

    def test_geom_helpers_scene(self):
        sc = {
            'title': 'تست کتابخانه هندسه', 'note': 'تست قطعات استاندارد',
            'parts': [{
                'id': 'std', 'name': 'قطعات استاندارد', 'info': 'تست همه توابع کمکی',
                'basis': 'concept', 'color': '#6688aa', 'items': [
                    gh.flange(120, 20, 14, 90, 4, 6, raised_face_od=70, raised_face_h=2, bevel=1),
                    gh.hex_bolt(4, 20, at=[45, 0, 10]),
                    gh.hex_nut(4, at=[45, 0, -12]),
                    gh.bearing(10, 22, 8, at=[0, 0, 25]),
                    gh.spur_gear(24, 16, 6, bore_r=6, at=[0, 0, 40]),
                    gh.spring(12, 20, 4, 1.5, at=[0, 0, 60]),
                    gh.cooling_fins(20, 30, 24, 8, at=[0, 0, -30])
                ]
            }]
        }
        self.validate(sc)

    def test_valve_and_motor_generators(self):
        with tempfile.TemporaryDirectory() as td:
            for script in ('examples/motor.py', 'examples/valve.py'):
                out_json = Path(td) / (Path(script).stem + '.json')
                res = subprocess.run([sys.executable, str(self.base / script), str(out_json)],
                                     capture_output=True, text=True, check=True)
                self.assertTrue(out_json.exists(), res.stdout)
                self.validate(json.loads(out_json.read_text(encoding='utf-8')))

    def test_v25_loft_scale_vertex_colors_and_ref_images(self):
        # 1x1 valid PNG bytes for refImages file embedding test
        tiny_png = (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
                    b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0'
                    b'\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82')
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            (tdp / 'ref_front.png').write_bytes(tiny_png)
            sc = {
                'title': 'تست نسخه ۲٫۵ عکس به سه‌بعدی',
                'note': 'تست loft، scale، رنگ رئوس، بافت و عکس مرجع',
                'theme': 'light',
                'refImages': [{'name': 'نمای جلو', 'file': 'ref_front.png', 'opacity': 50}],
                'parts': [
                    {
                        'id': 'curved', 'name': 'پوسته لافت و بیضوی', 'info': 'تست loft و scale',
                        'basis': 'concept', 'color': '#5588aa', 'hidden': False, 'items': [
                            gh.loft_rect_to_circle(40, 26, 12, 30, tag='duct'),
                            {'type': 'sphere', 'r': 10, 'scale': [1.5, 0.8, 1.2], 'at': [0, 0, 25], 'tex': 'metal', 'texScale': [2, 2], 'tag': 'oval'},
                            gh.wall_with_openings(120, 40, 6, openings=[(0, 24, 0, 28), (36, 20, 12, 28)], at=[0, -40, 0])
                        ]
                    },
                    {
                        'id': 'relief', 'name': 'مش تمام‌رنگی', 'info': 'تست vertexColors',
                        'basis': 'concept', 'color': '#ffffff', 'items': [{
                            'type': 'mesh',
                            'points': [[0, 0, 0], [10, 0, 0], [5, 10, 4]],
                            'faces': [[0, 1, 2]],
                            'colors': [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                            'tag': 'tri'
                        }]
                    }
                ],
                'joints': [
                    # Verify scale=[1.5, 0.8, 1.2] transforms local [10, 0, 0] to global [15, 0, 25]
                    {'name': 'scaled anchor', 'a': 'oval', 'pa': [10, 0, 0], 'b': 'tri', 'pb': [15, 0, 25]}
                ]
            }
            with redirect_stdout(StringIO()):
                build.validate(sc, base_dir=tdp)
            html_out = build.build(sc, base_dir=tdp)
            self.assertIn('data:image/png;base64,', html_out)
            self.assertNotIn('ref_front.png', html_out)
            self.assertIn('refOverlay', html_out)
            self.assertIn('themeBtn', html_out)

    def test_v25_invalid_loft_and_colors(self):
        bad_loft = {
            'title': 't', 'note': 'n', 'parts': [{
                'id': 'p', 'name': 'p', 'info': 'i', 'basis': 'concept', 'color': '#112233',
                'items': [{'type': 'loft', 'sections': [[[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]]]}]
            }]
        }
        with self.assertRaisesRegex(ValueError, 'same number of points'):
            self.validate(bad_loft)

        bad_vc = {
            'title': 't', 'note': 'n', 'parts': [{
                'id': 'p', 'name': 'p', 'info': 'i', 'basis': 'concept', 'color': '#112233',
                'items': [{'type': 'mesh', 'points': [[0, 0, 0], [1, 0, 0], [0, 1, 0]], 'faces': [[0, 1, 2]], 'colors': [[1, 0, 0]]}]
            }]
        }
        with self.assertRaisesRegex(ValueError, 'colors length'):
            self.validate(bad_vc)

    def test_photo_to_3d_pipeline(self):
        import os
        p3d = self.base / 'scripts/photo_to_3d.py'
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            img = tdp / 'shape.png'
            try:
                from PIL import Image, ImageDraw
                im = Image.new('RGB', (120, 160), (255, 255, 255))
                dr = ImageDraw.Draw(im)
                dr.rectangle([36, 70, 84, 144], fill=(40, 110, 175))
                dr.ellipse([32, 48, 88, 90], fill=(40, 110, 175))
                dr.rectangle([50, 18, 70, 56], fill=(220, 130, 45))
                im.save(img)
            except ImportError:
                if os.name != 'nt':
                    self.skipTest('Pillow not installed on non-Windows platform')
                ps = (
                    'Add-Type -AssemblyName System.Drawing;'
                    '$b=New-Object System.Drawing.Bitmap(120,160);'
                    '$g=[System.Drawing.Graphics]::FromImage($b);'
                    '$g.Clear([System.Drawing.Color]::White);'
                    '$br1=New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(40,110,175));'
                    '$br2=New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(220,130,45));'
                    '$g.FillRectangle($br1,36,70,48,74);'
                    '$g.FillEllipse($br1,32,48,56,42);'
                    '$g.FillRectangle($br2,50,18,20,38);'
                    '$g.Dispose();$br1.Dispose();$br2.Dispose();'
                    f'$b.Save("{img}",[System.Drawing.Imaging.ImageFormat]::Png);$b.Dispose()'
                )
                subprocess.run(['powershell', '-NoProfile', '-Command', ps], check=True)
            res = subprocess.run([sys.executable, str(p3d), 'inspect', str(img)], capture_output=True, text=True, check=True)
            rep = json.loads(res.stdout)
            self.assertEqual(rep['width_px'], 120)
            self.assertGreater(rep['horizontal_symmetry'], 0.9)
            for cmd, extra in [
                ('relief', ['--grid', '24', '--color', '--embed-ref']),
                ('lathe', ['--height', '180', '--embed-ref']),
                ('extrude', ['--width', '90', '--bevel', '1.5', '--embed-ref']),
                ('layers', ['--levels', '3', '--grid', '32', '--embed-ref']),
            ]:
                out_j = tdp / f'{cmd}.json'
                subprocess.run([sys.executable, str(p3d), cmd, str(img), str(out_j), *extra],
                               capture_output=True, text=True, check=True)
                sc = json.loads(out_j.read_text(encoding='utf-8'))
                self.validate(sc)
                if cmd == 'extrude':
                    self.assertGreaterEqual(len(sc['parts'][0]['items'][0]['outline']), 8)

    def test_hidden_shell_guardrails(self):
        # Cannot start in glass mode when the only shell part is hidden
        self.scene['mode'] = 'glass'
        self.scene['parts'][0]['hidden'] = True
        with self.assertRaisesRegex(ValueError, 'visible .*shell'):
            self.validate()
        # Switching initial mode to solid is valid, unless a glass view hides the only shell
        self.scene['mode'] = 'solid'
        self.scene['views'] = [{'name': 'broken glass', 'from': [1, 1, 1], 'mode': 'glass', 'hide': ['case']}]
        with self.assertRaisesRegex(ValueError, 'hides all shell'):
            self.validate()
        # Marking another part as shell allows the glass view hiding only 'case'
        self.scene['parts'][1]['shell'] = True
        self.validate()

    def test_v3_industrial_textures_and_studio_theme(self):
        self.scene['theme'] = 'studio'
        for idx, tx in enumerate(('steel', 'painted', 'insulation', 'grating', 'ceramic')):
            self.scene['parts'][0]['items'].append({
                'type': 'box', 'size': [4, 4, 4], 'at': [idx * 6, 20, 0],
                'tex': tx, 'texScale': [2, 2]
            })
        self.validate()
        html_out = build.build(self.scene)
        self.assertIn('makeFloorDisc', html_out)
        self.assertIn('PhysicalMat', html_out)
        self.assertIn('exportGLB', html_out)
        self.assertIn('measureBtn', html_out)

    def test_v4_glb_exporter_cli_and_structure(self):
        import struct
        import export_glb
        glb = export_glb.export_glb_bytes(self.scene)
        self.assertGreater(len(glb), 1000)
        magic, version, total_len = struct.unpack('<III', glb[:12])
        self.assertEqual(magic, 0x46546C67)
        self.assertEqual(version, 2)
        self.assertEqual(total_len, len(glb))
        json_len, json_type = struct.unpack('<II', glb[12:20])
        self.assertEqual(json_type, 0x4E4F534A)
        gltf = json.loads(glb[20:20 + json_len].decode('utf-8').strip())
        self.assertEqual(gltf['asset']['version'], '2.0')
        self.assertEqual(gltf['nodes'][0]['scale'], [0.001, 0.001, 0.001])
        self.assertEqual(len(gltf['meshes']), len(self.scene['parts']))
        self.assertGreaterEqual(len(gltf['materials']), 1)
        bin_off = 20 + json_len
        bin_len, bin_type = struct.unpack('<II', glb[bin_off:bin_off + 8])
        self.assertEqual(bin_type, 0x004E4942)
        self.assertEqual(bin_off + 8 + bin_len, len(glb))
        # Also verify vertex-colored mesh + loft export cleanly to GLB
        vc_scene = {
            'title': 'VC & Loft GLB', 'note': 'test',
            'parts': [{
                'id': 'p1', 'name': 'p1', 'info': 'i', 'basis': 'concept', 'color': '#4488cc',
                'items': [
                    gh.loft_rect_to_circle(30, 20, 10, 24),
                    {'type': 'mesh', 'points': [[0, 0, 0], [10, 0, 0], [5, 10, 3]],
                     'faces': [[0, 1, 2]], 'colors': [[1, 0, 0], [0, 1, 0], [0, 0, 1]]}
                ]
            }]
        }
        glb2 = export_glb.export_glb_bytes(vc_scene)
        jlen2 = struct.unpack('<I', glb2[12:16])[0]
        g2 = json.loads(glb2[20:20 + jlen2].decode('utf-8').strip())
        self.assertTrue(any('COLOR_0' in pr['attributes'] for pr in g2['meshes'][0]['primitives']))


if __name__ == '__main__':
    unittest.main()
