"""
Tầng 2 (Truy xuất & Kiểm định dữ liệu): Nạp dữ liệu POI đô thị.
Đọc danh mục chung cư cao tầng, TTTM, văn phòng từ CSV.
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


def load_notable_pois(file_path: Optional[Path] = None) -> pd.DataFrame:
    """Nạp và kiểm định danh mục các điểm POI đô thị phụ tải."""
    if file_path is None:
        file_path = RAW_DATA_DIR / "notable_pois_raw.csv"

    if not file_path.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp POI: {file_path}")

    df = pd.read_csv(file_path, encoding="utf-8")
    required_cols = ["name", "type", "lat", "lon", "segment_id"]
    validate_required_columns(df, required_cols, "notable_pois_raw.csv")
    validate_no_nulls(df, required_cols, "notable_pois_raw.csv")
    validate_numeric_ranges(
        df,
        {"lat": (10.5, 11.2), "lon": (106.4, 107.0)},
        "notable_pois_raw.csv",
    )
    return df
