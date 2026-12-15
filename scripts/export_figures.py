"""Export local HTML cards using Playwright and Google Chrome, without network access."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
# Keep figure IDs used by the existing presentation stable across notebook reordering.
IDS = [26, 27, *range(13), 15, 14, 13, 28, 29, *range(16, 24), 25, 24]


def export(reader, destination):
    destination.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1050})
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith("file:") else route.abort())
        page.goto(reader.resolve().as_uri() + "#part-0")
        page.wait_for_function("window.readerReady === true", timeout=60000)
        page.wait_for_selector("path.choroplethlocation", state="attached")
        cards = page.locator("section.card")
        if cards.count() != len(IDS):
            raise ValueError("Update the figure mapping before exporting")
        page.add_style_tag(content="header{display:none}.panels{display:block}")
        page.evaluate("Promise.all(charts.map(c=>Plotly.Plots.resize(c.el)))")
        for i, number in enumerate(IDS):
            cards.nth(i).screenshot(path=destination / f"{number:02}.png")
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reader", type=Path, nargs="?",
                        default=ROOT/"notebooks/SGU26_Global_Energy_CO2_Visualization.html")
    parser.add_argument("--out", type=Path, default=ROOT/"docs/figures")
    args = parser.parse_args()
    export(args.reader, args.out)
