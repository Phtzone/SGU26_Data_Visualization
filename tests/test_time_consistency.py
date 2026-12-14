import unittest
from dataclasses import replace

import pandas as pd

from src.analysis_context import (
    resolve_analysis_period, resolve_common_year, story_data, story_changes, vi,
)
from src.charts import build_asean_small_multiples, build_emissions_timeseries_with_forecast
from src.data_pipeline import ASEAN_COUNTRIES, build_owid_bundle


class PeriodTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = build_owid_bundle()
        cls.df = cls.bundle.clean_countries

    def test_latest(self):
        for metric, year in zip(("co2_per_capita", "renewables_share_elec", "gdp_per_capita"),
                                (2025, 2024, 2022)):
            self.assertEqual(resolve_analysis_period(self.df, metric).year, year)

    def test_fallback_notice(self):
        ctx = resolve_analysis_period(self.df, "renewables_share_elec", 2025)
        self.assertEqual(ctx.year, 2024)
        for year in ("2024", "2025"):
            self.assertIn(year, ctx.notice)

    def test_sparse_history_preserved(self):
        ctx = resolve_analysis_period(self.df, "renewables_share_elec", 1995)
        self.assertEqual((ctx.year, ctx.observed), (1995, 81))
        self.assertTrue(ctx.notice)

    def test_insufficient_codes(self):
        with self.assertRaises(ValueError):
            resolve_analysis_period(self.df.head(20), "co2_per_capita")

    def test_common_endpoint(self):
        self.assertEqual(resolve_common_year(self.df, ["renewables_share_elec", "co2"],
                                             2024, ASEAN_COUNTRIES), 2024)

    def test_no_common_endpoint(self):
        with self.assertRaises(ValueError):
            resolve_common_year(self.df, ["co2"], 2024, ["Vietnam", "unknown"])

    def test_comparison_units(self):
        table = story_changes(story_data(self.bundle))
        for country, values in [("Việt Nam", (11.08, 153.55)), ("Thế giới", (12.21, 15.97))]:
            for actual, expected in zip(table.loc[country], values):
                self.assertAlmostEqual(actual, expected, delta=.01)

    def test_invalid_endpoint(self):
        for value in [0, float("nan")]:
            df = self.df.copy()
            df.loc[df.iso_code.eq("VNM") & df.year.eq(2010), "co2"] = value
            with self.assertRaises(ValueError):
                story_data(replace(self.bundle, clean_countries=df))

    def test_formatting(self):
        self.assertEqual(vi(None), "N/A")
        self.assertEqual(vi(1050.01), "1.050,01")

    def test_asean_periods(self):
        for metric, end in [("co2_per_capita", 2025), ("renewables_share_elec", 2024)]:
            fig = build_asean_small_multiples(self.df, metric=metric)
            self.assertTrue(all(max(t.x) == end for t in fig.data))
            self.assertIn(str(end), fig.layout.title.text)

    def test_gap(self):
        df = self.df[~(self.df.country.eq("Vietnam") & self.df.year.eq(2015))]
        fig = build_asean_small_multiples(df)
        trace = next(t for t in fig.data if t.name == "Vietnam")
        self.assertTrue(pd.isna(trace.y[list(trace.x).index(2015)]))
        self.assertFalse(trace.connectgaps)

    def test_one_year(self):
        fig, _ = build_emissions_timeseries_with_forecast(
            self.bundle.income_aggregates, self.bundle.world_series, year_range=(2014, 2014))
        self.assertTrue(all("markers" in t.mode and list(t.x) == [2014] for t in fig.data))
