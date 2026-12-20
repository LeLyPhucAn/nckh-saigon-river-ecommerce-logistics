"""
Tầng 3 (Mô hình mô phỏng): Đánh giá vận hành đường thủy tích hợp RIS.
So sánh tuyến Hiệp Bình Chánh (HUB01) -> Bến tối ưu TOPSIS (Bến Tân Cảng - HUB06)
trên 3 nhóm chỉ số: Thời gian (phút), Chi phí (VNĐ), Phát thải CO₂ (kg CO₂).
Chuẩn hóa toàn bộ tham số vật lý và hệ số phát thải Việt Nam năm 2023 (CV 1726/BĐKH-PTCBT).
"""

from dataclasses import dataclass
from math import ceil
from typing import Dict, List
import pandas as pd

from src.units import (
    DIESEL_PRICE_VND_PER_L,
    ELECTRICITY_PRICE_VND_PER_KWH,
    EMISSION_FACTOR_DIESEL_KG_PER_L,
    EMISSION_FACTOR_GRID_VN_2023,
)


@dataclass(frozen=True)
class RISParameters:
    """Bộ tham số định mức kỹ thuật có gắn đơn vị đo rõ ràng."""
    truck_capacity_parcels: int = 1500            # kiện/xe (xe tải nhẹ 1,5–2,5 tấn)
    road_speed_kmh: float = 13.5                  # km/h (tốc độ giờ cao điểm QL13)
    road_loading_min: float = 15.0                # phút (chờ & gom hàng tại kho)
    road_stop_per_truck_min: float = 12.0         # phút/xe (giao trả & kẹt nút giao)
    diesel_l_per_km: float = 0.14                 # lít/km (14 lít/100 km nội đô)
    road_labor_vnd_per_truck: float = 350000.0    # VNĐ/xe/chuyến
    road_handling_vnd_per_parcel: float = 1800.0  # VNĐ/kiện (bốc xếp kho lẻ)

    water_speed_kmh: float = 18.0                 # km/h (~9,7 hải lý/giờ)
    water_loading_min: float = 18.0               # phút (bốc xếp roll-on/roll-off)
    water_last_mile_min: float = 15.0             # phút (giao chặng cuối xe máy điện)
    barge_kwh_per_tkm: float = 0.25               # kWh/tấn.km (hàng bưu kiện nhẹ cồng kềnh)
    barge_aux_kwh_per_trip: float = 1.5           # kWh/chuyến (phụ tải chiếu sáng, RIS)
    water_crew_vnd_per_trip: float = 420000.0     # VNĐ/chuyến (kíp thuyền viên)
    water_rollon_vnd_per_parcel: float = 800.0    # VNĐ/kiện (bốc xếp tại Micro-Hub)
    water_ebike_vnd_per_parcel: float = 400.0     # VNĐ/kiện (xe máy điện bán kính 1,5 km)


@dataclass
class SimulationResult:
    """Đóng gói kết quả so sánh kịch bản mô phỏng vận hành."""
    comparison_df: pd.DataFrame
    metrics_raw: Dict[str, float]
    multi_scenario_df: pd.DataFrame


def _format_delta(road_val: float, water_val: float, unit: str, decimals: int = 1) -> str:
    """Định dạng chuỗi chênh lệch rõ ràng, tránh lỗi dấu kép (--)."""
    diff = water_val - road_val
    pct = (diff / road_val * 100.0) if road_val else 0.0
    sign = "+" if diff > 0 else ""
    return f"{sign}{diff:,.{decimals}f} {unit} ({sign}{pct:.1f}%)"


class RISSimulationModel:
    """Mô hình mô phỏng logistics đa phương thức đường thủy đô thị."""

    def __init__(
        self,
        total_parcels: int = 3000,
        cargo_ton: float = 3.0,
        destination_hub_name: str = "Bến Tân Cảng (HUB06)",
        water_distance_km: float = 8.2,
        road_distance_km: float = 11.5,
        params: RISParameters = RISParameters(),
    ) -> None:
        self.total_parcels = total_parcels
        self.cargo_ton = cargo_ton
        self.destination_hub_name = destination_hub_name
        self.water_distance_km = water_distance_km
        self.road_distance_km = road_distance_km
        self.params = params

    def calculate_single_scenario(self, parcels: int, tons: float) -> Dict[str, float]:
        """Tính các chỉ số thời gian, chi phí và phát thải cho một mức sản lượng."""
        p = self.params

        # 1. Đường bộ: xe tải nhẹ chạy dầu diesel
        num_trucks = max(1, ceil(parcels / p.truck_capacity_parcels))
        road_time_min = (
            (self.road_distance_km / p.road_speed_kmh) * 60.0
            + p.road_loading_min
            + p.road_stop_per_truck_min * num_trucks
        )
        diesel_liters = self.road_distance_km * num_trucks * p.diesel_l_per_km
        road_fuel_cost = diesel_liters * DIESEL_PRICE_VND_PER_L
        road_labor_cost = p.road_labor_vnd_per_truck * num_trucks
        road_handling_cost = parcels * p.road_handling_vnd_per_parcel
        road_total_cost = road_fuel_cost + road_labor_cost + road_handling_cost
        road_cost_parcel = road_total_cost / parcels
        road_co2_kg = diesel_liters * EMISSION_FACTOR_DIESEL_KG_PER_L

        # 2. Đường thủy: sà lan điện tích hợp RIS + xe máy điện chặng cuối
        water_time_min = (
            (self.water_distance_km / p.water_speed_kmh) * 60.0
            + p.water_loading_min
            + p.water_last_mile_min
        )
        elec_kwh = tons * self.water_distance_km * p.barge_kwh_per_tkm + p.barge_aux_kwh_per_trip
        water_energy_cost = elec_kwh * ELECTRICITY_PRICE_VND_PER_KWH
        water_handling_cost = parcels * (p.water_rollon_vnd_per_parcel + p.water_ebike_vnd_per_parcel)
        water_total_cost = water_energy_cost + p.water_crew_vnd_per_trip + water_handling_cost
        water_cost_parcel = water_total_cost / parcels
        water_co2_kg = elec_kwh * EMISSION_FACTOR_GRID_VN_2023

        return {
            "parcels": float(parcels),
            "tons": float(tons),
            "num_trucks": float(num_trucks),
            "diesel_liters": diesel_liters,
            "elec_kwh": elec_kwh,
            "road_time_min": road_time_min,
            "water_time_min": water_time_min,
            "time_saving_pct": ((road_time_min - water_time_min) / road_time_min) * 100.0,
            "road_cost_total": road_total_cost,
            "water_cost_total": water_total_cost,
            "road_cost_parcel": road_cost_parcel,
            "water_cost_parcel": water_cost_parcel,
            "cost_saving_pct": ((road_cost_parcel - water_cost_parcel) / road_cost_parcel) * 100.0,
            "road_co2": road_co2_kg,
            "water_co2": water_co2_kg,
            "co2_saving_pct": ((road_co2_kg - water_co2_kg) / road_co2_kg) * 100.0,
        }

    def simulate(self) -> SimulationResult:
        """Chạy mô phỏng cơ sở (3.000 kiện) và 4 kịch bản sản lượng."""
        base = self.calculate_single_scenario(self.total_parcels, self.cargo_ton)

        records: List[Dict[str, str]] = [
            {
                "Chỉ số so sánh": "Tuyến kết nối mô phỏng",
                "Đơn vị": "hành lang",
                "Đường bộ truyền thống (Xe tải nhẹ)": "Kho Hiệp Bình Chánh -> QL13 -> Tân Cảng",
                "Đường thủy tích hợp RIS (Tàu điện)": f"Bến Hiệp Bình Chánh -> {self.destination_hub_name}",
                "Hiệu quả chênh lệch": "Theo bến hạng 1 TOPSIS",
            },
            {
                "Chỉ số so sánh": "Tổng khối lượng bưu kiện",
                "Đơn vị": "kiện (tấn)",
                "Đường bộ truyền thống (Xe tải nhẹ)": f"{self.total_parcels:,} kiện ({self.cargo_ton:.1f} tấn)",
                "Đường thủy tích hợp RIS (Tàu điện)": f"{self.total_parcels:,} kiện ({self.cargo_ton:.1f} tấn)",
                "Hiệu quả chênh lệch": f"Cần {int(base['num_trucks'])} xe tải / 1 sà lan",
            },
            {
                "Chỉ số so sánh": "Khoảng cách hành trình",
                "Đơn vị": "km",
                "Đường bộ truyền thống (Xe tải nhẹ)": f"{self.road_distance_km:.1f} km",
                "Đường thủy tích hợp RIS (Tàu điện)": f"{self.water_distance_km:.1f} km",
                "Hiệu quả chênh lệch": _format_delta(self.road_distance_km, self.water_distance_km, "km", 1),
            },
            {
                "Chỉ số so sánh": "Thời gian giao hàng giờ cao điểm",
                "Đơn vị": "phút",
                "Đường bộ truyền thống (Xe tải nhẹ)": f"{base['road_time_min']:.1f} phút",
                "Đường thủy tích hợp RIS (Tàu điện)": f"{base['water_time_min']:.1f} phút",
                "Hiệu quả chênh lệch": _format_delta(base["road_time_min"], base["water_time_min"], "phút", 1),
            },
            {
                "Chỉ số so sánh": "Năng lượng tiêu thụ",
                "Đơn vị": "lít / kWh",
                "Đường bộ truyền thống (Xe tải nhẹ)": f"{base['diesel_liters']:.2f} lít diesel",
                "Đường thủy tích hợp RIS (Tàu điện)": f"{base['elec_kwh']:.2f} kWh điện",
                "Hiệu quả chênh lệch": "Chuyển đổi năng lượng sạch",
            },
            {
                "Chỉ số so sánh": "Tổng chi phí vận hành (OPEX)",
                "Đơn vị": "VNĐ",
                "Đường bộ truyền thống (Xe tải nhẹ)": f"{int(base['road_cost_total']):,} VNĐ",
                "Đường thủy tích hợp RIS (Tàu điện)": f"{int(base['water_cost_total']):,} VNĐ",
                "Hiệu quả chênh lệch": _format_delta(base["road_cost_total"], base["water_cost_total"], "VNĐ", 0),
            },
            {
                "Chỉ số so sánh": "Chi phí trên mỗi bưu kiện",
                "Đơn vị": "VNĐ/kiện",
                "Đường bộ truyền thống (Xe tải nhẹ)": f"{int(base['road_cost_parcel']):,} VNĐ",
                "Đường thủy tích hợp RIS (Tàu điện)": f"{int(base['water_cost_parcel']):,} VNĐ",
                "Hiệu quả chênh lệch": _format_delta(base["road_cost_parcel"], base["water_cost_parcel"], "VNĐ/kiện", 0),
            },
            {
                "Chỉ số so sánh": "Phát thải khí nhà kính (CO₂)",
                "Đơn vị": "kg CO₂",
                "Đường bộ truyền thống (Xe tải nhẹ)": f"{base['road_co2']:.2f} kg",
                "Đường thủy tích hợp RIS (Tàu điện)": f"{base['water_co2']:.2f} kg",
                "Hiệu quả chênh lệch": _format_delta(base["road_co2"], base["water_co2"], "kg CO₂", 2),
            },
        ]

        metrics = {
            "road_time_min": base["road_time_min"],
            "water_time_min": base["water_time_min"],
            "road_cost_parcel": base["road_cost_parcel"],
            "water_cost_parcel": base["water_cost_parcel"],
            "road_co2": base["road_co2"],
            "water_co2": base["water_co2"],
        }

        volume_scenarios = [
            (1000, 1.0, "Kịch bản 1: Thử nghiệm / Ngoài giờ cao điểm"),
            (2000, 2.0, "Kịch bản 2: Vận hành tiêu chuẩn thường nhật"),
            (3000, 3.0, "Kịch bản 3: Giờ cao điểm / Chiến dịch khuyến mãi"),
            (5000, 5.0, "Kịch bản 4: Mở rộng toàn diện (Mega Campaign)"),
        ]

        multi_records = []
        for p_count, t_count, sc_name in volume_scenarios:
            s = self.calculate_single_scenario(p_count, t_count)
            multi_records.append({
                "scenario_name": sc_name,
                "parcels": p_count,
                "cargo_tons": t_count,
                "num_trucks": int(s["num_trucks"]),
                "road_time_min": round(s["road_time_min"], 1),
                "water_time_min": round(s["water_time_min"], 1),
                "time_saving_pct": round(s["time_saving_pct"], 1),
                "road_cost_parcel_vnd": int(s["road_cost_parcel"]),
                "water_cost_parcel_vnd": int(s["water_cost_parcel"]),
                "cost_saving_pct": round(s["cost_saving_pct"], 1),
                "road_co2_kg": round(s["road_co2"], 2),
                "water_co2_kg": round(s["water_co2"], 2),
                "co2_saving_pct": round(s["co2_saving_pct"], 1),
            })

        return SimulationResult(
            comparison_df=pd.DataFrame(records),
            metrics_raw=metrics,
            multi_scenario_df=pd.DataFrame(multi_records),
        )
