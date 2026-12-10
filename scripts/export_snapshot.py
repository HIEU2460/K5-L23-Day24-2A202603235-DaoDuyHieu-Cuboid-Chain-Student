"""Export a Day 24 CVAT 3D task as a local snapshot CSV."""

import argparse
import csv
import getpass
import math
import os
from pathlib import Path
import re

from cvat_sdk import make_client


# CVAT 2.74 may round a vertical cuboid to a sub-degree roll/pitch value.
# Day 24 snapshots do not store roll/pitch, so tolerate only numerical noise
# and continue rejecting visibly tilted cuboids.
VERTICAL_ANGLE_TOLERANCE = math.radians(1.0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--task", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    secret = os.environ.get("CVAT_PASSWORD") or getpass.getpass("Mật khẩu CVAT: ")
    with make_client(args.host, credentials=(args.user, secret)) as client:
        task = client.tasks.retrieve(args.task)
        annotation = task.get_annotations()
        if annotation.tracks or annotation.tags:
            parser.error("Day 24 cần cuboid ở chế độ Shape cho từng frame")
        meta = task.get_meta()
        frames = [Path(frame.name).stem.removesuffix("_pcd") for frame in meta.frames]
        if len(set(frames)) != len(frames) or any(re.fullmatch(r"s\d{2}f\d{2}", f) is None for f in frames):
            parser.error("Task thiếu tên frame duy nhất theo dạng sSSfII")
        labels = {label.id: label.name for label in task.get_labels()}
        rows = []
        for shape in annotation.shapes:
            # shape.frame is already a task-relative index into meta.frames, not a source frame number
            offset = shape.frame
            if (shape.type.value != "cuboid" or len(shape.points) != 16
                    or not 0 <= offset < len(frames)):
                parser.error("Task có hình dạng hoặc frame ngoài quy ước Day 24")
            x, y, z, rx, ry, yaw, length, width, height = shape.points[:9]
            raw = (x, y, z, rx, ry, yaw, length, width, height)
            # CVAT can preserve a negative scale when a cuboid was dragged
            # through an opposite corner.  The geometry is still valid; the
            # snapshot schema stores positive dimensions.  Day 14's exporter
            # uses the same normalization.
            length, width, height = abs(length), abs(width), abs(height)
            if (abs(rx) > VERTICAL_ANGLE_TOLERANCE or abs(ry) > VERTICAL_ANGLE_TOLERANCE
                    or not all(map(math.isfinite, raw)) or min(length, width, height) <= 0):
                parser.error(
                    f"Cuboid không hợp lệ: frame={frames[offset]}, id={shape.id}, "
                    f"rx={rx}, ry={ry}, kích thước gốc=({raw[6]}, {raw[7]}, {raw[8]})"
                )
            rows.append((frames[offset], shape.id, labels[shape.label_id], x, y, z, length, width,
                         height, yaw % math.tau, int(shape.occluded)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with args.out.open("x", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow("frame,id,class,x,y,z,l,w,h,yaw,occluded".split(","))
            writer.writerows(sorted(rows))
    except FileExistsError:
        parser.error(f"{args.out} đã có. Dùng tên snapshot mới.")
    print(f"{len(rows)} cuboid, {len(frames)} frame -> {args.out}")


if __name__ == "__main__":
    main()
