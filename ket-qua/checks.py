"""Flag cuboids for review using a local VF point cloud and a snapshot CSV."""

import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

FIELDS = "frame,id,class,x,y,z,l,w,h,yaw,occluded".split(",")
SIZES = {
    "Car": ((3.8, 5.3), (1.7, 2.1), (1.4, 2.1)),
    "Truck": ((2.0, 16.0), (1.5, 2.6), (0.8, 4.1)),
    "Bus": ((10.0, 18.5), (2.5, 3.1), (3.0, 3.5)),
    "Cyclist": ((1.6, 3.5), (0.5, 1.5), (1.4, 2.0)),
    "Pedestrian": ((0.3, 0.9), (0.3, 0.9), (0.9, 1.95)),
}


class Context:
    def __init__(self, points, boxes):
        self.points = points
        self.boxes = boxes

    def footprint(self, box):
        dx = self.points[:, 0] - box["x"]
        dy = self.points[:, 1] - box["y"]
        c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
        return abs(c * dx + s * dy), abs(-s * dx + c * dy)

    def points_in_box(self, box):
        u, v = self.footprint(box)
        z = self.points[:, 2]
        return self.points[(u <= box["l"] / 2) & (v <= box["w"] / 2)
                           & (abs(z - box["z"]) <= box["h"] / 2)]

    def ground_z(self, box):
        u, v = self.footprint(box)
        l, w = box["l"] / 2, box["w"] / 2
        z = self.points[(u <= l + 4) & (v <= w + 4) & ((u > l) | (v > w)), 2]
        if len(z) < 12:
            return None
        ground = float(np.percentile(z, 5))
        if np.count_nonzero((z >= ground - 0.1) & (z <= ground + 0.15)) < 12:
            return None
        return ground

    def size_range(self, cls):
        return tuple((low * 0.85, high * 1.15) for low, high in SIZES[cls])

    def neighbors(self, box, radius):
        return [other for other in self.boxes if other["id"] != box["id"]
                and math.hypot(other["x"] - box["x"], other["y"] - box["y"]) <= radius]


def _corners(box):
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    hl, hw = box["l"] / 2, box["w"] / 2
    return [(box["x"] + c * u - s * v, box["y"] + s * u + c * v)
            for u, v in ((hl, hw), (-hl, hw), (-hl, -hw), (hl, -hw))]


def _poly_area(poly):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]))) / 2


def _cross(p, q, a, b):
    dx, dy, ex, ey = q[0] - p[0], q[1] - p[1], b[0] - a[0], b[1] - a[1]
    denom = dx * ey - dy * ex
    if abs(denom) < 1e-12:
        return p
    t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / denom
    return p[0] + t * dx, p[1] + t * dy


def _clip_poly(subject, clipper):
    """Sutherland-Hodgman intersection of two convex CCW polygons."""
    out = subject
    for (ax, ay), (bx, by) in zip(clipper, clipper[1:] + clipper[:1]):
        src, out = out, []
        for p, q in zip(src, src[1:] + src[:1]):
            q_in = (bx - ax) * (q[1] - ay) - (by - ay) * (q[0] - ax) >= 0
            p_in = (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= 0
            if q_in:
                if not p_in:
                    out.append(_cross(p, q, (ax, ay), (bx, by)))
                out.append(q)
            elif p_in:
                out.append(_cross(p, q, (ax, ay), (bx, by)))
        if not out:
            return []
    return out


def _bev_iou(a, b):
    if math.hypot(a["x"] - b["x"], a["y"] - b["y"]) > (a["l"] + b["l"]) / 2 + (a["w"] + b["w"]) / 2:
        return 0.0
    inter = _clip_poly(_corners(a), _corners(b))
    inter_area = _poly_area(inter) if len(inter) >= 3 else 0.0
    union_area = a["l"] * a["w"] + b["l"] * b["w"] - inter_area
    return inter_area / union_area if union_area > 0 else 0.0


def _yaw_diff(a, b):
    d = abs(a - b) % math.tau
    return min(d, math.tau - d)


def _axis_diff(a, b):
    d = _yaw_diff(a, b)
    return min(d, math.pi - d)


def _local_coords(points, box):
    dx = points[:, 0] - box["x"]
    dy = points[:, 1] - box["y"]
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    return c * dx + s * dy, -s * dx + c * dy


def _above_ground_points(box, ctx, margin=0.25):
    pts = ctx.points_in_box(box)
    ground = ctx.ground_z(box)
    if ground is not None:
        return pts[pts[:, 2] > ground + margin]
    return pts


def rule_day(box, ctx):
    """Flag E2 when box bottom deviates > 0.3 m from local ground."""
    ground = ctx.ground_z(box)
    bottom = box["z"] - box["h"] / 2
    return ["E2"] if ground is not None and abs(bottom - ground) > 0.3 else []


def rule_size(box, ctx):
    """Flag E3 when length, width, or height falls outside Table 4.3 ± 15%."""
    bounds = ctx.size_range(box["cls"])
    return ["E3"] if any(not low <= box[axis] <= high
                          for axis, (low, high) in zip(("l", "w", "h"), bounds)) else []


def rule_pts(box, ctx):
    """Flag E6 when fewer than 5 LiDAR points lie inside the cuboid."""
    # Few points are a reason to inspect E6, including when a real object is occluded.
    return ["E6"] if len(ctx.points_in_box(box)) < 5 else []


def rule_overlap(box, ctx):
    """Flag E6 when a cuboid overlaps another cuboid with BEV-IoU > 0.30."""
    radius = (box["l"] + 18.5) / 2
    for other in ctx.neighbors(box, radius):
        if _bev_iou(box, other) > 0.30:
            return ["E6"]
    return []


def rule_ground_only(box, ctx):
    """Flag E6 when a box has >= 5 points total but almost all belong to the ground plane."""
    ground = ctx.ground_z(box)
    if ground is None:
        return []
    pts = ctx.points_in_box(box)
    if len(pts) < 5:
        return []
    above = pts[pts[:, 2] > ground + 0.25]
    if len(above) < 5 and len(above) / len(pts) < 0.20:
        return ["E6"]
    return []


def rule_yaw_pca(box, ctx):
    """Flag E1 when an elongated object's yaw disagrees > 30 deg with its 2D PCA axis."""
    if box["cls"] not in {"Car", "Truck", "Bus", "Cyclist"} or box["l"] / box["w"] < 1.5:
        return []
    above = _above_ground_points(box, ctx, margin=0.25)
    if len(above) < 25:
        return []
    xy = above[:, :2] - above[:, :2].mean(axis=0)
    cov = (xy.T @ xy) / len(xy)
    eigvals, eigvecs = np.linalg.eigh(cov)
    lam2, lam1 = float(eigvals[0]), float(eigvals[1])
    if lam1 / max(lam2, 1e-6) < 3.0:
        return []
    # Guard against bumper-only scans whose transverse width mimics elongation.
    proj = xy @ eigvecs[:, 1]
    span = float(proj.max() - proj.min())
    min_span = 1.1 if box["cls"] == "Cyclist" else max(2.2, 0.55 * box["l"])
    if span < min_span:
        return []
    pca_angle = math.atan2(float(eigvecs[1, 1]), float(eigvecs[0, 1]))
    if _axis_diff(box["yaw"], pca_angle) > math.radians(30):
        return ["E1"]
    return []


def rule_yaw_flow(box, ctx):
    """Flag E1 when a vehicle faces opposite to >= 2 aligned vehicles in the same lane."""
    if box["cls"] not in {"Car", "Truck", "Bus"}:
        return []
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    same_heading = []
    opposite = []
    for other in ctx.neighbors(box, 14.0):
        if other["cls"] not in {"Car", "Truck", "Bus"}:
            continue
        dx = other["x"] - box["x"]
        dy = other["y"] - box["y"]
        u_other = c * dx + s * dy
        v_other = -s * dx + c * dy
        if abs(v_other) > 3.0 or abs(u_other) > 14.0:
            continue
        if _axis_diff(box["yaw"], other["yaw"]) > math.radians(25):
            continue
        if _yaw_diff(box["yaw"], other["yaw"]) > math.radians(135):
            opposite.append(other)
        else:
            same_heading.append(other)
    if same_heading or len(opposite) < 2:
        return []
    for i, first in enumerate(opposite):
        for second in opposite[i + 1:]:
            if _yaw_diff(first["yaw"], second["yaw"]) <= math.radians(25):
                return ["E1"]
    return []


def rule_center_offset(box, ctx):
    """Flag E7 when points spill out one side of the box while the opposite interior is empty."""
    in_pts = _above_ground_points(box, ctx, margin=0.25)
    if len(in_pts) < 8:
        return []
    u_in, v_in = _local_coords(in_pts, box)
    if box["cls"] == "Pedestrian":
        if math.hypot(float(np.median(u_in)), float(np.median(v_in))) > 0.35:
            return ["E7"]

    ground = ctx.ground_z(box)
    bottom = box["z"] - box["h"] / 2
    top = box["z"] + box["h"] / 2
    z_min = max(bottom, ground + 0.25) if ground is not None else bottom

    hl, hw = box["l"] / 2, box["w"] / 2
    u_all, v_all = _local_coords(ctx.points, box)
    z_all = ctx.points[:, 2]
    cand_mask = ((z_all >= z_min) & (z_all <= top)
                 & (np.abs(u_all) <= hl + 0.50) & (np.abs(v_all) <= hw + 0.50)
                 & ((np.abs(u_all) > hl) | (np.abs(v_all) > hw)))
    cand_pts = ctx.points[cand_mask]
    if len(cand_pts) < 10:
        return []

    keep = np.ones(len(cand_pts), dtype=bool)
    for other in ctx.neighbors(box, box["l"] + 5.0):
        nu, nv = _local_coords(cand_pts, other)
        in_other = ((np.abs(nu) <= other["l"] / 2) & (np.abs(nv) <= other["w"] / 2)
                    & (np.abs(cand_pts[:, 2] - other["z"]) <= other["h"] / 2))
        keep &= ~in_other
    cand_pts = cand_pts[keep]
    if len(cand_pts) < 10:
        return []

    u_rim, v_rim = _local_coords(cand_pts, box)
    min_rim = max(10, math.ceil(0.25 * len(in_pts)))
    faces = (
        (int(np.count_nonzero((u_rim > hl) & (u_rim <= hl + 0.50) & (np.abs(v_rim) <= hw))),
         int(np.count_nonzero(u_in < -0.15 * box["l"]))),
        (int(np.count_nonzero((u_rim < -hl) & (u_rim >= -hl - 0.50) & (np.abs(v_rim) <= hw))),
         int(np.count_nonzero(u_in > 0.15 * box["l"]))),
        (int(np.count_nonzero((v_rim > hw) & (v_rim <= hw + 0.50) & (np.abs(u_rim) <= hl))),
         int(np.count_nonzero(v_in < -0.15 * box["w"]))),
        (int(np.count_nonzero((v_rim < -hw) & (v_rim >= -hw - 0.50) & (np.abs(u_rim) <= hl))),
         int(np.count_nonzero(v_in > 0.15 * box["w"]))),
    )
    if any(rim_cnt >= min_rim and opp_cnt < 3 for rim_cnt, opp_cnt in faces):
        return ["E7"]
    return []


def load_snapshot(path):
    boxes = {}
    seen = set()
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not set(FIELDS) <= set(reader.fieldnames or ()):
            raise ValueError(f"{path}: thiếu cột snapshot")
        for row in reader:
            f, ident = row["frame"], row["id"]
            key = f, ident
            box = {k: float(row[k]) for k in ("x", "y", "z", "l", "w", "h", "yaw")}
            if (key in seen or not ident or row["class"] not in SIZES
                    or not all(map(math.isfinite, box.values()))
                    or min(box["l"], box["w"], box["h"]) <= 0
                    or row["occluded"] not in {"0", "1"}):
                raise ValueError(f"{path}:{reader.line_num}: hộp không hợp lệ hoặc trùng ID")
            seen.add(key)
            if math.hypot(box["x"], box["y"]) <= 50:
                boxes.setdefault(f, []).append(dict(box, frame=f, id=ident, cls=row["class"],
                                                    occluded=row["occluded"] == "1"))
    return boxes


def load_points(data_dir, frame):
    match = re.fullmatch(r"s(\d{2})f(\d{2})", frame)
    if match is None:
        raise ValueError(f"Frame không hợp lệ: {frame}")
    seq, idx = match.groups()
    files = sorted((data_dir / f"sequence_{seq}" / "lidar").glob("*.bin"))
    if int(idx) >= len(files):
        raise ValueError(f"Không tìm thấy BIN VF cho {frame}")
    path = files[int(idx)]
    if not path.stat().st_size or path.stat().st_size % 16:
        raise ValueError(f"{path}: kích thước BIN không hợp lệ")
    return np.fromfile(path, dtype="<f4").reshape(-1, 4)


def compare_flags(flags, boxes, audit):
    """Quick check on one snapshot. Only meaningful when the audit errors still exist in it;
    on a K2 snapshot they were already fixed, so recall would be near zero by construction."""
    comparable = {(box["frame"], box["id"]) for frame in boxes.values() for box in frame}
    with audit.open(newline="", encoding="utf-8-sig") as handle:
        rows = csv.DictReader(handle)
        if not {"frame", "box_id", "ma_loi"} <= set(rows.fieldnames or ()):
            raise ValueError("Nhật ký thiếu frame, box_id hoặc ma_loi")
        keys = {(r["frame"], r["box_id"], r["ma_loi"]) for r in rows if r["ma_loi"]}
    observed = {key for key in keys if key[:2] in comparable}
    raised = {(f, ident, code) for f, ident, code, _ in flags}
    hits = len(observed & raised)
    return {"khop": hits, "audit_so_duoc": len(observed), "audit_ngoai_mau": len(keys - observed),
            "co_duy_nhat": len(raised), "recall": hits / len(observed) if observed else None,
            "precision": hits / len(raised) if raised else None}


def write_flags(handle, flags):
    writer = csv.writer(handle, lineterminator="\n")
    writer.writerow(("frame", "box_id", "ma_loi", "luat"))
    writer.writerows(flags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--data-vf", type=Path, required=True)
    parser.add_argument("--audit", type=Path,
                        help="Chỉ để thử nhanh trên MỘT snapshot chưa sửa. Recall/precision cho báo cáo: "
                             "dùng scripts/script_eval.py (chạy trên snapshot T và K1, không phải K2)")
    parser.add_argument("--out", type=Path, help="Ghi cờ CSV UTF-8 trực tiếp vào tệp")
    args = parser.parse_args()
    rules = [(f"R_{name[5:].upper()}", rule) for name, rule in globals().items()
             if name.startswith("rule_") and callable(rule)]
    try:
        boxes = load_snapshot(args.snapshot)
        flags = []
        for frame, rows in boxes.items():
            ctx = Context(load_points(args.data_vf, frame), rows)
            for box in rows:
                for label, rule in rules:
                    flags.extend((frame, box["id"], code, label) for code in rule(box, ctx))
        summary = {"cuboid": sum(map(len, boxes.values())), "co": len(flags)}
        if args.audit:
            summary.update(compare_flags(flags, boxes, args.audit))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8", newline="") as handle:
            write_flags(handle, flags)
    else:
        write_flags(sys.stdout, flags)
    print(json.dumps(summary, ensure_ascii=False), file=sys.stderr)


if __name__ == "__main__":
    main()
