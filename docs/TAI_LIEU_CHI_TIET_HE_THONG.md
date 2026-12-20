# Tài Liệu Chi Tiết Kiến Trúc Hệ Thống (5 Tầng)

Tài liệu mô tả kiến trúc phân tầng nâng cấp, luồng dữ liệu, đơn vị đo lường, công thức toán học và chú thích diễn giải cho toàn bộ hệ thống nghiên cứu **"Đưa dòng sông vào chuỗi cung ứng TMĐT TP.HCM"**.

---

## 1. Sơ đồ kiến trúc 5 tầng (Layered Architecture)

```mermaid
flowchart TD
    L1["Tầng 1: Cấu hình & Siêu dữ liệu\nsrc/config.py | src/units.py"]
    L2["Tầng 2: Truy xuất & Kiểm định dữ liệu\nsrc/validation.py | src/data_loaders/*"]
    L3["Tầng 3: Mô hình không gian & định lượng\nsrc/gis/* | src/models/*"]
    L4["Tầng 4: Điều phối & Tự động kiểm chứng\nsrc/pipeline/coordinator.py | run_full_pipeline.py"]
    L5["Tầng 5: Trình bày & Báo cáo\nsrc/visualization/* | generate_docx_report.py | docs/*"]

    L1 --> L2
    L2 --> L3
    L3 --> L4
    L4 --> L5
```

### Nhiệm vụ từng tầng
| Tầng | Thư mục / Tệp chính | Chức năng chính | Cơ chế tăng độ ổn định |
| :--- | :--- | :--- | :--- |
| **Tầng 1** | `src/config.py`, `src/units.py` | Lưu đường dẫn, hệ tọa độ (`EPSG:4326`, `EPSG:32648`), bán kính vùng đệm (`500 m`, `1.500 m`), **từ điển đơn vị đo** và **hệ số phát thải chuẩn**. | Loại bỏ hằng số rải rác; đồng nhất đơn vị từ đầu đến cuối. |
| **Tầng 2** | `src/validation.py`, `src/data_loaders/*.py` | Nạp CSV/JSON thô và kiểm tra schema, giá trị khuyết (`NaN`), miền giá trị vật lý, tính tương hỗ ma trận AHP (`A[j,i] = 1/A[i,j]`). | **Fail-fast**: dừng ngay với thông báo tiếng Việt rõ nguyên nhân nếu dữ liệu sai. |
| **Tầng 3** | `src/gis/*.py`, `src/models/*.py` | Dựng vùng đệm GIS; tính và **chứng minh trọng số Fuzzy AHP**; chấm điểm đoạn sông WLC; xếp hạng TOPSIS; phân tích độ nhạy; hồi quy OLS (dùng `pinv` ổn định số học); mô phỏng RIS. | Độc lập mô-đun; ràng buộc tổng trọng số = 1,0; không chia cho 0; không lặp lỗi dấu âm kép. |
| **Tầng 4** | `src/pipeline/coordinator.py`, `run_full_pipeline.py` | Điều phối tuần tự 7 giai đoạn và xuất toàn bộ bảng CSV (gồm cả bảng kiểm định nhất quán `CR_m`/`CR_g`, Monte Carlo, trọng số TOPSIS). | Kết quả tái lập 100% chỉ bằng 1 lệnh chạy duy nhất. |
| **Tầng 5** | `src/visualization/`, `generate_docx_report.py`, `docs/` | Vẽ 7 biểu đồ khoa học 300 DPI, bản đồ GIS, báo cáo Word chuẩn hóa và bộ tài liệu thuyết trình Markdown. | Đọc động trực tiếp từ kết quả mô hình, tránh lệch số liệu. |

---

## 2. Chú thích diễn giải nhanh cho các chỉ số đầu ra chính

| Mô hình / Chỉ số | Giá trị hiện hành | Đơn vị | Cách diễn giải dễ hiểu |
| :--- | :---: | :---: | :--- |
| **`CR_m` / `CR_g` (Fuzzy AHP)** | `0,0173` / `0,0074` | không thứ nguyên | Thấp hơn ngưỡng `0,10` rất nhiều → ma trận so sánh cặp rất nhất quán. |
| **Beta-PERT valid CR** | `100,0%` | `%` | Mọi ma trận mô phỏng ngẫu nhiên trong biên mờ đều đạt chuẩn nhất quán. |
| **Điểm đoạn sông `SEG2`** | `0,6869` | điểm (0–1) | Đoạn Thảo Điền – Tân Cảng có tiềm năng TMĐT cao nhất (hạng 1/3). |
| **Hệ số `CC` của `HUB06`** | `0,6431` | hệ số (0–1) | Bến Tân Cảng gần giải pháp lý tưởng nhất trong 8 bến ứng viên. |
| **Độ ổn định `HUB06`** | `100,0%` | `%` | Giữ nguyên hạng 1 trong toàn bộ kịch bản ±10%, ±20% và OAT. |
| **`R²` hồi quy OLS (`N = 28`)** | `0,9221` | không thứ nguyên | 4 biến độc lập giải thích được **92,21%** biến thiên nhu cầu TMĐT cấp phường (`Adjusted R² = 0,9085`, `F = 68,018`, `p < 0,001`). |
| **`VIF` tối đa (OLS)** | `4,17` | không thứ nguyên | Nhỏ hơn ngưỡng `5,0` → không bị đa cộng tuyến nghiêm trọng. |
| **Thời gian RIS (3.000 kiện)** | `60,3` so với `90,1` | phút | Giảm **29,8 phút (-33,0%)** vào giờ cao điểm. |
| **Chi phí RIS (3.000 kiện)** | `1.348` so với `2.056` | VNĐ/kiện | Tiết kiệm **708 VNĐ/kiện (-34,4%)**. |
| **Phát thải RIS (3.000 kiện)** | `5,04` so với `8,63` | kg CO₂ | Giảm **3,59 kg CO₂ (-41,6%)** theo hệ số điện lưới VN 2023. |

---

## 3. Từ điển đơn vị đo theo từng nhóm biến

### 3.1. Nhóm dữ liệu GIS & TOPSIS (8 bến ứng viên)
| Biến | Đơn vị | Chiều ưu tiên | Ý nghĩa |
| :--- | :---: | :---: | :--- |
| `bridge_clearance_m` | `m` | `+` | Tĩnh không thông thuyền cầu gần nhất |
| `river_depth_m` | `m` | `+` | Độ sâu luồng chạy tàu tại bến |
| `ris_readiness_score` | `điểm (1–5)` | `+` | Mức sẵn sàng hạ tầng số RIS (AIS/ECDIS/NtS) |
| `condos_1500m` | `chung cư/1,5 km` | `+` | Số cụm chung cư trong vùng phủ chặng cuối |
| `malls_1500m` | `TTTM/1,5 km` | `+` | Số trung tâm thương mại trong bán kính 1,5 km |
| `road_density_1500m` | `km/km²` | `+` | Mật độ đường bộ kết nối xe máy điện |
| `pop_catchment` | `người/1,5 km` | `+` | Quy mô dân số phục vụ quanh bến |
| `dist_to_cbd_km` | `km` | `−` | Cự ly đường thủy về lõi CBD (Quận 1) |
| `est_land_rent_vnd_m2` | `VNĐ/m²/tháng` | `−` | Giá thuê mặt bằng dự kiến |
| `erosion_safety` | `điểm an toàn (1–5)` | `+` | Mức kiên cố kè bờ (5 = rất an toàn) |

### 3.2. Nhóm biến hồi quy OLS cấp phường (`N = 28`)
| Biến | Đơn vị | Dấu hệ số `B` | Diễn giải kinh tế lượng |
| :--- | :---: | :---: | :--- |
| `pop_density_k_per_km2` (`X1`) | `nghìn người/km²` | `+0,5619` (`p < 0,001`) | Mật độ dân càng cao → nhu cầu TMĐT càng lớn. |
| `dist_to_hub_km` (`X2`) | `km` | `−6,0622` (`p = 0,002`) | Càng xa bến thủy → tiềm năng chuyển dịch càng giảm. |
| `land_rent_mil_vnd_m2` (`X3`) | `triệu VNĐ/m²/tháng` | `+17,4579` (`p = 0,190`) | Chưa có ý nghĩa thống kê ở mức 5% (giá đất tăng vừa phản ánh sức mua vừa là rào cản). |
| `road_ris_score` (`X4`) | `điểm (1–5)` | `+13,8095` (`p = 0,004`) | Đường bộ càng kẹt xe → động lực chuyển sang đường thủy càng cao. |
| `ecommerce_demand_index` (`Y`) | `điểm (0–100)` | Biến phụ thuộc | Chỉ số tổng hợp nhu cầu TMĐT cấp phường. |

---

## 4. Danh mục tệp kết quả xuất tự động (`outputs/tables/`)

| Tệp CSV | Nguồn sinh | Nội dung |
| :--- | :--- | :--- |
| `fuzzy_ahp_weights.csv` | `FuzzyAHPModel` | 15 chỉ số kèm **đơn vị đo**, trọng số nhóm/cục bộ/toàn cục, khoảng mờ và chú thích diễn giải |
| `fuzzy_ahp_consistency_tests.csv` | `FuzzyAHPModel` | Bằng chứng `λmax`, `CI`, `RI`, `CR_m` (Saaty) và `CR_g` (Gogus–Boucher) cho cả 6 ma trận |
| `fuzzy_ahp_monte_carlo_summary.csv` | `FuzzyAHPModel` | Kết quả mô phỏng Beta-PERT 2.000 lần lặp (mean, std, CI 95%, tỷ lệ CR hợp lệ) |
| `corridor_segment_scores.csv` | `SegmentEvaluator` | Điểm tiềm năng (0–1) và thứ hạng 3 tiểu đoạn sông |
| `topsis_criteria_weights.csv` | `TOPSISModel` | Truy xuất ánh xạ trọng số từ Fuzzy AHP sang 10 tiêu chí TOPSIS kèm đơn vị đo |
| `topsis_hub_rankings.csv` | `TOPSISModel` | Bảng xếp hạng 8 bến thủy ứng viên theo hệ số `CC` |
| `sensitivity_analysis_results.csv` | `SensitivityEngine` | Thứ hạng các bến qua 5 kịch bản chi phí – nhu cầu (±10%, ±20%) |
| `econometric_regression_results.csv` | `WardEconometricModel` | Hệ số hồi quy OLS kèm đơn vị đo, `t`, `p-value` và `VIF` |
| `ris_operational_simulation_comparison.csv` | `RISSimulationModel` | Đối chiếu chi tiết kịch bản 3.000 bưu kiện (đường bộ vs. đường thủy + RIS) |
| `ris_multiscenario_simulation.csv` | `RISSimulationModel` | So sánh 4 mức sản lượng: 1.000 / 2.000 / 3.000 / 5.000 bưu kiện |

---

## 5. Hướng dẫn chạy và tái lập kết quả

```powershell
# Chạy toàn bộ 7 giai đoạn mô hình, xuất CSV, biểu đồ 300 DPI và báo cáo Word
python run_full_pipeline.py
```

Tệp báo cáo Word sẽ được xuất tại `outputs/Bao_Cao_Chi_Tiet_Mo_Hinh_NCKH_Song_Sai_Gon.docx`.
