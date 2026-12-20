"""
Tầng 3 (Mô hình định lượng): Triangular Fuzzy AHP (TFN-AHP).
- Tính trọng số mờ theo phương pháp trung bình nhân Buckley (1985).
- Khử mờ theo trọng tâm diện tích COA: w = (l + m + u) / 3.
- Chứng minh độ tin cậy trọng số qua 3 kiểm định chuẩn quốc tế:
  1) Kiểm định nhất quán Saaty (CR = CI / RI < 0,10; bảng RI Alonso & Lamata, 2006).
  2) Kiểm định nhất quán mờ Gogus & Boucher (1998): CR_m (giá trị giữa) & CR_g (cận l, u).
  3) Mô phỏng Monte Carlo Beta-PERT (Peña et al., 2019) kiểm chứng độ ổn định trọng số.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from src.data_loaders.ahp_matrix_loader import load_ahp_matrices
from src.units import INDICATOR_METADATA
from src.validation import (
    validate_square_positive_matrix,
    validate_weights_sum_to_one,
)

# Chỉ số ngẫu nhiên Saaty (RI) chuẩn hóa theo Alonso & Lamata (2006)
SAATY_RI: Dict[int, float] = {
    1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12,
    6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49,
    11: 1.51, 12: 1.48, 13: 1.56, 14: 1.57, 15: 1.5834,
}


@dataclass
class AHPResult:
    """Đóng gói kết quả và bằng chứng kiểm định của mô hình Fuzzy AHP."""
    group_weights: Dict[str, float]
    group_fuzzy_weights: Dict[str, Tuple[float, float, float]]
    group_cr: float
    subcriteria_weights: Dict[str, Dict[str, float]]
    subcriteria_fuzzy_weights: Dict[str, Dict[str, Tuple[float, float, float]]]
    subcriteria_cr: Dict[str, float]
    global_weights_df: pd.DataFrame
    consistency_proof_df: pd.DataFrame
    is_consistent: bool
    monte_carlo_summary: Dict[str, float]


class FuzzyAHPModel:
    """Mô hình tính và chứng minh trọng số toàn cục Triangular Fuzzy AHP."""

    def __init__(
        self,
        ahp_matrices: Optional[dict] = None,
        mc_iterations: int = 2000,
        random_seed: int = 42,
    ) -> None:
        self.matrices = (
            ahp_matrices if ahp_matrices is not None else load_ahp_matrices()
        )
        self.mc_iterations = mc_iterations
        self.random_seed = random_seed

    @staticmethod
    def crisp_to_tfn(val: float) -> np.ndarray:
        """Chuyển giá trị Saaty sang số mờ tam giác (l, m, u)."""
        if np.isclose(val, 1.0):
            return np.array([1.0, 1.0, 1.0])
        if val > 1.0:
            return np.array([max(1.0, val - 1.0), val, min(9.0, val + 1.0)])
        recip = 1.0 / val
        lower = 1.0 / min(9.0, recip + 1.0)
        mid = val
        upper = 1.0 / max(1.0, recip - 1.0)
        return np.array([lower, mid, upper])

    @staticmethod
    def _saaty_consistency(matrix: np.ndarray, weights: np.ndarray) -> Tuple[float, float, float]:
        """Tính lambda_max, CI và CR cho một ma trận tương hỗ dương."""
        n = matrix.shape[0]
        if n <= 2:
            return float(n), 0.0, 0.0
        weighted_sum = np.dot(matrix, weights)
        lambda_max = float(np.mean(weighted_sum / weights))
        ci = max(0.0, (lambda_max - n) / (n - 1))
        ri = SAATY_RI.get(n, 1.45)
        cr = ci / ri if ri > 0 else 0.0
        return lambda_max, ci, cr

    @classmethod
    def calculate_fuzzy_priority_vector(
        cls, crisp_matrix: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray, float, bool]:
        """Tính trọng số mờ Buckley (1985), khử mờ COA và kiểm định CR."""
        validate_square_positive_matrix(crisp_matrix, "FuzzyAHP")
        n = crisp_matrix.shape[0]

        fuzzy_mat = np.zeros((n, n, 3))
        for i in range(n):
            for j in range(n):
                fuzzy_mat[i, j] = cls.crisp_to_tfn(crisp_matrix[i, j])

        # Trung bình nhân mờ theo từng hàng
        geom_l = np.prod(fuzzy_mat[:, :, 0], axis=1) ** (1.0 / n)
        geom_m = np.prod(fuzzy_mat[:, :, 1], axis=1) ** (1.0 / n)
        geom_u = np.prod(fuzzy_mat[:, :, 2], axis=1) ** (1.0 / n)

        fuzzy_weights = np.column_stack([
            geom_l / float(np.sum(geom_u)),
            geom_m / float(np.sum(geom_m)),
            geom_u / float(np.sum(geom_l)),
        ])

        # Khử mờ bằng tâm diện tích (COA) và chuẩn hóa tổng = 1
        crisp_weights = np.mean(fuzzy_weights, axis=1)
        normalized_weights = crisp_weights / np.sum(crisp_weights)

        _, _, cr = cls._saaty_consistency(crisp_matrix, normalized_weights)
        return normalized_weights, fuzzy_weights, cr, cr < 0.10

    @classmethod
    def compute_consistency_proof_row(
        cls, matrix_name: str, crisp_matrix: np.ndarray, weights: np.ndarray
    ) -> Dict[str, object]:
        """
        Tạo dòng bằng chứng kiểm định nhất quán đầy đủ cho một ma trận:
        - CR Saaty (trên ma trận giá trị giữa m_ij)
        - CR_g Gogus & Boucher (1998) trên ma trận trung bình nhân cận sqrt(l_ij * u_ij)
        """
        n = crisp_matrix.shape[0]
        lambda_max, ci, cr_m = cls._saaty_consistency(crisp_matrix, weights)
        ri = SAATY_RI.get(n, 1.45)

        # Ma trận trung bình nhân hai cận g_ij = sqrt(l_ij * u_ij)
        g_mat = np.ones((n, n))
        for i in range(n):
            for j in range(n):
                tfn = cls.crisp_to_tfn(crisp_matrix[i, j])
                g_mat[i, j] = np.sqrt(tfn[0] * tfn[2])

        g_row = np.prod(g_mat, axis=1) ** (1.0 / n)
        g_weights = g_row / np.sum(g_row)
        _, _, cr_g = cls._saaty_consistency(g_mat, g_weights)

        return {
            "matrix_name": matrix_name,
            "size_n": n,
            "lambda_max": round(lambda_max, 4),
            "CI": round(ci, 4),
            "RI": round(ri, 4),
            "CR_m": round(cr_m, 4),
            "CR_g": round(cr_g, 4),
            "status": "Đạt (CR < 0.10)" if (cr_m < 0.10 and cr_g < 0.10) else "Cần rà soát",
        }

    def _run_beta_pert_monte_carlo(
        self, crisp_matrix: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, float]:
        """
        Mô phỏng Monte Carlo phân phối Beta-PERT (Peña et al., 2019) trên tam giác trên
        của ma trận nhóm để chứng minh trọng số ổn định trước sai số chuyên gia.
        Trả về: (mean_w, std_w, ci95_half, valid_cr_ratio).
        """
        rng = np.random.default_rng(self.random_seed)
        n = crisp_matrix.shape[0]
        accepted_weights: List[np.ndarray] = []

        for _ in range(self.mc_iterations):
            sample = np.ones((n, n))
            for i in range(n):
                for j in range(i + 1, n):
                    a, b, c = self.crisp_to_tfn(crisp_matrix[i, j])
                    if np.isclose(a, c):
                        val = b
                    else:
                        # Tham số Beta-PERT chuẩn: mu = (a + 4b + c) / 6
                        mu = (a + 4.0 * b + c) / 6.0
                        alpha1 = 1.0 + 4.0 * (mu - a) / (c - a)
                        alpha2 = 1.0 + 4.0 * (c - mu) / (c - a)
                        val = a + rng.beta(alpha1, alpha2) * (c - a)
                    sample[i, j] = val
                    sample[j, i] = 1.0 / val

            geom = np.prod(sample, axis=1) ** (1.0 / n)
            w = geom / np.sum(geom)
            _, _, cr = self._saaty_consistency(sample, w)
            if cr < 0.10:
                accepted_weights.append(w)

        valid_ratio = len(accepted_weights) / max(1, self.mc_iterations)
        arr = np.array(accepted_weights) if accepted_weights else np.zeros((1, n))
        mean_w = np.mean(arr, axis=0)
        std_w = np.std(arr, axis=0, ddof=1) if len(arr) > 1 else np.zeros(n)
        ci95 = 1.96 * std_w
        return mean_w, std_w, ci95, valid_ratio

    def fit(self) -> AHPResult:
        """Tính trọng số toàn cục và xuất đầy đủ bằng chứng kiểm định."""
        m_group = self.matrices["group_matrix"]
        w_group, fw_group, cr_group, cons_g = self.calculate_fuzzy_priority_vector(m_group)
        if not cons_g:
            raise ValueError(f"Ma trận nhóm không nhất quán: CR = {cr_group:.4f} >= 0.10")

        group_labels = self.matrices["group_labels"]
        group_weights = {label: float(w_group[i]) for i, label in enumerate(group_labels)}
        group_fuzzy_weights = {
            label: (float(fw_group[i, 0]), float(fw_group[i, 1]), float(fw_group[i, 2]))
            for i, label in enumerate(group_labels)
        }

        proof_rows = [
            self.compute_consistency_proof_row("Nhóm tiêu chí (5x5)", m_group, w_group)
        ]

        # Mô phỏng độ ổn định Monte Carlo Beta-PERT cho ma trận nhóm
        mc_mean, mc_std, mc_ci95, mc_valid_ratio = self._run_beta_pert_monte_carlo(m_group)
        mc_summary: Dict[str, float] = {
            "iterations": float(self.mc_iterations),
            "valid_cr_pct": round(mc_valid_ratio * 100.0, 2),
        }
        for i, label in enumerate(group_labels):
            mc_summary[f"{label}_mean"] = round(float(mc_mean[i]), 4)
            mc_summary[f"{label}_std"] = round(float(mc_std[i]), 4)
            mc_summary[f"{label}_ci95"] = round(float(mc_ci95[i]), 4)

        # Trọng số cục bộ 5 nhóm tiêu chí con
        sub_weights: Dict[str, Dict[str, float]] = {}
        sub_fuzzy_weights: Dict[str, Dict[str, Tuple[float, float, float]]] = {}
        sub_cr: Dict[str, float] = {}
        all_consistent = cons_g

        for g_key, m_sub in self.matrices["sub_matrices"].items():
            w_sub, fw_sub, cr_s, cons_s = self.calculate_fuzzy_priority_vector(m_sub)
            if not cons_s:
                raise ValueError(
                    f"Ma trận nhóm {g_key} không nhất quán: CR = {cr_s:.4f} >= 0.10"
                )
            labels = self.matrices["sub_labels"][g_key]
            sub_weights[g_key] = {labels[i]: float(w_sub[i]) for i in range(len(labels))}
            sub_fuzzy_weights[g_key] = {
                labels[i]: (float(fw_sub[i, 0]), float(fw_sub[i, 1]), float(fw_sub[i, 2]))
                for i in range(len(labels))
            }
            sub_cr[g_key] = cr_s
            all_consistent = all_consistent and cons_s
            proof_rows.append(
                self.compute_consistency_proof_row(f"Tiêu chí con {g_key} (3x3)", m_sub, w_sub)
            )

        # Tổng hợp trọng số toàn cục: W_global = W_group * W_local
        indicators_def: List[Tuple[str, str, str]] = [
            ("NAV1", "NAV", "+"), ("NAV2", "NAV", "+"), ("NAV3", "NAV", "+"),
            ("ECO1", "ECO", "+"), ("ECO2", "ECO", "-"), ("ECO3", "ECO", "+"),
            ("FIN1", "FIN", "-"), ("FIN2", "FIN", "-"), ("FIN3", "FIN", "-"),
            ("ENV1", "ENV", "+"), ("ENV2", "ENV", "+"), ("ENV3", "ENV", "-"),
            ("BEH1", "SOC_BEH", "+"), ("BEH2", "SOC_BEH", "+"), ("SOC1", "SOC_BEH", "-"),
        ]

        records = []
        for code, grp, direction in indicators_def:
            meta = INDICATOR_METADATA[code]
            local_w = sub_weights[grp][code]
            grp_w = group_weights[grp]
            gw = grp_w * local_w
            fw_local = sub_fuzzy_weights[grp][code]
            fw_grp = group_fuzzy_weights[grp]
            records.append({
                "indicator_code": code,
                "indicator_name": meta["name"],
                "unit": meta["unit"],
                "group_code": grp,
                "direction": direction,
                "group_weight": round(grp_w, 4),
                "local_weight": round(local_w, 4),
                "global_weight": round(gw, 4),
                "global_weight_pct": round(gw * 100.0, 2),
                "fuzzy_l": round(fw_local[0] * fw_grp[0], 4),
                "fuzzy_m": round(fw_local[1] * fw_grp[1], 4),
                "fuzzy_u": round(fw_local[2] * fw_grp[2], 4),
                "interpretation": meta["note"],
            })

        df_global = pd.DataFrame(records)
        df_global["global_weight"] = (
            df_global["global_weight"] / df_global["global_weight"].sum()
        ).round(4)
        df_global["global_weight_pct"] = (df_global["global_weight"] * 100.0).round(2)

        validate_weights_sum_to_one(
            dict(zip(df_global["indicator_code"], df_global["global_weight"])),
            "Trọng số toàn cục Fuzzy AHP",
        )

        return AHPResult(
            group_weights=group_weights,
            group_fuzzy_weights=group_fuzzy_weights,
            group_cr=cr_group,
            subcriteria_weights=sub_weights,
            subcriteria_fuzzy_weights=sub_fuzzy_weights,
            subcriteria_cr=sub_cr,
            global_weights_df=df_global,
            consistency_proof_df=pd.DataFrame(proof_rows),
            is_consistent=all_consistent,
            monte_carlo_summary=mc_summary,
        )
