from __future__ import annotations

from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform
import statsmodels.api as sm


def compute_group_ci(
    df: pd.DataFrame,
    *,
    group_col: str,
    value_col: str,
    confidence: float = 0.95,
) -> pd.DataFrame:
    """Compute sample size, mean, median, IQR, and t-based confidence interval per group."""
    records: list[dict[str, object]] = []
    if df.empty or group_col not in df.columns or value_col not in df.columns:
        return pd.DataFrame(
            columns=[group_col, "n", "mean", "median", "std", "iqr", "ci_low", "ci_high", "ci_half_width"]
        )

    for group_val, subset in df.groupby(group_col, dropna=True):
        values = pd.to_numeric(subset[value_col], errors="coerce").dropna().to_numpy(dtype=float)
        n = len(values)
        if n == 0:
            continue
        mean = float(np.mean(values))
        median = float(np.median(values))
        q75, q25 = np.percentile(values, [75, 25])
        iqr = float(q75 - q25)
        std = float(np.std(values, ddof=1)) if n > 1 else 0.0
        if n > 1 and std > 0:
            se = std / np.sqrt(n)
            t_crit = float(stats.t.ppf((1.0 + confidence) / 2.0, df=n - 1))
            half_width = t_crit * se
        else:
            half_width = 0.0
        records.append(
            {
                group_col: group_val,
                "n": n,
                "mean": mean,
                "median": median,
                "std": std,
                "iqr": iqr,
                "ci_low": max(0.0, mean - half_width),
                "ci_high": mean + half_width,
                "ci_half_width": half_width,
            }
        )

    return pd.DataFrame(records)


def bootstrap_group_ci(
    df: pd.DataFrame,
    *,
    group_col: str,
    value_col: str,
    n_boot: int = 2000,
    confidence: float = 0.95,
    seed: int = 42,
) -> pd.DataFrame:
    """Non-parametric Bootstrap 95% CI for both Mean and Median (robust to right-skewed emissions)."""
    rng = np.random.default_rng(seed)
    alpha = (1.0 - confidence) / 2.0
    rows: list[dict[str, object]] = []
    for grp, subset in df.groupby(group_col, dropna=True):
        vals = pd.to_numeric(subset[value_col], errors="coerce").dropna().to_numpy(dtype=float)
        n = len(vals)
        if n == 0:
            continue
        samples = rng.choice(vals, size=(n_boot, n), replace=True)
        boot_means = samples.mean(axis=1)
        boot_medians = np.median(samples, axis=1)
        rows.append(
            {
                group_col: grp,
                "n": n,
                "mean": float(np.mean(vals)),
                "mean_ci_low": float(np.quantile(boot_means, alpha)),
                "mean_ci_high": float(np.quantile(boot_means, 1.0 - alpha)),
                "median": float(np.median(vals)),
                "median_ci_low": float(np.quantile(boot_medians, alpha)),
                "median_ci_high": float(np.quantile(boot_medians, 1.0 - alpha)),
            }
        )
    return pd.DataFrame(rows)


def run_income_group_hypothesis_tests(
    df: pd.DataFrame,
    *,
    group_col: str,
    value_col: str,
    group_order: list[str],
) -> tuple[dict[str, float], pd.DataFrame]:
    """
    Run Kruskal-Wallis H-test across all income groups + pairwise Mann-Whitney U post-hoc tests
    with Bonferroni correction.
    """
    group_arrays: dict[str, np.ndarray] = {}
    for g in group_order:
        vals = pd.to_numeric(df.loc[df[group_col] == g, value_col], errors="coerce").dropna().to_numpy(dtype=float)
        if len(vals) >= 3:
            group_arrays[g] = vals

    if len(group_arrays) < 2:
        return {"kruskal_h": float("nan"), "kruskal_p": float("nan")}, pd.DataFrame()

    kw_stat, kw_p = stats.kruskal(*group_arrays.values())
    pairs = list(combinations(group_arrays.keys(), 2))
    n_pairs = len(pairs)

    posthoc_rows: list[dict[str, Any]] = []
    for g1, g2 in pairs:
        u_stat, p_raw = stats.mannwhitneyu(group_arrays[g1], group_arrays[g2], alternative="two-sided")
        p_adj = min(1.0, float(p_raw) * n_pairs)
        med1, med2 = float(np.median(group_arrays[g1])), float(np.median(group_arrays[g2]))
        posthoc_rows.append(
            {
                "Nhóm A": g1.split(" (")[0],
                "Nhóm B": g2.split(" (")[0],
                "Trung vị A": round(med1, 2),
                "Trung vị B": round(med2, 2),
                "Tỷ lệ A / B": round(med1 / med2, 2) if med2 > 0 else float("nan"),
                "Mann-Whitney U": round(float(u_stat), 1),
                "p-value (Bonferroni)": f"{p_adj:.2e}" if p_adj < 0.001 else f"{p_adj:.4f}",
                "Ý nghĩa (α=0.05)": "Có ý nghĩa thống kê" if p_adj < 0.05 else "Không khác biệt rõ",
            }
        )

    return {"kruskal_h": float(kw_stat), "kruskal_p": float(kw_p)}, pd.DataFrame(posthoc_rows)


def compute_yearly_ci_band(
    df: pd.DataFrame,
    *,
    value_col: str,
    group_col: str | None = None,
    year_col: str = "year",
    confidence: float = 0.95,
) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()

    group_keys = [year_col] if group_col is None else [group_col, year_col]
    rows: list[dict[str, object]] = []
    for keys, subset in df.groupby(group_keys, dropna=True):
        vals = pd.to_numeric(subset[value_col], errors="coerce").dropna().to_numpy(dtype=float)
        n = len(vals)
        if n == 0:
            continue
        mean = float(np.mean(vals))
        std = float(np.std(vals, ddof=1)) if n > 1 else 0.0
        half = (
            float(stats.t.ppf((1.0 + confidence) / 2.0, df=n - 1)) * (std / np.sqrt(n))
            if n > 1 and std > 0
            else 0.0
        )
        entry: dict[str, object] = {
            "n": n,
            "mean": mean,
            "ci_low": max(0.0, mean - half),
            "ci_high": mean + half,
        }
        if group_col is None:
            entry[year_col] = keys
        else:
            entry[group_col], entry[year_col] = keys
        rows.append(entry)

    out = pd.DataFrame(rows)
    return out.sort_values(group_keys).reset_index(drop=True) if not out.empty else out


def forecast_series_with_ci(
    series_df: pd.DataFrame,
    *,
    year_col: str = "year",
    value_col: str = "co2",
    fit_start_year: int = 2000,
    horizon_years: int = 10,
    alpha: float = 0.05,
) -> tuple[pd.DataFrame, dict[str, float]]:
    clean = series_df[[year_col, value_col]].dropna().sort_values(year_col).copy()
    fit_df = clean[clean[year_col] >= fit_start_year]
    if len(fit_df) < 5:
        fit_df = clean
    if len(fit_df) < 3:
        return pd.DataFrame(columns=[year_col, "forecast", "pi_low", "pi_high"]), {
            "r2": float("nan"),
            "rmse": float("nan"),
            "slope_per_year": float("nan"),
        }

    x_hist = fit_df[year_col].to_numpy(dtype=float)
    y_hist = fit_df[value_col].to_numpy(dtype=float)
    X_hist = sm.add_constant(x_hist)
    model = sm.OLS(y_hist, X_hist).fit()

    last_year = int(clean[year_col].max())
    future_years = np.arange(last_year, last_year + horizon_years + 1, dtype=float)
    X_future = sm.add_constant(future_years)
    pred_summary = model.get_prediction(X_future).summary_frame(alpha=alpha)

    forecast_df = pd.DataFrame(
        {
            year_col: future_years.astype(int),
            "forecast": np.maximum(0.0, pred_summary["mean"].to_numpy(dtype=float)),
            "pi_low": np.maximum(0.0, pred_summary["obs_ci_lower"].to_numpy(dtype=float)),
            "pi_high": np.maximum(0.0, pred_summary["obs_ci_upper"].to_numpy(dtype=float)),
        }
    )

    rmse = float(np.sqrt(np.mean(model.resid**2)))
    metrics = {
        "r2": float(model.rsquared),
        "rmse": rmse,
        "slope_per_year": float(model.params[1]),
    }
    return forecast_df, metrics


def compare_forecast_models(
    series_df: pd.DataFrame,
    *,
    year_col: str = "year",
    value_col: str = "co2",
    fit_start_year: int = 2000,
    backtest_years: int = 6,
    horizon_years: int = 10,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """
    Compare OLS Linear vs Quadratic (Damped/Curved) trend models:
    - Backtest on the last `backtest_years` observations (MAE, RMSE, MAPE)
    - Fit on full [fit_start_year..latest] for residuals & 95% PI forecast
    """
    clean = series_df[[year_col, value_col]].dropna().sort_values(year_col).copy()
    fit_df = clean[clean[year_col] >= fit_start_year].reset_index(drop=True)
    t0 = float(fit_df[year_col].min())
    t_all = fit_df[year_col].to_numpy(dtype=float) - t0
    y_all = fit_df[value_col].to_numpy(dtype=float)

    split_idx = max(6, len(fit_df) - backtest_years)
    t_tr, y_tr = t_all[:split_idx], y_all[:split_idx]
    t_te, y_te = t_all[split_idx:], y_all[split_idx:]

    def design_matrix(t_vec: np.ndarray, degree: int) -> np.ndarray:
        cols = [np.ones_like(t_vec), t_vec]
        if degree == 2:
            cols.append(t_vec**2)
        return np.column_stack(cols)

    last_year = int(fit_df[year_col].max())
    future_years = np.arange(last_year, last_year + horizon_years + 1, dtype=float)
    t_fut = future_years - t0

    results: dict[str, Any] = {"fit_df": fit_df, "backtest_start_year": int(fit_df[year_col].iloc[split_idx])}
    metrics_rows: list[dict[str, Any]] = []

    for label, degree in [("OLS Tuyến tính (Linear)", 1), ("Xu hướng Bậc 2 (Quadratic)", 2)]:
        bt_model = sm.OLS(y_tr, design_matrix(t_tr, degree)).fit()
        bt_pred = bt_model.predict(design_matrix(t_te, degree))
        bt_mae = float(np.mean(np.abs(y_te - bt_pred)))
        bt_rmse = float(np.sqrt(np.mean((y_te - bt_pred) ** 2)))
        bt_mape = float(np.mean(np.abs((y_te - bt_pred) / np.maximum(y_te, 1e-6))) * 100.0)

        full_model = sm.OLS(y_all, design_matrix(t_all, degree)).fit()
        pred_frame = full_model.get_prediction(design_matrix(t_fut, degree)).summary_frame(alpha=alpha)

        key = "linear" if degree == 1 else "quadratic"
        results[key] = {
            "label": label,
            "fitted": full_model.fittedvalues,
            "residuals": full_model.resid,
            "forecast_df": pd.DataFrame(
                {
                    year_col: future_years.astype(int),
                    "forecast": np.maximum(0.0, pred_frame["mean"].to_numpy(dtype=float)),
                    "pi_low": np.maximum(0.0, pred_frame["obs_ci_lower"].to_numpy(dtype=float)),
                    "pi_high": np.maximum(0.0, pred_frame["obs_ci_upper"].to_numpy(dtype=float)),
                }
            ),
        }
        metrics_rows.append(
            {
                "Mô hình": label,
                "R² (In-sample)": round(float(full_model.rsquared), 4),
                "AIC": round(float(full_model.aic), 1),
                f"Backtest MAE ({backtest_years} năm, Mt)": round(bt_mae, 1),
                f"Backtest RMSE ({backtest_years} năm, Mt)": round(bt_rmse, 1),
                f"Backtest MAPE (%)": round(bt_mape, 2),
                f"Dự báo {int(future_years[-1])} (Mt)": round(float(pred_frame["mean"].iloc[-1]), 1),
            }
        )

    results["comparison_table"] = pd.DataFrame(metrics_rows)
    return results


def compute_loess_curve(
    x: pd.Series | np.ndarray,
    y: pd.Series | np.ndarray,
    *,
    frac: float = 0.45,
) -> tuple[np.ndarray, np.ndarray]:
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    mask = np.isfinite(x_arr) & np.isfinite(y_arr)
    x_valid, y_valid = x_arr[mask], y_arr[mask]
    if len(x_valid) < 8:
        order = np.argsort(x_valid)
        return x_valid[order], y_valid[order]

    smoothed = sm.nonparametric.lowess(y_valid, x_valid, frac=frac, return_sorted=True)
    return smoothed[:, 0], smoothed[:, 1]


def compute_missingness_matrix(
    raw_df: pd.DataFrame,
    *,
    columns: list[str],
    row_group_col: str = "decade",
) -> pd.DataFrame:
    available_cols = [c for c in columns if c in raw_df.columns]
    if raw_df.empty or not available_cols or row_group_col not in raw_df.columns:
        return pd.DataFrame()

    pct_missing = (
        raw_df.groupby(row_group_col, dropna=True)[available_cols]
        .apply(lambda g: g.isna().mean() * 100.0)
    )
    col_order = raw_df[available_cols].isna().mean().sort_values(ascending=False).index.tolist()
    return pct_missing[col_order].round(1)


def compute_seriated_correlation_matrix(
    df: pd.DataFrame,
    *,
    columns: list[str],
    method: str = "spearman",
) -> pd.DataFrame:
    """Compute Spearman correlation matrix and reorder rows/columns via hierarchical clustering (Seriation)."""
    avail = [c for c in columns if c in df.columns]
    if len(avail) < 2:
        return pd.DataFrame()
    corr = df[avail].corr(method=method).fillna(0.0)
    corr_mat = corr.to_numpy(dtype=float, copy=True)
    np.fill_diagonal(corr_mat, 1.0)
    corr = pd.DataFrame(corr_mat, index=avail, columns=avail)
    if len(avail) >= 3:
        dist = np.clip(1.0 - np.abs(corr_mat), 0.0, 2.0)
        np.fill_diagonal(dist, 0.0)
        order = leaves_list(linkage(squareform(dist), method="average"))
        ordered_cols = [avail[i] for i in order]
        corr = corr.loc[ordered_cols, ordered_cols]
    return corr.round(2)
