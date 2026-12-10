# Báo cáo Script Kiểm lỗi (`checks.py`) · Day 24

- **Phụ trách (Script lead):** Phạm Vũ Tùng Dương (`DUONG`) — kiêm tác giả phần việc `L2` (`s03f02 s01f24 s01f01 s01f37 s04f07 s03f12`, CVAT Task `#33` · `D14-DAY24-DUONG-L2-A`)
- **Tệp script:** `ket-qua/checks.py` (8 luật `rule_*`: 3 luật mẫu + 5 luật mới)
- **Tệp kiểm thử tự động:** `tests/test_checks.py`
- **Phạm vi đo:** Các cuboid trong bán kính ngang `≤ 50 m` (khớp `load_snapshot` trong `checks.py` và quy ước Day 24).

---

## 1. Danh sách 8 luật trong `ket-qua/checks.py`

| Mã luật (`luat`) | Hàm Python | Mã lỗi | Nhóm | Tiêu chí và ngưỡng đo | Lớp áp dụng |
| --- | --- | --- | --- | --- | --- |
| `R_DAY` | `rule_day` | `E2` | Mẫu | Khoảng hở đáy `\|(z - h/2) - ground_z\| > 0,30 m` (khi ước lượng được `ground_z` từ ≥ 12 điểm nền quanh hộp) | Tất cả 5 lớp |
| `R_SIZE` | `rule_size` | `E3` | Mẫu | Ít nhất một chiều `l`, `w` hoặc `h` nằm ngoài khoảng Bảng 4.3 ± 15% | Tất cả 5 lớp |
| `R_PTS` | `rule_pts` | `E6` | Mẫu | Số điểm LiDAR nằm trong hộp `< 5` điểm | Tất cả 5 lớp |
| `R_OVERLAP` | `rule_overlap` | `E6` | Mới | Tồn tại hộp lân cận trong cùng frame có `BEV-IoU > 0,30` (Sutherland–Hodgman 2D xoay) | Tất cả 5 lớp |
| `R_GROUND_ONLY` | `rule_ground_only` | `E6` | Mới | Tổng điểm trong hộp ≥ 5 và ước lượng được `ground_z`, nhưng điểm trên mặt đất (`z > ground_z + 0,25 m`) có `< 5` điểm và `< 20%` tổng điểm trong hộp | Tất cả 5 lớp |
| `R_YAW_PCA` | `rule_yaw_pca` | `E1` | Mới | Hộp thuôn dài (`l/w ≥ 1,5`) có ≥ 25 điểm trên mặt đất, tỉ số trị riêng PCA 2D `λ1/λ2 ≥ 3,0`, độ trải cụm điểm dọc trục chính `span ≥ max(2,2 m, 0,55·l)` (`≥ 1,1 m` với `Cyclist`), và góc lệch trục vô hướng `> 30°` | `Car`, `Truck`, `Bus`, `Cyclist` |
| `R_YAW_FLOW` | `rule_yaw_flow` | `E1` | Mới | Trong dải cùng làn quanh xe (`\|v\| ≤ 3,0 m`, `\|u\| ≤ 14,0 m`) có `0` xe cùng hướng (`≤ 25°`) và có `≥ 2` xe cùng trục nhưng ngược chiều (`> 135°`, tự đồng thuận nhau trong `≤ 25°`) | `Car`, `Truck`, `Bus` |
| `R_CENTER_OFFSET` | `rule_center_offset` | `E7` | Mới | (1) Với `Pedestrian`: độ lệch trung vị điểm `(u, v)` trên mặt đất `> 0,35 m`. (2) Với tất cả lớp có ≥ 8 điểm trên đất: dải vành `0,50 m` sát ngoài một mặt hộp (đã loại điểm thuộc hộp lân cận) có `≥ max(10, ⌈0,25 · N_in⌉)` điểm trên mặt đất trong khi phần nội thất phía đối diện (`> 0,15·l` hoặc `> 0,15·w`) có `< 3` điểm | Tất cả 5 lớp |

---

## 2. Cách kiểm chứng các luật (theo `RULES.md`, tách riêng ca tự tạo và dữ liệu thật)

Các luật mới được thiết kế có hỗ trợ AI và được kiểm chứng độc lập qua 2 tầng:
1. **Kiểm chứng đơn vị trên ca tự tạo (synthetic point cloud):** chạy `tests/test_checks.py` để xác nhận từng luật bắt đúng lỗi mục tiêu (TP) và không báo nhầm trên các ca biên hợp lệ (TN) như quét chữ L chỉ thấy 2 cạnh xe, đường 2 chiều ngược làn cách `4,5 m`, hai xe đỗ nối đuôi sát nhau. **Kết quả:** `20/20` test trong `tests/test_checks.py` và `tests/test_tools.py` đạt `OK` (`Ran 20 tests in 23.085s`). Phần này chỉ kiểm logic hình học của script, tách riêng hoàn toàn khỏi số đo recall/precision thật của buổi lab.
2. **Kiểm thử trên dữ liệu thật Data-VF (pre-label PointPillars `r0_L2.csv`):** chạy `checks.py` trên `ket-qua/snapshots/r0_L2.csv` (159 hộp trong 6 frame phần `L2`: `s01f01`, `s01f24`, `s01f37`, `s03f02`, `s03f12`, `s04f07`), sau đó xuất 50 hình BEV + nhìn ngang (local trong `ket-qua/bev/r0_L2/`, không commit lên fork) bằng `scripts/bev_viz.py` để kiểm tra bằng mắt các ca bị gắn cờ và hiệu chỉnh ngưỡng.

### 2.1 Bảng kiểm chứng ca tự tạo (`tests/test_checks.py`)

| Luật | Ca dương tính (TP) đã kiểm | Ca âm tính / biên (TN) đã kiểm | Kết quả |
| --- | --- | --- | --- |
| `R_DAY` | `Car` lơ lửng `0,7 m` trên mặt đất | `Car`, `Truck`, `Cyclist`, `Pedestrian` sát đất | Đạt |
| `R_SIZE` | `Car` co ngắn `l = 2,5 m` | 4 lớp chuẩn kích thước Bảng 4.3 | Đạt |
| `R_PTS` | Hộp `Car` rỗng `0` điểm | 4 lớp đủ điểm thân vật | Đạt |
| `R_OVERLAP` | Hai hộp `Car` lệch `0,5 m` (`BEV-IoU > 0,30`) | Hai xe đỗ cách nhau `0,6 m` | Đạt |
| `R_GROUND_ONLY` | Hộp `Car` chỉ chứa điểm mặt đường (`z ≈ -1,7 m`) | Xe thật có điểm thân xe trên đất | Đạt |
| `R_YAW_PCA` | `Car` lệch góc `60°` so với cụm điểm | `Car` thẳng hướng `0°` | Đạt |
| `R_YAW_FLOW` | `Car` quay `180°` ngược 2 xe cùng làn (`\|v\| ≤ 0,2 m`) | Đường 2 chiều ngược làn cách `4,5 m` | Đạt |
| `R_CENTER_OFFSET` | `Car` lệch tâm lộ cản sau vào vành `0,5 m`; `Pedestrian` lệch trung vị `0,4 m` | Xe quét chữ L 2 cạnh; 2 xe đỗ sát `4,8 m` | Đạt |

### 2.2 Kết quả chạy thử nghiệm thực tế trên `ket-qua/snapshots/r0_L2.csv` (Data-VF)

Chạy lệnh:

```sh
python3 ket-qua/checks.py ket-qua/snapshots/r0_L2.csv --data-vf /Users/poseidon/Downloads/Data-VF --out local/flags_r0_L2.csv
```

- **Tổng số hộp đầu vào (≤ 50 m):** `159` hộp (`Car: 120`, `Cyclist: 38`, `Pedestrian: 1`).
- **Tổng số cờ (sau hiệu chỉnh):** `52` cờ trên `50` hộp duy nhất.

| Theo mã lỗi | Số cờ | Theo luật | Số cờ |
| --- | ---: | --- | ---: |
| `E2` | 45 | `R_DAY` | 45 |
| `E1` | 1 | `R_YAW_FLOW` | 1 |
| `E7` | 3 | `R_CENTER_OFFSET` | 3 |
| `E6` | 3 | `R_PTS` | 2 |
| `E3` | 0 | `R_GROUND_ONLY` | 1 |
| `E4` | 0 | `R_SIZE` / `R_OVERLAP` / `R_YAW_PCA` | 0 |

### 2.3 Ví dụ cờ đúng, cờ nhầm và quá trình hiệu chỉnh (đối chiếu bằng `bev_viz.py`)

**3 ví dụ cờ đúng tiêu biểu trên dữ liệu thật (`r0_L2.csv`, ID khớp `shape.id` trên CVAT Task `#33`):**
1. **`s01f01` · hộp `4530` (`Car`, `R_YAW_FLOW` → `E1`):** Hộp đặt ở `(7,85; -18,88)` với `yaw = 292,2°` (`161` điểm trong hộp, `111` điểm trên đất), ngược `156,5°–159,8°` so với các xe lân cận cùng hàng `4512` (`yaw = 88,6°`, lệch ngang `v = 1,2 m`) và `4515` (`yaw = 91,9°`, `v = -2,4 m`). Kiểm tra BEV xác nhận `4530` bị PointPillars gán ngược đầu.
2. **`s01f24` · hộp `4564` (`Car`, `R_GROUND_ONLY` → `E6`):** Hộp ở `(-1,18; 21,10)`, `4,09 × 1,68 × 1,44 m` có tới `69` điểm bên trong nên lọt qua luật mẫu `R_PTS` (`< 5`), nhưng ở nhìn ngang BEV/Side toàn bộ `69/69` điểm nằm phẳng trên mặt đường (`z ≈ -1,66 m`), `0` điểm trên mặt đất (`> ground + 0,25 m`). Đây là hộp ma trên mặt đường mà `R_GROUND_ONLY` bắt trúng.
3. **`s04f07` · hộp `4652` (`Car`, `R_CENTER_OFFSET` → `E7` + `R_DAY` → `E2`) và `s01f24` · hộp `4548` (`Car`, `R_CENTER_OFFSET` → `E7`):** Tại `s04f07/4652` (`13,99; -3,26`), đáy hộp lơ lửng `0,51 m` trên mặt đường (`bot = -1,38 m`, `ground = -1,89 m`) đồng thời cụm điểm xe tập trung dồn ra ngoài mặt sau `-u` trong khi phần nửa trước hộp trống. Tương tự tại `s01f24/4548` (`783` điểm), khối điểm xe bị cắt ở rìa `-u` và tràn ra ngoài trong khi nửa trước `+u` trống.

**2 ví dụ cờ nhầm / ca biên đã phát hiện khi mở BEV và cách xử lý:**
1. **Cờ nhầm do quét chỉ thấy một cản xe (`s01f01/4527` và `s01f24/4549`, `R_YAW_PCA` bản nháp):** Trước khi thêm điều kiện độ trải `span`, `R_YAW_PCA` gắn `10` cờ `E1` trên `r0_L2.csv`. Khi mở BEV/Side với `bev_viz.py`, các hộp như `s01f01/4527` (`417` điểm trên đất, `span = 1,66 m`, `l = 3,40 m`) và `s01f24/4549` (`49` điểm trên đất, `span = 1,11 m`, `l = 3,85 m`) đều là xe đúng hướng nhưng LiDAR chỉ quét trúng phần cản trước/sau (`~1,1–1,7 m` theo chiều ngang xe), làm trục PCA 2D xoay ngang `90°` theo chiều rộng cản. Sau khi thêm ngưỡng `span ≥ max(2,2 m, 0,55·l)` (và `≥ 1,1 m` cho `Cyclist`), toàn bộ `10` cờ nhầm này được loại bỏ (`10 → 0`).
2. **Ca biên mặt đất ở cự ly xa/vỉa hè (`s01f37/4573`, `Cyclist`, `R_DAY` → `E2`):** Hộp ở khoảng cách `r = 39,2 m` (`-10,40; -37,79`), đáy hộp ở `-1,37 m` nhưng `ground_z` quanh hộp ước lượng thành `-1,01 m` (lệch `-0,36 m`) do khu vực lề đường có cụm điểm vỉa hè/bụi cây kéo phân vị thứ 5 lên cao hơn mặt đường chính (và thực tế khi đối chiếu 7 ảnh camera, `4573` là hộp ma bám bụi cây nên đã được tác giả xóa ở `r1_L2_T.csv`). Tương tự ở phần `L1`, hộp `s01f59/4279` (`r = 26,0 m`, `8,93; -24,44`) là xe thật đỗ sát dải phân cách bị `R_DAY` báo nhầm (`dz = -0,91 m`) vì điểm lề nâng `ground_z` lên `-0,89 m` trong khi mặt đường thật ở `-1,84 m`.

### 2.4 Kết quả hoàn thiện lượt tác giả `L2` (`r1_L2_T.csv`) và kiểm chéo `L3`

- **Lượt tác giả `L2` (`r0_L2.csv` → `r1_L2_T.csv`, CVAT Task `#33`):**
  - Chạy `checks.py` trước và sau sửa: giảm từ **`52` cờ (`50` hộp) xuống `0` cờ trên toàn bộ `116` cuboid** (`{"cuboid": 116, "co": 0}`).
  - Kết quả `scripts/prelabel.py cost ket-qua/snapshots/r0_L2.csv ket-qua/snapshots/r1_L2_T.csv`: `prelabel = 159`, `final = 116`, `kept = 82`, `edited = 19`, `deleted = 58`, `added = 15`, `chi_phi_sua = 41,9`, **`tiet_kiem = 0,639` (63,9%)**.
- **Kiểm chéo nhanh trên phần việc `L3` (`SON`):**
  - Chạy `checks.py` trên `ket-qua/snapshots/r1_L3_T.csv` và `r1_L3_K1.csv` (`56` cuboid `≤ 50 m`): phát hiện **`8` cờ** gồm `E2/R_DAY` (3 cờ: `s01f34/4903`, `s03f53/4993`, `s03f53/4999`), `E3/R_SIZE` (3 cờ: `s03f53/4999`, `s05f01/4958`, `s05f01/4972`), `E1/R_YAW_PCA` (1 cờ: `s01f56/5006`) và `E7/R_CENTER_OFFSET` (1 cờ: `s05f01/4963`). Kết quả cho thấy các luật mới (`R_YAW_PCA`, `R_CENTER_OFFSET`) hoạt động nhất quán trên dữ liệu của thành viên khác.

---

## 3. Đo Recall và Precision so với nhật ký nhóm (`script_eval.py`)

### 3.1 Trạng thái dữ liệu hiện tại & kết quả đo thực tế trên `L1` (`luot = 2`)

Tính đến hiện tại, trong `ket-qua/` đã có `guideline_v0.md`, `schedule.csv`, `schedule_r2.csv`, `session.md`, bộ `L1` (`r0_L1.csv`, `r1_L1_T.csv`, `r1_L1_K1.csv`), `L2` (`r0_L2.csv`, `r1_L2_T.csv`), `L3` (`r0_L3.csv`, `r1_L3_T.csv`, `r1_L3_K1.csv`, `r1_L3_K2.csv`) và `audit_log_r1.csv` (12 dòng lỗi của `DUONG` khi làm `K1` cho `L1`). **Chưa thể chạy `scripts/script_eval.py` toàn lô vòng 1** vì còn thiếu `r1_L2_K1.csv` (chờ `SON`), `r1_L4_T.csv` & `r1_L4_K1.csv` (chờ `MINH` / `HIEU`), và các dòng audit của `L2/L3/L4`. Do đó `script_eval_r1.json` toàn lô và vòng 2 tạm giữ `null` phần chưa có snapshot/audit, còn số đo thực tế trên `L1` (`r1_L1_T.csv` đối chiếu `audit_log_r1.csv`) đã được đo trực tiếp qua `checks.py --audit`:

- **Tổng hợp `L1` (`r1_L1_T.csv`, 57 hộp `≤ 50 m`):** `audit_so_duoc = 11`, `audit_ngoai_mau = {"E5": 1}` (1 ca thiếu `Cyclist` `r = 16,4 m` ở `s04f43` chưa có hộp để gắn cờ hình học), `co = 15`, `khop = 11`, **`recall = 1,000 (11/11)`**, **`precision_toi_thieu = 0,733 (11/15)`**.
- **Theo mã lỗi (`L1`):**
  - `E2` (`R_DAY`): `audit = 5`, `co = 6`, `khop = 5`, `recall = 1,000 (5/5)`, `precision_toi_thieu = 0,833 (5/6)` (1 cờ nhầm `s01f59/4279` do lề phân cách nâng `ground_z`).
  - `E3` (`R_SIZE`): `audit = 3`, `co = 3`, `khop = 3`, `recall = 1,000 (3/3)`, `precision_toi_thieu = 1,000 (3/3)`.
  - `E6` (`R_OVERLAP`): `audit = 3`, `co = 6`, `khop = 3`, `recall = 1,000 (3/3)`, `precision_toi_thieu = 0,500 (3/6)` — `R_OVERLAP` gắn cờ cả 2 hộp của 3 cặp trùng (`4297/4318`, `4298/4316`, `4301/4317`, `BEV-IoU = 0,633–0,894`), còn nhật ký ghi 3 ID bản dư đã xóa (`4316`, `4317`, `4318`).
- **Sau khi `DUONG` sửa thành `r1_L1_K1.csv` (62 hộp tổng, 55 hộp `≤ 50 m`):** `checks.py` chỉ còn `1` cờ duy nhất (`s01f59/4279` `R_DAY` ca biên lề phân cách đã xác minh giữ nguyên).

### 3.2 Lệnh đo chính thức ngay khi nhóm có đủ snapshot và audit

Ngay khi nhóm hoàn tất đủ T3 (vòng 1) và T6 (vòng 2), chạy đúng bộ lệnh dưới đây từ thư mục gốc repo để cập nhật bảng tổng toàn lô ở mục 3.3:

```sh
# Vòng 1 (chạy trên cả r1_L<n>_T.csv và r1_L<n>_K1.csv theo schedule.csv)
python3 scripts/script_eval.py ket-qua/checks.py ket-qua/audit_log_r1.csv \
  --snapshots ket-qua/snapshots --schedule ket-qua/schedule.csv \
  --data-vf "/Users/poseidon/Downloads/Data-VF" --round 1 \
  --flags-out ket-qua/flags_eval_r1.csv --out ket-qua/script_eval_r1.json

# Mở BEV các cờ chưa khớp audit (khop_audit=0) trước khi kết luận cờ nhầm
python3 scripts/bev_viz.py ket-qua/flags_eval_r1.csv \
  --snapshot ket-qua/snapshots/r1_L2_T.csv \
  --data-vf "/Users/poseidon/Downloads/Data-VF" \
  --checks ket-qua/checks.py --out ket-qua/bev/r1_L2_T

# Vòng 2 (đổi lịch sang schedule_r2.csv)
python3 scripts/script_eval.py ket-qua/checks.py ket-qua/audit_log_r2.csv \
  --snapshots ket-qua/snapshots --schedule ket-qua/schedule_r2.csv \
  --data-vf "/Users/poseidon/Downloads/Data-VF" --round 2 \
  --flags-out ket-qua/flags_eval_r2.csv --out ket-qua/script_eval_r2.json
```

### 3.3 Bảng số liệu `script_eval` (đã có `L1` vòng 1; chờ `L2/L3/L4` để tổng hợp toàn lô)

| Phạm vi / Vòng | `audit_so_duoc` | `audit_ngoai_mau` | `co` | `khop` | Recall (`khop / audit_so_duoc`) | Precision tối thiểu (`khop / co`) | Ghi chú |
| --- | ---: | --- | ---: | ---: | --- | --- | --- |
| Vòng 1 · `L1` (`r1_L1_T`) | 11 | `{"E5": 1}` | 15 | 11 | `1,000` (11/11) | `0,733` (11/15) | Đo trực tiếp từ `r1_L1_T.csv` + `audit_log_r1.csv` |
| Vòng 1 · Toàn lô | — | — | — | — | `null` *(chờ đủ `L2/L3/L4`)* | `null` *(chờ đủ `L2/L3/L4`)* | Thiếu `r1_L2_K1`, `r1_L4_T/K1` và audit nhóm |
| Vòng 2 · Toàn lô | 0 *(chờ `audit_log_r2.csv`)* | — | — | 0 | `null` (0/0) | `null` (0/0) | Chưa chạy vòng 2 |

| Mã lỗi (`theo_ma_loi`) | Vòng 1 (`L1`): `khop / audit` (Recall) | Vòng 1 (`L1`): `khop / co` (Prec. tối thiểu) | Vòng 2: `khop / audit` (Recall) | Vòng 2: `khop / co` (Prec. tối thiểu) |
| --- | --- | --- | --- | --- |
| `E1` | `null` (0/0 trên `L1`) | `null` (0/0 trên `L1`) | `null` (chờ vòng 2) | `null` (chờ vòng 2) |
| `E2` | `1,000` (5/5) | `0,833` (5/6) | `null` (chờ vòng 2) | `null` (chờ vòng 2) |
| `E3` | `1,000` (3/3) | `1,000` (3/3) | `null` (chờ vòng 2) | `null` (chờ vòng 2) |
| `E6` | `1,000` (3/3) | `0,500` (3/6) | `null` (chờ vòng 2) | `null` (chờ vòng 2) |
| `E7` | `null` (0/0 trên `L1`) | `null` (0/0 trên `L1`) | `null` (chờ vòng 2) | `null` (chờ vòng 2) |

---

## 4. Vận hành Cổng QC vòng 2 và phương án Đơn đổi yêu cầu

### 4.1 Chạy cổng QC trước khi chuyền tay ở vòng 2

Ở vòng 2, trước khi tác giả (`T`) chuyền cho `K1` và trước khi `K1` chuyền cho `K2`, chạy lệnh:

```sh
python3 ket-qua/checks.py ket-qua/snapshots/r2_L<n>_<VAI>.csv \
  --data-vf "/Users/poseidon/Downloads/Data-VF" --out local/flags_r2_L<n>_<VAI>.csv
```

- Mọi cờ báo về phải được xử lý hết trên CVAT và xuất lại snapshot, hoặc ghi rõ lý do giữ nguyên trong `audit_log_r2.csv` (ví dụ: *"cờ E2 ở rìa vỉa hè `r > 35 m`, đã kiểm camera thấy bánh xe chạm đất"*).
- Khi ghi lỗi vào `audit_log_r2.csv`, điền đầy đủ cột `co_bi_script_co` (`co` / `khong`) để tách lỗi do cổng script bắt được và lỗi do người kiểm phát hiện thêm.

### 4.2 Phương án cập nhật `checks.py` nếu Coach công bố Đơn đổi yêu cầu (phút 145)

- **Nếu nhận Đơn A (siết phạm vi `30 m` và sai số kích thước `±5%` cho `Car`/`Truck`/`Bus`, `±10%` cho `Pedestrian`/`Cyclist`):**
  1. Trong `load_snapshot`, đổi ngưỡng lọc bán kính `math.hypot(box["x"], box["y"]) <= 50` thành `<= 30`.
  2. Trong `Context.size_range(self, cls)`, đổi hệ số `(0.85, 1.15)` thành `(0.95, 1.05)` khi `cls in {"Car", "Truck", "Bus"}` và `(0.90, 1.10)` khi `cls in {"Pedestrian", "Cyclist"}`.
  3. Chạy lại `tests/test_checks.py` (cập nhật case `size_range`) và ghi mã đề xuất đổi quy tắc đã duyệt vào `cr_form.csv` và `guideline_v1.md` trước khi áp dụng cho vòng 2.
- **Nếu nhận Đơn B (tách `Cyclist` thành 2 hộp người và xe):**
  1. Bổ sung vào `rule_overlap` ngoại lệ không báo `E6` cho cặp `Pedestrian`–`Cyclist`/`Vehicle` thuộc cùng một cụm xe đạp khi có quy tắc tách hộp đã duyệt trong `guideline_v1.md`.

---

## 5. Kết quả phần L4 của MINH

> Phần này ghi nhận kết quả xử lý và đồng bộ cuboid L4 của MINH. Đây là kết quả kiểm tra riêng bằng `scripts/checks_starter.py`, không phải kết quả đánh giá 8 luật của `ket-qua/checks.py` ở các mục trên.

### 5.1 Phạm vi và dữ liệu

- **Người thực hiện:** MINH.
- **CVAT Task:** `#45` — `D14-DAY24-MINH-L4-A`.
- **6 frame:** `s02f01`, `s05f47`, `s05f41`, `s02f13`, `s04f27`, `s04f54`.
- **Snapshot pre-label ban đầu:** `ket-qua/snapshots/r1_L4_T_prelabel.csv` — 165 cuboid.
- **Snapshot cuối:** `ket-qua/snapshots/r1_L4_T.csv` — 65 cuboid.

### 5.2 Kết quả kiểm tra QA

Chạy `scripts/checks_starter.py` trên snapshot cuối với dữ liệu Data-VF:

- Số cuboid đầu ra: **65**.
- Số cờ QA: **0**.
- File kết quả: `ket-qua/qa/r1_L4_T_final_flags.csv`.
- File CSV chỉ có header, không có dòng flag.

Kết quả này xác nhận snapshot cuối không còn vi phạm các điều kiện được kiểm tra bởi `checks_starter.py`; không đồng nghĩa với việc mọi kích thước hình học đã được xác minh là ground truth.

### 5.3 Chi phí chỉnh sửa so với pre-label

Kết quả đối chiếu `r1_L4_T_prelabel.csv` với `r1_L4_T.csv`:

| Chỉ số | Kết quả |
| --- | ---: |
| Frame | 6 |
| Pre-label | 165 |
| Final | 65 |
| Kept | 52 |
| Edited | 7 |
| Deleted | 106 |
| Added | 6 |
| Chi phí sửa | 41,3 |
| Chi phí vẽ từ đầu | 65 |
| Tiết kiệm | **36,5%** |

Các chỉ số `kept`, `edited`, `deleted`, `added` thuộc phép so sánh với pre-label ban đầu, không phải số lượng thao tác tạo/xóa shape trong lần đồng bộ CVAT cuối cùng.

### 5.4 Đồng bộ và kiểm chứng ngược với CVAT

- Sao lưu annotation trước đồng bộ: `ket-qua/snapshots/task45_L4_backup_before_sync.json` — 66 shapes.
- Đồng bộ snapshot cuối lên CVAT Task `#45`: cập nhật 65 cuboid, giữ nguyên ID; xóa cuboid ID `11478`; không tạo ID mới.
- Xuất annotation từ CVAT sau đồng bộ: `ket-qua/snapshots/r1_L4_T_cvat_synced.csv` — 65 cuboid trên 6 frame.
- Đối chiếu `r1_L4_T.csv` với `r1_L4_T_cvat_synced.csv`: so sánh ID, frame, class, tọa độ tâm, kích thước, yaw và trạng thái occluded.
- **Kết quả đối chiếu: 65/65 khớp, 0 khác biệt — PASS.**

### 5.5 Kết luận phần L4

Phần L4 đã hoàn tất snapshot cuối, kiểm tra QA, đồng bộ lên CVAT và xuất ngược để đối chiếu. Bằng chứng hiện có gồm snapshot pre-label, snapshot cuối, file QA, bản sao lưu trước đồng bộ, CSV xuất ngược từ CVAT và audit log. Kết quả tiết kiệm theo phép so sánh pre-label là 36,5%; kết quả đồng bộ được xác nhận độc lập bằng phép đối chiếu CSV 65/65.
