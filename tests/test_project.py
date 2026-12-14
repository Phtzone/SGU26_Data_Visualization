from __future__ import annotations

import unittest

import numpy as np
import plotly.graph_objects as go

from src.charts import (
    build_accessibility_3way_audit,
    build_annual_vs_cumulative_comparison,
    build_asean_small_multiples,
    build_ci_error_bar_chart,
    build_correlation_matrix_seriated,
    build_decoupling_bubble_loess,
    build_decoupling_trajectory,
    build_distribution_violin_box,
    build_eda_splom,
    build_emissions_timeseries_with_forecast,
    build_emitters_bump_chart,
    build_forecast_comparison_and_residuals,
    build_fuel_and_electricity_mix,
    build_global_choropleth,
    build_histogram_binwidth_sensitivity,
    build_kaya_identity_small_multiples,
    build_missingness_by_income_bar,
    build_missingness_heatmap,
    build_parallel_coordinates_multivariate,
    build_production_vs_consumption_co2,
    build_renewables_slopegraph,
    build_top_countries_horizontal_bar,
    build_univariate_eda_grid,
)
from src.eda_utils import (
    build_data_quality_audit,
    build_descriptive_stats_table,
    detect_iqr_outliers,
)
from src.data_pipeline import CORRELATION_COLUMNS, MISSING_EDA_COLUMNS, build_owid_bundle
from src.stats_utils import (
    bootstrap_group_ci,
    compare_forecast_models,
    compute_group_ci,
    compute_loess_curve,
    compute_missingness_matrix,
    compute_seriated_correlation_matrix,
    forecast_series_with_ci,
    run_income_group_hypothesis_tests,
)
from src.theme import HSL_TOKENS, INCOME_GROUP_ORDER, get_hsl_palette_table, simulate_color_vision


class OWIDProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_owid_bundle(analysis_start_year=1990)

    def test_raw_dataset_exceeds_minimum_1000_rows(self) -> None:
        self.assertGreaterEqual(self.bundle.raw_full_row_count, 1000)
        self.assertGreaterEqual(len(self.bundle.raw_countries), 10000)
        self.assertGreaterEqual(len(self.bundle.clean_countries), 5000)
        for col in ("consumption_co2", "energy_per_gdp", "co2_per_unit_energy"):
            self.assertIn(col, self.bundle.clean_countries.columns)

    def test_imputation_report_includes_ks_test(self) -> None:
        self.assertIn("KS-test p-value", self.bundle.imputation_report.columns)
        self.assertTrue((self.bundle.imputation_report["KS-test p-value"] > 0.05).all())

    def test_country_table_has_only_valid_iso3_codes(self) -> None:
        iso_series = self.bundle.clean_countries["iso_code"]
        self.assertTrue(iso_series.str.match(r"^[A-Z]{3}$").all())
        self.assertNotIn("World", self.bundle.clean_countries["country"].values)

    def test_hsl_palette_and_3way_vision_simulation(self) -> None:
        table = get_hsl_palette_table()
        self.assertGreaterEqual(len(table), 5)
        for token in HSL_TOKENS.values():
            base = token.to_hex("normal")
            self.assertEqual(len(simulate_color_vision(base, "deuteranopia")), 7)
            self.assertEqual(len(simulate_color_vision(base, "grayscale")), 7)

    def test_bootstrap_ci_and_hypothesis_tests(self) -> None:
        slice_2023 = self.bundle.clean_countries[
            (self.bundle.clean_countries["year"] == 2023)
            & self.bundle.clean_countries["income_group"].isin(INCOME_GROUP_ORDER)
        ]
        ci_df = compute_group_ci(slice_2023, group_col="income_group", value_col="co2_per_capita")
        self.assertEqual(len(ci_df), 4)

        boot_df = bootstrap_group_ci(slice_2023, group_col="income_group", value_col="co2_per_capita", n_boot=300)
        self.assertEqual(len(boot_df), 4)
        self.assertTrue((boot_df["median_ci_high"] >= boot_df["median_ci_low"]).all())

        kw, posthoc = run_income_group_hypothesis_tests(
            slice_2023, group_col="income_group", value_col="co2_per_capita", group_order=INCOME_GROUP_ORDER
        )
        self.assertLess(kw["kruskal_p"], 0.001)
        self.assertEqual(len(posthoc), 6)

    def test_forecast_comparison_and_seriated_correlation(self) -> None:
        forecast_df, metrics = forecast_series_with_ci(self.bundle.world_series[self.bundle.world_series["year"] >= 1990])
        self.assertEqual(len(forecast_df), 11)
        self.assertTrue(np.isfinite(metrics["r2"]))

        comp = compare_forecast_models(self.bundle.world_series, fit_start_year=2000, backtest_years=6, horizon_years=10)
        self.assertEqual(len(comp["comparison_table"]), 2)
        self.assertEqual(len(comp["quadratic"]["forecast_df"]), 11)

        corr = compute_seriated_correlation_matrix(
            self.bundle.clean_countries[self.bundle.clean_countries["year"] == 2022],
            columns=CORRELATION_COLUMNS,
        )
        self.assertGreaterEqual(corr.shape[0], 6)

    def test_loess_and_missingness_matrix(self) -> None:
        x = np.linspace(1, 10, 40)
        y = np.log(x) + np.sin(x) * 0.1
        lx, ly = compute_loess_curve(x, y)
        self.assertEqual(len(lx), len(ly))

        mat = compute_missingness_matrix(
            self.bundle.raw_countries,
            columns=MISSING_EDA_COLUMNS,
            row_group_col="decade",
        )
        self.assertFalse(mat.empty)
        self.assertTrue(((mat >= 0.0) & (mat <= 100.0)).all().all())

    def test_all_21_plotly_charts_build_cleanly(self) -> None:
        clean = self.bundle.clean_countries
        raw = self.bundle.raw_countries
        world = self.bundle.world_series
        mat = compute_missingness_matrix(raw, columns=MISSING_EDA_COLUMNS, row_group_col="decade")

        self.assertIsInstance(build_global_choropleth(clean, year=2023, metric="co2_per_capita", focus_country="Vietnam"), go.Figure)
        self.assertIsInstance(build_top_countries_horizontal_bar(clean, year=2023, metric="co2", focus_country="Vietnam"), go.Figure)
        fig_ts, _ = build_emissions_timeseries_with_forecast(self.bundle.income_aggregates, world, year_range=(1990, 2023))
        self.assertIsInstance(fig_ts, go.Figure)
        self.assertIsInstance(build_renewables_slopegraph(clean, start_year=2010, end_year=2023, focus_country="Vietnam"), go.Figure)
        self.assertIsInstance(build_distribution_violin_box(clean, year=2023, metric="co2_per_capita"), go.Figure)
        fig_ci, _ = build_ci_error_bar_chart(clean, year=2023, metric="co2_per_capita")
        self.assertIsInstance(fig_ci, go.Figure)
        self.assertIsInstance(build_decoupling_bubble_loess(clean, year=2022, focus_country="Vietnam"), go.Figure)
        self.assertIsInstance(build_missingness_heatmap(mat), go.Figure)
        self.assertIsInstance(build_missingness_by_income_bar(raw, columns=MISSING_EDA_COLUMNS), go.Figure)

        # 12 advanced charts (tested across normal + deuteranopia)
        self.assertIsInstance(build_annual_vs_cumulative_comparison(clean, year=2023, vision_mode="deuteranopia"), go.Figure)
        self.assertIsInstance(build_emitters_bump_chart(clean, start_year=1990, end_year=2023), go.Figure)
        self.assertIsInstance(build_production_vs_consumption_co2(clean), go.Figure)
        self.assertIsInstance(build_fuel_and_electricity_mix(clean, world, focus_country="Vietnam"), go.Figure)
        self.assertIsInstance(build_asean_small_multiples(clean, metric="co2_per_capita"), go.Figure)
        self.assertIsInstance(build_kaya_identity_small_multiples(clean, base_year=1995, end_year=2022), go.Figure)
        self.assertIsInstance(build_decoupling_trajectory(clean, start_year=1990, end_year=2022), go.Figure)
        self.assertIsInstance(build_parallel_coordinates_multivariate(clean, year=2022), go.Figure)
        self.assertIsInstance(build_correlation_matrix_seriated(clean, year=2022), go.Figure)
        self.assertIsInstance(build_histogram_binwidth_sensitivity(clean, year=2023), go.Figure)
        fig_fc, comp_tbl = build_forecast_comparison_and_residuals(world, fit_start_year=2000)
        self.assertIsInstance(fig_fc, go.Figure)
        self.assertEqual(len(comp_tbl), 2)
        self.assertIsInstance(build_accessibility_3way_audit(clean, year=2023), go.Figure)
        self.assertIsInstance(build_univariate_eda_grid(clean, year=2022), go.Figure)
        self.assertIsInstance(build_eda_splom(clean, year=2022), go.Figure)

    def test_eda_profiling_and_outliers(self) -> None:
        audit = build_data_quality_audit(self.bundle.raw_countries, self.bundle.clean_countries)
        self.assertGreaterEqual(len(audit), 5)
        desc = build_descriptive_stats_table(self.bundle.clean_countries, year=2022)
        self.assertEqual(len(desc), 6)
        self.assertIn("Skewness", desc.columns)
        summary, outliers = detect_iqr_outliers(self.bundle.clean_countries, year=2023, metric="co2_per_capita")
        self.assertGreater(summary["outlier_count"], 5)
        self.assertFalse(outliers.empty)


if __name__ == "__main__":
    unittest.main()
