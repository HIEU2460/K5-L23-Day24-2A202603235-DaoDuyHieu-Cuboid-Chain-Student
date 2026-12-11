# Báo cáo thành viên sau vòng 2 · Nhóm 03235

## Phạm vi và nguồn số liệu

Nhóm đối chiếu `audit_log_r1.csv`, `audit_log_r2.csv`, kết quả `checks.py` và các snapshot K2. Phân công cuối cùng: HIEU điều phối guideline và hồ sơ; DUONG phụ trách `checks.py`; SON gom audit và snapshot; MINH phụ trách QC5, quyết định và trình bày.

## Điểm yếu và kết quả cải thiện

| Thành viên / vai | Điểm yếu ở vòng 1 | Việc đã làm ở vòng 2 | Kết quả kiểm tra |
|---|---|---|---|
| HIEU — tác giả L1, điều phối | L1 có 13 dòng audit: E2=6, E3=3, E5=1, E6=3 | kiểm lại đáy, kích thước, hộp trùng và hộp thiếu trước khi chuyển | còn 1 ca E2 ở L1; đã ghi rõ lý do giữ lại trong audit vòng 2 |
| DUONG — K1 L1, tác giả L2 | đã ghi 12 dòng audit vòng 1; cần giữ cách ghi bằng chứng thống nhất | đối chiếu các cờ với audit và kiểm lại ca ở rìa đường | các cột Rule ID, frame, mức và bằng chứng có trong các dòng được ghi |
| SON — K2 L1, tác giả L3 | L3 có 8 dòng lỗi, gồm E1, E2, E3 và E7 | sửa yaw, đáy, kích thước và tâm theo từng Rule ID | L3 K2 còn 0 cờ trên 55 cuboid trong phạm vi 50 m |
| MINH — K2 L2, K1 L3 vòng 1, QA | phụ trách nhiều lượt kiểm và nghiệm thu nên cần giữ đủ dấu vết | kiểm hạn ngạch QC5 và ký quyết định theo mẫu | L2 có đủ T/K1/K2; QC5 có 15 cuboid L2 và quét đủ 24 frame |

## Kết quả `checks.py`

| Vòng | Audit đối chiếu được | Cờ script | Recall | Precision tối thiểu |
|---|---:|---:|---:|---:|
| R1 | 20 | 32 | 20/20 = 1,000 | 20/32 = 0,625 |
| R2 | 1 | 2 | 1/1 = 1,000 | 1/2 = 0,500 |

E5 không có `box_id` nên được ghi riêng là một ca ngoài mẫu hình học. Precision dùng toàn bộ cờ script làm mẫu số; vì vậy đây là mức tối thiểu, không phải khẳng định mọi cờ chưa khớp đều là cờ sai.

## Những thay đổi đã áp dụng

- R-03235-06: khi hai hộp cùng lớp có BEV-IoU > 0,60, nhóm kiểm tra lại camera/BEV trước khi xóa. Ba ca E6 ở L1 có ID hộp và IoU trong audit.
- R-03235-07: ca thiếu vật phải có tọa độ hoặc khoảng cách, số điểm và camera xác nhận. Ca E5 ở L1 đã ghi đủ các thông tin này.
- R-03235-04/05: audit ghi `bottom_z`, `ground_z`, kích thước quan sát và kích thước sau sửa cho các ca E2/E3.

## Bàn giao

- Đủ snapshot `r0/T/K1/K2` vòng 1 và `T/K1/K2` vòng 2 cho L1–L4.
- `qc5.csv` có 60 cuboid, chia đều 15 cuboid mỗi phần; `qc5-frames.csv` có đủ 24 frame.
- `decision.md` ghi kết luận Release theo mẫu QC5. Phần Gold vẫn để chờ vì Coach chưa cung cấp bảng Gold trong workspace.
