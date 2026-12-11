# Báo cáo sprint `checks.py` · Nhóm 03235

## Phạm vi

- Dữ liệu là bộ Data-VF do Coach cung cấp; dữ liệu gốc và ảnh không nằm trong repo.
- Chỉ xét cuboid có tâm trong bán kính ngang 50 m.
- Script có 8 luật: `R_DAY`, `R_SIZE`, `R_PTS`, `R_OVERLAP`, `R_GROUND_ONLY`, `R_YAW_PCA`, `R_YAW_FLOW`, `R_CENTER_OFFSET`.
- Bộ kiểm thử tự động có 24/24 test đạt.

## Kết quả định lượng

| Vòng | Audit đối chiếu được | Audit ngoài mẫu | Cờ script | Recall | Precision tối thiểu |
|---|---:|---:|---:|---:|---:|
| R1 | 20 | E5: 1 | 32 | 20/20 = 1,000 | 20/32 = 0,625 |
| R2 | 1 | 0 | 2 | 1/1 = 1,000 | 1/2 = 0,500 |

Precision lấy toàn bộ cờ script làm mẫu số. Ca E5 thiếu `box_id` nên không thể ghép bằng hình học; nhóm ghi riêng ca này thay vì cố ép vào phép tính.

## Kiểm tra snapshot K2 vòng 2

| Snapshot | Cuboid trong phạm vi 50 m | Cờ còn lại |
|---|---:|---:|
| `r2_L1_K2.csv` | 55 | 1 — E2 ở rìa phân cách, giữ lại để xem bằng mắt |
| `r2_L2_K2.csv` | 116 | 0 |
| `r2_L3_K2.csv` | 55 | 0 |
| `r2_L4_K2.csv` | 65 | 0 |

Ở L3, các cờ E1/E2/E3/E7 đã được xử lý bằng cách chỉnh yaw, đáy, kích thước và tâm hộp. Ca L1 `s01f59/4279` vẫn được giữ vì mặt đường ở rìa phân cách khó ước lượng; nhóm không tự động xóa hộp chỉ vì script gắn cờ.

## Ví dụ các luật mới

- `R_OVERLAP` giúp phát hiện các hộp trùng ở L1; nhóm đối chiếu BEV-IoU rồi mới xóa hộp.
- `R_CENTER_OFFSET` gắn cờ một hộp L3 có cụm điểm lệch tâm; K2 căn lại hộp theo cụm điểm.
- `R_YAW_PCA` gắn cờ yaw lệch trục chính ở L3; K2 kiểm lại hướng bằng điểm và camera.

Các luật chỉ dùng để đưa ca nghi ngờ vào danh sách kiểm. Chúng không tự kết luận hộp ma hoặc tự xóa nhãn khi chưa có bằng chứng camera/BEV.

## Đối chiếu với hồ sơ

- `audit_log_r1.csv`: 21 dòng; sau khi loại ca E5 ngoài mẫu còn 20 dòng có thể đối chiếu hình học.
- `audit_log_r2.csv`: 1 dòng, là ca E2 ở L1 được giữ lại.
- `qc5.csv`: 60 cuboid, 15 cuboid mỗi phần việc; `qc5-frames.csv`: đủ 24 frame, seed `20261210`.
- Các snapshot cuối đã đủ theo lịch chuyền. Gold của Coach chưa có trong workspace nên `gold_report.md` để `null` cho các chỉ số Gold.
