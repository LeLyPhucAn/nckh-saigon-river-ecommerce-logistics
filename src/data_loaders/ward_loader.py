"""
Tầng 2 (Truy xuất & Kiểm định dữ liệu): Nạp dữ liệu kinh tế - xã hội cấp phường.
Đọc và kiểm định dữ liệu 28 phường ven sông từ CSV.
"""

from pathlib import Path
from typing import Optional
import pandas as pd

from src.config import RAW_DATA_DIR
from src.validation import (
    validate_no_nulls,
    validate_numeric_ranges,
    validate_required_columns,
)


def load_ward_socioeconomic_data(
    file_path: Optional[Path] = None
) -> pd.DataFrame:
    """Nạp và kiểm định tập dữ liệu 28 phường ven sông Sài Gòn."""
    if file_path is None:
        file_path = RAW_DATA_DIR / "ward_socioeconomic_raw.csv"

    if not file_path.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp dữ liệu phường: {file_path}")

    df = pd.read_csv(file_path, encoding="utf-8")
    required_cols = [
        "ward_name", "district", "pop_density_k_per_km2",
        "dist_to_hub_km", "land_rent_mil_vnd_m2",
        "road_ris_score", "est_saving_pct"
    ]
    validate_required_columns(df, required_cols, "ward_socioeconomic_raw.csv")
    validate_no_nulls(df, required_cols, "ward_socioeconomic_raw.csv")
    validate_numeric_ranges(
        df,
        {
            "pop_density_k_per_km2": (0.1, 200.0),
            "dist_to_hub_km": (0.0, 30.0),
            "land_rent_mil_vnd_m2": (0.01, 50.0),
            "road_ris_score": (1.0, 5.0),
            "est_saving_pct": (0.0, 100.0),
        },
        "ward_socioeconomic_raw.csv",
    )

    if len(df) < 25:
        raise ValueError(f"Số lượng phường quá ít ({len(df)}), yêu cầu tối thiểu 25")

    return df
