"""Annual world CO₂ series. Expanding-window validation, equal weights by horizon."""
from functools import lru_cache
from typing import TypedDict

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm


class ForecastResult(TypedDict):
    selected: str
    comparison_table: pd.DataFrame
    validation: pd.DataFrame
    fit_df: pd.DataFrame
    naive: dict
    linear: dict
    quadratic: dict


def compare_forecast_models(series_df, *, year_col="year", value_col="co2", fit_start_year=2000,
                            backtest_years=6, horizon_years=10, alpha=0.05) -> ForecastResult:
    data = series_df.loc[series_df[year_col] >= fit_start_year, [year_col, value_col]].dropna().sort_values(year_col)
    if len(data) < 10 + max(3, backtest_years) or not data[year_col].diff().dropna().eq(1).all():
        raise ValueError("Cần chuỗi năm liên tục và đủ 10 năm huấn luyện trước kỳ kiểm tra")
    if min(horizon_years, backtest_years) < 1 or not np.isfinite(data).all().all():
        raise ValueError("Kiểm tra thời hạn và giá trị đầu vào")
    return _fit(tuple(data[year_col]), tuple(data[value_col]), year_col, value_col,
                backtest_years, horizon_years, alpha)


@lru_cache(maxsize=16)
def _fit(years, values, year_col, value_col, backtest, horizon, alpha):
    y = np.asarray(values, float)
    n = len(y)
    x = np.arange(n + horizon)
    result = {"fit_df": pd.DataFrame({year_col: years, value_col: values})}
    rows, scores, diagnostics = [], {}, []
    for degree, key in enumerate(("naive", "linear", "quadratic")):
        label = ["Giữ nguyên", "Tuyến tính", "Bậc hai"][degree]
        X = np.vander(x, degree + 1, increasing=True)
        errors = {h: [] for h in sorted({1, 3, backtest})}
        for end in range(10, n):
            coef = np.linalg.lstsq(X[:end], y[:end], rcond=None)[0]
            for h, err in errors.items():
                target = end + h - 1
                if target < n:
                    pred = X[target] @ coef if degree else y[end - 1]
                    err.append((pred - y[target], y[target]))
        summary = []
        for h, pairs in errors.items():
            e, actual = np.asarray(pairs).T
            mask = actual != 0
            stats = [abs(e).mean(), np.sqrt((e**2).mean()),
                     100 * abs(e[mask] / actual[mask]).mean() if mask.any() else np.nan]
            summary.append(stats)
            diagnostics.append([label, h, len(e), *stats])
        mae, rmse, mape = np.mean(summary, axis=0)
        scores[key] = mae
        if degree:
            model = sm.OLS(y, X[:n]).fit()
            frame = model.get_prediction(X[n:]).summary_frame(alpha=alpha)
            pred, low, high = (frame[c].to_numpy() for c in ("mean", "obs_ci_lower", "obs_ci_upper"))
            fitted, r2 = model.fittedvalues, model.rsquared
        else:
            fitted = np.r_[np.nan, y[:-1]]
            pred = np.repeat(y[-1], horizon)
            half = norm.ppf(1-alpha/2) * np.sqrt(np.mean(np.diff(y)**2) * np.arange(1, horizon+1))
            low, high = pred-half, pred+half
            r2 = 1 - np.sum(np.diff(y)**2) / max(np.sum((y[1:] - y[1:].mean())**2), 1e-12)
        residuals = y - fitted
        result[key] = dict(label=label, fitted=fitted, residuals=residuals, r2=r2,
                           forecast_df=pd.DataFrame({year_col: years[-1]+np.arange(1,horizon+1),
                                                     "forecast":pred, "pi_low":low, "pi_high":high}))
        rows.append([label, mae, rmse, mape, pd.Series(residuals).autocorr(), pred[-1]])
    selected = next(key for key, score in scores.items() if score <= min(scores.values()) * 1.01)
    cols = ["MAE (Mt)", "RMSE (Mt)", "MAPE (%)"]
    result["selected"] = selected
    result["comparison_table"] = pd.DataFrame(rows, columns=["Mô hình", *cols, "ACF(1)", f"{years[-1]+horizon} (Mt)"]).round(3)
    result["comparison_table"]["Chọn"] = [k == selected for k in scores]
    result["validation"] = pd.DataFrame(diagnostics, columns=["Mô hình", "Kỳ hạn", "Số lượt", *cols])
    return result


def forecast_series_with_ci(series_df, **kwargs):
    result = compare_forecast_models(series_df, **kwargs)
    best = result[result["selected"]]
    return best["forecast_df"].copy(), {"r2": best["r2"], "model": best["label"]}
