"""Headless unit tests for Core.slicing and multi-sheet Core.flat_layout.

Runs under standard Python 3 (no FreeCAD or Qt required):
    python3 Tests/slicing_core_test.py
"""
import math
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Core import flat_layout, slicing


def parse_dxf_polylines(text):
    tokens = [line.strip() for line in text.splitlines()]
    i = 0
    entities = []
    in_entities = False
    while i < len(tokens) - 1:
        code, val = tokens[i], tokens[i + 1]
        i += 2
        if code == '2' and val == 'ENTITIES':
            in_entities = True
            continue
        if in_entities and code == '0' and val == 'ENDSEC':
            break
        if in_entities and code == '0' and val == 'LWPOLYLINE':
            layer = None
            closed = False
            pts = []
            x = None
            while i < len(tokens) - 1:
                c, v = tokens[i], tokens[i + 1]
                if c == '0':
                    break
                i += 2
                if c == '8':
                    layer = v
                elif c == '70':
                    closed = (int(v) & 1) == 1
                elif c == '10':
                    x = float(v)
                elif c == '20' and x is not None:
                    pts.append((x, float(v)))
                    x = None
            entities.append({'layer': layer, 'closed': closed, 'points': pts})
    return entities


def boxes_overlap(a, b, tol=1e-6):
    return (min(a[2], b[2]) - max(a[0], b[0]) > tol
            and min(a[3], b[3]) - max(a[1], b[1]) > tol)


class SlicingCoreTests(unittest.TestCase):
    def test_wave_wall_preset_counts_and_geometry(self):
        spec = slicing.wave_wall_preset()
        plan = slicing.build(spec)
        s = plan.summary()
        self.assertEqual(s['slats'], 28)
        self.assertEqual(s['rails'], 3)
        self.assertEqual(s['shelves'], 1)
        self.assertGreater(s['slat_pieces'], 28)  # TV splits intersecting slats
        self.assertEqual(len(plan.steps), len(plan.parts))
        for p in plan.parts:
            self.assertEqual(len(p.cuts), 1)
            self.assertGreater(p.area, 100.0)
            self.assertGreater(slicing.polygon_area(p.cuts[0]), 0.0)  # CCW
            self.assertGreater(p.width, 0.0)
            self.assertGreater(p.height, 0.0)
            self.assertTrue(p.marks, f'Missing engraved ID on {p.part_id}')

    def test_exact_interlocking_slot_dimensions(self):
        spec = slicing.WallSpec(
            stock=18.0,
            slat_count=6,
            gap=25.0,
            height=600.0,
            base_depth=100.0,
            min_stock=20.0,
            rail_count=2,
            rail_depth=60.0,
            clearance=0.4,
            slot_ratio=0.5,
            wave_layers=[],
        )
        plan = slicing.build(spec)
        self.assertEqual(len(plan.islands), 0)
        self.assertEqual(len(plan.min_stock_issues), 0)
        # Slot depth must be exactly 30 mm on both mating parts
        self.assertAlmostEqual(plan.slot_depth, 30.0)
        expected_slot_w = spec.stock + spec.clearance  # 18.4 mm
        rail = next(p for p in plan.parts if p.kind == 'rail')
        slat = next(p for p in plan.parts if p.kind == 'slat')
        self.assertEqual(rail.slot_count, 6)
        self.assertEqual(slat.slot_count, 2)
        # Check rail notch depths (from y=60 down to y=30)
        slot_ys = sorted({round(y, 4) for _, y in rail.cuts[0]})
        self.assertEqual(slot_ys, [0.0, 30.0, 60.0])
        # Check rail notch widths along X
        bottom_pts = sorted([(x, y) for x, y in rail.cuts[0] if abs(y - 30.0) < 1e-4])
        self.assertEqual(len(bottom_pts), 12)
        for i in range(0, len(bottom_pts), 2):
            w = bottom_pts[i + 1][0] - bottom_pts[i][0]
            self.assertAlmostEqual(w, expected_slot_w, places=4)
            mid_x = 0.5 * (bottom_pts[i][0] + bottom_pts[i + 1][0]) + rail.world_bounds[0]
            self.assertAlmostEqual(mid_x, plan.slat_centers[i // 2], places=4)
        # Check slat area: flat rectangle 100 x 600 minus two 30 x 18.4 notches
        expected_slat_area = 100.0 * 600.0 - 2 * 30.0 * expected_slot_w
        self.assertAlmostEqual(slat.area, expected_slat_area, places=3)
        # Check rail area: (width + 2*overhang)*60 minus 6 notches of 30 x 18.4
        rail_len = spec.width + 2 * spec.rail_overhang
        expected_rail_area = rail_len * 60.0 - 6 * 30.0 * expected_slot_w
        self.assertAlmostEqual(rail.area, expected_rail_area, places=3)

    def test_tv_zone_rail_skips_removed_slat_and_flags_island(self):
        spec = slicing.wave_wall_preset()
        plan = slicing.build(spec)
        # Middle rail crosses inside the TV opening: must NOT cut notches for removed slats
        mid_rail = [p for p in plan.parts if p.kind == 'rail'][1]
        top_rail = [p for p in plan.parts if p.kind == 'rail'][2]
        self.assertLess(mid_rail.slot_count, top_rail.slot_count)
        self.assertGreater(len(plan.islands), 0)
        self.assertTrue(any(i.reason == 'detached_by_tv' for i in plan.islands))

        # Applying suggested bridges reconnects split slats and clears TV islands
        bridges = slicing.suggest_bridges(plan)
        self.assertTrue(bridges)
        spec.bridges = bridges
        rebuilt = slicing.build(spec)
        self.assertFalse(any(i.reason == 'detached_by_tv' for i in rebuilt.islands))
        self.assertEqual(rebuilt.summary()['slat_pieces'], spec.slat_count)

    def test_unmounted_segment_and_min_stock_detection(self):
        # Single rail in middle + full-height thin dip triggers thin_neck & min_stock issue
        spec = slicing.WallSpec(
            stock=18.0,
            slat_count=4,
            gap=20.0,
            height=500.0,
            base_depth=40.0,
            min_stock=25.0,
            rail_count=1,
            rail_depth=50.0,
            wave_layers=[slicing.WaveLayer(amplitude=30.0, wavelength_x=400.0, wavelength_z=500.0)],
            clamp_min_stock=False,
        )
        plan = slicing.build(spec)
        self.assertGreater(len(plan.min_stock_issues), 0)
        self.assertGreater(len(plan.islands), 0)

        spec.clamp_min_stock = True
        spec.rail_depth = 20.0
        clamped = slicing.build(spec)
        self.assertEqual(len(clamped.min_stock_issues), 0)

    def test_height_field_layer_add_and_replace(self):
        grid = [[0.0, 1.0], [0.5, 1.0]]
        spec = slicing.WallSpec(
            stock=18.0, slat_count=3, gap=20.0, height=400.0, base_depth=80.0,
            wave_layers=[],
            height_layers=[slicing.HeightFieldLayer('Photo', grid, strength=20.0, mode='add')],
        )
        self.assertAlmostEqual(spec.profile_depth(0.0, 0.0), 80.0)
        self.assertAlmostEqual(spec.profile_depth(spec.width, 0.0), 100.0)
        self.assertAlmostEqual(spec.profile_depth(0.0, spec.height), 90.0)

    def test_engrave_marks_stay_inside_part_bounds(self):
        spec = slicing.wave_wall_preset()
        plan = slicing.build(spec)
        for p in plan.parts:
            for line in p.marks:
                for x, y in line:
                    self.assertGreaterEqual(x, -1e-4, p.part_id)
                    self.assertGreaterEqual(y, -1e-4, p.part_id)
                    self.assertLessEqual(x, p.width + 1e-4, p.part_id)
                    self.assertLessEqual(y, p.height + 1e-4, p.part_id)

    def test_json_round_trip(self):
        spec = slicing.wave_wall_preset()
        spec.height_layers.append(slicing.HeightFieldLayer('Brush', [[0.2, 0.4]], 10.0, 'add'))
        spec.bridges.append(slicing.BridgeSpec(16, 360.0, 760.0, 36.0))
        restored = slicing.WallSpec.from_json(spec.to_json())
        p1 = slicing.build(spec)
        p2 = slicing.build(restored)
        self.assertEqual(p1.summary(), p2.summary())
        self.assertAlmostEqual(p1.total_area, p2.total_area, places=4)

    def test_multi_sheet_packing_no_overlap_and_export(self):
        spec = slicing.wave_wall_preset()
        plan = slicing.build(spec)
        sheet_w, sheet_h, gap = 1220.0, 2440.0, 8.0
        parts = plan.layout_parts()
        sheets = flat_layout.pack_sheets(parts, sheet_w, sheet_h, gap, rotate=True)
        self.assertGreaterEqual(len(sheets), 1)
        placed_labels = []
        for placed in sheets:
            boxes = [box for _, _, box in placed]
            for label, contours, box in placed:
                placed_labels.append(label)
                self.assertGreaterEqual(box[0], gap - 1e-5)
                self.assertGreaterEqual(box[1], gap - 1e-5)
                self.assertLessEqual(box[2], sheet_w - gap + 1e-5)
                self.assertLessEqual(box[3], sheet_h - gap + 1e-5)
                for loop in contours:
                    for x, y in loop:
                        self.assertGreaterEqual(x, box[0] - 1e-4)
                        self.assertLessEqual(x, box[2] + 1e-4)
                        self.assertGreaterEqual(y, box[1] - 1e-4)
                        self.assertLessEqual(y, box[3] + 1e-4)
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    self.assertFalse(boxes_overlap(boxes[i], boxes[j]))
        self.assertEqual(sorted(placed_labels), sorted(p.part_id for p in plan.parts))

        # Force multi-sheet packing with smaller 1220x600 stock (rails fit rotated or split?)
        small_spec = slicing.WallSpec(
            stock=18.0, slat_count=14, gap=25.0, height=700.0,
            base_depth=95.0, rail_count=2, rail_depth=52.0, rail_overhang=20.0,
        )
        small_plan = slicing.build(small_spec)
        small_sheets = flat_layout.pack_sheets(small_plan.layout_parts(), 760.0, 420.0, 6.0, rotate=True)
        self.assertGreaterEqual(len(small_sheets), 2)

        # Oversized part raises ValueError
        with self.assertRaises(ValueError):
            flat_layout.pack_sheets(parts, 200.0, 200.0, 5.0)

        with tempfile.TemporaryDirectory() as tmp:
            dxf_files = flat_layout.write_sheets(tmp, 'wavewall', sheets, sheet_w, sheet_h, '.dxf')
            svg_files = flat_layout.write_sheets(tmp, 'wavewall', sheets, sheet_w, sheet_h, '.svg')
            self.assertEqual(len(dxf_files), len(sheets))
            self.assertEqual(len(svg_files), len(sheets))
            total_cut = 0
            total_engrave = 0
            for path in dxf_files:
                entities = parse_dxf_polylines(path.read_text(encoding='ascii'))
                cuts = [e for e in entities if e['layer'] == 'CUT']
                marks = [e for e in entities if e['layer'] == 'ENGRAVE']
                self.assertTrue(all(e['closed'] for e in cuts))
                self.assertTrue(all(not e['closed'] for e in marks))
                total_cut += len(cuts)
                total_engrave += len(marks)
            self.assertEqual(total_cut, len(plan.parts))
            self.assertGreater(total_engrave, len(plan.parts))
            for path in svg_files:
                root = ET.fromstring(path.read_text(encoding='ascii'))
                self.assertTrue(root.tag.endswith('svg'))

    def test_existing_single_sheet_pack_still_works(self):
        loop = [(0.0, 0.0), (100.0, 0.0), (100.0, 50.0), (0.0, 50.0)]
        placed = flat_layout.pack([('A', flat_layout.Contours([loop]), 100.0, 50.0)], 300.0, 200.0, 5.0)
        self.assertEqual(len(placed), 1)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'legacy.dxf'
            flat_layout.write(out, placed, 300.0, 200.0)
            entities = parse_dxf_polylines(out.read_text(encoding='ascii'))
            self.assertEqual(len(entities), 1)
            self.assertTrue(entities[0]['closed'])


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SlicingCoreTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    print('PASS END')
