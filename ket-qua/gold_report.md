# Gold report — nhóm 03235

## Trạng thái

Coach Gold chưa được cung cấp trong workspace/repo tại thời điểm chốt hồ sơ. Theo quy định lab, không lấy Gold từ nguồn ngoài để tự chấm. Vì vậy các điểm sau được để `null`, không suy đoán:

| Chỉ số | Kết quả |
|---|---|
| F1 theo lớp | `null` — chờ bảng Gold của Coach |
| Ca ngược đầu | `null` |
| Sai đáy | `null` |
| Sai kích thước | `null` |

## Dữ liệu sẵn sàng để đối chiếu

- Bộ cần so: `ket-qua/snapshots/r2_L1_K2.csv` đến `r2_L4_K2.csv`.
- Guideline khóa: `ket-qua/guideline_v1.md`.
- QC5 đã ghi seed và hạn ngạch trong `qc5.csv`/`qc5-frames.csv`.

Khi Coach công bố Gold, ghép theo `frame`, `class`, BEV-IoU ≥ 0,50 rồi ghi F1 theo lớp, số ca ngược đầu và sai số đáy/kích thước vào file này. Không thay đổi snapshot v1 sau khi mở Gold.
