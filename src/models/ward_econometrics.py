"""
Tầng 3 (Mô hình định lượng): Hồi quy kinh tế lượng OLS cấp phường (N = 28).
Sử dụng nghịch đảo giả (pinv) để tăng ổn định số học khi ma trận gần suy biến.
Bổ sung đơn vị đo cho từng biến và chú thích diễn giải ý nghĩa dấu hệ số.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional
import numpy as np
import pandas as pd
from scipy import stats

from src.config import SPSS_DIR
from src.data_loaders.ward_loader import load_ward_socioeconomic_data
from src.units import WARD_VARIABLE_UNITS
from src.validation import validate_no_nulls, validate_required_columns


@dataclass
class RegressionResult:
    """Đóng gói kết quả ước lượng hồi quy kinh tế lượng."""
    model_metrics: Dict[str, float]
    coefficients_df: pd.DataFrame
    processed_ward_df: pd.DataFrame
    spss_syntax_path: Path


class WardEconometricModel:
    """Mô hình hồi quy tuyến tính bội OLS cho 28 phường ven sông."""

    def __init__(self, raw_ward_df: Optional[pd.DataFrame] = None) -> None:
        self.ward_df = (
            raw_ward_df if raw_ward_df is not None
            else load_ward_socioeconomic_data()
        )

    def fit(self, random_seed: int = 42) -> RegressionResult:
        """Ước lượng hồi quy OLS và thực hiện kiểm định kinh tế lượng toàn diện."""
        _ = random_seed  # Giữ tham số tương thích ngược với pipeline cũ
        df = self.ward_df.copy()

        x_cols = [
            "pop_density_k_per_km2",
            "dist_to_hub_km",
            "land_rent_mil_vnd_m2",
            "road_ris_score",
        ]
        validate_required_columns(df, x_cols, "ward_socioeconomic_raw.csv")
        if "ecommerce_demand_index" in df.columns:
            df["demand_index_Y"] = df["ecommerce_demand_index"]
        elif "demand_index_Y" not in df.columns:
            raise ValueError(
                "Không tìm thấy biến phụ thuộc 'ecommerce_demand_index' trong dữ liệu phường."
            )
        validate_no_nulls(df, x_cols + ["demand_index_Y"], "ward_socioeconomic_raw.csv")

        X = df[x_cols].values.astype(float)
        y = df["demand_index_Y"].values.astype(float)
        n, p = len(y), X.shape[1]

        # 1. Ước lượng OLS ổn định số học bằng np.linalg.pinv
        X_des = np.column_stack([np.ones(n), X])
        xtx_inv = np.linalg.pinv(np.dot(X_des.T, X_des))
        beta = np.dot(xtx_inv, np.dot(X_des.T, y))

        y_pred = np.dot(X_des, beta)
        residuals = y - y_pred

        df_resid = n - p - 1
        rss = float(np.sum(residuals ** 2))
        tss = float(np.sum((y - np.mean(y)) ** 2))
        r2 = 1.0 - (rss / tss)
        adj_r2 = 1.0 - ((rss / df_resid) / (tss / (n - 1)))

        s2 = rss / df_resid
        se_beta = np.sqrt(np.maximum(0.0, s2 * np.diag(xtx_inv)))
        t_stats = beta / se_beta
        p_values = [
            float(2 * (1 - stats.t.cdf(np.abs(t), df=df_resid)))
            for t in t_stats
        ]

        f_stat = ((tss - rss) / p) / (rss / df_resid)
        f_pvalue = float(1.0 - stats.f.cdf(f_stat, p, df_resid))

        # 2. Kiểm định đa cộng tuyến bằng VIF (< 5.0 là đạt yêu cầu)
        vifs: List[str | float] = ["-"]
        for i in range(p):
            xi = X[:, i]
            other_x = np.delete(X, i, axis=1)
            other_des = np.column_stack([np.ones(n), other_x])
            b_aux, *_ = np.linalg.lstsq(other_des, xi, rcond=None)
            pred_aux = np.dot(other_des, b_aux)
            r2_aux = 1.0 - (
                np.sum((xi - pred_aux) ** 2) / np.sum((xi - np.mean(xi)) ** 2)
            )
            vif_val = 1.0 / (1.0 - r2_aux) if r2_aux < 0.99 else 100.0
            vifs.append(round(vif_val, 2))

        # 3. Hệ số Beta chuẩn hóa để so sánh mức độ tác động giữa các biến khác đơn vị
        y_std = np.std(y, ddof=1)
        std_betas: List[str | float] = ["-"]
        for i in range(p):
            x_std = np.std(X[:, i], ddof=1)
            std_betas.append(round(beta[i + 1] * (x_std / y_std), 4))

        # 4. Kiểm định tự tương quan phần dư Durbin-Watson
        dw_stat = float(np.sum(np.diff(residuals) ** 2) / rss)

        # 5. Kiểm định phương sai sai số thay đổi Breusch-Pagan (LM)
        u2 = residuals ** 2
        f_bp = u2 / np.mean(u2) - 1.0
        bp_pred = np.dot(X_des, np.dot(xtx_inv, np.dot(X_des.T, f_bp)))
        lm_stat = float(0.5 * np.sum(bp_pred ** 2))
        bp_pvalue = float(1.0 - stats.chi2.cdf(lm_stat, df=p))

        labels = [
            "(Hệ số chặn)",
            "Mật độ dân số (X1)",
            "Cự ly ra bến (X2)",
            "Giá thuê mặt bằng (X3)",
            "Mức độ ùn tắc đường bộ (X4)",
        ]
        units = [
            "điểm (0–100)",
            WARD_VARIABLE_UNITS["pop_density_k_per_km2"],
            WARD_VARIABLE_UNITS["dist_to_hub_km"],
            WARD_VARIABLE_UNITS["land_rent_mil_vnd_m2"],
            WARD_VARIABLE_UNITS["road_ris_score"],
        ]

        coeff_records = []
        for i, label in enumerate(labels):
            coeff_records.append({
                "Variable": label,
                "Unit": units[i],
                "B (Unstandardized)": round(float(beta[i]), 4),
                "Std. Error": round(float(se_beta[i]), 4),
                "Beta (Standardized)": std_betas[i],
                "t-Statistic": round(float(t_stats[i]), 3),
                "Sig. (p-value)": round(p_values[i], 4),
                "VIF": vifs[i],
            })

        model_metrics = {
            "R": round(float(np.sqrt(r2)), 4),
            "R_squared": round(r2, 4),
            "Adjusted_R_squared": round(adj_r2, 4),
            "Std_Error_Estimate": round(float(np.sqrt(s2)), 4),
            "F_Statistic": round(float(f_stat), 3),
            "Sig_F": round(f_pvalue, 6),
            "Durbin_Watson": round(dw_stat, 3),
            "Breusch_Pagan_LM": round(lm_stat, 3),
            "Breusch_Pagan_p": round(bp_pvalue, 4),
            "N_Observations": int(n),
        }

        # Xuất tệp cú pháp SPSS để đối chiếu độc lập
        SPSS_DIR.mkdir(parents=True, exist_ok=True)
        sps_path = SPSS_DIR / "regression_syntax.sps"
        ward_csv_path = SPSS_DIR / "spss_ward_data.csv"
        sps_content = f"""* Cu phap SPSS hoi quy kinh te luong {n} phuong ven song Sai Gon.
GET DATA /TYPE=TXT
  /FILE="{str(ward_csv_path).replace(chr(92), '/')}"
  /ENCODING='UTF8'
  /DELIMITERS=","
  /QUALIFIER='"'
  /ARRANGEMENT=DELIMITED
  /FIRSTCASE=2
  /VARIABLES=
  ward_name A50
  district A30
  pop_density_k_per_km2 F8.2
  dist_to_hub_km F8.2
  land_rent_mil_vnd_m2 F8.2
  road_ris_score F8.2
  ecommerce_demand_index F8.2
  demand_index_Y F8.2.
EXECUTE.

REGRESSION
  /MISSING LISTWISE
  /STATISTICS COEFF OUTS R ANOVA COLLIN TOL
  /CRITERIA=PIN(.05) POUT(.10)
  /NOORIGIN
  /DEPENDENT demand_index_Y
  /METHOD=ENTER pop_density_k_per_km2 dist_to_hub_km land_rent_mil_vnd_m2 road_ris_score
  /RESIDUALS DURBIN HISTOGRAM(ZRESID) NORMPROB(ZRESID).
"""
        with open(sps_path, "w", encoding="utf-8") as f:
            f.write(sps_content)

        return RegressionResult(
            model_metrics=model_metrics,
            coefficients_df=pd.DataFrame(coeff_records),
            processed_ward_df=df,
            spss_syntax_path=sps_path,
        )
