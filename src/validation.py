"""
Tầng 2 (Kiểm soát chất lượng dữ liệu): Bộ kiểm định schema, giá trị khuyết và miền giá trị.
Giúp hệ thống dừng sớm với thông báo tiếng Việt rõ ràng khi dữ liệu đầu vào bất thường.
"""

from typing import Dict, Iterable, Sequence, Tuple
import numpy as np
import pandas as pd


def validate_required_columns(
    df: pd.DataFrame, required_cols: Sequence[str], dataset_name: str
) -> None:
    """Kiểm tra đầy đủ các cột bắt buộc trong bảng dữ liệu."""
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(
            f"[{dataset_name}] Thiếu cột bắt buộc: {', '.join(missing)}"
        )


def validate_no_nulls(
    df: pd.DataFrame, cols: Iterable[str], dataset_name: str
) -> None:
    """Kiểm tra không có giá trị rỗng (NaN/null) ở các cột quan trọng."""
    null_counts = df[list(cols)].isna().sum()
    bad = {col: int(cnt) for col, cnt in null_counts.items() if cnt > 0}
    if bad:
        detail = ", ".join(f"{k} ({v} ô)" for k, v in bad.items())
        raise ValueError(
            f"[{dataset_name}] Phát hiện dữ liệu khuyết (NaN): {detail}"
        )


def validate_numeric_ranges(
    df: pd.DataFrame,
    ranges: Dict[str, Tuple[float, float]],
    dataset_name: str,
) -> None:
    """Kiểm tra miền giá trị hợp lệ (min, max) cho các cột số."""
    for col, (low, high) in ranges.items():
        if col not in df.columns:
            continue
        series = pd.to_numeric(df[col], errors="coerce")
        if series.isna().any():
            raise ValueError(
                f"[{dataset_name}] Cột '{col}' chứa giá trị không phải số."
            )
        out_of_bounds = (series < low) | (series > high)
        if out_of_bounds.any():
            actual_min, actual_max = float(series.min()), float(series.max())
            raise ValueError(
                f"[{dataset_name}] Cột '{col}' vượt miền hợp lệ [{low}, {high}]: "
                f"thực tế [{actual_min:.3f}, {actual_max:.3f}]."
            )


def validate_square_positive_matrix(mat: np.ndarray, name: str) -> None:
    """Kiểm tra ma trận so sánh cặp phải vuông, dương và không có NaN/Inf."""
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError(f"[{name}] Ma trận phải có dạng vuông (n x n).")
    if not np.all(np.isfinite(mat)) or np.any(mat <= 0):
        raise ValueError(
            f"[{name}] Mọi phần tử trong ma trận phải hữu hạn và lớn hơn 0."
        )


def validate_weights_sum_to_one(
    weights: Dict[str, float], name: str, tol: float = 0.01
) -> None:
    """Đảm bảo tổng các trọng số luôn xấp xỉ 1.0 (100%)."""
    total = float(sum(weights.values()))
    if not np.isclose(total, 1.0, atol=tol):
        raise ValueError(
            f"[{name}] Tổng trọng số phải bằng 1.0 (hiện tại = {total:.4f})."
        )
