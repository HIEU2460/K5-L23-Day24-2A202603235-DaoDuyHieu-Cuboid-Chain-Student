"""Bring Day 14 PointPillars pre-labels into the Day 24 chain and measure what they saved.

The detector itself stays in the Day 14 repo (K5-L23-Day14-PointPillars-Prelabel, needs PyTorch);
this script only reads its output JSON (pp_prelabel.py --out), so Day 24 needs no model.

  to-csv  Day 14 JSON -> snapshot CSV (same columns as export_snapshot.py), e.g. r0_prelabel.csv
  push    upload that snapshot as cuboid shapes into an empty CVAT 3D task
  cost    compare pre-label with the final snapshot: kept / edited / deleted / added boxes and
          the Day 14 correction cost 0.3*delete + 1*add + 0.5*edit

CVAT's own automatic-annotation dialog does not offer models for 3D tasks (cvat-ai/cvat PR #11518
proposed it and was closed unmerged), which is why pre-labels go through the SDK here.
"""

import argparse
import csv
import getpass
import json
import math
import os
from pathlib import Path
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FIELDS = "frame,id,class,x,y,z,l,w,h,yaw,occluded".split(",")
CLASSES = {"Car", "Truck", "Bus", "Cyclist", "Pedestrian"}
MATCH_IOU = 0.5  # a pre-label box counts as "used" when the final box overlaps it this much
EDIT_IOU = 0.7  # below this, or with another class or a heading off by > 30 deg, it was edited


def read_snapshot(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not set(FIELDS) <= set(reader.fieldnames or ()):
            raise ValueError(f"{path}: thiếu cột snapshot")
        rows = []
        for r in reader:
            box = {k: float(r[k]) for k in ("x", "y", "z", "l", "w", "h", "yaw")}
            rows.append(dict(box, frame=r["frame"], id=r["id"], cls=r["class"], occluded=r["occluded"]))
    return rows


def corners(b):
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    return [(b["x"] + c * u - s * v, b["y"] + s * u + c * v)
            for u, v in ((b["l"] / 2, b["w"] / 2), (-b["l"] / 2, b["w"] / 2),
                         (-b["l"] / 2, -b["w"] / 2), (b["l"] / 2, -b["w"] / 2))]


def area(poly):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]))) / 2


def clip(subject, clipper):
    """Sutherland-Hodgman: intersection of two convex counter-clockwise polygons."""
    out = subject
    for (ax, ay), (bx, by) in zip(clipper, clipper[1:] + clipper[:1]):
        inside = lambda p: (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= 0
        src, out = out, []
        for p, q in zip(src, src[1:] + src[:1]):
            if inside(q):
                if not inside(p):
                    out.append(cross(p, q, (ax, ay), (bx, by)))
                out.append(q)
            elif inside(p):
                out.append(cross(p, q, (ax, ay), (bx, by)))
        if not out:
            return []
    return out


def cross(p, q, a, b):
    dx, dy, ex, ey = q[0] - p[0], q[1] - p[1], b[0] - a[0], b[1] - a[1]
    t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / (dx * ey - dy * ex)
    return p[0] + t * dx, p[1] + t * dy


def bev_iou(a, b):
    if math.hypot(a["x"] - b["x"], a["y"] - b["y"]) > (a["l"] + b["l"]) / 2 + 1:
        return 0.0
    inter = clip(corners(a), corners(b))
    inter = area(inter) if len(inter) >= 3 else 0.0
    return inter / (a["l"] * a["w"] + b["l"] * b["w"] - inter)


def yaw_diff(a, b):
    d = abs(a - b) % math.tau
    return min(d, math.tau - d)


def match(pred, final):
    """Greedy one-to-one matching by BEV-IoU (enough for a few dozen boxes per frame)."""
    pairs = sorted(((bev_iou(p, f), i, j) for i, p in enumerate(pred) for j, f in enumerate(final)), reverse=True)
    used_p, used_f, out = set(), set(), []
    for iou, i, j in pairs:
        if iou < MATCH_IOU:
            break
        if i not in used_p and j not in used_f:
            used_p.add(i), used_f.add(j), out.append((iou, pred[i], final[j]))
    return out


def cmd_to_csv(args):
    doc = json.loads(args.json.read_text(encoding="utf-8"))
    rows = []
    for frame, boxes in sorted(doc["frames"].items()):
        if re.fullmatch(r"s\d{2}f\d{2}", frame) is None:
            raise ValueError(f"Tên frame không đúng dạng sSSfII: {frame}")
        for n, b in enumerate(boxes, 1):
            if b["label"] not in CLASSES or float(b.get("score", 1)) < args.min_score:
                continue
            rows.append((frame, f"p{n}", b["label"], b["x"], b["y"], b["z"], b["length"], b["width"],
                         b["height"], float(b["yaw"]) % math.tau, 0))
    with args.out.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"{len(rows)} hộp pre-label, {len(doc['frames'])} frame -> {args.out}")


def cmd_push(args):
    from cvat_sdk import make_client, models

    boxes = read_snapshot(args.snapshot)
    secret = os.environ.get("CVAT_PASSWORD") or getpass.getpass("Mật khẩu CVAT: ")
    with make_client(args.host, credentials=(args.user, secret)) as client:
        task = client.tasks.retrieve(args.task)
        annotations = task.get_annotations()
        if annotations.shapes or annotations.tracks or annotations.tags:
            raise ValueError("Task đã có nhãn. Chỉ nạp pre-label vào task trống.")
        meta = task.get_meta()
        # annotation frame numbers are task-relative indices into meta.frames, not source numbers
        index = {Path(f.name).stem.removesuffix("_pcd"): i for i, f in enumerate(meta.frames)}
        labels = {label.name: label.id for label in task.get_labels()}
        shapes, skipped = [], 0
        for b in boxes:
            if b["frame"] not in index or b["cls"] not in labels:
                skipped += 1
                continue
            # CVAT 3D cuboids carry 16 numbers: x,y,z, rx,ry,rz, l,w,h then 7 zeros.
            points = [b["x"], b["y"], b["z"], 0.0, 0.0, b["yaw"], b["l"], b["w"], b["h"]] + [0.0] * 7
            shapes.append(models.LabeledShapeRequest(type="cuboid", frame=index[b["frame"]],
                                                     label_id=labels[b["cls"]], points=points))
        task.update_annotations(models.PatchedLabeledDataRequest(shapes=shapes))
    print(f"Đã đẩy {len(shapes)} cuboid; bỏ qua {skipped} (frame hoặc lớp không có trong task)")


def is_edited(iou, prelabel, final):
    bottom = abs((final["z"] - final["h"] / 2) - (prelabel["z"] - prelabel["h"] / 2))
    dimensions = max(abs(prelabel[k] - final[k]) / final[k] for k in ("l", "w", "h"))
    return (iou < EDIT_IOU or prelabel["cls"] != final["cls"]
            or yaw_diff(prelabel["yaw"], final["yaw"]) > math.radians(30)
            or bottom > 0.2 or dimensions > 0.15)


def cmd_cost(args):
    pred, final = read_snapshot(args.prelabel), read_snapshot(args.final)
    # union: a frame whose prelabels were all deleted must still count those deletions
    frames = sorted({b["frame"] for b in final} | {b["frame"] for b in pred})
    total = dict(frames=len(frames), prelabel=0, final=0, kept=0, edited=0, deleted=0, added=0)
    for f in frames:
        p = [b for b in pred if b["frame"] == f]
        q = [b for b in final if b["frame"] == f]
        pairs = match(p, q)
        edited = sum(is_edited(iou, a, b) for iou, a, b in pairs)
        total["prelabel"] += len(p)
        total["final"] += len(q)
        total["edited"] += edited
        total["kept"] += len(pairs) - edited
        total["deleted"] += len(p) - len(pairs)
        total["added"] += len(q) - len(pairs)
    total["chi_phi_sua"] = round(0.3 * total["deleted"] + total["added"] + 0.5 * total["edited"], 2)
    total["chi_phi_ve_tu_dau"] = total["final"]  # drawing every final box by hand costs 1 each
    total["tiet_kiem"] = (round(1 - total["chi_phi_sua"] / total["final"], 3) if total["final"] else None)
    print(json.dumps(total, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("to-csv", help="JSON của pp_prelabel.py -> snapshot CSV")
    a.add_argument("json", type=Path)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--min-score", type=float, default=0.0)
    a.set_defaults(run=cmd_to_csv)
    b = sub.add_parser("push", help="đẩy snapshot pre-label vào task CVAT trống")
    b.add_argument("snapshot", type=Path)
    b.add_argument("--host", required=True)
    b.add_argument("--user", required=True)
    b.add_argument("--task", type=int, required=True)
    b.set_defaults(run=cmd_push)
    c = sub.add_parser("cost", help="so pre-label với snapshot cuối để đo công sửa")
    c.add_argument("prelabel", type=Path)
    c.add_argument("final", type=Path)
    c.set_defaults(run=cmd_cost)
    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
