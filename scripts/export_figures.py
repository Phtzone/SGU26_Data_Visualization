"""Export all updated Plotly charts and SVG diagrams to crisp PNGs for reports."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.graph_objects as go

from src.analysis_context import resolve_analysis_period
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
from src.charts_story import (
    build_vietnam_indicators,
    build_vietnam_trends,
    build_vietnam_waterfall,
)
from src.data_pipeline import MISSING_EDA_COLUMNS, build_owid_bundle
from src.narrative import story_metrics
from src.stats_utils import compute_missingness_matrix

FIG_DIR = ROOT / "docs" / "figures"
IMG_DIR = ROOT / "assets" / "images"


def build_before_redesign_chart(df, year: int) -> go.Figure:
    """Cluttered 'Before' chart matching Chapter 4.4 of the Notebook."""
    top10 = df[(df["year"] == year) & df["co2"].notna()].nlargest(10, "co2")
    rainbow = [
        "#e6194b", "#3cb44b", "#ffe119", "#4363d8", "#f58231",
        "#911eb4", "#46f0f0", "#f032e6", "#bcf60c", "#fabebe",
    ]
    fig = go.Figure(
        go.Bar(
            x=top10["country"],
            y=top10["co2"],
            marker=dict(color=rainbow, line=dict(color="#111111", width=1.5)),
        )
    )
    fig.update_layout(
        title=f"Trước tối ưu: Top 10 quốc gia phát thải CO₂ ({year})",
        plot_bgcolor="#DCE3EC",
        paper_bgcolor="#EDF1F5",
        height=440,
        margin=dict(l=65, r=25, t=65, b=95),
        xaxis=dict(tickangle=-45, showgrid=True, gridcolor="#888888", gridwidth=1),
        yaxis=dict(title="Mt CO₂", showgrid=True, gridcolor="#888888", gridwidth=1),
    )
    return fig


def rasterize_svgs() -> None:
    """Rasterize the 4 minimalist SVG diagrams to crisp 2x PNGs via Chromium/Edge."""
    browser = (
        shutil.which("chrome")
        or shutil.which("msedge")
        or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        or r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    )
    if not Path(browser).exists():
        for candidate in (
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ):
            if Path(candidate).exists():
                browser = candidate
                break
    svg_sizes = {
        "diagram_data_pipeline.svg": (920, 260),
        "diagram_carbon_boundary.svg": (900, 235),
        "diagram_kaya_vietnam.svg": (920, 235),
        "diagram_expanding_backtest.svg": (920, 250),
    }
    for name, (w, h) in svg_sizes.items():
        svg_path = IMG_DIR / name
        png_path = IMG_DIR / name.replace(".svg", ".png")
        if not svg_path.exists():
            continue
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            f"--window-size={w},{h}",
            f"--screenshot={png_path}",
            svg_path.resolve().as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"Rasterized {png_path.name}")


def export_all() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    bundle = build_owid_bundle()
    clean = bundle.clean_countries
    raw = bundle.raw_countries
    world = bundle.world_series
    income = bundle.income_aggregates

    latest_co2 = resolve_analysis_period(clean, "co2_per_capita").year
    latest_elec = resolve_analysis_period(clean, "renewables_share_elec").year
    latest_gdp = resolve_analysis_period(clean, "gdp_per_capita").year
    m = story_metrics(bundle)
    missing_mat = compute_missingness_matrix(raw, columns=MISSING_EDA_COLUMNS, row_group_col="decade")

    fig_ci, _ = build_ci_error_bar_chart(clean, year=latest_co2, metric="co2_per_capita")
    fig_ts, _ = build_emissions_timeseries_with_forecast(income, world, year_range=(1990, latest_co2), horizon_years=10)
    fig_fc, _ = build_forecast_comparison_and_residuals(world, fit_start_year=2000, horizon_years=10)

    figures: dict[str, tuple[go.Figure, int, int]] = {
        "00": (build_univariate_eda_grid(clean, year=latest_gdp), 1120, 620),
        "01": (build_eda_splom(clean, year=latest_gdp), 1050, 760),
        "02": (build_missingness_heatmap(missing_mat), 1080, 480),
        "03": (build_missingness_by_income_bar(raw, columns=MISSING_EDA_COLUMNS, start_year=1990), 1050, 480),
        "04": (build_before_redesign_chart(clean, latest_co2), 1050, 460),
        "05": (build_top_countries_horizontal_bar(clean, year=latest_co2, metric="co2", top_n=10, focus_country="Vietnam"), 1050, 480),
        "06": (build_accessibility_3way_audit(clean, year=latest_co2, metric="co2_per_capita"), 1140, 460),
        "07": (build_annual_vs_cumulative_comparison(clean, year=latest_co2, top_n=10), 1140, 470),
        "08": (build_emitters_bump_chart(clean, start_year=1990, end_year=latest_co2, top_n=10, focus_country="Vietnam"), 1120, 520),
        "09": (build_global_choropleth(clean, year=latest_co2, metric="co2_per_capita", focus_country="Vietnam"), 1100, 520),
        "10": (build_global_choropleth(clean, year=latest_elec, metric="renewables_share_elec", focus_country="Vietnam"), 1100, 520),
        "11": (build_production_vs_consumption_co2(clean), 1100, 540),
        "12": (build_vietnam_trends(m.trends, "normal"), 1080, 460),
        "13": (build_fuel_and_electricity_mix(clean, world, focus_country="Vietnam", start_year=2010, end_year=2024), 1100, 520),
        "14": (build_asean_small_multiples(clean, metric="co2_per_capita", start_year=2010, end_year=2024, focus_country="Vietnam"), 1100, 520),
        "15": (build_asean_small_multiples(clean, metric="renewables_share_elec", start_year=2010, end_year=2024, focus_country="Vietnam"), 1100, 520),
        "16": (build_kaya_identity_small_multiples(clean, base_year=1995, end_year=latest_gdp), 1120, 540),
        "17": (build_decoupling_trajectory(clean, start_year=1990, end_year=latest_gdp), 1100, 520),
        "18": (build_decoupling_bubble_loess(clean, year=latest_gdp, focus_country="Vietnam"), 1080, 520),
        "19": (build_correlation_matrix_seriated(clean, year=latest_gdp), 960, 620),
        "21": (build_histogram_binwidth_sensitivity(clean, year=latest_co2, metric="co2_per_capita"), 1120, 440),
        "22": (build_distribution_violin_box(clean, year=latest_co2, metric="co2_per_capita"), 1080, 480),
        "23": (fig_ci, 1050, 460),
        "24": (fig_ts, 1100, 500),
        "25": (fig_fc, 1100, 580),
        "26": (build_vietnam_waterfall(m.evidence, "normal"), 1080, 490),
        "27": (build_vietnam_indicators(m.evidence, "normal"), 1080, 580),
        "28": (build_renewables_slopegraph(clean, start_year=2010, end_year=latest_elec, top_n=10, focus_country="Vietnam"), 1080, 520),
        "29": (build_parallel_coordinates_multivariate(clean, year=latest_gdp), 1120, 500),
    }

    for key, (fig, w, h) in figures.items():
        cur_t = int(fig.layout.margin.t) if fig.layout.margin and fig.layout.margin.t is not None else 90
        fig.update_layout(
            paper_bgcolor="#FFFFFF",
            title=dict(y=0.955, yanchor="top", x=0.02, xanchor="left", pad=dict(t=14, b=8)),
            margin=dict(t=max(cur_t + 26, 118)),
        )
        out = FIG_DIR / f"{key}.png"
        fig.write_image(str(out), width=w, height=h + 28, scale=2)
        print(f"Exported {out.name}")

    rasterize_svgs()


if __name__ == "__main__":
    export_all()
