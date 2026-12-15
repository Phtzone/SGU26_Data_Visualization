import json
from pathlib import Path
import unittest

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from src.data_pipeline import build_owid_bundle, fill_short_gaps, income_lookup
from src.data_quality import verify_snapshot, quality_report
from src.forecasting import compare_forecast_models
from src.insights import changes, kaya_check
from src.theme import INCOME_GROUP_ORDER
from src.stats_utils import run_income_group_hypothesis_tests
from src.charts import build_annual_vs_cumulative_comparison, build_emitters_bump_chart

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = build_owid_bundle()
        cls.df = cls.b.clean_countries
        cls.fc = compare_forecast_models(cls.b.world_series)

    def test_contrast(self):
        from src.theme import HSL_TOKENS, INCOME_GROUP_HSL
        for key, token in {**HSL_TOKENS, **INCOME_GROUP_HSL}.items():
            if key == "muted_light":
                continue  # Decorative grids.
            rgb = token.to_hex("normal")
            channels = [int(rgb[i:i+2],16)/255 for i in (1,3,5)]
            luminance = sum(w*(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4)
                            for w,x in zip((.2126,.7152,.0722),channels))
            self.assertGreaterEqual(1.05/(.05+luminance),4.5 if key.startswith("ink") else 3,key)

    def test_checksum(self):
        self.assertEqual(verify_snapshot()["files"]["owid-co2-data.csv"]["rows"], self.b.raw_full_row_count)

    def test_unique(self):
        self.assertFalse(self.df.duplicated(["iso_code", "year"]).any())

    def test_reference(self):
        self.assertEqual(income_lookup()["VNM"], INCOME_GROUP_ORDER[1])

    def test_coverage(self):
        self.assertEqual(quality_report(self.b)["unclassified"], 17)

    def test_income_totals(self):
        df = self.df[self.df.income_group.isin(INCOME_GROUP_ORDER)].dropna(subset=["co2", "population"])
        actual = self.b.income_aggregates.set_index(["income_group","year"])
        pd.testing.assert_series_equal(df.groupby(["income_group","year"]).co2.sum(), actual.co2)

    def test_flags(self):
        self.assertEqual(self.df.filter(regex="_imputed$").sum().sum(), 7)

    def test_kaya(self):
        check = kaya_check(self.df)
        self.assertEqual(check.error_pct.count(), 168)
        self.assertLess(check.error_pct.abs().max(), .1)

    def test_trade(self):
        us = changes(self.df).loc["United States"]
        self.assertTrue(us.decoupling_co2)
        self.assertFalse(us.decoupling_consumption_co2)

    def test_gap_boundaries(self):
        values = pd.Series([np.nan, 2, np.nan, 6, np.nan])
        got = fill_short_gaps(values, pd.Series([1]*5))
        np.testing.assert_allclose(got, [np.nan,2,4,6,np.nan])

    def test_gap_two(self):
        np.testing.assert_allclose(fill_short_gaps(pd.Series([0.,np.nan,np.nan,3]),pd.Series([1]*4)), range(4))

    def test_gap_three(self):
        v = pd.Series([0.,np.nan,np.nan,np.nan,4])
        pd.testing.assert_series_equal(fill_short_gaps(v,pd.Series([1]*5)),v)

    def test_gap_across_entities(self):
        v = pd.Series([1.,np.nan,4])
        pd.testing.assert_series_equal(fill_short_gaps(v,pd.Series([1,1,2])),v)

    def test_effects(self):
        kw, pairs = run_income_group_hypothesis_tests(self.df[self.df.year==2025],
            group_col="income_group", value_col="co2_per_capita", group_order=INCOME_GROUP_ORDER)
        self.assertTrue(0 < kw["epsilon_squared"] < 1)
        self.assertEqual(len(pairs),6)
        self.assertTrue(pairs["Rank-biserial A−B"].between(-1,1).all())

    def test_forecast_years(self):
        self.assertEqual(self.fc[self.fc["selected"]]["forecast_df"].year.tolist(),list(range(2026,2036)))

    def test_future_not_used_by_naive(self):
        y = self.fc["fit_df"].co2.to_numpy()
        expected = np.abs(y[10:]-y[9:-1]).mean()
        self.assertAlmostEqual(self.fc["validation"].iloc[0]["MAE (Mt)"],expected)

    def test_horizons(self):
        self.assertEqual(self.fc["validation"]["Số lượt"].tolist(), [16,14,11]*3)

    def test_prediction_bands(self):
        for k in ["naive","linear","quadratic"]:
            d = self.fc[k]["forecast_df"]
            self.assertTrue(d.forecast.between(d.pi_low,d.pi_high).all())

    def test_short_history(self):
        with self.assertRaises(ValueError):
            compare_forecast_models(self.b.world_series.tail(12))

    def test_missing_year(self):
        with self.assertRaises(ValueError):
            compare_forecast_models(self.b.world_series.query("year != 2012"))

    def test_rank_1995(self):
        self.assertIn("United States dẫn đầu năm",build_annual_vs_cumulative_comparison(self.df,year=1995).layout.title.text)

    def test_rank_2025(self):
        self.assertIn("China dẫn đầu năm",build_annual_vs_cumulative_comparison(self.df,year=2025).layout.title.text)

    def test_period(self):
        self.assertIn("1995–2000",build_emitters_bump_chart(self.df,start_year=1995,end_year=2000).layout.title.text)

    def test_notebook(self):
        cells = json.loads(next((ROOT/"notebooks").glob("*.ipynb")).read_bytes())["cells"]
        self.assertTrue(all(c["execution_count"] for c in cells if c["cell_type"]=="code"))
        self.assertFalse(any(o["output_type"]=="error" for c in cells for o in c.get("outputs",[])))
        plotly_outputs = sum(
            1 for c in cells if c["cell_type"] == "code"
            for o in c.get("outputs", [])
            if "application/vnd.plotly.v1+json" in o.get("data", {})
        )
        self.assertEqual(plotly_outputs, 30)
        markdown_text = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "markdown")
        self.assertIn("Tóm tắt nghiên cứu", markdown_text)
        self.assertIn("Tài liệu tham khảo", markdown_text)
        self.assertNotIn("Mở bản HTML", markdown_text)

    def test_interactions(self):
        app = AppTest.from_file(str(ROOT/"app.py"),default_timeout=40).run()
        self.assertFalse(app.exception)
        app.radio(key="route").set_value("Khám phá").run()
        for country in ("Monaco", "Vatican", "Antarctica"):
            app.selectbox[0].select(country).run()
            self.assertFalse(app.exception)
            self.assertIn("N/A", [m.value for m in app.metric])
        app.slider[0].set_value(1995)
        app.slider[1].set_value((1995,2000)).run()
        self.assertEqual(len(app.metric), 4)
        for i, page in enumerate(app.radio(key="page").options):
            app.radio(key="page").set_value(page)
            vision = app.radio(key="vision_label")
            vision.set_value(vision.options[i % 3]).run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.get("plotly_chart")), [6,3,5,4,5][i])
        app.button[0].click().run()
        self.assertEqual(app.selectbox[0].value, "Vietnam")
