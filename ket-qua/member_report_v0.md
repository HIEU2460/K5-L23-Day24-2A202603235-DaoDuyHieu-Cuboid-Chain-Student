# Báo cáo điểm yếu trước vòng 2 · Nhóm 03235

Bản này ghi lại tình hình sau vòng 1, trước khi nhóm đổi guideline và chạy vòng 2. Số liệu lấy từ `audit_log_r1.csv`: có 21 dòng lỗi, thuộc L1 và L3. Các dòng này là lỗi được phát hiện trong lúc kiểm, không phải số lỗi của toàn bộ dữ liệu.

## Lỗi theo tác giả

| Tác giả | E1 | E2 | E3 | E4 | E5 | E6 | E7 | E8 | Tổng |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HIEU | 0 | 6 | 3 | 0 | 1 | 3 | 0 | 0 | 13 |
| DUONG | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| SON | 1 | 3 | 3 | 0 | 0 | 0 | 1 | 0 | 8 |
| MINH | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Tổng** | **1** | **9** | **6** | **0** | **1** | **3** | **1** | **0** | **21** |

E2 là nhóm lỗi nhiều nhất, 9/21 dòng (42,9%); tiếp theo là E3 với 6/21 (28,6%). E5 có một ca thiếu Cyclist ở L1, được ghi bằng tọa độ, khoảng cách, số điểm và camera. Một cuboid có thể có nhiều mã lỗi nên tổng số dòng không đồng nghĩa tổng số cuboid.

## Người kiểm và việc cần làm

Trong log vòng 1, DUONG ghi 12 dòng, MINH ghi 8 dòng và SON ghi 1 dòng. Log này chưa đủ để tính riêng số lỗi bị bỏ lọt hoặc số lỗi phát sinh bởi từng người kiểm, nên nhóm không tự điền số 0 cho hai chỉ số đó.

| Thành viên | Điểm cần cải thiện | Việc thử ở vòng 2 | Cách đo |
| --- | --- | --- | --- |
| HIEU | L1 có 13 dòng lỗi; E2, E3 và E6 chiếm 12 dòng | kiểm Side view, kích thước và hộp trùng trước khi chuyển | số dòng E2+E3+E6 của L1 giảm so với 12 dòng vòng 1 |
| DUONG | đã ghi 12 dòng audit; cần kiểm thống nhất theo Rule ID | đối chiếu cờ script với frame/box trước khi kết luận | mọi cờ được dùng trong báo cáo đều có frame, mã lỗi và bằng chứng |
| SON | L3 có 8 dòng lỗi, trong đó có E1, E2, E3 và E7 | chỉnh yaw, đáy, kích thước và tâm theo từng Rule ID | số cờ còn lại trên L3 K2 |
| MINH | phụ trách kiểm L2/L3 và nghiệm thu QC5 | kiểm đủ hạn ngạch, không bỏ qua lớp Truck/Bus | 15 cuboid L2 và đủ 24 frame trong QC5 |

## Đề xuất đổi guideline

| Mã lỗi | Số dòng | Đề xuất | Mã đề xuất |
| --- | ---: | --- | --- |
| E2 | 9 | ghi `bottom_z`, `ground_z` và độ lệch khi kiểm Side view | CR-03235-03 |
| E3 | 6 | ghi kích thước quan sát và kích thước sau khi sửa | CR-03235-04 |
| E6 | 3 | kiểm hộp trùng bằng BEV-IoU trước khi xóa | CR-03235-01 |
| E5 | 1 | ghi khoảng cách, số điểm và camera khi quét thiếu vật | CR-03235-02 |

Các đề xuất trên đã được đưa vào `cr_form.csv` và dùng để lập `guideline_v1.md`.
