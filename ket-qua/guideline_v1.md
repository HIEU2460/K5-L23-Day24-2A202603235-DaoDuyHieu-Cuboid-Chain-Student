# Guideline v1 — Day 24 / NHOM03

**Phạm vi:** L1 — 6 frame; áp dụng cho 5 lớp VF: `Car`, `Truck`, `Bus`, `Cyclist`, `Pedestrian`.
**Hệ tọa độ:** x sang trái, y ra sau, z hướng lên; kích thước tính bằng mét; yaw tính từ +x ngược chiều kim đồng hồ (rad). Chỉ xét đối tượng có tâm hộp trong bán kính ngang 50 m.

## 1. Quy tắc gán nhãn

| Rule ID | Chủ đề | Tiêu chí kiểm tra và xử lý |
|---|---|---|
| [R-NHOM03-01] | Che khuất | Ước lượng tỷ lệ vật thể bị che theo quy ước Day 13 (ngưỡng 15–20%). Ghi `occluded=1` khi đạt ngưỡng che khuất đã thống nhất; ngược lại `0`. Nếu không đủ góc nhìn để ước lượng, ghi bằng chứng và chuyển kiểm tra, không đoán. |
| [R-NHOM03-02] | Thưa điểm LiDAR | Đếm điểm nằm bên trong cuboid. Dưới 5 điểm là cờ cần kiểm tra E6, không tự động kết luận hộp ma hoặc xóa hộp; đối chiếu camera/BEV để xác minh vật thật, nhất là trường hợp bị che khuất. |
| [R-NHOM03-03] | Hướng đầu xe | So yaw với hướng đúng xác định từ hình dạng xe và ảnh camera. Sai khác ≤30°: đạt; >30° đến 90°: E1 lệch hướng; >90°: E1 ngược đầu (mức nặng). Không suy đoán đầu/đuôi chỉ từ một cụm điểm không đủ bằng chứng. |
| [R-NHOM03-04] | Đáy chạm đường | Tính `bottom_z = z - h/2`, so với mặt đường tại vị trí hộp. Nếu khoảng cách tuyệt đối >0,3 m: E2. Nếu không ước lượng được mặt đường đáng tin cậy, chuyển kiểm tra thủ công, không tự động kết luận. |
| [R-NHOM03-05] | Ranh giới Car/Truck | Dùng cấu trúc thân xe và công năng thể hiện qua bằng chứng camera; đối chiếu kích thước theo Bảng 4.3 Day 13 (dung sai kiểm tra ±15%). Xe có thùng chở hàng/kiểu thân xe tải xếp `Truck`; xe chở khách thông thường xếp `Car`. Bán tải/van không rõ cấu hình hoặc mục đích: ghi bằng chứng, chuyển nhóm phân xử và không ép nhãn. Không dùng kích thước đơn lẻ để quyết định lớp. |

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

**Trạng thái:** Bản v1 dự thảo, kế thừa quy tắc từ v0 và chờ các thay đổi được phê duyệt.

---

## 4. Changelog v1

| Proposal ID | Nội dung thay đổi | Trạng thái |
|---|---|---|
| Chưa có | Chưa ghi nhận đề xuất thay đổi nào được nhóm phê duyệt. v1 hiện kế thừa nguyên trạng quy tắc từ v0. | Chờ xác nhận |

**Trạng thái:** Bản v1 dự thảo. Chưa có thay đổi được phê duyệt; khi có Proposal ID hợp lệ sẽ cập nhật nội dung và changelog.
