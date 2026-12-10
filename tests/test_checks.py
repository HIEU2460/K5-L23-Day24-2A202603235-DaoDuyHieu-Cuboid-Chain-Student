"""Synthetic verification suite for ket-qua/checks.py (no Data-VF required)."""

import csv
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CHECKS_PATH = ROOT / "ket-qua" / "checks.py"
SCRIPTS = ROOT / "scripts"
FIELDS = "frame,id,class,x,y,z,l,w,h,yaw,occluded".split(",")


def load_checks():
    spec = importlib.util.spec_from_file_location("team_checks", CHECKS_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_ground(rng, x_range=(-30, 30), y_range=(-30, 30), z=-1.7, n=12000):
    return np.c_[rng.uniform(*x_range, n), rng.uniform(*y_range, n), rng.normal(z, 0.02, n)]


def make_car_points(rng, cx, cy, z_bot=-1.7, l=4.4, w=1.8, h=1.5, yaw=0.0, n=300):
    u = rng.uniform(-l / 2 + 0.05, l / 2 - 0.05, n)
    v = rng.uniform(-w / 2 + 0.05, w / 2 - 0.05, n)
    z = rng.uniform(z_bot + 0.35, z_bot + h - 0.05, n)
    c, s = math.cos(yaw), math.sin(yaw)
    return np.c_[cx + c * u - s * v, cy + s * u + c * v, z]


def make_l_shaped_car(rng, cx, cy, z_bot=-1.7, l=4.4, w=1.8, h=1.5, yaw=0.0):
    """Simulate a single-view LiDAR L-scan touching only the front (+u) and right (-v) faces."""
    u_side = rng.uniform(-l / 2 + 0.1, l / 2 - 0.1, 140)
    v_side = np.full(140, -w / 2 + 0.05) + rng.normal(0, 0.02, 140)
    u_front = np.full(80, l / 2 - 0.05) + rng.normal(0, 0.02, 80)
    v_front = rng.uniform(-w / 2 + 0.1, w / 2 - 0.1, 80)
    u = np.concatenate([u_side, u_front])
    v = np.concatenate([v_side, v_front])
    z = rng.uniform(z_bot + 0.35, z_bot + h - 0.05, len(u))
    c, s = math.cos(yaw), math.sin(yaw)
    return np.c_[cx + c * u - s * v, cy + s * u + c * v, z]


def box_dict(ident, cls="Car", x=10.0, y=0.0, z=-0.95, l=4.4, w=1.8, h=1.5, yaw=0.0, occluded=False, frame="s01f00"):
    return {"frame": frame, "id": str(ident), "cls": cls, "x": float(x), "y": float(y), "z": float(z),
            "l": float(l), "w": float(w), "h": float(h), "yaw": float(yaw), "occluded": bool(occluded)}


def to_csv_row(b):
    return {"frame": b["frame"], "id": b["id"], "class": b["cls"], "x": b["x"], "y": b["y"], "z": b["z"],
            "l": b["l"], "w": b["w"], "h": b["h"], "yaw": b["yaw"], "occluded": int(b["occluded"])}


def pad_intensity(pts):
    return np.c_[pts, np.zeros(len(pts))].astype("<f4")


class ChecksRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checks = load_checks()

    def test_rule_count_at_least_six(self):
        rules = [name for name, fn in vars(self.checks).items()
                 if name.startswith("rule_") and callable(fn)]
        self.assertGreaterEqual(len(rules), 8)

    def test_clean_vehicles_pedestrian_cyclist_truck(self):
        rng = np.random.default_rng(42)
        ground = make_ground(rng)
        car_pts = make_car_points(rng, 10.0, 0.0)
        truck_pts = make_car_points(rng, 22.0, 0.0, l=7.0, w=2.3, h=2.8, n=400)
        cyc_pts = make_car_points(rng, 14.0, -5.0, l=1.9, w=0.8, h=1.6, n=80)
        ped_pts = make_car_points(rng, 8.0, 4.0, l=0.6, w=0.6, h=1.7, n=40)
        pts = pad_intensity(np.vstack([ground, car_pts, truck_pts, cyc_pts, ped_pts]))

        boxes = [
            box_dict(1, "Car", x=10.0, y=0.0, z=-0.95, l=4.4, w=1.8, h=1.5),
            box_dict(2, "Truck", x=22.0, y=0.0, z=-0.30, l=7.0, w=2.3, h=2.8),
            box_dict(3, "Cyclist", x=14.0, y=-5.0, z=-0.90, l=1.9, w=0.8, h=1.6),
            box_dict(4, "Pedestrian", x=8.0, y=4.0, z=-0.85, l=0.6, w=0.6, h=1.7),
        ]
        ctx = self.checks.Context(pts, boxes)
        rules = [fn for name, fn in vars(self.checks).items() if name.startswith("rule_") and callable(fn)]
        for b in boxes:
            for rule in rules:
                self.assertEqual(rule(b, ctx), [], f"Unexpected flag for {b['cls']} on {rule.__name__}")

    def test_starter_rules_day_size_pts(self):
        rng = np.random.default_rng(1)
        pts = pad_intensity(np.vstack([
            make_ground(rng),
            make_car_points(rng, 10.0, 0.0, z_bot=-1.0),
            make_car_points(rng, 20.0, 0.0, l=2.5),
        ]))
        b_float = box_dict(1, x=10.0, z=-0.25)
        b_small = box_dict(2, x=20.0, l=2.5)
        b_empty = box_dict(3, x=-15.0, y=15.0, z=1.0)
        ctx = self.checks.Context(pts, [b_float, b_small, b_empty])
        self.assertEqual(self.checks.rule_day(b_float, ctx), ["E2"])
        self.assertEqual(self.checks.rule_size(b_small, ctx), ["E3"])
        self.assertEqual(self.checks.rule_pts(b_empty, ctx), ["E6"])

    def test_rule_overlap_tp_and_tn(self):
        pts = pad_intensity(make_ground(np.random.default_rng(2)))
        b1 = box_dict(1, x=10.0, y=0.0)
        b2_dup = box_dict(2, x=10.5, y=0.2)
        b3_adj = box_dict(3, x=15.0, y=0.0)
        ctx = self.checks.Context(pts, [b1, b2_dup, b3_adj])
        self.assertEqual(self.checks.rule_overlap(b1, ctx), ["E6"])
        self.assertEqual(self.checks.rule_overlap(b2_dup, ctx), ["E6"])
        self.assertEqual(self.checks.rule_overlap(b3_adj, ctx), [])

    def test_rule_ground_only_tp_and_tn(self):
        rng = np.random.default_rng(3)
        pts = pad_intensity(np.vstack([make_ground(rng), make_car_points(rng, 18.0, 0.0)]))
        b_ghost = box_dict(1, x=10.0, y=0.0, z=-0.95)
        b_real = box_dict(2, x=18.0, y=0.0, z=-0.95)
        ctx = self.checks.Context(pts, [b_ghost, b_real])
        self.assertEqual(self.checks.rule_ground_only(b_ghost, ctx), ["E6"])
        self.assertEqual(self.checks.rule_ground_only(b_real, ctx), [])

    def test_rule_yaw_pca_tp_and_tn(self):
        rng = np.random.default_rng(4)
        pts = pad_intensity(np.vstack([
            make_ground(rng),
            make_car_points(rng, 10.0, 0.0, yaw=0.0, n=250),
            make_car_points(rng, 20.0, 0.0, yaw=0.0, n=250),
        ]))
        b_skew = box_dict(1, x=10.0, y=0.0, yaw=math.radians(60))
        b_good = box_dict(2, x=20.0, y=0.0, yaw=0.0)
        ctx = self.checks.Context(pts, [b_skew, b_good])
        self.assertEqual(self.checks.rule_yaw_pca(b_skew, ctx), ["E1"])
        self.assertEqual(self.checks.rule_yaw_pca(b_good, ctx), [])

    def test_rule_yaw_flow_tp_and_opposite_lane_tn(self):
        pts = pad_intensity(make_ground(np.random.default_rng(5)))
        # Same lane at y=0: b1 flipped pi, b2 & b3 at 0 rad -> flags b1
        b1_flipped = box_dict(1, x=10.0, y=0.0, yaw=math.pi)
        b2_flow = box_dict(2, x=16.0, y=0.2, yaw=0.0)
        b3_flow = box_dict(3, x=22.0, y=-0.2, yaw=0.05)
        # Opposite lane at y=4.5 (> 3.0 m lateral): b4 & b5 face pi, must NOT flag b2 or b3
        b4_opp = box_dict(4, x=16.0, y=4.5, yaw=math.pi)
        b5_opp = box_dict(5, x=22.0, y=4.5, yaw=math.pi)
        ctx = self.checks.Context(pts, [b1_flipped, b2_flow, b3_flow, b4_opp, b5_opp])
        self.assertEqual(self.checks.rule_yaw_flow(b1_flipped, ctx), ["E1"])
        self.assertEqual(self.checks.rule_yaw_flow(b2_flow, ctx), [])
        self.assertEqual(self.checks.rule_yaw_flow(b4_opp, ctx), [])

    def test_rule_center_offset_tp_and_l_scan_and_neighbor_tn(self):
        rng = np.random.default_rng(6)
        ground = make_ground(rng)
        # Rear bumper + half-side car scan at x in [7.8, 10.4] so shifting the box +0.35 m
        # pushes the 80-pt rear bumper into the 0.50 m -u rim while +u > 0.15*l stays empty.
        rear_bumper = np.c_[np.full(80, 7.85) + rng.normal(0, 0.02, 80),
                            rng.uniform(-0.85, 0.85, 80),
                            rng.uniform(-1.35, -0.25, 80)]
        side_body = np.c_[rng.uniform(8.2, 10.4, 80),
                          np.full(80, -0.85) + rng.normal(0, 0.02, 80),
                          rng.uniform(-1.35, -0.25, 80)]
        car_shifted = np.vstack([rear_bumper, side_body])
        car_lscan = make_l_shaped_car(rng, 20.0, 0.0)
        car_adj_1 = make_car_points(rng, -10.0, 0.0, n=200)
        car_adj_2 = make_car_points(rng, -14.8, 0.0, n=200)
        ped_shifted = make_car_points(rng, 5.0, 5.0, l=0.5, w=0.5, h=1.7, n=30)
        pts = pad_intensity(np.vstack([ground, car_shifted, car_lscan, car_adj_1, car_adj_2, ped_shifted]))

        b_shifted = box_dict(1, x=10.35, y=0.0)
        b_lscan = box_dict(2, x=20.0, y=0.0)
        # Adjacent cars 4.8 m apart (0.4 m gap): points in car_adj_2 belong to neighbor box, must NOT flag b_adj_1
        b_adj_1 = box_dict(3, x=-10.0, y=0.0)
        b_adj_2 = box_dict(4, x=-14.8, y=0.0)
        # Pedestrian shifted by 0.40 m so median is > 0.35 m inside box
        b_ped = box_dict(5, "Pedestrian", x=5.40, y=5.0, z=-0.85, l=0.9, w=0.9, h=1.7)
        ctx = self.checks.Context(pts, [b_shifted, b_lscan, b_adj_1, b_adj_2, b_ped])
        self.assertEqual(self.checks.rule_center_offset(b_shifted, ctx), ["E7"])
        self.assertEqual(self.checks.rule_center_offset(b_lscan, ctx), [])
        self.assertEqual(self.checks.rule_center_offset(b_adj_1, ctx), [])
        self.assertEqual(self.checks.rule_center_offset(b_ped, ctx), ["E7"])

    def test_end_to_end_script_eval_and_bev_viz(self):
        rng = np.random.default_rng(7)
        ground = make_ground(rng)
        rear_bumper = np.c_[np.full(80, 7.85) + rng.normal(0, 0.02, 80),
                            rng.uniform(-0.85, 0.85, 80),
                            rng.uniform(-1.35, -0.25, 80)]
        side_body = np.c_[rng.uniform(8.2, 10.4, 80),
                          np.full(80, -0.85) + rng.normal(0, 0.02, 80),
                          rng.uniform(-1.35, -0.25, 80)]
        car1 = np.vstack([rear_bumper, side_body])
        car2 = make_car_points(rng, 20.0, 0.0, yaw=0.0, n=200)
        car3 = make_car_points(rng, -12.0, 0.0, n=200)
        pts = pad_intensity(np.vstack([ground, car1, car2, car3]))

        with tempfile.TemporaryDirectory(prefix="day24-checks-") as tmpdir:
            tmp = Path(tmpdir)
            lidar = tmp / "vf" / "sequence_01" / "lidar"
            lidar.mkdir(parents=True)
            pts.tofile(lidar / "000000.bin")

            snaps = tmp / "snaps"
            snaps.mkdir()
            b1_bad = box_dict(1, x=10.35, y=0.0)
            b1_ok = box_dict(1, x=10.0, y=0.0)
            b2_skew = box_dict(2, x=20.0, y=0.0, yaw=math.radians(60))
            b2_ok = box_dict(2, x=20.0, y=0.0, yaw=0.0)
            b3_ok = box_dict(3, x=-12.0, y=0.0)

            for name, rows in [
                ("r1_L1_T.csv", [b1_bad, b2_skew, b3_ok]),
                ("r1_L1_K1.csv", [b1_ok, b2_skew, b3_ok]),
                ("r1_L1_K2.csv", [b1_ok, b2_ok, b3_ok]),
            ]:
                with (snaps / name).open("w", newline="", encoding="utf-8") as h:
                    w = csv.DictWriter(h, FIELDS)
                    w.writeheader()
                    w.writerows(to_csv_row(r) for r in rows)

            audit = tmp / "audit.csv"
            head = (ROOT / "templates/audit_log_r1.csv").read_text(encoding="utf-8").strip().split(",")
            with audit.open("w", newline="", encoding="utf-8") as h:
                w = csv.DictWriter(h, head)
                w.writeheader()
                base = dict(round="1", lat="L1", frame="s01f00", **{"class": "Car"}, tac_gia="A",
                            muc="chinh", da_sua="co", nguon_loi="T", ghi_chu="")
                w.writerow(dict(base, box_id="1", nguoi_kiem="B", luot="2", ma_loi="E7"))
                w.writerow(dict(base, box_id="2", nguoi_kiem="C", luot="3", ma_loi="E1"))

            flags_out = tmp / "flags_eval.csv"
            res_raw = subprocess.run(
                [sys.executable, str(SCRIPTS / "script_eval.py"), str(CHECKS_PATH), str(audit),
                 "--snapshots", str(snaps), "--data-vf", str(tmp / "vf"), "--round", "1",
                 "--flags-out", str(flags_out)],
                capture_output=True, text=True, check=True,
            ).stdout
            res = json.loads(res_raw)
            self.assertEqual(res["audit_so_duoc"], 2)
            self.assertEqual(res["khop"], 2)
            self.assertEqual(res["recall"], 1.0)
            self.assertIn("E1", res["theo_ma_loi"])
            self.assertIn("E7", res["theo_ma_loi"])

            try:
                import matplotlib  # noqa: F401
            except ImportError:
                return
            env = dict(os.environ, MPLCONFIGDIR=str(tmp / "mpl"))
            subprocess.run(
                [sys.executable, str(SCRIPTS / "bev_viz.py"), str(flags_out),
                 "--snapshot", str(snaps / "r1_L1_T.csv"), "--data-vf", str(tmp / "vf"),
                 "--checks", str(CHECKS_PATH), "--out", str(tmp / "bev")],
                env=env, capture_output=True, text=True, check=True,
            )
            self.assertTrue((tmp / "bev" / "s01f00_1.png").stat().st_size > 1000)


if __name__ == "__main__":
    unittest.main()
