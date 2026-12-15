import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


class StoryTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
        self.assertFalse(self.app.exception)

    def switch(self, route):
        self.app.radio(key="route").set_value(route).run()
        self.assertFalse(self.app.exception)

    def test_opening(self):
        self.assertEqual(self.app.radio(key="route").value, "Câu chuyện")
        self.assertEqual(len(self.app.metric), 4)
        self.assertEqual(self.app.metric[0].value, "128,36 TWh")
        self.assertEqual(len(self.app.get("plotly_chart")), 1)

    def test_guided_steps(self):
        for expected in (2, 1, 2, 0):
            next(b for b in self.app.button if "Tiếp theo" in b.label).click().run()
            self.assertFalse(self.app.exception)
            self.assertEqual(len(self.app.get("plotly_chart")), expected)
        self.assertEqual([v.value for v in self.app.metric], ["+11,08 điểm %", "+112,12 TWh", "75,3%"])
        next(b for b in self.app.button if "dữ liệu →" in b.label).click().run()
        self.assertEqual(self.app.slider(key="year_range").value, (2010, 2024))

    def test_deep_link_and_replay(self):
        app = self.app
        step = app.radio(key="step")
        step.set_value(step.options[3]).run()
        next(b for b in app.button if b.label == "Tìm hiểu sâu hơn").click().run()
        self.assertEqual(app.radio(key="page").value, "Động lực phát thải")
        self.switch("Câu chuyện")
        self.assertEqual(app.radio(key="step").value, step.options[3])
        next(b for b in app.button if "Tiếp theo" in b.label).click().run()
        next(b for b in app.button if "Xem lại" in b.label).click().run()
        self.assertEqual(app.radio(key="step").value, step.options[0])

    def test_filters_and_reset(self):
        self.switch("Khám phá")
        self.app.selectbox(key="focus_country").select("Germany")
        self.app.slider(key="year_range").set_value((2000, 2019)).run()
        self.switch("Câu chuyện")
        self.switch("Khám phá")
        self.assertEqual(self.app.selectbox(key="focus_country").value, "Germany")
        self.assertEqual(self.app.slider(key="year_range").value, (2000, 2019))
        next(b for b in self.app.button if "Đặt lại" in b.label).click().run()
        self.assertEqual(self.app.slider(key="year_range").value, (2010, 2024))
        self.assertEqual(self.app.selectbox(key="focus_country").value, "Vietnam")

    def test_latest_electricity_label(self):
        self.switch("Khám phá")
        self.app.slider(key="selected_co2_year").set_value(2025).run()
        self.assertTrue(any("2025" in c.value and "2024" in c.value for c in self.app.caption))


class ReaderTests(unittest.TestCase):
    def test_offline_reader(self):
        reader = (ROOT / "notebooks/SGU26_Global_Energy_CO2_Visualization.html").read_text(encoding="utf8")
        self.assertEqual(reader.count('<h2 id="part-'), 15)
        self.assertEqual(reader.count('class="card '), 30)
        self.assertEqual(reader.count('id="contents"'), 1)
        for i in range(15):
            self.assertEqual(reader.count(f'id="part-{i}"'), 1)
        self.assertEqual(reader.count('class="wireframe"'), 2)
        self.assertIn('window.PlotlyGeoAssets', reader)
        self.assertIn('id="vision"', reader)
        self.assertIn('id="fast"', reader)
        self.assertNotIn('<script src="https://', reader)
