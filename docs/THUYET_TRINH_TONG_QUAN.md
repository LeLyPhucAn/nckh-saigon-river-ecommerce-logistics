# Kịch Bản Thuyết Trình Tổng Quan Đề Tài (Markdown Slides)

**Đề tài:** *Đưa Dòng Sông vào Chuỗi Cung Ứng Thương Mại Điện Tử: Tiềm Năng Vận Tải Thủy tại Hành Lang Hiệp Bình Chánh – Trung Tâm TP.HCM*  
**Thời lượng gợi ý:** 8–12 phút thuyết trình + 5 phút hỏi đáp.

---

## Slide 1: Tên đề tài & Vấn đề đặt ra
- **Bối cảnh:** Lượng đơn TMĐT tại TP.HCM tăng mạnh, nhưng xe tải giao hàng từ kho phía Đông Bắc (Thủ Đức, Bình Dương) vào trung tâm phải dồn qua nút cổ chai **QL13 – Cầu Bình Triệu – Xô Viết Nghệ Tĩnh**.
- **Ý tưởng:** Tận dụng hành lang **sông Sài Gòn (14,2 km, cấp II–III)** để chuyển tải bưu kiện bằng **sà lan điện tích hợp RIS** về các trạm trung chuyển vi mô (**Micro-Hubs**) ven sông, sau đó giao chặng cuối bằng **xe máy điện (1,5 km)**.
- **Lời dẫn gợi ý:** *"Thay vì chỉ mở rộng đường bộ đang quá tải, nhóm đề xuất biến sông Sài Gòn thành tuyến logistics đô thị xanh có kiểm chứng định lượng."*

---

## Slide 2: Mục tiêu & Tính mới so với nghiên cứu gốc
So với **Fathoni et al. (2017)** *(sông Musi – Indonesia)*, đề tài nâng cấp 4 điểm cốt lõi:
1. **Đối tượng:** Chuyển từ hàng rời nông thôn → **bưu kiện TMĐT đô thị**.
2. **Đầu ra 2 tầng:** Không chỉ xếp hạng 3 đoạn sông mà còn chọn **bến tối ưu đặt Micro-Hub** (`HUB01`–`HUB08`).
3. **Kinh tế thực tiễn:** Bổ sung nhóm chi phí mặt bằng & vận hành (`FIN`: **29,47%**).
4. **Kiểm chứng khoa học:** Tích hợp **RIS**, **Fuzzy AHP**, kiểm định nhất quán kép (`CR_m`, `CR_g`), **Beta-PERT Monte Carlo**, **hồi quy OLS 28 phường** và **mô phỏng vận hành**.

---

## Slide 3: Cơ sở lý thuyết & Tài liệu tham khảo chính
- **Fathoni et al. (2017):** Khung 4 nhóm 12 chỉ số và vùng đệm sông 500 m – 1 km.
- **Peña, Zapata & Barrios (2019):** Chuẩn `RI` (Alonso & Lamata, 2006) & **mô phỏng Beta-PERT**.
- **Hagos et al. (2022):** Kết hợp **GIS + WLC** và mô hình cấp hành chính cơ sở.
- **Mazarakis et al. (2025):** Vùng đệm đa tầng & **phân tích độ nhạy** trọng số.
- **Janjevic & Ndiaye (2014); Rao et al. (2015); Hwang & Yoon (1981):** Mô hình sà lan đô thị, định vị trung tâm logistics và TOPSIS.
- **Chuẩn Việt Nam:** Hệ số điện lưới 2023 **0,6592 kg CO₂/kWh** (CV 1726/BĐKH-PTCBT) & IPCC **2,68 kg CO₂/lít diesel**.

---

## Slide 4: Kiến trúc hệ thống 5 tầng (Clean Architecture)
1. **Tầng 1 – Cấu hình & Đơn vị đo:** `config.py`, `units.py` *(mọi biến đều có đơn vị chuẩn)*.
2. **Tầng 2 – Nạp & Kiểm định dữ liệu:** `validation.py`, `data_loaders/` *(kiểm tra NaN, miền giá trị, tương hỗ ma trận)*.
3. **Tầng 3 – Mô hình định lượng:** `GIS` → `Fuzzy AHP` → `WLC` → `TOPSIS` → `Sensitivity` → `OLS` → `RIS`.
4. **Tầng 4 – Điều phối tự động:** `coordinator.py` / `run_full_pipeline.py` *(1 lệnh chạy trọn bộ 7 bước)*.
5. **Tầng 5 – Trực quan & Báo cáo:** 7 biểu đồ 300 DPI, bản đồ GIS, bảng CSV và báo cáo Word chuẩn hóa.

---

## Slide 5: Dữ liệu đầu vào & Đơn vị đo tiêu biểu
- **8 bến ứng viên (`candidate_hubs_raw.csv`):** Tĩnh không cầu (`m`), độ sâu luồng (`m`), cự ly CBD (`km`), giá thuê (`VNĐ/m²/tháng`), điểm RIS (`1–5`).
- **3 tiểu đoạn sông (`river_corridor_raw.csv`):** Chiều dài (`km`), độ sâu TB (`m`), số cầu, tĩnh không tối thiểu (`m`).
- **16 điểm POI (`notable_pois_raw.csv`):** Chung cư & TTTM trọng điểm theo tọa độ WGS84 (`EPSG:4326`), chiếu sang `EPSG:32648` để tạo vùng đệm **`500 m`** và **`1.500 m`**.
- **28 phường ven sông (`ward_socioeconomic_raw.csv`):** Mật độ dân (`nghìn người/km²`), cự ly bến (`km`), giá thuê (`triệu VNĐ/m²/tháng`), ùn tắc đường (`1–5`), nhu cầu TMĐT (`0–100`).

---

## Slide 6: Trọng số toàn cục Fuzzy AHP & Chứng minh khoa học
- **Phân bổ 5 nhóm:** `ECO` **31,14%** | `FIN` **29,47%** | `NAV` **19,95%** | `SOC_BEH` **11,71%** | `ENV` **7,74%**.
- **Top 3 chỉ số toàn cục:**
  1. `ECO1` – Mật độ dân cư & Chung cư: **16,16%** *(đơn vị: điểm / POI)*
  2. `FIN1` – Giá thuê mặt bằng ven sông: **15,30%** *(đơn vị: VNĐ/m²/tháng)*
  3. `NAV1` – Tĩnh không cầu & Độ sâu luồng: **10,35%** *(đơn vị: m)*
- **3 bằng chứng độ tin cậy:**
  - **Nhất quán Saaty (`CR_m`):** Cả 6/6 ma trận đạt `0,0123–0,0173 < 0,10`.
  - **Nhất quán mờ Gogus–Boucher (`CR_g`):** Đạt `0,0003–0,0074 < 0,10`.
  - **Monte Carlo Beta-PERT (2.000 mẫu):** **100,0%** mẫu hợp lệ (`CR < 0,10`); độ lệch chuẩn mỗi nhóm `< 1,6%`, thứ hạng `ECO > FIN > NAV > SOC_BEH > ENV` không đổi.

---

## Slide 7: Kết quả Giai đoạn 1 – Xếp hạng 3 tiểu đoạn sông (WLC)
1. **Hạng 1 – `SEG2` (Thảo Điền – Tân Cảng):** **`0,6869`** → Hành lang trung tâm ưu tiên số 1.
2. **Hạng 2 – `SEG3` (Ba Son – Bạch Đằng – Khánh Hội):** **`0,4598`** → Phân phối lõi CBD Quận 1–4.
3. **Hạng 3 – `SEG1` (Hiệp Bình Chánh – Thanh Đa):** **`0,4109`** → Cửa ngõ gom hàng phía Bắc.

*(Đơn vị điểm: thang chuẩn hóa tổng hợp `0–1`, càng gần 1 càng tiềm năng.)*

---

## Slide 8: Kết quả Giai đoạn 2 – Chọn trạm Micro-Hub (TOPSIS) & Độ nhạy
- **Top 3 vị trí tối ưu:**
  1. **`HUB06` – Bến Tân Cảng:** `CC = 0,6431` *(Trạm trung chuyển chính)*
  2. **`HUB05` – Bến Bình An:** `CC = 0,5901` *(Trạm hỗ trợ Thủ Thiêm)*
  3. **`HUB03` – Bến Thanh Đa:** `CC = 0,5707` *(Trạm khu vực trung gian)*
- **Phân tích độ nhạy (±10%, ±20% & OAT 10 tiêu chí):**
  - **`HUB06` giữ Hạng 1 ở 100,0% kịch bản**, chứng minh quyết định chọn bến rất vững chắc.

---

## Slide 9: Kết quả Giai đoạn 3 – Hồi quy kinh tế lượng 28 phường (OLS)
- **Mức độ phù hợp mô hình:** `R = 0,9602`, **`R² = 0,9221`**, `Adjusted R² = 0,9085`, `F = 68,018` (`p < 0,001`), mọi `VIF ≤ 4,17 < 5,0`.
- **Tác động có ý nghĩa thống kê:**
  - Mật độ dân số (`X1`): **+** (`B = +0,5619`, `p < 0,001`) → Dân đông kéo theo cầu TMĐT cao.
  - Cự ly ra bến (`X2`): **−** (`B = −6,0622`, `p = 0,002`) → Cách bến xa làm giảm tính hấp dẫn.
  - Mức ùn tắc đường bộ (`X4`): **+** (`B = +13,8095`, `p = 0,004`) → Đường càng kẹt càng có động lực chuyển sang sông.

---

## Slide 10: Kết quả Giai đoạn 4 – Mô phỏng vận hành RIS (3.000 bưu kiện)
So sánh tuyến **Hiệp Bình Chánh → Bến Tân Cảng (`HUB06`)**:

| Chỉ số | Đơn vị | Đường bộ (2 xe tải) | Đường thủy + RIS (1 sà lan điện) | Mức cải thiện |
| :--- | :---: | :---: | :---: | :---: |
| Cự ly | km | 11,5 | 8,2 | **−3,3 km (−28,7%)** |
| Thời gian giờ cao điểm | phút | 90,1 | 60,3 | **−29,8 phút (−33,0%)** |
| Chi phí đơn vị | VNĐ/kiện | 2.056 | 1.348 | **−708 VNĐ (−34,4%)** |
| Phát thải CO₂ | kg CO₂ | 8,63 | 5,04 | **−3,59 kg (−41,6%)** |

*(Khi mở rộng lên **5.000 kiện/chuyến**, tiết kiệm đạt **47,1%** thời gian, **38,7%** chi phí và **55,1%** CO₂.)*

---

## Slide 11: Kết luận & Kiến nghị thí điểm
- **Khả thi cả kỹ thuật – kinh tế – môi trường** trên hành lang sông Sài Gòn.
- **Đề xuất Sandbox:** Thí điểm sà lan điện chở bưu kiện ngoài giờ cao điểm/ban đêm, tận dụng hạ tầng **Bến Tân Cảng (`HUB06`)** và **Bến Bình An (`HUB05`)** tích hợp sạc xe máy điện và giám sát RIS.
- **Minh bạch mã nguồn:** Toàn bộ số liệu, kiểm định và biểu đồ có thể tái lập bằng `python run_full_pipeline.py`.

---

## Slide 12: Câu hỏi phản biện thường gặp (Q&A nhanh)
- **Hỏi:** *Sao tin được bộ trọng số Fuzzy AHP không phải cảm tính?*  
  **Trả lời:** Trọng số được kế thừa từ **Fathoni et al. (2017)**, kiểm định nhất quán kép (`CR_m = 0,0173`, `CR_g = 0,0074 < 0,10`), mô phỏng **Beta-PERT 2.000 mẫu** (`100%` đạt chuẩn, `std < 1,6%`) và kiểm tra **độ nhạy TOPSIS** (`HUB06` ổn định `100%`).
- **Hỏi:** *Vì sao CO₂ đường thủy giảm 41,6%?*  
  **Trả lời:** Sử dụng suất điện sà lan đô thị **`0,25 kWh/tấn·km`** + phụ tải RIS **`1,5 kWh/chuyến`** nhân hệ số lưới điện Việt Nam năm 2023 (**`0,6592 kg CO₂/kWh`**, CV 1726/BĐKH-PTCBT) thay vì tham số ước lượng cao cũ.
- **Hỏi:** *Sao giá thuê đất (`X3`) trong hồi quy OLS có `p = 0,19`?*  
  **Trả lời:** Đây là biến hai chiều (khu đắt tiền thì giàu nhu cầu TMĐT nhưng đồng thời làm tăng chi phí thuê bến), vì vậy `p > 0,05` là hợp lý về mặt kinh tế thực nghiệm; mô hình vẫn giữ `X3` để kiểm soát yếu tố chi phí.
