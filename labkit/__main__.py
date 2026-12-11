"""Check the local Day 24 submission structure at a chosen checkpoint."""

import argparse
import csv
from pathlib import Path
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_FIELDS = set("frame,id,class,x,y,z,l,w,h,yaw,occluded".split(","))
ROUND_1 = ("session.md", "guideline_v0.md")
ROUND_2 = ("guideline_v1.md",)
FINAL = ("TEAM.md", "checks.py", "script_report.md", "member_report_v0.md",
         "member_report_v1.md", "gold_report.md", "present.pdf")
ROUND_1_SNAPSHOTS = ("r0_{part}.csv", "r1_{part}_T.csv", "r1_{part}_K1.csv", "r1_{part}_K2.csv")
ROUND_2_SNAPSHOTS = ("r2_{part}_T.csv", "r2_{part}_K1.csv", "r2_{part}_K2.csv")


def read_csv(path, fields):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, strict=True)
        header = reader.fieldnames or []
        if len(header) != len(set(header)) or not fields <= set(header):
            raise ValueError("cột CSV thiếu hoặc trùng")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"dòng {reader.line_num}: số cột không khớp tiêu đề")
            yield row


def template_fields(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as handle:
        return set(next(csv.reader(handle)))


def load_schedule(schedule):
    rows = list(read_csv(schedule, {"lat", "frames", "T", "K1", "K2"}))
    parts = {row["lat"] for row in rows}
    if not 3 <= len(rows) <= 5 or parts != {f"L{i+1}" for i in range(len(rows))}:
        raise ValueError("cần lịch L1…LN cho 3 đến 5 thành viên")
    seen_frames = set()
    for row in rows:
        frames = row["frames"].split()
        if (len(frames) != 6 or len(set(frames)) != 6 or seen_frames.intersection(frames)
                or any(re.fullmatch(r"s\d{2}f\d{2}", frame) is None for frame in frames)):
            raise ValueError(f"{row['lat']}: cần 6 mã frame hợp lệ và riêng cho phần việc")
        seen_frames.update(frames)
        reviewers = {row["T"].strip(), row["K1"].strip(), row["K2"].strip()}
        if len(reviewers) != 3 or "" in reviewers:
            raise ValueError(f"{row['lat']}: cần ba người khác nhau cho T, K1, K2")
    return {row["lat"]: row for row in rows}


def check_submission(out_dir, checkpoint):
    problems = []
    file_names = []
    snapshots = []
    tables = []
    if checkpoint in {"round-1", "submit"}:
        file_names.extend(ROUND_1)
        tables.append(("audit_log_r1.csv", "templates/audit_log_r1.csv"))
        snapshots.extend(ROUND_1_SNAPSHOTS)
    if checkpoint in {"qc", "submit"}:
        file_names.extend(ROUND_2)
        tables.extend((
            ("audit_log_r2.csv", "templates/audit_log_r2.csv"),
            ("qc5.csv", "docs/qc5.csv"),
            ("qc5-frames.csv", "docs/qc5-frames.csv"),
        ))
        snapshots.extend(ROUND_2_SNAPSHOTS)
        if not any(nonempty(out_dir / name) for name in ("decision.md", "qc5.pdf")):
            problems.append("thiếu decision.md hoặc qc5.pdf")
    if checkpoint == "submit":
        file_names.extend(FINAL)
        tables.append(("cr_form.csv", "templates/cr_form.csv"))

    for name in file_names:
        if not nonempty(out_dir / name):
            problems.append(f"thiếu hoặc trống {name}")
    for name, template in tables:
        verify_csv(out_dir, name, template_fields(template), problems)

    try:
        schedule = load_schedule(out_dir / "schedule.csv")
    except (OSError, ValueError, csv.Error) as exc:
        problems.append(f"schedule.csv: {exc}")
        return problems
    if checkpoint in {"qc", "submit"}:
        try:
            second = load_schedule(out_dir / "schedule_r2.csv")
            if second.keys() != schedule.keys():
                raise ValueError("phần việc phải khớp vòng 1")
            for part, first in schedule.items():
                row = second[part]
                if (row["T"] != first["T"] or row["frames"].split() != first["frames"].split()
                        or (row["K1"], row["K2"]) != (first["K2"], first["K1"])):
                    raise ValueError(f"{part}: giữ tác giả và frame, đổi chỗ K1/K2")
        except (OSError, ValueError, csv.Error) as exc:
            problems.append(f"schedule_r2.csv: {exc}")
    for part, row in sorted(schedule.items()):
        frames = set(row["frames"].split())
        for pattern in snapshots:
            name = "snapshots/" + pattern.format(part=part)
            verify_csv(out_dir, name, SNAPSHOT_FIELDS, problems, frames=frames)
    return problems


def nonempty(path):
    return path.is_file() and path.stat().st_size > 0


def verify_csv(out_dir, name, fields, problems, frames=None):
    try:
        for row in read_csv(out_dir / name, fields):
            if frames is not None and row["frame"] not in frames:
                raise ValueError(f"frame {row['frame']} không thuộc phần việc")
    except (OSError, ValueError, csv.Error) as exc:
        problems.append(f"{name}: {exc}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", choices=("round-1", "qc", "submit"), default="submit")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "ket-qua")
    args = parser.parse_args()
    problems = check_submission(args.out_dir, args.checkpoint)
    if problems:
        for issue in problems:
            print(f"✗ {issue}", file=sys.stderr)
        return 1
    print(f"Đủ cấu trúc hồ sơ ở mốc {args.checkpoint}. Đối chiếu nội dung trước khi gửi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
