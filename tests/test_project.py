from __future__ import annotations

import unittest

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.charts import (
    build_ci_error_bar_chart,
    build_decoupling_bubble_loess,
    build_distribution_violin_box,
    build_emissions_timeseries_with_forecast,
    build_global_choropleth,
    build_missingness_by_income_bar,
    build_missingness_heatmap,
    build_renewables_slopegraph,
    build_top_countries_horizontal_bar,
)
from src.data_pipeline import MISSING_EDA_COLUMNS, build_owid_bundle
from src.stats_utils import (
    compute_group_ci,
    compute_loess_curve,
    compute_missingness_matrix,
    forecast_series_with_ci,
)
from src.theme import HSL_TOKENS, get_hsl_palette_table


class OWIDProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_owid_bundle(analysis_start_year=1990)

    def test_raw_dataset_exceeds_minimum_1000_rows(self) -> None:
        self.assertGreaterEqual(self.bundle.raw_full_row_count, 1000)
        self.assertGreaterEqual(len(self.bundle.raw_countries), 10000)
        self.assertGreaterEqual(len(self.bundle.clean_countries), 5000)

    def test_country_table_has_only_valid_iso3_codes(self) -> None:
        iso_series = self.bundle.clean_countries["iso_code"]
        self.assertTrue(iso_series.str.match(r"^[A-Z]{3}$").all())
        self.assertNotIn("World", self.bundle.clean_countries["country"].values)

    def test_hsl_palette_table_and_grayscale_conversion(self) -> None:
        table = get_hsl_palette_table()
        self.assertGreaterEqual(len(table), 5)
        for token in HSL_TOKENS.values():
            self.assertTrue(token.to_hex().startswith("#"))
            self.assertEqual(len(token.to_grayscale_hex()), 7)

    def test_compute_group_ci_and_forecast(self) -> None:
        ci_df = compute_group_ci(
            self.bundle.clean_countries[self.bundle.clean_countries["year"] == 2023],
            group_col="income_group",
            value_col="co2_per_capita",
        )
        self.assertGreaterEqual(len(ci_df), 4)
        self.assertTrue((ci_df["ci_high"] >= ci_df["mean"]).all())
        self.assertTrue((ci_df["mean"] >= ci_df["ci_low"]).all())

        forecast_df, metrics = forecast_series_with_ci(
            self.bundle.world_series[self.bundle.world_series["year"] >= 1990],
            horizon_years=10,
        )
        self.assertEqual(len(forecast_df), 11)
        self.assertTrue((forecast_df["pi_high"] >= forecast_df["forecast"]).all())
        self.assertTrue(np.isfinite(metrics["r2"]))

    def test_loess_and_missingness_matrix(self) -> None:
        x = np.linspace(1, 10, 40)
        y = np.log(x) + np.sin(x) * 0.1
        lx, ly = compute_loess_curve(x, y)
        self.assertEqual(len(lx), len(ly))
        self.assertGreater(len(lx), 10)

        mat = compute_missingness_matrix(
            self.bundle.raw_countries,
            columns=MISSING_EDA_COLUMNS,
            row_group_col="decade",
        )
        self.assertFalse(mat.empty)
        self.assertTrue(((mat >= 0.0) & (mat <= 100.0)).all().all())

    def test_all_plotly_charts_build_in_color_and_grayscale(self) -> None:
        clean = self.bundle.clean_countries
        raw = self.bundle.raw_countries
        mat = compute_missingness_matrix(raw, columns=MISSING_EDA_COLUMNS, row_group_col="decade")

        for gray in (False, True):
            self.assertIsInstance(
                build_global_choropleth(clean, year=2023, metric="co2_per_capita", focus_country="Vietnam", grayscale=gray),
                go.Figure,
            )
            self.assertIsInstance(
                build_top_countries_horizontal_bar(clean, year=2023, metric="co2", focus_country="Vietnam", grayscale=gray),
                go.Figure,
            )
            fig_ts, _ = build_emissions_timeseries_with_forecast(
                self.bundle.income_aggregates,
                self.bundle.world_series,
                year_range=(1990, 2023),
                grayscale=gray,
            )
            self.assertIsInstance(fig_ts, go.Figure)
            self.assertIsInstance(
                build_renewables_slopegraph(clean, start_year=2010, end_year=2023, focus_country="Vietnam", grayscale=gray),
                go.Figure,
            )
            self.assertIsInstance(
                build_distribution_violin_box(clean, year=2023, metric="co2_per_capita", grayscale=gray),
                go.Figure,
            )
            fig_ci, _ = build_ci_error_bar_chart(clean, year=2023, metric="co2_per_capita", grayscale=gray)
            self.assertIsInstance(fig_ci, go.Figure)
            self.assertIsInstance(
                build_decoupling_bubble_loess(clean, year=2022, focus_country="Vietnam", grayscale=gray),
                go.Figure,
            )
            self.assertIsInstance(build_missingness_heatmap(mat, grayscale=gray), go.Figure)
            self.assertIsInstance(
                build_missingness_by_income_bar(raw, columns=MISSING_EDA_COLUMNS, grayscale=gray),
                go.Figure,
            )


if __name__ == "__main__":
    unittest.main()
