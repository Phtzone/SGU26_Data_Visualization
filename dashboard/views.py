from __future__ import annotations

from html import escape
from pathlib import Path
import re

import pandas as pd
import streamlit as st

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
from src.data_pipeline import (
    ASEAN_COUNTRIES,
    DATA_DICTIONARY,
    MISSING_EDA_COLUMNS,
    OWIDDatasetBundle,
)
from src.stats_utils import (
    bootstrap_group_ci,
    compute_missingness_matrix,
    run_income_group_hypothesis_tests,
)
from src.theme import (
    INCOME_GROUP_ORDER,
    get_hsl_palette_table,
)

from src.analysis_context import resolve_analysis_period, resolve_common_year, vi
from src.forecasting import compare_forecast_models
from src.insights import changes, kaya_check
from dashboard.filters import DashboardFilters

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets" / "images"

bootstrap_group_ci = st.cache_data(show_spinner=False)(bootstrap_group_ci)
build_correlation_matrix_seriated = st.cache_data(show_spinner=False)(build_correlation_matrix_seriated)


def plot(figure, **kwargs):
    heading, _, note = (figure.layout.title.text or "").partition("<br>")
    clean_heading = re.sub("<[^>]*>", "", heading).strip()
    if clean_heading:
        st.markdown(f'<div class="chart-heading">{escape(clean_heading)}</div>', unsafe_allow_html=True)
    if note:
        clean_note = re.sub("<[^>]*>", "", note).strip()
        st.markdown(f'<div class="chart-subtitle">{escape(clean_note)}</div>', unsafe_allow_html=True)
    figure.update_layout(title_text="", margin_b=65, margin_t=42 if figure.layout.annotations else 20)
    if any(t.type in ("choropleth", "bar") for t in figure.data) and len(figure.data) == 1:
        figure.update_layout(height=390)
        if figure.data[0].type == "choropleth":
            figure.update_layout(margin=dict(l=0, r=2, t=10, b=16))
            figure.update_traces(colorbar=dict(orientation="h", y=-0.1, len=0.88, title_text=""))
        else:
            figure.update_layout(margin=dict(l=85, r=62, t=16, b=55))
    if figure.layout.annotations:
        figure.layout.annotations = [a for a in figure.layout.annotations if a.name != "source"]
    if not figure.data:
        st.caption("Không có đủ quan sát trong khoảng đã chọn.")
        return
    st.plotly_chart(figure, theme=None, **kwargs)


def render(
    page: int,
    bundle: OWIDDatasetBundle,
    filters: DashboardFilters,
    latest_co2: int,
    latest_gdp: int,
    latest_elec: int,
):
    clean_df, raw_df = bundle.clean_countries, bundle.raw_countries
    world_df, income_agg = bundle.world_series, bundle.income_aggregates
    focus_country, selected_co2_year = filters.country, filters.year
    year_range, top_n, vision_mode = filters.period, filters.top_n, filters.vision

    # ==================== PAGE 0: TỔNG QUAN TOÀN CẦU ====================
    if page == 0:
        leader = clean_df.query("year == @selected_co2_year").nlargest(1, "co2").iloc[0]
        st.markdown(
            f'<div class="editorial-note"><b>Bức tranh năm {int(leader.year)}:</b> '
            f'{escape(str(leader.country))} dẫn đầu toàn cầu với <b>{vi(leader.co2, 0)} Mt CO₂</b> theo ranh giới lãnh thổ. '
            f'Sử dụng bản đồ và các thẻ bên dưới để đối chiếu trách nhiệm hiện tại, tích lũy lịch sử và thương mại carbon.</div>',
            unsafe_allow_html=True,
        )

        # Row 1: Primary Executive Bento Grid (Map + Top N Bar)
        map_metric = st.segmented_control(
            "Chỉ số bản đồ toàn cầu",
            options=["co2_per_capita", "renewables_share_elec"],
            key="map_metric",
            format_func=lambda m: "CO₂ bình quân đầu người (tấn)" if m == "co2_per_capita" else "Tỷ trọng điện tái tạo (%)",
        )
        map_metric = map_metric or "co2_per_capita"
        map_year = selected_co2_year if map_metric == "co2_per_capita" else min(selected_co2_year, latest_elec)

        col_l, col_r = st.columns([1.4, 1], gap="medium")
        with col_l:
            with st.container(border=True):
                plot(
                    build_global_choropleth(clean_df, year=map_year, metric=map_metric, focus_country=focus_country, vision_mode=vision_mode),
                    config={"topojsonURL": "/app/static/"},
                    width="stretch",
                )
        with col_r:
            with st.container(border=True):
                plot(
                    build_top_countries_horizontal_bar(clean_df, year=selected_co2_year, metric="co2", top_n=top_n, focus_country=focus_country, vision_mode=vision_mode),
                    width="stretch",
                )
                if focus_country not in clean_df[clean_df.year.eq(selected_co2_year)].nlargest(top_n, "co2").country.values:
                    st.caption(f"{focus_country} không thuộc Top {top_n} năm {selected_co2_year}.")

        # Row 2: Clean Sub-Navigation Tabs — every wide/multi-subplot chart gets FULL WIDTH (zero overlap!)
        t_resp, t_rank, t_trade, t_proj = st.tabs([
            "Hiện tại vs. Tích lũy",
            "Dịch chuyển Thứ hạng",
            "Thương mại Carbon (2×2)",
            "Triển vọng Toàn cầu 2035",
        ])
        with t_resp:
            with st.container(border=True):
                plot(
                    build_annual_vs_cumulative_comparison(clean_df, year=selected_co2_year, top_n=top_n, vision_mode=vision_mode),
                    width="stretch",
                )
        with t_rank:
            with st.container(border=True):
                plot(
                    build_emitters_bump_chart(clean_df, start_year=year_range[0], end_year=year_range[1], top_n=top_n, focus_country=focus_country, vision_mode=vision_mode),
                    width="stretch",
                )
        with t_trade:
            with st.container(border=True):
                plot(
                    build_production_vs_consumption_co2(clean_df, vision_mode=vision_mode),
                    width="stretch",
                )
            boundary_svg = ASSETS_DIR / "diagram_carbon_boundary.svg"
            if boundary_svg.exists():
                with st.expander("Sơ đồ cơ chế: Phân biệt CO₂ theo Sản xuất và Tiêu dùng", expanded=False):
                    st.image(str(boundary_svg), caption="Sơ đồ phân biệt ranh giới hạch toán CO₂ theo sản xuất lãnh thổ và theo tiêu dùng.", width="stretch")
        with t_proj:
            with st.container(border=True):
                fig_ts, _ = build_emissions_timeseries_with_forecast(
                    income_agg,
                    world_df,
                    year_range=year_range,
                    horizon_years=10,
                    vision_mode=vision_mode,
                )
                plot(fig_ts, width="stretch")

    # ==================== PAGE 1: VIỆT NAM VÀ ASEAN ====================
    elif page == 1:
        asean_metric = st.segmented_control(
            "Chỉ số so sánh ASEAN-6",
            options=["co2_per_capita", "renewables_share_elec"],
            key="asean_metric",
            format_func=lambda m: "CO₂/người (tấn)" if m == "co2_per_capita" else "Tỷ trọng điện tái tạo (%)",
        )
        asean_metric = asean_metric or "renewables_share_elec"
        start, requested = year_range
        limit = resolve_analysis_period(clean_df, asean_metric, requested, start)
        if limit.notice:
            st.caption(limit.notice)
        try:
            end = resolve_common_year(clean_df, [asean_metric], limit.year, ASEAN_COUNTRIES)
        except ValueError:
            end = start - 1

        if end < start:
            st.warning("Không có năm chung cho sáu nước trong kỳ. Hãy mở rộng khoảng thời gian.")
        else:
            if end != limit.year:
                st.caption(f"Năm cuối đủ sáu nước là {end}.")
            region = clean_df[clean_df.country.isin(ASEAN_COUNTRIES) & clean_df.year.between(start, end)]
            values = region.pivot(index="country", columns="year", values=asean_metric)
            change = values[end].sub(values[start]).dropna()
            if start < end and not change.empty:
                unit = "điểm phần trăm" if asean_metric == "renewables_share_elec" else "tấn/người"
                st.markdown(
                    f'<div class="editorial-note"><b>ASEAN-6 ({start}–{end}):</b> {escape(str(values[end].idxmax()))} đạt mức cao nhất cuối kỳ; '
                    f'{escape(str(change.idxmax()))} ghi nhận mức thay đổi lớn nhất ({vi(change.max())} {unit}).</div>',
                    unsafe_allow_html=True,
                )

            # Row 1: Small Multiples + Executive ASEAN Scorecard with ProgressColumn
            col_a1, col_a2 = st.columns([1.4, 1], gap="medium")
            with col_a1:
                with st.container(border=True):
                    plot(
                        build_asean_small_multiples(
                            clean_df,
                            metric=asean_metric,
                            start_year=start,
                            end_year=end,
                            focus_country=focus_country,
                            vision_mode=vision_mode,
                        ),
                        width="stretch",
                    )
            with col_a2:
                with st.container(border=True):
                    st.markdown(f'<div class="chart-heading">Bảng đối chiếu ASEAN-6 ({start} → {end})</div>', unsafe_allow_html=True)
                    st.markdown('<div class="chart-subtitle">Sắp xếp theo giá trị cuối kỳ để nhận diện thứ hạng và tốc độ thay đổi.</div>', unsafe_allow_html=True)
                    score_df = pd.DataFrame(
                        {
                            "Quốc gia": values.index,
                            f"{start}": values[start].round(2).values,
                            f"{end}": values[end].round(2).values,
                            "Thay đổi": (values[end] - values[start]).round(2).values,
                        }
                    ).sort_values(f"{end}", ascending=False)
                    max_val = float(max(score_df[f"{end}"].max(), 1.0))
                    st.dataframe(
                        score_df,
                        hide_index=True,
                        width="stretch",
                        column_config={
                            f"{end}": st.column_config.ProgressColumn(
                                f"Mức {end}",
                                format="%.2f%%" if asean_metric == "renewables_share_elec" else "%.2f",
                                min_value=0,
                                max_value=100.0 if asean_metric == "renewables_share_elec" else max_val * 1.1,
                            ),
                        },
                    )
                    if focus_country not in ASEAN_COUNTRIES:
                        st.caption(f"{focus_country} nằm ngoài mẫu ASEAN. Biểu đồ cơ cấu bên dưới vẫn hiển thị theo {focus_country}.")

        # Row 2: Clean Sub-Tabs — each wide chart gets FULL WIDTH (zero label/legend overlap!)
        energy_end = min(requested, latest_elec)
        t_mix, t_slope, t_geo = st.tabs([
            "Cơ cấu Nguồn điện & Nhiên liệu",
            "Bước nhảy Điện tái tạo (Slopegraph)",
            "Bản đồ Quang điện Việt Nam (PVOUT)",
        ])
        with t_mix:
            if start <= energy_end:
                with st.container(border=True):
                    plot(
                        build_fuel_and_electricity_mix(
                            clean_df, world_df, focus_country=focus_country, start_year=start, end_year=energy_end, vision_mode=vision_mode
                        ),
                        width="stretch",
                    )
            else:
                st.warning(f"Điện chỉ đủ độ phủ đến {energy_end}. Hãy chọn năm bắt đầu sớm hơn.")
        with t_slope:
            if start < energy_end:
                with st.container(border=True):
                    plot(
                        build_renewables_slopegraph(
                            clean_df, start_year=start, end_year=energy_end, top_n=top_n, focus_country=focus_country, vision_mode=vision_mode
                        ),
                        width="stretch",
                    )
            else:
                st.caption("Cần khoảng thời gian tối thiểu 2 năm để vẽ biểu đồ độ dốc.")
        with t_geo:
            solar_map = ASSETS_DIR / "vietnam_solar_potential_solargis.png"
            if solar_map.exists():
                with st.container(border=True):
                    st.markdown('<div class="chart-heading">Bản đồ tiềm năng điện mặt trời Việt Nam (PVOUT)</div>', unsafe_allow_html=True)
                    st.markdown('<div class="chart-subtitle">Bức xạ quang điện tập trung tại Nam Trung Bộ và Tây Nguyên, lệch pha không gian với các trung tâm phụ tải lớn ở miền Bắc.</div>', unsafe_allow_html=True)
                    c_map, c_txt = st.columns([1.05, 1.35], gap="medium")
                    with c_map:
                        st.image(
                            str(solar_map),
                            caption="Nguồn: Global Solar Atlas 2.0 · World Bank Group / ESMAP / Solargis (CC BY 4.0).",
                            width="stretch",
                        )
                    with c_txt:
                        st.markdown(
                            "- **Phân bố không đều theo vĩ độ:** Miền Nam Trung Bộ (Ninh Thuận, Bình Thuận) và Tây Nguyên đạt tiềm năng quang điện cao nhất cả nước (`1.534–1.680 kWh/kWp/năm`), trong khi đồng bằng sông Hồng chỉ đạt mức trung bình thấp (`949–1.241 kWh/kWp/năm`).\n"
                            "- **Hệ quả lên hệ thống điện:** Sự bùng nổ điện mặt trời giai đoạn 2019–2021 tập trung dày đặc tại khu vực có phụ tải địa phương nhỏ, tạo áp lực giải tỏa công suất lên trục truyền tải **500 kV Bắc–Nam**.\n"
                            "- **Liên kết với nghịch lý phát thải:** Trong khi công suất tái tạo dư thừa cục bộ vào giờ nắng đỉnh, phụ tải nền ở miền Bắc và các giờ cao điểm tối vẫn phụ thuộc lớn vào nhiệt điện than."
                        )

    # ==================== PAGE 2: ĐỘNG LỰC PHÁT THẢI ====================
    elif page == 2:
        st.markdown(
            f'<div class="editorial-note"><b>Phân rã động lực cấu trúc (đến năm {latest_gdp}):</b> '
            f'Đồng nhất thức Kaya giải thích trực tiếp tại sao mức cải thiện cường độ carbon chưa đủ bù đắp tốc độ tăng quy mô kinh tế và năng lượng.</div>',
            unsafe_allow_html=True,
        )
        # Row 1: Kaya Small Multiples full-width + Kaya Diagram & Table full-width below (no cramped tables!)
        with st.container(border=True):
            plot(
                build_kaya_identity_small_multiples(clean_df, base_year=1995, end_year=latest_gdp, vision_mode=vision_mode),
                width="stretch",
            )
        kaya_svg = ASSETS_DIR / "diagram_kaya_vietnam.svg"
        if kaya_svg.exists():
            with st.container(border=True):
                st.markdown('<div class="chart-heading">Cơ chế phân rã Kaya · Việt Nam (2010–2022)</div>', unsafe_allow_html=True)
                st.image(str(kaya_svg), width="stretch")
        with st.container(border=True):
            st.markdown('<div class="chart-heading">Kiểm chứng tổng GDP & CO₂ (1990–2022)</div>', unsafe_allow_html=True)
            st.dataframe(changes(clean_df).round(2), width="stretch")
            st.caption(f"Sai số tái tạo đồng nhất thức Kaya lớn nhất: {kaya_check(clean_df).error_pct.abs().max():.3f}%.")

        # Row 2: Clean Sub-tabs — every chart gets FULL WIDTH (zero overlap!)
        t_traj, t_loess, t_par, t_corr = st.tabs([
            "Quỹ đạo Tách rời (1990–2022)",
            "GDP vs. CO₂ (LOESS)",
            "Hồ sơ Đa biến (6 trục)",
            "Ma trận Tương quan Spearman",
        ])
        with t_traj:
            with st.container(border=True):
                plot(
                    build_decoupling_trajectory(clean_df, start_year=1990, end_year=latest_gdp, vision_mode=vision_mode),
                    width="stretch",
                )
        with t_loess:
            with st.container(border=True):
                plot(
                    build_decoupling_bubble_loess(clean_df, year=latest_gdp, focus_country=focus_country, vision_mode=vision_mode),
                    width="stretch",
                )
        with t_par:
            with st.container(border=True):
                plot(
                    build_parallel_coordinates_multivariate(clean_df, year=latest_gdp, vision_mode=vision_mode),
                    width="stretch",
                )
        with t_corr:
            with st.container(border=True):
                plot(
                    build_correlation_matrix_seriated(clean_df, year=latest_gdp, vision_mode=vision_mode),
                    width="stretch",
                )

    # ==================== PAGE 3: THỐNG KÊ VÀ DỰ BÁO ====================
    elif page == 3:
        st.markdown(
            '<div class="editorial-note"><b>Suy luận thống kê & Ngoại suy 2035:</b> '
            'Mỗi quốc gia có trọng số như nhau trong kiểm định nhóm; dự báo toàn cầu dùng kiểm định cuốn chiếu mở rộng và báo cáo dải dự báo 95% PI.</div>',
            unsafe_allow_html=True,
        )
        # Row 1: Full-width Forecast Chart (crystal-clear!) + Full-width What-If Sensitivity & Table below
        with st.container(border=True):
            fig_fc, comp_table = build_forecast_comparison_and_residuals(
                world_df, fit_start_year=2000, horizon_years=10, vision_mode=vision_mode
            )
            plot(fig_fc, width="stretch")

        with st.container(border=True):
            st.markdown('<div class="whatif-title">Độ nhạy cửa sổ huấn luyện (What-If) & Sai số kiểm định cuốn chiếu</div>', unsafe_allow_html=True)
            w1, w2 = st.columns([1, 2.1], gap="medium")
            with w1:
                sim_start = st.segmented_control(
                    "Năm bắt đầu huấn luyện",
                    options=[1995, 2000, 2005],
                    default=2000,
                    key="whatif_fc_start",
                ) or 2000
                tr = compare_forecast_models(world_df, fit_start_year=sim_start, horizon_years=10)
                ch = tr[tr["selected"]]
                t2035 = ch["forecast_df"].set_index("year").loc[2035]
                st.markdown(
                    f"**Mốc {sim_start} → 2025:** Chọn **{ch['label']}**\n\n"
                    f"Dự báo 2035: **{vi(t2035['forecast']/1000, 2)} Gt**\n\n"
                    f"95% PI: `{vi(t2035['pi_low']/1000, 2)} – {vi(t2035['pi_high']/1000, 2)} Gt`"
                )
            with w2:
                st.dataframe(comp_table, width="stretch", hide_index=True)

        backtest_svg = ASSETS_DIR / "diagram_expanding_backtest.svg"
        if backtest_svg.exists():
            with st.expander("Sơ đồ phương pháp: Kiểm định cuốn chiếu mở rộng & Phân biệt CI với PI", expanded=False):
                st.image(str(backtest_svg), width="stretch")

        # Row 2: Sub-tabs for Distribution & Hypothesis Tests
        t_dist, t_test = st.tabs(["Phân phối & Khoảng tin cậy 95% (Q4)", "Độ nhạy Histogram & Bảng Kiểm định"])
        with t_dist:
            c1, c2 = st.columns(2, gap="medium")
            with c1:
                with st.container(border=True):
                    plot(
                        build_distribution_violin_box(clean_df, year=selected_co2_year, metric="co2_per_capita", vision_mode=vision_mode),
                        width="stretch",
                    )
            with c2:
                with st.container(border=True):
                    fig_ci, _ = build_ci_error_bar_chart(clean_df, year=selected_co2_year, metric="co2_per_capita", vision_mode=vision_mode)
                    plot(fig_ci, width="stretch")

        latest_slice = clean_df[
            (clean_df["year"] == selected_co2_year) & clean_df["income_group"].isin(INCOME_GROUP_ORDER)
        ]
        kw_res, posthoc_df = run_income_group_hypothesis_tests(
            latest_slice, group_col="income_group", value_col="co2_per_capita", group_order=INCOME_GROUP_ORDER
        )
        boot_df = bootstrap_group_ci(latest_slice, group_col="income_group", value_col="co2_per_capita", n_boot=2000)

        with t_test:
            with st.container(border=True):
                plot(
                    build_histogram_binwidth_sensitivity(clean_df, year=selected_co2_year, metric="co2_per_capita", vision_mode=vision_mode),
                    width="stretch",
                )
            with st.container(border=True):
                st.markdown(f'<div class="chart-heading">Bootstrap 95% CI (2.000 lần lặp · {selected_co2_year})</div>', unsafe_allow_html=True)
                st.dataframe(boot_df.round(2), width="stretch", hide_index=True)
            with st.container(border=True):
                st.markdown(
                    f'<div class="chart-heading">Kruskal–Wallis (H = {kw_res["kruskal_h"]:.2f}, p = {kw_res["kruskal_p"]:.2e}, ε² = {kw_res["epsilon_squared"]:.3f}) & Hậu kiểm Bonferroni</div>',
                    unsafe_allow_html=True,
                )
                st.dataframe(posthoc_df, width="stretch", hide_index=True)

    # ==================== PAGE 4: EDA VÀ CHẤT LƯỢNG DỮ LIỆU ====================
    else:
        st.markdown(
            '<div class="editorial-note"><b>Kiểm toán Dữ liệu & Khả năng Tiếp cận:</b> '
            'Xác thực toàn vẹn dữ liệu thô, ngoại lai Tukey 1,5×IQR, cấu trúc khuyết thiếu, nội suy nội bộ và kiểm chứng 3 chế độ thị giác HSL.</div>',
            unsafe_allow_html=True,
        )
        t_audit, t_eda, t_miss = st.tabs([
            "Kiểm toán & Ngoại lai Tukey",
            "Phân phối Đơn biến & SPLOM",
            "Dữ liệu Khuyết & Tiếp cận Màu HSL",
        ])

        with t_audit:
            pipeline_svg = ASSETS_DIR / "diagram_data_pipeline.svg"
            if pipeline_svg.exists():
                with st.container(border=True):
                    st.image(str(pipeline_svg), caption="Quy trình tích hợp, xác thực SHA-256, kiểm toán chất lượng và ba tầng phân tích (SGU26).", width="stretch")
            with st.container(border=True):
                st.markdown('<div class="chart-heading">Kiểm toán Chất lượng Dữ liệu</div>', unsafe_allow_html=True)
                st.dataframe(build_data_quality_audit(raw_df, clean_df), width="stretch", hide_index=True)
            with st.container(border=True):
                out_summary, out_table = detect_iqr_outliers(clean_df, year=selected_co2_year, metric="co2_per_capita", top_n=8)
                st.markdown(
                    f'<div class="chart-heading">Ngoại lai Tukey 1,5×IQR ({out_summary["outlier_count"]} nước vượt {out_summary["upper_fence"]} tấn/người)</div>',
                    unsafe_allow_html=True,
                )
                st.dataframe(out_table, width="stretch", hide_index=True)
            with st.container(border=True):
                st.markdown(f'<div class="chart-heading">Thống kê Mô tả 6 Biến Cốt lõi (Năm {latest_gdp})</div>', unsafe_allow_html=True)
                st.dataframe(build_descriptive_stats_table(clean_df, year=latest_gdp), width="stretch", hide_index=True)
            with st.expander("Từ điển dữ liệu (Phân loại 5 nhóm thang đo)"):
                st.dataframe(pd.DataFrame(DATA_DICTIONARY), width="stretch", hide_index=True)

        with t_eda:
            with st.container(border=True):
                plot(build_univariate_eda_grid(clean_df, year=latest_gdp, vision_mode=vision_mode), width="stretch")
            with st.container(border=True):
                plot(build_eda_splom(clean_df, year=latest_gdp, vision_mode=vision_mode), width="stretch")

        with t_miss:
            missing_matrix = compute_missingness_matrix(raw_df, columns=MISSING_EDA_COLUMNS, row_group_col="decade")
            col_m1, col_m2 = st.columns([1.35, 1], gap="medium")
            with col_m1:
                with st.container(border=True):
                    plot(build_missingness_heatmap(missing_matrix, vision_mode=vision_mode), width="stretch")
            with col_m2:
                with st.container(border=True):
                    plot(
                        build_missingness_by_income_bar(raw_df, columns=MISSING_EDA_COLUMNS, start_year=1990, vision_mode=vision_mode),
                        width="stretch",
                    )
            with st.container(border=True):
                st.markdown('<div class="chart-heading">Báo cáo Xử lý Dữ liệu Thiếu & So sánh phân phối (KS mô tả)</div>', unsafe_allow_html=True)
                st.dataframe(bundle.imputation_report, width="stretch", hide_index=True)
                st.caption("Các mẫu trước và sau nội suy trùng nhau phần lớn. KS chỉ mô tả, không chứng minh tương đương.")
            with st.container(border=True):
                plot(
                    build_accessibility_3way_audit(clean_df, year=selected_co2_year, metric="co2_per_capita"),
                    width="stretch",
                )
                st.dataframe(pd.DataFrame(get_hsl_palette_table()), width="stretch", hide_index=True)
            with st.expander("Độ phủ theo nhóm và năm"):
                st.dataframe(bundle.coverage, width="stretch")
