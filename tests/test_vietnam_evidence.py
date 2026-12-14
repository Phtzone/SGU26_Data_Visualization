import unittest

import pandas as pd

from src.charts_story import build_vietnam_waterfall, build_vietnam_indicators
from src.data_pipeline import build_owid_bundle
from src.insights import vietnam_evidence
from src.charts import build_missingness_heatmap
from src.theme import HSL_TOKENS, INCOME_GROUP_HSL


class VietnamEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = build_owid_bundle().raw_countries
        cls.raw = raw.loc[raw.iso_code.eq("VNM")].copy()
        cls.evidence = vietnam_evidence(cls.raw)

    def changed(self, field, value, year=2024):
        df = self.raw.copy()
        df.loc[df.year.eq(year), field] = value
        return df

    def test_generation(self):
        d = self.evidence.annual
        self.assertEqual(len(d), 15)
        self.assertEqual(d.at[2024, "electricity_generation"], 303.58)
        self.assertEqual(d.at[2024, "renewables_electricity"], 128.36)
        self.assertEqual(d.at[2024, "fossil_electricity"], 175.22)
        for actual, expected in zip(self.evidence.generation_change, (211.86, 99.74, 112.12)):
            self.assertAlmostEqual(actual, expected)

    def test_balance(self):
        with self.assertRaisesRegex(ValueError, "nguồn điện"):
            vietnam_evidence(self.changed("fossil_electricity", 0))

    def test_sources(self):
        table = self.evidence.breakdown
        self.assertAlmostEqual(table.iloc[:, 0].sum(), 216.473)
        self.assertAlmostEqual(table.iloc[:, 1].sum(), 100)
        self.assertAlmostEqual(table.at["Than đá", "Thay đổi (Mt)"], 162.916)
        self.assertAlmostEqual(table.at["Than đá", "Đóng góp (%)"], 75.25927, places=5)
        self.assertAlmostEqual(table.at["Đốt bỏ khí", "Thay đổi (Mt)"], -.225)

    def test_zero_net(self):
        result = vietnam_evidence(self.changed("co2", self.evidence.annual.at[2010, "co2"]))
        self.assertTrue(result.breakdown["Đóng góp (%)"].isna().all())
        self.assertNotIn("nan", build_vietnam_waterfall(result).layout.title.text)

    def test_unknown_source(self):
        result = vietnam_evidence(self.changed("co2", 360))
        self.assertAlmostEqual(result.breakdown.at["Chưa phân bổ", "Thay đổi (Mt)"], 2.549)

    def test_missing_milestone(self):
        for year in (2010, 2019, 2024):
            with self.assertRaisesRegex(ValueError, "Thiếu dữ liệu"):
                vietnam_evidence(self.changed("coal_co2", float("nan"), year))

    def test_no_synthetic_zero(self):
        result = vietnam_evidence(self.changed("carbon_intensity_elec", float("nan"), 2017))
        trace = build_vietnam_indicators(result).data[1]
        self.assertTrue(pd.isna(trace.y[7]))
        self.assertFalse(trace.connectgaps)

    def test_intensity(self):
        self.assertAlmostEqual(self.evidence.intensity_change[2010], 7.45474, places=5)
        self.assertAlmostEqual(self.evidence.intensity_change[2019], -12.56026, places=5)

    def test_visual_modes(self):
        for mode in ("normal", "deuteranopia", "grayscale"):
            chart = build_vietnam_waterfall(self.evidence, mode)
            trace = chart.data[0]
            self.assertEqual(list(trace.measure), ["absolute"] + ["relative"] * 5 + ["total"])
            self.assertAlmostEqual(sum(trace.y), 357.451)
            self.assertIn("75,3%", chart.layout.title.text)
            indicators = build_vietnam_indicators(self.evidence, mode)
            self.assertEqual(len(set(t.marker.symbol for t in indicators.data)), 3)
            self.assertIn("CO₂e/kWh", indicators.data[1].name)

    def test_duplicate_year(self):
        with self.assertRaisesRegex(ValueError, "Trùng năm"):
            vietnam_evidence(pd.concat([self.raw, self.raw.tail(1)]))

    def test_heatmap_ink(self):
        for mode in ("normal", "deuteranopia", "grayscale"):
            chart = build_missingness_heatmap(pd.DataFrame({"co2": [0., 100.]}), vision_mode=mode)
            cells = [a for a in chart.layout.annotations if (a.name or "").startswith("cell-")]
            self.assertEqual([a.font.color for a in cells], ["#000000", "#ffffff"])

    def test_palette(self):
        for name, token in {**HSL_TOKENS, **INCOME_GROUP_HSL}.items():
            if name == "muted_light":
                continue
            for mode in ("normal", "grayscale", "deuteranopia"):
                h = token.to_hex(mode)
                rgb = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
                linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
                y = sum(a*b for a,b in zip(linear, (.2126, .7152, .0722)))
                self.assertGreaterEqual(1.05/(.05+y), 4.5 if name.startswith("ink_") else 3, (name, mode))
