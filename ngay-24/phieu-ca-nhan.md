# Phiếu tự kiểm cá nhân · Day 24

Đọc [bài bằng ảnh](../docs/lab/nhap-mon-day-24.html). Tự trả lời rồi mới mở gợi ý. Có thể ghi trên giấy hoặc lưu phiếu PDF trực tiếp từ bài bằng ảnh.

| Ca | Kết luận của tôi | Dấu hiệu tôi nhìn thấy | Việc cần kiểm thêm hoặc hành động kế tiếp |
| --- | --- | --- | --- |
| Ảnh bãi xe · Hướng đầu | | | |
| Sơ đồ · Đáy hộp | | | |
| Sơ đồ · Kích thước và tâm | | | |
| Ảnh Hội An | | | |
| Lô A | | | |
| Lô B | | | |
| Lô C | | | |

Một điều tôi đổi hoặc vẫn còn phân vân sau khi tự đối chiếu:

---

## Bổ sung kết quả thực hiện phần L4 — MINH

- **Phạm vi:** 6 frame `s02f01`, `s05f47`, `s05f41`, `s02f13`, `s04f27`, `s04f54`; CVAT Task `#45`.
- **Kết quả:** snapshot cuối có 65 cuboid; kiểm tra bằng `checks_starter.py` không phát hiện flag.
- **Chi phí chỉnh sửa:** từ 165 cuboid pre-label xuống 65 cuboid cuối; kept 52, edited 7, deleted 106, added 6; mức tiết kiệm theo phép so sánh pre-label là 36,5%.
- **Đồng bộ CVAT:** 65 cuboid được cập nhật và giữ ID, xóa ID `11478`, không tạo ID mới.
- **Kiểm chứng:** xuất annotation từ CVAT sau đồng bộ và so sánh với snapshot cuối; 65/65 cuboid khớp, 0 khác biệt.

**Bằng chứng:** `ket-qua/snapshots/r1_L4_T_prelabel.csv`, `ket-qua/snapshots/r1_L4_T.csv`, `ket-qua/snapshots/r1_L4_T_cvat_synced.csv`, `ket-qua/qa/r1_L4_T_final_flags.csv`, `ket-qua/snapshots/task45_L4_backup_before_sync.json`, `ket-qua/audit_log_r1.csv`.

**Tự đánh giá:** Phần L4 đã hoàn thành quy trình chỉnh sửa, kiểm tra QA, đồng bộ và kiểm chứng ngược. Kết quả QA là kết quả kiểm tra tự động theo các điều kiện của script; cần phân biệt với việc xác minh ground truth hình học bằng dữ liệu camera/LiDAR.
