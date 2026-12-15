from __future__ import annotations

from html import escape
from pathlib import Path
import re

import pandas as pd
import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets" / "images"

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
from src.insights import changes, kaya_check
from dashboard.filters import DashboardFilters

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
    if any(t.type in ("choropleth","bar") for t in figure.data) and len(figure.data)==1:
        figure.update_layout(height=400)
        if figure.data[0].type=="choropleth":
            figure.update_layout(margin=dict(l=0,r=2,t=10,b=16))
            figure.update_traces(colorbar=dict(orientation="h",y=-.1,len=.88,title_text=""))
        else:
            figure.update_layout(margin=dict(l=85,r=62,t=16,b=55))
    if figure.layout.annotations:
        figure.layout.annotations = [a for a in figure.layout.annotations if a.name != "source"]
    if not figure.data:
        st.caption("Không có đủ quan sát trong khoảng đã chọn.")
        return
    st.plotly_chart(figure, theme=None, **kwargs)


def render(page: int, bundle: OWIDDatasetBundle, filters: DashboardFilters,
           latest_co2: int, latest_gdp: int, latest_elec: int):
    clean_df, raw_df = bundle.clean_countries, bundle.raw_countries
    world_df, income_agg = bundle.world_series, bundle.income_aggregates
    focus_country, selected_co2_year = filters.country, filters.year
    year_range, top_n, vision_mode = filters.period, filters.top_n, filters.vision
    if page == 0:
        leader = clean_df.query("year == @selected_co2_year").nlargest(1, "co2").iloc[0]
        st.markdown(
            f'<div class="editorial-note"><b>Năm {int(leader.year)}:</b> {escape(str(leader.country))} dẫn đầu toàn cầu với '
            f'<b>{vi(leader.co2, 0)} Mt CO₂</b> theo ranh giới lãnh thổ.</div>',
            unsafe_allow_html=True,
        )
        map_metric = st.segmented_control(
            "Chọn chỉ số bản đồ toàn cầu",
            options=["co2_per_capita", "renewables_share_elec"],
            key="map_metric",
            format_func=lambda m: "CO₂ bình quân đầu người (tấn)" if m == "co2_per_capita" else "Tỷ trọng điện tái tạo (%)",
        )
        map_metric = map_metric or "co2_per_capita"
        map_year = selected_co2_year if map_metric == "co2_per_capita" else min(selected_co2_year, latest_elec)

        col_l, col_r = st.columns([1.45,1])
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

        if focus_country not in clean_df[clean_df.year.eq(selected_co2_year)].nlargest(top_n,"co2").country.values:
            st.caption(f"{focus_country} không thuộc Top {top_n} năm {selected_co2_year}.")
        with st.container(border=True):
            plot(
                build_annual_vs_cumulative_comparison(clean_df, year=selected_co2_year, top_n=top_n, vision_mode=vision_mode),
                width="stretch",
            )

        with st.container(border=True):
            fig_ts, _ = build_emissions_timeseries_with_forecast(
                income_agg,
                world_df,
                year_range=year_range,
                horizon_years=10,
                vision_mode=vision_mode,
            )
            plot(fig_ts, width="stretch")

        c_a, c_b = st.container(), st.container()
        with c_a:
            with st.container(border=True):
                plot(
                    build_emitters_bump_chart(clean_df, start_year=year_range[0], end_year=year_range[1], top_n=top_n, focus_country=focus_country, vision_mode=vision_mode),
                    width="stretch",
                )
        with c_b:
            boundary_svg = ASSETS_DIR / "diagram_carbon_boundary.svg"
            if boundary_svg.exists():
                with st.expander("Sơ đồ cơ chế: Phân biệt CO₂ theo Sản xuất và Tiêu dùng", expanded=False):
                    st.image(str(boundary_svg), caption="Sơ đồ phân biệt ranh giới hạch toán CO₂ theo sản xuất lãnh thổ và theo tiêu dùng.", width="stretch")
            with st.container(border=True):
                plot(
                    build_production_vs_consumption_co2(clean_df, vision_mode=vision_mode),
                    width="stretch",
                )


    elif page == 1:
        st.caption("Sáu nền kinh tế được chọn. Biểu đồ cơ cấu bên dưới theo quốc gia trong thanh bên.")
        st.subheader("Việt Nam và năm nước ASEAN trên cùng thang đo")
        if focus_country not in ASEAN_COUNTRIES:
            st.caption(f"{focus_country} nằm ngoài mẫu ASEAN. Biểu đồ cơ cấu vẫn theo nước đã chọn.")
        asean_metric = st.radio(
            "Chỉ số so sánh ASEAN",
            options=["co2_per_capita", "renewables_share_elec"],
            horizontal=True, key="asean_metric",
            format_func=lambda m: "CO₂/người (tấn)" if m == "co2_per_capita" else "Tỷ trọng điện tái tạo (%)",
        )
        start, requested = year_range
        limit = resolve_analysis_period(clean_df, asean_metric, requested, start)
        if limit.notice:
            st.caption(limit.notice)
        try:
            end = resolve_common_year(clean_df,[asean_metric],limit.year,ASEAN_COUNTRIES)
        except ValueError:
            end = start-1
        if end < start:
            st.warning("Không có năm chung cho sáu nước trong kỳ. Hãy mở rộng khoảng thời gian.")
        else:
            if end != limit.year:
                st.caption(f"Năm cuối đủ sáu nước là {end}.")
            region = clean_df[clean_df.country.isin(ASEAN_COUNTRIES) & clean_df.year.between(start,end)]
            values = region.pivot(index="country",columns="year",values=asean_metric)
            change = values[end].sub(values[start]).dropna()
            if start < end and not change.empty:
                unit = "điểm phần trăm" if asean_metric=="renewables_share_elec" else "tấn/người"
                st.markdown(
                    f'<div class="editorial-note"><b>Giai đoạn {start}–{end}:</b> {escape(str(values[end].idxmax()))} đạt mức cao nhất cuối kỳ; '
                    f'{escape(str(change.idxmax()))} ghi nhận mức thay đổi lớn nhất ({vi(change.max())} {unit}).</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.caption("Chỉ có một mốc hoặc thiếu dữ liệu đầu kỳ, không tính thay đổi.")
            with st.container(border=True):
                plot(build_asean_small_multiples(clean_df, metric=asean_metric,start_year=start,
                     end_year=end,focus_country=focus_country,vision_mode=vision_mode))
                with st.expander("Bảng số liệu ASEAN"):
                    st.dataframe(values)
        energy_end = min(requested,latest_elec)
        if start < energy_end:
            with st.container(border=True):
                plot(build_renewables_slopegraph(clean_df, start_year=start, end_year=energy_end,
                     top_n=top_n,focus_country=focus_country,vision_mode=vision_mode))
        if start <= energy_end:
            with st.container(border=True):
                plot(build_fuel_and_electricity_mix(clean_df,world_df,focus_country=focus_country,
                     start_year=start,end_year=energy_end,vision_mode=vision_mode))
        else:
            st.warning(f"Điện chỉ đủ độ phủ đến {energy_end}. Hãy chọn năm bắt đầu sớm hơn.")
        solar_map = ASSETS_DIR / "vietnam_solar_potential_solargis.png"
        if solar_map.exists():
            with st.container(border=True):
                st.markdown('<div class="chart-heading">Bản đồ tiềm năng điện mặt trời Việt Nam (PVOUT)</div>', unsafe_allow_html=True)
                st.markdown('<div class="chart-subtitle">Bức xạ quang điện tập trung tại Nam Trung Bộ và Tây Nguyên, lệch pha không gian với các trung tâm phụ tải lớn ở miền Bắc.</div>', unsafe_allow_html=True)
                c_map, c_txt = st.columns([1.05, 1.35])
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

    elif page == 2:
        st.caption(f"Chỉ tiêu GDP dừng ở {latest_gdp}. Quỹ đạo bình quân đầu người không đủ để kết luận tổng CO₂ giảm.")
        kaya_svg = ASSETS_DIR / "diagram_kaya_vietnam.svg"
        if kaya_svg.exists():
            with st.container(border=True):
                st.image(str(kaya_svg), caption="Phân rã đồng nhất thức Kaya đối với Việt Nam giai đoạn 2010–2022.", width="stretch")
        with st.container(border=True):
            plot(
                build_kaya_identity_small_multiples(clean_df, base_year=1995, end_year=latest_gdp, vision_mode=vision_mode),
                width="stretch",
            )

        with st.expander("Kiểm chứng tổng GDP và CO₂ · thay đổi 1990–2022 (%)"):
            st.dataframe(changes(clean_df))
            st.caption(f"Sai số tái tạo Kaya lớn nhất {kaya_check(clean_df).error_pct.abs().max():.3f}%")
        m1, m2 = st.container(), st.container()
        with m1:
            with st.container(border=True):
                plot(
                    build_decoupling_trajectory(clean_df, start_year=1990, end_year=latest_gdp, vision_mode=vision_mode),
                    width="stretch",
                )
        with m2:
            with st.container(border=True):
                plot(
                    build_decoupling_bubble_loess(clean_df, year=latest_gdp, focus_country=focus_country, vision_mode=vision_mode),
                    width="stretch",
                )

        p1, p2 = st.container(), st.container()
        with p1:
            with st.container(border=True):
                plot(
                    build_parallel_coordinates_multivariate(clean_df, year=latest_gdp, vision_mode=vision_mode),
                    width="stretch",
                )
        with p2:
            with st.container(border=True):
                plot(
                    build_correlation_matrix_seriated(clean_df, year=latest_gdp, vision_mode=vision_mode),
                    width="stretch",
                )


    elif page == 3:
        st.caption("Mỗi quốc gia có trọng số như nhau. Dự báo toàn cầu dùng chuỗi từ 2000, độc lập với năm so sánh.")
        backtest_svg = ASSETS_DIR / "diagram_expanding_backtest.svg"
        if backtest_svg.exists():
            with st.container(border=True):
                st.image(str(backtest_svg), caption="Sơ đồ kiểm định cuốn chiếu mở rộng (Expanding-Window Backtesting) và phân biệt CI với PI.", width="stretch")
        with st.container(border=True):
            fig_fc, comp_table = build_forecast_comparison_and_residuals(world_df, fit_start_year=2000, horizon_years=10, vision_mode=vision_mode)
            plot(fig_fc, width="stretch")
            st.dataframe(comp_table, width="stretch", hide_index=True)

        c1, c2 = st.columns(2)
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

        with st.container(border=True):
            plot(
                build_histogram_binwidth_sensitivity(clean_df, year=selected_co2_year, metric="co2_per_capita", vision_mode=vision_mode),
                width="stretch",
            )

        latest_slice = clean_df[
            (clean_df["year"] == selected_co2_year) & clean_df["income_group"].isin(INCOME_GROUP_ORDER)
        ]
        kw_res, posthoc_df = run_income_group_hypothesis_tests(
            latest_slice, group_col="income_group", value_col="co2_per_capita", group_order=INCOME_GROUP_ORDER
        )
        boot_df = bootstrap_group_ci(latest_slice, group_col="income_group", value_col="co2_per_capita", n_boot=2000)

        t1, t2 = st.columns(2)
        with t1:
            st.caption(f"Bootstrap 95% CI (2.000 lần lặp) — Năm {selected_co2_year}")
            st.dataframe(boot_df.round(2), width="stretch", hide_index=True)
        with t2:
            st.caption(f"Kiểm định Kruskal-Wallis: H = {kw_res['kruskal_h']:.2f}, p = {kw_res['kruskal_p']:.2e}")
            st.dataframe(posthoc_df, width="stretch", hide_index=True)


        st.caption(f"ε² = {kw_res['epsilon_squared']:.3f} · Dấu của hệ số rank-biserial dương khi nhóm A có xu hướng cao hơn nhóm B.")
    else:
        st.markdown(
            '<div class="editorial-note"><b>Exploratory Data Analysis (EDA):</b> Kiểm toán chất lượng dữ liệu thô, '
            "thống kê mô tả (Skewness/Kurtosis/IQR), phát hiện ngoại lai Tukey 1,5×IQR, phân bố đơn biến 2×3 và ma trận tán xạ SPLOM.</div>",
            unsafe_allow_html=True,
        )
        pipeline_svg = ASSETS_DIR / "diagram_data_pipeline.svg"
        if pipeline_svg.exists():
            with st.container(border=True):
                st.image(str(pipeline_svg), caption="Quy trình tích hợp, xác thực SHA-256, kiểm toán chất lượng và phân tích ba tầng (SGU26).", width="stretch")
        e1, e2 = st.columns([1.05, 1.25])
        with e1:
            st.subheader("Kiểm toán Chất lượng Dữ liệu")
            st.dataframe(build_data_quality_audit(raw_df, clean_df), width="stretch", hide_index=True)
        with e2:
            out_summary, out_table = detect_iqr_outliers(clean_df, year=selected_co2_year, metric="co2_per_capita", top_n=8)
            st.subheader(f"Phát hiện Ngoại lai Tukey 1.5×IQR ({out_summary['outlier_count']} nước vượt {out_summary['upper_fence']} tấn/người)")
            st.dataframe(out_table, width="stretch", hide_index=True)

        st.subheader(f"Thống kê Mô tả 6 Biến Cốt lõi (Năm {latest_gdp})")
        st.dataframe(build_descriptive_stats_table(clean_df, year=latest_gdp), width="stretch", hide_index=True)

        with st.container(border=True):
            plot(build_univariate_eda_grid(clean_df, year=latest_gdp, vision_mode=vision_mode), width="stretch")
        with st.container(border=True):
            plot(build_eda_splom(clean_df, year=latest_gdp, vision_mode=vision_mode), width="stretch")

        missing_matrix = compute_missingness_matrix(raw_df, columns=MISSING_EDA_COLUMNS, row_group_col="decade")
        col_m1, col_m2 = st.columns([1.4,1])
        with col_m1:
            with st.container(border=True):
                plot(build_missingness_heatmap(missing_matrix, vision_mode=vision_mode), width="stretch")
        with col_m2:
            with st.container(border=True):
                plot(
                    build_missingness_by_income_bar(raw_df, columns=MISSING_EDA_COLUMNS, start_year=1990, vision_mode=vision_mode),
                    width="stretch",
                )

        st.subheader("Báo cáo Xử lý Dữ liệu Thiếu & So sánh phân phối (KS-Test)")
        st.dataframe(bundle.imputation_report, width="stretch", hide_index=True)

        st.subheader("Kiểm chứng Hệ màu HSL — 3 Chế độ Thị giác (Mục 2.1)")
        with st.container(border=True):
            plot(
                build_accessibility_3way_audit(clean_df, year=selected_co2_year, metric="co2_per_capita"),
                width="stretch",
            )
        st.dataframe(pd.DataFrame(get_hsl_palette_table()), width="stretch", hide_index=True)

        with st.expander("Từ điển dữ liệu (Phân loại 5 nhóm thang đo — Mục 1.1)"):
            st.dataframe(pd.DataFrame(DATA_DICTIONARY), width="stretch", hide_index=True)

        st.caption("Các mẫu trước và sau nội suy trùng nhau phần lớn. KS chỉ mô tả, không chứng minh tương đương.")
        with st.expander("Độ phủ theo nhóm và năm"):
            st.dataframe(bundle.coverage)
