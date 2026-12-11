# Quyết định QC5 — nhóm 03235

## Phạm vi khóa

- Bộ đánh giá: `r2_L1_K2.csv` … `r2_L4_K2.csv`.
- Guideline: `guideline_v1.md` — bản đã duyệt ngày 2026-12-11.
- Seed lấy mẫu: `20261210`.
- Mẫu: 60 cuboid, chia đều 15 cuboid cho mỗi L1–L4; `qc5-frames.csv` ghi đủ 24/24 frame.
- Mẫu có 4 Truck/Bus và 30 cuboid ở khoảng cách trên 30 m.

## Số liệu nhập phiếu QC5

| Trường | Giá trị |
|---|---:|
| Cuboid duy nhất đã kiểm | 60 |
| Lỗi nặng trong mẫu | 0 |
| Lỗi chính trong mẫu | 0 |
| Lỗi nhẹ trong mẫu | 0 |
| Cuboid chờ phân xử | 0 |
| Cuboid ít nhất mỗi phần việc | 15 |
| Cuboid trong frame bẫy | 6 |
| Frame trong danh sách / đã quét | 24 / 24 |
| Frame có E5 đã xác minh | 0 / 24 |
| E5 nặng / E5 chính | 0 / 0 |

## Kết luận

**Release theo luật phiếu QC5 trên mẫu đã khóa.** 60 cuboid trong mẫu không có cờ `checks.py` và đạt hạn ngạch. Khi quét toàn bộ 24 frame, nhóm phát hiện thêm một cờ E2 ngoài mẫu tại `L1/s01f59/4279`; ca này được ghi trong `audit_log_r2.csv` và giữ nguyên vì là rìa phân cách, không phải E5.

QC5 do MINH phụ trách theo vai trò nghiệm thu; DUONG phụ trách kiểm tra script, SON phụ trách audit/snapshot và HIEU điều phối guideline/hồ sơ. Nếu Coach mở gold và xác nhận ca rìa đường hoặc bất kỳ cuboid mẫu nào sai, chuyển quyết định sang `Rework`/`Hold` và giữ nguyên seed để lấy lại mẫu.

Người ghi hồ sơ: `HIEU` · QA lead và người ký quyết định: `MINH`.
