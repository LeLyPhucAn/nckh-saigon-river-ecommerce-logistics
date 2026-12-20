# Tài Liệu Liên Quan & Chứng Minh Trọng Số Toàn Cục (Fuzzy AHP)

Tài liệu này tổng hợp kết quả đọc sâu các công trình khoa học gốc trong `data_bai_bao/` và `documnet/`, bổ sung thêm tài liệu quốc tế và quy chuẩn Việt Nam liên quan, đồng thời **chứng minh định lượng toàn bộ trọng số toàn cục** của hệ thống mô hình sông Sài Gòn.

---

## 1. Phân tích sâu từ các tài liệu nền tảng (So sánh & Kế thừa)

| Công trình khoa học | Đóng góp cốt lõi rút ra cho đề tài | Điểm sâu sắc đã nâng cấp vào hệ thống |
| :--- | :--- | :--- |
| **Fathoni et al. (2017)** – *Transportation Research Procedia*, 25, 4544–4559 (`documnet/1-s2.0-S2352146517306580-main.pdf`) | Đánh giá tiềm năng sông Musi (Indonesia) qua 50 chuyên gia, 4 nhóm (**ECO 42%**, **NAV 26%**, **SOC 20%**, **ENV 12%**), 12 chỉ số chuẩn hóa theo vùng đệm 500 m – 1 km; `CI = 0,0521 < 0,10`. | Tái cấu trúc cho **TMĐT đô thị TP.HCM**: tách nhóm **Tài chính – Chi phí (`FIN`: 29,47%)** từ yếu tố thu nhập/kinh tế; thay chỉ số hộ nghèo bằng **Sẵn sàng chuyển đổi xanh (`BEH1`, `BEH2`)**; nâng báo hiệu vật lý `NAV3` thành **hạ tầng số RIS**. |
| **Peña, Zapata & Barrios (2019)** – *Hydrological Sciences Journal*, 64(14), 1783–1792 (`data_bai_bao/Analytic hierarchy process approach...pdf`) | Chuẩn hóa kiểm định nhất quán AHP bằng chỉ số ngẫu nhiên `RI` (Alonso & Lamata, 2006) và **mô phỏng Monte Carlo phân phối Beta-PERT** để chứng minh trọng số không bị nhạy cảm bởi sai số chủ quan chuyên gia. | Tích hợp trực tiếp **mô phỏng Beta-PERT (2.000 lần lặp, hạt giống cố định `42`)** vào `src/models/fuzzy_ahp.py` để kiểm chứng khoảng tin cậy 95% của 5 nhóm trọng số. |
| **Hagos et al. (2022)** – *Applied Water Science*, 12, 148 (`data_bai_bao/s13201-022-01674-8.pdf`) | Quy trình chuẩn hóa cột ma trận so sánh cặp AHP, tổ hợp tuyến tính có trọng số (**WLC**) kết hợp GIS và phân tích theo đơn vị hành chính cơ sở (*Kebele*). | Áp dụng **Min-Max + WLC** cho 3 tiểu đoạn sông Sài Gòn (`SEG1`–`SEG3`) và mô hình hóa hồi quy OLS cấp hành chính **28 phường ven sông** (`ward_econometrics.py`). |
| **Mazarakis et al. (2025)** – *Land*, 14(3), 658 (`data_bai_bao/land-14-00658.pdf`) | Sử dụng **vùng đệm đa tầng** quanh luồng sông, tính bảng trọng số chuẩn hóa & vector nhất quán (`λmax`, `CI`, `RI`, `CR`), và **phân tích độ nhạy** bằng cách dịch chuyển trọng số tiêu chí mạnh nhất. | Thiết lập vùng đệm **500 m** (tiếp cận vi mô) và **1.500 m** (giao xe máy điện chặng cuối), đồng thời thực hiện **độ nhạy đa kịch bản (±10%, ±20%) + OAT toàn bộ 10 tiêu chí** trong `sensitivity_engine.py`. |

### Tài liệu quốc tế & quy chuẩn Việt Nam bổ sung

- **Alonso & Lamata (2006)** – *IJUFKS*, 14(4), 445–459: Bảng chỉ số ngẫu nhiên `RI` chuẩn hóa (đến `n = 15`, `RI = 1,5834`).
- **Buckley (1985)** – *Fuzzy Sets and Systems*, 17(3), 233–247: Phương pháp trung bình nhân mờ tính trọng số số mờ tam giác (TFN).
- **Gogus & Boucher (1998)** – *Fuzzy Sets and Systems*, 94(2), 133–144: Kiểm định kép tính nhất quán ma trận mờ (`CR_m` cho giá trị giữa và `CR_g` cho trung bình nhân hai cận `√(l·u)`).
- **Chang (1996)** – *EJOR*, 95(3), 649–655: Phân tích mở rộng trong Fuzzy AHP.
- **Janjevic & Ndiaye (2014)** – *WIT Transactions on the Built Environment*, 138, 279–292 (DOI: `10.2495/UT140241`): Tổng quan mô hình sà lan đô thị chở bưu kiện và vai trò chính quyền địa phương.
- **Rao, Goh, Zhao & Zheng (2015)** – *Transportation Research Part D*, 36, 29–44 (DOI: `10.1016/j.trd.2015.02.008`): Cơ sở lựa chọn vị trí trung tâm logistics đô thị bền vững (chi phí đất, kết nối, môi trường).
- **Hwang & Yoon (1981)** – *Multiple Attribute Decision Making*, Springer: Thuật toán TOPSIS xếp hạng đa tiêu chí theo hệ số gần gũi `CC_i`.
- **Bộ TN&MT / Cục Biến đổi Khí hậu (Công văn 1726/BĐKH-PTCBT)**: Hệ số phát thải lưới điện Việt Nam năm **2023** là **0,6592 kg CO₂/kWh** (2022: 0,6766; 2021: 0,7221).
- **IPCC (2006)**: Hệ số phát thải đốt cháy dầu diesel tham chiếu **2,68 kg CO₂/lít**.

---

## 2. Chuyển dịch trọng số từ bài báo gốc sang hành lang sông Sài Gòn

| Nhóm tiêu chí | Fathoni et al. (2017) *(Sông Musi – hàng rời)* | Hệ thống TP.HCM *(Sông Sài Gòn – TMĐT)* | Lý giải khoa học sự điều chỉnh |
| :--- | :---: | :---: | :--- |
| **Kinh tế – Nhu cầu (`ECO`)** | 42,00% | **31,14%** | Tách riêng gánh nặng chi phí đất & vận hành sang nhóm `FIN`; giữ `ECO` tập trung vào mật độ đơn hàng, khoảng cách kho tổng và kết nối đường nhánh. |
| **Tài chính – Chi phí (`FIN`)** | *(gộp trong `ECO`)* | **29,47%** | Đặc thù lõi đô thị TP.HCM: giá thuê mặt bằng ven sông quyết định tính khả thi mô hình Micro-Hub (`ECO + FIN = 60,61%`, tương đương vai trò động lực kinh tế trong Rao et al., 2015). |
| **Luồng lạch & RIS (`NAV`)** | 26,00% | **19,95%** | Sông Sài Gòn có luồng ổn định cấp II–III nhưng chịu khống chế tĩnh không cầu (Bình Lợi 7,0 m) và cần số hóa RIS thay vì đếm phao thủ công. |
| **Xã hội & Hành vi (`SOC_BEH`)** | 20,00% | **11,71%** | Loại bỏ tiêu chí hộ nghèo (chỉ hợp vùng nông thôn Indonesia), thay bằng mức sẵn sàng chuyển đổi của 3PL/shop và thái độ ủng hộ logistics xanh. |
| **Môi trường (`ENV`)** | 12,00% | **7,74%** | Chuyển sang chỉ tiêu đo được: giảm CO₂ (kg), giảm ùn tắc và rủi ro sạt lở bờ sông. |
| **Tổng cộng** | **100,00%** | **100,00%** | Toàn bộ đều được kiểm định nhất quán kép và mô phỏng độ ổn định. |

---

## 3. Chứng minh toán học quy trình tính trọng số toàn cục

### Bước 1: Chuyển đổi sang Số mờ tam giác (TFN)
Mỗi phần tử `a_ij` của ma trận so sánh cặp Saaty (`data/raw/ahp_pairwise_matrices.json`) được mờ hóa thành `(l_ij, m_ij, u_ij)`:
- Nếu `a_ij = 1` → `(1, 1, 1)`
- Nếu `a_ij > 1` → `(max(1, a_ij − 1), a_ij, min(9, a_ij + 1))`
- Nếu `a_ij < 1` → `(1/min(9, 1/a_ij + 1), a_ij, 1/max(1, 1/a_ij − 1))`

### Bước 2: Tính trọng số mờ Buckley (1985) & Khử mờ COA
- Trung bình nhân theo hàng: `r_i = ( (∏ l_ij)^(1/n), (∏ m_ij)^(1/n), (∏ u_ij)^(1/n) )`
- Trọng số mờ chuẩn hóa: `w̃_i = ( r_il / ∑ r_u, r_im / ∑ r_m, r_iu / ∑ r_l )`
- Khử mờ tâm diện tích (COA): `w_i = (w̃_il + w̃_im + w̃_iu) / 3`, sau đó chuẩn hóa để `∑ w_i = 1`.

### Bước 3: Trọng số toàn cục (Global Weight)
$$W_{\text{global}, k} = W_{\text{group}, g} \times W_{\text{local}, k|g}, \quad \sum_{k=1}^{15} W_{\text{global}, k} = 1,0000$$

---

## 4. Ba bằng chứng kiểm định định lượng (Kết quả chạy thực tế)

### Bằng chứng 1: Kiểm định nhất quán kép Saaty (`CR_m`) & Gogus–Boucher (`CR_g`)
Nguồn xuất tự động: `outputs/tables/fuzzy_ahp_consistency_tests.csv`.

| Ma trận so sánh cặp | Kích thước | `λ_max` | `CI` | `RI` | `CR_m` *(Saaty)* | `CR_g` *(Gogus–Boucher)* | Kết luận |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Nhóm tiêu chí (5×5) | 5 | 5,0773 | 0,0193 | 1,12 | **0,0173** | **0,0074** | Đạt (< 0,10) |
| Tiêu chí con `NAV` (3×3) | 3 | 3,0143 | 0,0071 | 0,58 | **0,0123** | **0,0003** | Đạt (< 0,10) |
| Tiêu chí con `ECO` (3×3) | 3 | 3,0143 | 0,0071 | 0,58 | **0,0123** | **0,0003** | Đạt (< 0,10) |
| Tiêu chí con `FIN` (3×3) | 3 | 3,0143 | 0,0071 | 0,58 | **0,0123** | **0,0003** | Đạt (< 0,10) |
| Tiêu chí con `ENV` (3×3) | 3 | 3,0143 | 0,0071 | 0,58 | **0,0123** | **0,0003** | Đạt (< 0,10) |
| Tiêu chí con `SOC_BEH` (3×3) | 3 | 3,0143 | 0,0071 | 0,58 | **0,0123** | **0,0003** | Đạt (< 0,10) |

> **Chú thích diễn giải:** Cả 6/6 ma trận đều có `CR_m ≤ 0,0173` và `CR_g ≤ 0,0074`, thấp hơn rất nhiều so với ngưỡng chuẩn `0,10`. Điều này chứng minh đánh giá so sánh cặp không bị mâu thuẫn logic cả ở giá trị trung tâm lẫn biên mờ.

### Bằng chứng 2: Mô phỏng ổn định Monte Carlo Beta-PERT (2.000 mẫu, Peña et al., 2019)
Nguồn xuất tự động: `outputs/tables/fuzzy_ahp_monte_carlo_summary.csv`.
- **Tỷ lệ mẫu đạt chuẩn `CR < 0,10`:** **100,0%** (2.000/2.000 ma trận ngẫu nhiên).

| Nhóm tiêu chí | Trọng số Fuzzy AHP | Trung bình Beta-PERT | Độ lệch chuẩn (`std`) | Khoảng tin cậy 95% (`±1,96·std`) |
| :--- | :---: | :---: | :---: | :---: |
| `ECO` | 31,14% | 31,68% | 1,44% | ±2,83% |
| `FIN` | 29,47% | 29,89% | 1,43% | ±2,80% |
| `NAV` | 19,95% | 19,89% | 1,58% | ±3,09% |
| `SOC_BEH` | 11,71% | 10,92% | 0,81% | ±1,60% |
| `ENV` | 7,74% | 7,63% | 0,51% | ±1,01% |

> **Chú thích diễn giải:** Dù giá trị so sánh cặp biến thiên ngẫu nhiên trong khoảng mờ `(l, m, u)`, thứ tự ưu tiên `ECO > FIN > NAV > SOC_BEH > ENV` vẫn giữ nguyên và độ lệch chuẩn đều dưới **1,6%**.

### Bằng chứng 3: Phân tích độ nhạy TOPSIS (`sensitivity_engine.py`)
Khi thay đổi đồng thời trọng số chi phí đất và nhu cầu chung cư **±10%, ±20%** (5 kịch bản) và chạy **OAT trên toàn bộ 10 tiêu chí**, bến tối ưu số 1 **`HUB06` – Bến Tân Cảng** giữ vững **Hạng 1 trong 100,0%** kịch bản kiểm định.

---

## 5. Bảng trọng số toàn cục 15 chỉ số (kèm đơn vị đo & ý nghĩa)

Trích xuất từ `outputs/tables/fuzzy_ahp_weights.csv`:

| Mã | Tên chỉ số | Đơn vị đo | Nhóm | Chiều | Trọng số nhóm | Trọng số cục bộ | Trọng số toàn cục |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `ECO1` | Mật độ dân cư & Chung cư | điểm (1–10) / POI | ECO | + | 31,14% | 51,90% | **16,16%** |
| `FIN1` | Giá thuê mặt bằng ven sông | VNĐ/m²/tháng | FIN | − | 29,47% | 51,90% | **15,30%** |
| `NAV1` | Tĩnh không cầu & Độ sâu luồng | m | NAV | + | 19,95% | 51,90% | **10,35%** |
| `ECO2` | Khoảng cách tới kho tổng | km | ECO | − | 31,14% | 30,79% | **9,59%** |
| `FIN2` | Chi phí vận hành tàu điện/hybrid | VNĐ/chuyến | FIN | − | 29,47% | 30,79% | **9,07%** |
| `NAV3` | Hạ tầng số RIS & Viễn thông | điểm (1–5) | NAV | + | 19,95% | 30,79% | **6,14%** |
| `BEH2` | Sẵn sàng chuyển đổi của 3PL/Shop | điểm (1–5) | SOC_BEH | + | 11,71% | 51,90% | **6,08%** |
| `ECO3` | Kết nối mạng lưới đường bộ | km/km² | ECO | + | 31,14% | 17,30% | **5,39%** |
| `FIN3` | Chi phí bốc xếp tại Micro-Hub | VNĐ/kiện | FIN | − | 29,47% | 17,30% | **5,10%** |
| `ENV1` | Tiềm năng giảm phát thải CO₂ | kg CO₂/chuyến | ENV | + | 7,74% | 51,90% | **4,02%** |
| `BEH1` | Thái độ ủng hộ logistics xanh | điểm (1–5) | SOC_BEH | + | 11,71% | 30,79% | **3,60%** |
| `NAV2` | Mật độ cầu bến tiếp cận | bến/km² | NAV | + | 19,95% | 17,30% | **3,45%** |
| `ENV2` | Giảm tải điểm nóng ùn tắc | điểm (1–5) | ENV | + | 7,74% | 30,79% | **2,38%** |
| `SOC1` | Xung đột giao thông thủy & Rủi ro | điểm (1–5) | SOC_BEH | − | 11,71% | 17,30% | **2,03%** |
| `ENV3` | Rủi ro sạt lở & Sóng tàu | điểm (1–5) | ENV | − | 7,74% | 17,30% | **1,34%** |

---

## 6. Ghi chú minh bạch về tham số phát thải CO₂ trong mô phỏng RIS

Trước khi nâng cấp, tham số tiêu thụ điện tàu thủy trong code cũ đặt là `6,16 kWh/tấn·chuyến` cho đoạn ngắn 8,2 km (quá cao so với định mức thực tế của sà lan điện đô thị), dẫn tới kết quả CO₂ bị ngược dấu và lỗi hiển thị `--4,71`. Sau khi đối chiếu tài liệu năng lượng vận tải thủy nội địa đô thị (`0,10–0,30 kWh/tấn·km` cho hàng bưu kiện nhẹ):
- Đặt suất tiêu thụ sà lan điện đô thị = **`0,25 kWh/tấn·km`** + phụ tải phụ trợ (chiếu sáng, RIS) **`1,5 kWh/chuyến`**.
- Cập nhật hệ số phát thải lưới điện Việt Nam năm **2023** = **`0,6592 kg CO₂/kWh`** (Công văn 1726/BĐKH-PTCBT).
- Kết quả mô phỏng 3.000 bưu kiện (3,0 tấn, 8,2 km): **`5,04 kg CO₂`** (đường thủy + RIS) so với **`8,63 kg CO₂`** (2 xe tải nhẹ diesel 11,5 km), giảm **`3,59 kg CO₂` (`-41,6%`)**.
