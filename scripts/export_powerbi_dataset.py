from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from src.data_pipeline import (
    ASEAN_COUNTRIES,
    COLUMN_LABELS_VI,
    DECOUPLING_BENCHMARKS,
    MISSING_EDA_COLUMNS,
    build_owid_bundle,
)
from src.stats_utils import compare_forecast_models, compute_group_ci
from src.theme import INCOME_GROUP_ORDER

POWERBI_DATA_DIR = PROJECT_ROOT / "powerbi" / "data"


def export_powerbi_tables(output_dir: Path = POWERBI_DATA_DIR) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    bundle = build_owid_bundle(analysis_start_year=1990)
    clean = bundle.clean_countries
    raw = bundle.raw_countries
    world = bundle.world_series
    income_agg = bundle.income_aggregates

    # 1. dim_country.csv
    income_rank_map = {g: i + 1 for i, g in enumerate(INCOME_GROUP_ORDER)}
    dim_country = (
        clean[["iso_code", "country", "income_group"]]
        .drop_duplicates(subset=["iso_code"])
        .sort_values("country")
        .reset_index(drop=True)
    )
    dim_country["income_order"] = dim_country["income_group"].map(income_rank_map).fillna(99).astype(int)
    dim_country["is_asean"] = dim_country["country"].isin(ASEAN_COUNTRIES)
    dim_country["is_decoupling_benchmark"] = dim_country["country"].isin(DECOUPLING_BENCHMARKS)

    # 2. dim_year.csv (1950..2035 covering historical EDA + 10Y forecast)
    max_actual_year = int(clean["year"].max())
    all_years = list(range(1950, max_actual_year + 11))
    dim_year = pd.DataFrame(
        {
            "year": all_years,
            "decade": [f"{(y // 10) * 10}s" for y in all_years],
            "is_forecast_period": [y > max_actual_year for y in all_years],
        }
    )

    # 3. fact_country_emissions.csv (1990..latest)
    fact_cols = [
        "iso_code",
        "year",
        "population",
        "gdp",
        "gdp_per_capita",
        "co2",
        "co2_per_capita",
        "cumulative_co2",
        "consumption_co2",
        "consumption_co2_per_capita",
        "coal_co2",
        "oil_co2",
        "gas_co2",
        "cement_co2",
        "energy_per_gdp",
        "co2_per_unit_energy",
        "primary_energy_consumption",
        "energy_per_capita",
        "renewables_share_energy",
        "renewables_share_elec",
        "fossil_share_elec",
        "solar_share_elec",
        "wind_share_elec",
        "hydro_share_elec",
        "nuclear_share_elec",
        "carbon_intensity_elec",
    ]
    avail_fact = [c for c in fact_cols if c in clean.columns]
    fact_country = clean[avail_fact].copy()

    # 4. fact_income_forecast.csv (Actual 4 income groups + World + Quadratic/OLS 95% PI Forecast)
    inc_actual = income_agg[income_agg["year"] >= 1990][["income_group", "year", "co2", "co2_per_capita"]].copy()
    inc_actual["series_type"] = "Actual"
    inc_actual["pi_low"] = pd.NA
    inc_actual["pi_high"] = pd.NA

    world_actual = world[world["year"] >= 1990][["year", "co2", "co2_per_capita"]].copy()
    world_actual["income_group"] = "Toàn cầu (World)"
    world_actual["series_type"] = "Actual"
    world_actual["pi_low"] = pd.NA
    world_actual["pi_high"] = pd.NA

    comp = compare_forecast_models(world, fit_start_year=2000, backtest_years=6, horizon_years=10)
    quad_fc = comp["quadratic"]["forecast_df"].copy()
    quad_fc = quad_fc.rename(columns={"forecast": "co2"})
    quad_fc["income_group"] = "Toàn cầu (Dự báo Bậc 2 — 95% PI)"
    quad_fc["co2_per_capita"] = pd.NA
    quad_fc["series_type"] = "Forecast"

    fact_income_forecast = pd.concat(
        [
            inc_actual[["income_group", "year", "series_type", "co2", "co2_per_capita", "pi_low", "pi_high"]],
            world_actual[["income_group", "year", "series_type", "co2", "co2_per_capita", "pi_low", "pi_high"]],
            quad_fc[["income_group", "year", "series_type", "co2", "co2_per_capita", "pi_low", "pi_high"]],
        ],
        ignore_index=True,
    )

    # 5. fact_missingness.csv (Long format: decade x income_group x indicator for Matrix Heatmap)
    miss_rows: list[dict[str, object]] = []
    avail_miss = [c for c in MISSING_EDA_COLUMNS if c in raw.columns]
    for (decade, grp), sub in raw.groupby(["decade", "income_group"], dropna=True):
        n_rows = len(sub)
        for col in avail_miss:
            miss_rows.append(
                {
                    "decade": decade,
                    "income_group": grp,
                    "indicator": col,
                    "indicator_vi": COLUMN_LABELS_VI.get(col, col),
                    "missing_pct": round(float(sub[col].isna().mean() * 100.0), 2),
                    "missing_count": int(sub[col].isna().sum()),
                    "total_rows": n_rows,
                }
            )
    fact_missingness = pd.DataFrame(miss_rows)

    # 6. fact_group_ci_stats.csv (Precomputed 95% CI per year & income_group for Power BI Error Bars)
    ci_frames: list[pd.DataFrame] = []
    for yr in sorted(clean["year"].dropna().unique()):
        sub_yr = clean[(clean["year"] == yr) & clean["income_group"].isin(INCOME_GROUP_ORDER)]
        ci_yr = compute_group_ci(sub_yr, group_col="income_group", value_col="co2_per_capita", confidence=0.95)
        if not ci_yr.empty:
            ci_yr["year"] = int(yr)
            ci_frames.append(ci_yr)
    fact_group_ci = pd.concat(ci_frames, ignore_index=True) if ci_frames else pd.DataFrame()

    tables = {
        "dim_country.csv": dim_country,
        "dim_year.csv": dim_year,
        "fact_country_emissions.csv": fact_country,
        "fact_income_forecast.csv": fact_income_forecast,
        "fact_missingness.csv": fact_missingness,
        "fact_group_ci_stats.csv": fact_group_ci,
    }

    written: dict[str, Path] = {}
    for fname, df in tables.items():
        path = output_dir / fname
        # UTF-8 with BOM so Power BI Desktop reads Vietnamese diacritics cleanly out of the box
        df.to_csv(path, index=False, encoding="utf-8-sig")
        written[fname] = path
        print(f"[OK] {fname:30s} -> {len(df):6,} rows × {df.shape[1]} cols")
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Star Schema CSV tables for Power BI Desktop.")
    parser.add_argument("--output-dir", type=Path, default=POWERBI_DATA_DIR)
    args = parser.parse_args()
    export_powerbi_tables(output_dir=args.output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
