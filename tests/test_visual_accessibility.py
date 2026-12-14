import re
import unittest

import pandas as pd

from src.charts import (build_emitters_bump_chart, build_emissions_timeseries_with_forecast,
                        build_forecast_comparison_and_residuals)
from src.data_pipeline import build_owid_bundle
from src.theme import color_hex


class VisualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = build_owid_bundle()

    def forecast(self, **options):
        return build_emissions_timeseries_with_forecast(
            self.bundle.income_aggregates, self.bundle.world_series, **options)[0]

    def assert_neutral(self, fig):
        payload = fig.to_plotly_json()
        payload["layout"].pop("template", None)
        colors = re.findall(r"#[0-9a-fA-F]{6}|rgba?\([0-9., ]+\)", str(payload))
        self.assertGreater(len(colors), 5)
        for token in colors:
            if token.startswith("#"):
                values = re.findall("..", token[1:].lower())
            else:
                values = token.split("(")[1][:-1].replace(" ", "").split(",")[:3]
            self.assertEqual(len(set(values)), 1, token)

    def test_forecast_grayscale(self):
        self.assert_neutral(self.forecast(vision_mode="grayscale"))

    def test_residuals_grayscale(self):
        chart, _ = build_forecast_comparison_and_residuals(self.bundle.world_series, grayscale=True)
        self.assert_neutral(chart)

    def test_legacy_switch(self):
        self.assertEqual(self.forecast(grayscale=True).data[-1].line.color,
                         self.forecast(vision_mode="grayscale").data[-1].line.color)

    def test_deuteranopia(self):
        chart = self.forecast(vision_mode="deuteranopia")
        self.assertEqual(chart.data[-1].line.color, color_hex("accent_primary", vision_mode="deuteranopia"))
        self.assertNotEqual(chart.data[-1].line.color, self.forecast().data[-1].line.color)
        self.assertEqual(chart.data[-1].line.dash, "dash")

    def rank(self, values):
        df = pd.DataFrame([(country, year, v) for year, x in enumerate(values, 2000)
                           for country, v in [("A", x), ("B", 5)]], columns=["country", "year", "co2"])
        chart = build_emitters_bump_chart(df, start_year=2000, end_year=1999+len(values), top_n=1)
        return next(t for t in chart.data if t.name == "A")

    def test_rank_entry_exit(self):
        t = self.rank([4, 6, 7, 3])
        self.assertEqual(list(t.y), [None, 1, 1, None])
        self.assertEqual(list(t.marker.symbol)[1:3], ["triangle-up", "triangle-down"])

    def test_rank_isolated(self):
        self.assertEqual(self.rank([4, 6, 4]).marker.symbol[1], "diamond")

    def test_rank_missing(self):
        t = self.rank([6, None, 7])
        self.assertEqual(list(t.y), [1, None, 1])
        self.assertEqual(set(t.marker.symbol), {"circle"})

    def test_crossover(self):
        fig = build_emitters_bump_chart(self.bundle.clean_countries)
        self.assertTrue(any("2006" in a.text for a in fig.layout.annotations))
