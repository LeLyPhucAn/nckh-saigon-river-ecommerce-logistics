"""
Tầng 1 (Cấu hình & Siêu dữ liệu): Từ điển đơn vị đo lường toàn hệ thống.
Đảm bảo mọi biến số, tiêu chí, bảng kết quả và báo cáo đều gắn đơn vị chuẩn.
"""

from typing import Dict

# Đơn vị đo và giải thích ngắn cho 15 chỉ số Fuzzy AHP
INDICATOR_METADATA: Dict[str, Dict[str, str]] = {
    "NAV1": {
        "name": "Tĩnh không cầu & Độ sâu luồng",
        "unit": "m",
        "note": "Tĩnh không tối thiểu cầu vượt sông và độ sâu luồng chạy tàu; càng cao càng dễ thông thuyền.",
    },
    "NAV2": {
        "name": "Mật độ cầu bến tiếp cận",
        "unit": "bến/km²",
        "note": "Số bến thủy khả dụng trên diện tích vùng đệm hành lang sông.",
    },
    "NAV3": {
        "name": "Hạ tầng số RIS & Viễn thông",
        "unit": "điểm (1–5)",
        "note": "Mức sẵn sàng AIS, thủy đồ điện tử ECDIS, NtS và phủ sóng 4G/5G (chuẩn PIANC).",
    },
    "ECO1": {
        "name": "Mật độ dân cư & Chung cư",
        "unit": "điểm (1–10) / POI",
        "note": "Quy mô nguồn cầu đơn hàng TMĐT từ chung cư, TTTM và dân cư trong vùng đệm.",
    },
    "ECO2": {
        "name": "Khoảng cách tới kho tổng",
        "unit": "km",
        "note": "Cự ly tiếp cận từ kho chia chọn cửa ngõ; càng ngắn càng tiết kiệm thời gian.",
    },
    "ECO3": {
        "name": "Kết nối mạng lưới đường bộ",
        "unit": "km/km²",
        "note": "Mật độ đường nhánh hỗ trợ giao chặng cuối bằng xe máy điện.",
    },
    "FIN1": {
        "name": "Giá thuê mặt bằng ven sông",
        "unit": "VNĐ/m²/tháng",
        "note": "Chi phí thuê mặt bằng làm trạm trung chuyển vi mô (CAPEX/thuê cố định).",
    },
    "FIN2": {
        "name": "Chi phí vận hành tàu điện/hybrid",
        "unit": "VNĐ/chuyến",
        "note": "Chi phí năng lượng, kíp lái và bảo dưỡng trên một lượt vận chuyển.",
    },
    "FIN3": {
        "name": "Chi phí bốc xếp tại Micro-Hub",
        "unit": "VNĐ/kiện",
        "note": "Chi phí trung chuyển roll-on/roll-off từ tàu sang xe máy điện.",
    },
    "ENV1": {
        "name": "Tiềm năng giảm phát thải CO₂",
        "unit": "kg CO₂/chuyến",
        "note": "Lượng khí nhà kính có thể cắt giảm so với xe tải diesel cùng tuyến.",
    },
    "ENV2": {
        "name": "Giảm tải điểm nóng ùn tắc",
        "unit": "điểm (1–5)",
        "note": "Mức độ giảm áp lực cho các nút giao QL13, cầu Bình Triệu, Hàng Xanh.",
    },
    "ENV3": {
        "name": "Rủi ro sạt lở & Sóng tàu",
        "unit": "điểm (1–5)",
        "note": "Cấp độ rủi ro bờ sông (với mô hình đoạn sông là rủi ro càng thấp càng tốt).",
    },
    "BEH1": {
        "name": "Thái độ ủng hộ logistics xanh",
        "unit": "điểm (1–5)",
        "note": "Mức độ đồng thuận của cộng đồng và chính quyền với giao hàng xanh.",
    },
    "BEH2": {
        "name": "Sẵn sàng chuyển đổi của 3PL/Shop",
        "unit": "điểm (1–5)",
        "note": "Khả năng thích ứng quy trình của đơn vị vận chuyển và nhà bán hàng.",
    },
    "SOC1": {
        "name": "Xung đột giao thông thủy & Rủi ro",
        "unit": "điểm (1–5)",
        "note": "Mức giao cắt với buýt sông, tàu du lịch và ghe chở hàng dân sinh.",
    },
}

# Đơn vị đo cho 10 tiêu chí thực nghiệm của thuật toán TOPSIS
TOPSIS_CRITERIA_UNITS: Dict[str, str] = {
    "bridge_clearance_m": "m",
    "river_depth_m": "m",
    "ris_readiness_score": "điểm (1–5)",
    "condos_1500m": "chung cư/1,5 km",
    "malls_1500m": "TTTM/1,5 km",
    "road_density_1500m": "km/km²",
    "pop_catchment": "người/1,5 km",
    "dist_to_cbd_km": "km",
    "est_land_rent_vnd_m2": "VNĐ/m²/tháng",
    "erosion_safety": "điểm an toàn (1–5)",
}

# Đơn vị đo cho các biến hồi quy OLS cấp phường
WARD_VARIABLE_UNITS: Dict[str, str] = {
    "pop_density_k_per_km2": "nghìn người/km²",
    "dist_to_hub_km": "km",
    "land_rent_mil_vnd_m2": "triệu VNĐ/m²/tháng",
    "road_ris_score": "điểm (1–5)",
    "ecommerce_demand_index": "điểm (0–100)",
}

# Tham số phát thải & năng lượng chuẩn có nguồn gốc minh bạch
EMISSION_FACTOR_DIESEL_KG_PER_L = 2.68      # kg CO₂/lít dầu diesel (IPCC 2006)
EMISSION_FACTOR_GRID_VN_2023 = 0.6592      # kg CO₂/kWh điện lưới VN năm 2023 (CV 1726/BĐKH-PTCBT)
DIESEL_PRICE_VND_PER_L = 21500.0           # VNĐ/lít (mức giá tham chiếu vùng 1)
ELECTRICITY_PRICE_VND_PER_KWH = 3200.0     # VNĐ/kWh (giá điện sản xuất/sạc thương mại)
