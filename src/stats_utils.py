from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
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


def compute_yearly_ci_band(
    df: pd.DataFrame,
    *,
    value_col: str,
    group_col: str | None = None,
    year_col: str = "year",
    confidence: float = 0.95,
) -> pd.DataFrame:
    """Compute yearly mean and 95% confidence interval across countries (optionally by group)."""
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
    """
    Fit an OLS trend on recent historical years and forecast forward with 95% prediction intervals.
    Returns (forecast_df, metrics_dict).
    """
    clean = (
        series_df[[year_col, value_col]]
        .dropna()
        .sort_values(year_col)
        .copy()
    )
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


def compute_loess_curve(
    x: pd.Series | np.ndarray,
    y: pd.Series | np.ndarray,
    *,
    frac: float = 0.45,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute a smooth LOESS curve over finite (x, y) pairs."""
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
    """Compute % missing values per (row_group_col x column), sorted by overall missing rate (seriation)."""
    available_cols = [c for c in columns if c in raw_df.columns]
    if raw_df.empty or not available_cols or row_group_col not in raw_df.columns:
        return pd.DataFrame()

    pct_missing = (
        raw_df.groupby(row_group_col, dropna=True)[available_cols]
        .apply(lambda g: g.isna().mean() * 100.0)
    )
    # Order columns by overall missingness descending (effect ordering / seriation)
    col_order = raw_df[available_cols].isna().mean().sort_values(ascending=False).index.tolist()
    return pct_missing[col_order].round(1)
