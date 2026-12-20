"""
Tầng 2 (Truy xuất & Kiểm định dữ liệu): Nạp dữ liệu bến ứng viên và đoạn sông.
Đọc từ data/raw/candidate_hubs_raw.csv và data/raw/river_corridor_raw.csv.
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


def load_candidate_hubs(file_path: Optional[Path] = None) -> pd.DataFrame:
    """Nạp và kiểm định dữ liệu 8 bến Micro-Hub ứng viên."""
    if file_path is None:
        file_path = RAW_DATA_DIR / "candidate_hubs_raw.csv"

    if not file_path.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp bến ứng viên: {file_path}")

    df = pd.read_csv(file_path, encoding="utf-8")
    required_cols = [
        "hub_id", "hub_name", "segment_id", "district",
        "lat", "lon", "nearest_bridge", "bridge_clearance_m",
        "river_depth_m", "dist_to_cbd_km", "est_land_rent_vnd_m2",
        "ris_readiness_score"
    ]
    validate_required_columns(df, required_cols, "candidate_hubs_raw.csv")
    validate_no_nulls(df, required_cols, "candidate_hubs_raw.csv")
    validate_numeric_ranges(
        df,
        {
            "lat": (10.5, 11.2),
            "lon": (106.4, 107.0),
            "bridge_clearance_m": (1.0, 30.0),
            "river_depth_m": (1.0, 30.0),
            "dist_to_cbd_km": (0.0, 50.0),
            "est_land_rent_vnd_m2": (10000.0, 5000000.0),
            "ris_readiness_score": (1.0, 5.0),
        },
        "candidate_hubs_raw.csv",
    )
    return df


def load_river_segments(file_path: Optional[Path] = None) -> pd.DataFrame:
    """Nạp và kiểm định dữ liệu 3 tiểu đoạn hành lang sông."""
    if file_path is None:
        file_path = RAW_DATA_DIR / "river_corridor_raw.csv"

    if not file_path.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp đoạn sông: {file_path}")

    df = pd.read_csv(file_path, encoding="utf-8")
    required_cols = [
        "segment_id", "segment_name", "start_point", "end_point",
        "length_km", "avg_depth_m", "num_bridges",
        "min_bridge_clearance_m", "role"
    ]
    validate_required_columns(df, required_cols, "river_corridor_raw.csv")
    validate_no_nulls(df, required_cols, "river_corridor_raw.csv")
    validate_numeric_ranges(
        df,
        {
            "length_km": (0.1, 50.0),
            "avg_depth_m": (1.0, 30.0),
            "num_bridges": (0.0, 20.0),
            "min_bridge_clearance_m": (1.0, 30.0),
        },
        "river_corridor_raw.csv",
    )
    return df
