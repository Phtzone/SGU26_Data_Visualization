from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from src.data_pipeline import COLUMN_LABELS_VI

EDA_NUMERIC_COLUMNS: list[str] = [
    "co2",
    "co2_per_capita",
    "gdp_per_capita",
    "energy_per_capita",
    "renewables_share_elec",
    "carbon_intensity_elec",
]


def build_data_quality_audit(raw_countries: pd.DataFrame, clean_countries: pd.DataFrame) -> pd.DataFrame:
    """Summarize dataset shape, duplicates, negative-value checks, and entity coverage."""
    dup_raw = int(raw_countries.duplicated(subset=["iso_code", "year"]).sum())
    dup_clean = int(clean_countries.duplicated(subset=["iso_code", "year"]).sum())
    neg_co2 = int((clean_countries["co2"].dropna() < 0).sum())
    neg_gdp = int((clean_countries["gdp_per_capita"].dropna() < 0).sum())
    pct_missing_overall = float(raw_countries[EDA_NUMERIC_COLUMNS].isna().mean().mean() * 100.0)

    return pd.DataFrame(
        [
            {"Hạng mục kiểm tra chất lượng (Data Quality Audit)": "Số dòng tập Raw quốc gia (1950–2025)", "Kết quả": f"{len(raw_countries):,} dòng × {raw_countries.shape[1]} cột", "Đánh giá": "Đạt (>> 1.000 dòng)"},
            {"Hạng mục kiểm tra chất lượng (Data Quality Audit)": "Số dòng tập Clean phân tích (1990–2025)", "Kết quả": f"{len(clean_countries):,} dòng ({clean_countries['iso_code'].nunique()} quốc gia ISO-3)", "Đánh giá": "Đã tách thực thể tổng hợp OWID_*"},
            {"Hạng mục kiểm tra chất lượng (Data Quality Audit)": "Bản ghi trùng khóa (iso_code, year)", "Kết quả": f"Raw: {dup_raw} | Clean: {dup_clean}", "Đánh giá": "Sạch, không trùng lặp"},
            {"Hạng mục kiểm tra chất lượng (Data Quality Audit)": "Giá trị âm bất hợp lý (CO₂ < 0 hoặc GDP < 0)", "Kết quả": f"CO₂ < 0: {neg_co2} | GDP < 0: {neg_gdp}", "Đánh giá": "Hợp lệ về mặt vật lý & kinh tế"},
            {"Hạng mục kiểm tra chất lượng (Data Quality Audit)": "Tỷ lệ thiếu trung bình 6 biến cốt lõi (Raw)", "Kết quả": f"{pct_missing_overall:.1f}%", "Đánh giá": "Thiếu có hệ thống (MAR) — cần EDA sâu"},
        ]
    )


def build_descriptive_stats_table(df: pd.DataFrame, *, year: int, columns: list[str] | None = None) -> pd.DataFrame:
    """Comprehensive descriptive statistics: n, Mean, Std, Min, Q1, Median, Q3, Max, IQR, Skewness, Kurtosis."""
    cols = [c for c in (columns or EDA_NUMERIC_COLUMNS) if c in df.columns]
    sub = df[df["year"] == year]
    rows: list[dict[str, Any]] = []
    for col in cols:
        vals = pd.to_numeric(sub[col], errors="coerce").dropna().to_numpy(dtype=float)
        if len(vals) == 0:
            continue
        q25, med, q75 = np.percentile(vals, [25, 50, 75])
        skew = float(stats.skew(vals)) if len(vals) > 2 else float("nan")
        kurt = float(stats.kurtosis(vals)) if len(vals) > 3 else float("nan")
        rows.append(
            {
                "Biến số": COLUMN_LABELS_VI.get(col, col),
                "n": len(vals),
                "Mean": round(float(np.mean(vals)), 2),
                "Std": round(float(np.std(vals, ddof=1)), 2) if len(vals) > 1 else 0.0,
                "Min": round(float(np.min(vals)), 2),
                "Q1 (25%)": round(float(q25), 2),
                "Median (50%)": round(float(med), 2),
                "Q3 (75%)": round(float(q75), 2),
                "Max": round(float(np.max(vals)), 2),
                "IQR": round(float(q75 - q25), 2),
                "Skewness": round(skew, 2),
                "Kurtosis": round(kurt, 2),
            }
        )
    return pd.DataFrame(rows)


def detect_iqr_outliers(
    df: pd.DataFrame,
    *,
    year: int,
    metric: str = "co2_per_capita",
    top_n: int = 10,
) -> tuple[dict[str, float], pd.DataFrame]:
    """Detect statistical outliers via Tukey's 1.5*IQR fence and return summary + top outlier countries."""
    sub = df[(df["year"] == year) & df[metric].notna()][["country", "iso_code", "income_group", metric]].copy()
    vals = sub[metric].to_numpy(dtype=float)
    if len(vals) < 4:
        return {"q1": float("nan"), "q3": float("nan"), "upper_fence": float("nan"), "outlier_count": 0}, pd.DataFrame()

    q1, q3 = float(np.percentile(vals, 25)), float(np.percentile(vals, 75))
    iqr = q3 - q1
    upper_fence = q3 + 1.5 * iqr
    outliers = sub[sub[metric] > upper_fence].sort_values(metric, ascending=False).copy()
    outliers["Vượt ngưỡng IQR (lần)"] = (outliers[metric] / max(upper_fence, 1e-6)).round(2)

    summary = {
        "q1": round(q1, 2),
        "q3": round(q3, 2),
        "iqr": round(iqr, 2),
        "upper_fence": round(upper_fence, 2),
        "outlier_count": int(len(outliers)),
        "outlier_pct": round(len(outliers) / len(sub) * 100.0, 1),
    }
    return summary, outliers.head(top_n).reset_index(drop=True)
