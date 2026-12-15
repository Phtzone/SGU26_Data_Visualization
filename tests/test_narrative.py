import json
import re
import unittest
from dataclasses import replace
from pathlib import Path

from src.data_pipeline import build_owid_bundle
from src.narrative import cards, chapters, split_html, story_metrics


class NarrativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = build_owid_bundle()
        cls.m = story_metrics(cls.bundle)

    def test_ratios(self):
        self.assertAlmostEqual(self.m.generation_factor, 4.485, places=3)
        self.assertAlmostEqual(self.m.growth_factor, 9.61, places=2)
        self.assertAlmostEqual(self.m.renewable_pct, 47.08, places=2)
        self.assertAlmostEqual(self.m.fossil_pct, 52.92, places=2)
        self.assertAlmostEqual(self.m.fossil_pct + self.m.renewable_pct, 100.)

    def test_shared_reader(self):
        path = Path(__file__).resolve().parents[1]/"notebooks/SGU26_Global_Energy_CO2_Visualization.html"
        html = path.read_text(encoding="utf8")
        payload = re.search(r'id="narrative">(.+?)</script>', html).group(1)
        saved = json.loads(payload)["chapters"]
        self.assertEqual(len(saved), 5)
        self.assertNotIn("75,3%", str(saved[:3]))
        self.assertIn("75,3%", saved[3]["lead"])
        for c, entry in zip(chapters(self.m), saved):
            self.assertEqual(entry["title"], c.title)
            self.assertEqual(entry["takeaway"], c.takeaway)
            self.assertIn(f'id="{c.target}"', html)
            for key in c.figures:
                self.assertEqual(html.count(f'data-figure="{key}"'), 1)
        for _, value, _ in cards(self.m, closing=True):
            self.assertIn(value, html)
        self.assertIn(split_html(self.m), html)

    def test_mixed_or_no_growth(self):
        for fossil in (63.1, 10., 40.):
            df = self.bundle.raw_countries.copy()
            mask = df.iso_code.eq("VNM") & df.year.eq(2024)
            df.loc[mask, ["electricity_generation", "renewables_electricity", "fossil_electricity"]] = [
                fossil + 28.62, 28.62, fossil]
            m = story_metrics(replace(self.bundle, raw_countries=df))
            self.assertIsNone(m.fossil_pct)
            self.assertIn("<table>", split_html(m))
            self.assertNotIn("Cứ 100", chapters(m)[2].lead)

    def test_opposite_directions(self):
        df = self.bundle.raw_countries.copy()
        mask = df.iso_code.eq("VNM") & df.year.eq(2024)
        df.loc[mask, ["electricity_generation", "renewables_electricity", "fossil_electricity"]] = [
            168.36, 128.36, 40.]
        m = story_metrics(replace(self.bundle, raw_countries=df))
        self.assertIsNone(m.renewable_pct)
        self.assertIn("giảm", chapters(m)[2].takeaway)

    def test_zero_world_growth(self):
        world = self.bundle.world_series.copy()
        world.loc[world.year.eq(2024),"co2"] = world.loc[world.year.eq(2010),"co2"].iloc[0]
        m = story_metrics(replace(self.bundle, world_series=world))
        self.assertIsNone(m.growth_factor)
        self.assertNotIn("gấp", chapters(m)[1].lead)

    def test_missing_endpoint(self):
        df = self.bundle.raw_countries.copy()
        mask = df.iso_code.eq("VNM") & df.year.eq(2010)
        with self.assertRaisesRegex(ValueError, "Thiếu dữ liệu"):
            story_metrics(replace(self.bundle, raw_countries=df[~mask]))
