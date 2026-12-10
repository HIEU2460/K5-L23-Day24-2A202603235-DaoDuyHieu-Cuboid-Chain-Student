# Guideline v0 · Day 24

## Phạm vi

Gán nhãn cuboid 3D dạng **Shape** cho năm lớp `Car`, `Truck`, `Bus`, `Pedestrian`, `Cyclist` trong phạm vi 50 m. Kiểm theo thứ tự: lớp → tâm → đáy → kích thước → hướng → che khuất. Mọi thay đổi phải được lưu trước khi xuất snapshot.

## Quy tắc đo được

| Rule ID | Tiêu chí | Mã lỗi / mức xử lý |
| --- | --- | --- |
| R-HIEU-01 | Góc hướng đầu xe lệch 30–90° so với hướng đúng | E1 / chính |
| R-HIEU-02 | Góc hướng đầu xe lệch trên 90°; xác nhận bằng camera | E1 / nặng |
| R-HIEU-03 | Đáy hộp lệch mặt đường trên 0,30 m | E2 / chính |
| R-HIEU-04 | Một trong dài/rộng/cao lệch trên 15% so với vật | E3 / chính |
| R-HIEU-05 | Tâm hộp lệch rõ trên 0,30 m so với cụm điểm | E7 / chính |
| R-HIEU-06 | Hộp không có vật thật, chỉ bám đất/tường/cây hoặc có quá ít điểm | E6 / chính |
| R-HIEU-07 | Vật thật trong phạm vi 50 m chưa có hộp; ≤30 m là nặng | E5 / nặng hoặc chính |
| R-HIEU-08 | `occluded` sai theo ngưỡng che khuất 15–20% | E8 / nhẹ |

## Mã lỗi bổ sung

- `E4`: sai lớp, ưu tiên sửa các nhầm lẫn Car/Truck, Pedestrian/Cyclist.
- `E5`: thiếu vật; ghi frame và khoảng cách quan sát được.
- `E6`: hộp ma; không xóa nếu ca mơ hồ, chuyển phân xử và ghi bằng chứng.

## Quy trình chuyền

Tác giả sửa bản pre-label và xuất `T`; K1 kiểm độc lập và xuất `K1`; K2 kiểm lại và xuất `K2`. Ghi audit ngay sau mỗi lượt với frame, ID hộp, mã lỗi, mức, trạng thái sửa và nguồn lỗi (`PL`, `T` hoặc `K1`). Vòng 2 giữ tác giả/frame, đổi chỗ K1/K2.
