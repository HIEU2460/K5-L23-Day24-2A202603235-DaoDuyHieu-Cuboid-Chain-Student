# Guideline v1 — Day 24 / 03235

**Phạm vi:** L1–L4 — 24 frame của nhóm; áp dụng cho 5 lớp VF: `Car`, `Truck`, `Bus`, `Cyclist`, `Pedestrian`.
**Hệ tọa độ:** x sang trái, y ra sau, z hướng lên; kích thước tính bằng mét; yaw tính từ +x ngược chiều kim đồng hồ (rad). Chỉ xét đối tượng có tâm hộp trong bán kính ngang 50 m.

## 1. Quy tắc gán nhãn

| Rule ID | Chủ đề | Tiêu chí kiểm tra và xử lý |
|---|---|---|
| [R-03235-01] | Che khuất | Ước lượng tỷ lệ vật thể bị che theo quy ước Day 13 (ngưỡng 15–20%). Ghi `occluded=1` khi đạt ngưỡng che khuất đã thống nhất; ngược lại `0`. Nếu không đủ góc nhìn để ước lượng, ghi bằng chứng và chuyển kiểm tra, không đoán. |
| [R-03235-02] | Thưa điểm LiDAR | Đếm điểm nằm bên trong cuboid. Dưới 5 điểm là cờ cần kiểm tra E6, không tự động kết luận hộp ma hoặc xóa hộp; đối chiếu camera/BEV để xác minh vật thật, nhất là trường hợp bị che khuất. |
| [R-03235-03] | Hướng đầu xe | So yaw với hướng đúng xác định từ hình dạng xe và ảnh camera. Sai khác ≤30°: đạt; >30° đến 90°: E1 lệch hướng; >90°: E1 ngược đầu (mức nặng). Không suy đoán đầu/đuôi chỉ từ một cụm điểm không đủ bằng chứng. |
| [R-03235-04] | Đáy chạm đường | Tính `bottom_z = z - h/2`, so với mặt đường tại vị trí hộp. Nếu khoảng cách tuyệt đối >0,3 m: E2. Nếu không ước lượng được mặt đường đáng tin cậy, chuyển kiểm tra thủ công, không tự động kết luận. |
| [R-03235-05] | Ranh giới Car/Truck | Dùng cấu trúc thân xe và công năng thể hiện qua bằng chứng camera; đối chiếu kích thước theo Bảng 4.3 Day 13 (dung sai kiểm tra ±15%). Xe có thùng chở hàng/kiểu thân xe tải xếp `Truck`; xe chở khách thông thường xếp `Car`. Bán tải/van không rõ cấu hình hoặc mục đích: ghi bằng chứng, chuyển nhóm phân xử và không ép nhãn. Không dùng kích thước đơn lẻ để quyết định lớp; ghi kích thước quan sát được khi có E3. |
| [R-03235-06] | Hộp trùng | Nếu hai hộp cùng lớp có BEV-IoU > 0,60, gắn cờ E6 để kiểm tra. Chỉ xóa sau khi đối chiếu camera/BEV và xác nhận một hộp không đại diện cho vật riêng. |
| [R-03235-07] | Quét thiếu vật | Khi phát hiện vật chưa có hộp, ghi frame, tọa độ hoặc khoảng cách, số điểm và camera xác nhận. Vật đủ điều kiện ở <=30 m là E5 mức nặng; trên 30–50 m là E5 mức chính. |

## 2. Mã lỗi dùng chung

| Mã | Ý nghĩa | Mức mặc định / tiêu chí |
|---|---|---|
| E1 | Sai hướng | Lệch 30°–90°: chính; ngược đầu >90°: nặng. |
| E2 | Sai đáy z | Đáy lơ lửng/chìm >0,3 m so với mặt đường: chính. |
| E3 | Sai kích thước | Dài/rộng/cao lệch >15% so với vật hoặc ngoài dải Bảng 4.3: chính. |
| E4 | Sai lớp | Sai Car/Truck, Pedestrian/Cyclist hoặc Bus/Truck; Pedestrian ↔ Cyclist: nặng. |
| E5 | Thiếu vật | Vật đủ điều kiện nhưng không có hộp trong 50 m; ≤30 m: nặng, >30–50 m: chính. |
| E6 | Hộp ma | Hộp không bao vật thật; ít điểm chỉ là dấu hiệu cần xác minh thêm. |
| E7 | Lệch tâm | Tâm lệch rõ khỏi cụm điểm (dấu hiệu thường gặp >0,3 m); đối chiếu BEV-IoU khi có Gold. |
| E8 | Sai thuộc tính che khuất | `occluded` không theo ngưỡng 15–20% của Day 13: nhẹ. |

## 3. Nguyên tắc kiểm tra và ghi nhận

- Không xóa hộp chỉ vì ít điểm; phải đối chiếu camera/BEV và khả năng che khuất.
- Mọi lỗi phải ghi frame, ID cuboid, mã lỗi, mức độ và bằng chứng quan sát được.
- Ca mơ hồ phải chuyển phân xử; không tự thay đổi quy tắc khi chưa được nhóm duyệt.
- Chỉ dùng 5 lớp cố định nêu trên. Không tạo lớp mới.
- E1–E8 theo bảng mã lỗi chung của Lab Day 24; không tự thêm E9/E10.

**Trạng thái:** Bản v1 đã được nhóm duyệt ngày 2026-12-11; áp dụng cho vòng 2.

---

## 4. Changelog v1

| Proposal ID | Nội dung thay đổi | Trạng thái |
|---|---|---|
| CR-03235-01 | Thêm R-03235-06: cờ hộp trùng khi BEV-IoU > 0,60, xác minh trước khi xóa. | Đã duyệt |
| CR-03235-02 | Thêm R-03235-07: bắt buộc ghi khoảng cách, điểm LiDAR và camera khi xác minh E5. | Đã duyệt |
| CR-03235-03 | Bắt buộc ghi bottom_z, ground_z và độ lệch khi xử lý E2. | Đã duyệt |
| CR-03235-04 | Bắt buộc ghi kích thước quan sát được và kích thước sửa khi xử lý E3. | Đã duyệt |

**Trạng thái:** Bản v1 đã khóa sau khi nhóm xác nhận; dùng đúng các quy tắc này ở vòng 2.
