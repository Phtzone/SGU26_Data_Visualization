from __future__ import annotations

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
    build_owid_bundle,
    latest_complete_year,
)
from src.stats_utils import (
    bootstrap_group_ci,
    compute_missingness_matrix,
    run_income_group_hypothesis_tests,
)
from src.theme import (
    INCOME_GROUP_ORDER,
    VisionMode,
    get_hsl_palette_table,
    inject_dashboard_css,
)


st.set_page_config(
    page_title="Global Energy & CO₂ Transition — Executive BI",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(inject_dashboard_css(), unsafe_allow_html=True)


@st.cache_data(show_spinner="Đang tải & chuẩn hóa dữ liệu Our World in Data...")
def load_bundle() -> OWIDDatasetBundle:
    return build_owid_bundle(analysis_start_year=1990)


VISION_LABELS: dict[str, VisionMode] = {
    "Hệ màu HSL Chuẩn": "normal",
    "Mô phỏng Mù màu (Deuteranopia)": "deuteranopia",
    "Kiểm tra In trắng đen (Grayscale)": "grayscale",
}


def render_header(bundle: OWIDDatasetBundle, focus_country: str, vision_label: str) -> None:
    st.markdown(
        f"""
        <div class="bi-header">
            <div class="bi-kicker">SGU26 Data Visualization • Executive BI Dashboard (Our World in Data)</div>
            <div class="bi-title">Chuyển dịch Năng lượng &amp; Phát thải CO₂ Toàn cầu (1950–2025)</div>
            <p class="bi-sub">
                {bundle.raw_full_row_count:,} dòng dữ liệu thô • Quốc gia trọng tâm: <b>{focus_country}</b> •
                Chế độ thị giác: <b>{vision_label}</b>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_strip(
    bundle: OWIDDatasetBundle,
    *,
    co2_year: int,
    elec_year: int,
    focus_country: str,
) -> None:
    world_df = bundle.world_series
    clean_df = bundle.clean_countries

    w_now = world_df[world_df["year"] == co2_year]
    w_prev = world_df[world_df["year"] == co2_year - 10]
    f_now = clean_df[(clean_df["country"] == focus_country) & (clean_df["year"] == co2_year)]
    f_prev = clean_df[(clean_df["country"] == focus_country) & (clean_df["year"] == co2_year - 10)]
    f_elec = clean_df[(clean_df["country"] == focus_country) & (clean_df["year"] == elec_year)]
    f_elec_2010 = clean_df[(clean_df["country"] == focus_country) & (clean_df["year"] == 2010)]

    c1, c2, c3, c4 = st.columns(4)
    if not w_now.empty and not w_prev.empty:
        w_val = float(w_now["co2"].iloc[0])
        w_delta = (w_val - float(w_prev["co2"].iloc[0])) / float(w_prev["co2"].iloc[0]) * 100.0
        c1.metric(f"Tổng CO₂ Toàn cầu ({co2_year})", f"{w_val:,.0f} Mt", f"{w_delta:+.1f}% vs 10 năm trước", delta_color="inverse")

        w_pc = float(w_now["co2_per_capita"].iloc[0])
        w_pc_delta = w_pc - float(w_prev["co2_per_capita"].iloc[0])
        c2.metric(f"CO₂/người Toàn cầu ({co2_year})", f"{w_pc:.2f} tấn", f"{w_pc_delta:+.2f} tấn vs 10 năm trước", delta_color="inverse")

    if not f_now.empty:
        f_pc = float(f_now["co2_per_capita"].iloc[0])
        f_pc_delta = (
            f"{f_pc - float(f_prev['co2_per_capita'].iloc[0]):+.2f} tấn vs 10 năm trước"
            if not f_prev.empty and pd.notna(f_prev["co2_per_capita"].iloc[0])
            else None
        )
        c3.metric(f"CO₂/người — {focus_country} ({co2_year})", f"{f_pc:.2f} tấn", f_pc_delta, delta_color="inverse")

    if not f_elec.empty and pd.notna(f_elec["renewables_share_elec"].iloc[0]):
        e_val = float(f_elec["renewables_share_elec"].iloc[0])
        e_delta = (
            f"{e_val - float(f_elec_2010['renewables_share_elec'].iloc[0]):+.1f} điểm % vs 2010"
            if not f_elec_2010.empty and pd.notna(f_elec_2010["renewables_share_elec"].iloc[0])
            else None
        )
        c4.metric(f"Điện tái tạo — {focus_country} ({elec_year})", f"{e_val:.1f}%", e_delta)


def main() -> None:
    try:
        bundle = load_bundle()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.info("Chạy lệnh `python scripts/fetch_owid_data.py` để tải dữ liệu chính thống từ Our World in Data.")
        return

    clean_df = bundle.clean_countries
    raw_df = bundle.raw_countries
    income_agg = bundle.income_aggregates
    world_df = bundle.world_series

    latest_co2 = latest_complete_year(clean_df, "co2_per_capita", min_countries=150)
    latest_elec = latest_complete_year(clean_df, "renewables_share_elec", min_countries=150)
    latest_gdp = latest_complete_year(clean_df, "gdp_per_capita", min_countries=120)

    all_countries = sorted(clean_df["country"].dropna().unique().tolist())
    default_idx = all_countries.index("Vietnam") if "Vietnam" in all_countries else 0

    with st.sidebar:
        st.header("Bộ lọc Điều hành (Slicers)")
        focus_country = st.selectbox("Quốc gia trọng tâm (Linked Highlight)", options=all_countries, index=default_idx)
        selected_co2_year = st.slider("Năm phân tích CO₂", min_value=1995, max_value=latest_co2, value=latest_co2)
        year_range = st.slider("Khoảng thời gian chuỗi xu hướng", min_value=1990, max_value=latest_co2, value=(1990, latest_co2))
        top_n = st.slider("Top quốc gia xếp hạng", min_value=6, max_value=15, value=10)

        st.divider()
        st.subheader("Kiểm chứng Thị giác (Mục 2.1)")
        vision_label = st.radio("Chế độ màu sắc", options=list(VISION_LABELS.keys()), index=0)
        vision_mode: VisionMode = VISION_LABELS[vision_label]

        st.divider()
        csv_bytes = clean_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Tải dữ liệu sạch (.CSV cho Power BI)",
            data=csv_bytes,
            file_name="owid_clean_countries_1990_2025.csv",
            mime="text/csv",
            use_container_width=True,
        )

    render_header(bundle, focus_country, vision_label)
    render_kpi_strip(bundle, co2_year=selected_co2_year, elec_year=latest_elec, focus_country=focus_country)

    tab_eda, tab1, tab2, tab3, tab4 = st.tabs(
        [
            "0. Khám phá Dữ liệu (EDA)",
            "1. Chiến lược Toàn cầu & ASEAN (US1)",
            "2. Chuyển dịch, Kaya & Dự báo 2035 (US1/US2)",
            "3. Thống kê, Đa biến & Kiểm định 95% CI (US2)",
            "4. Dữ liệu Thiếu & Hệ màu HSL (Mục 2.1 & 2.3)",
        ]
    )

    with tab_eda:
        st.markdown(
            '<div class="insight-card"><b>Exploratory Data Analysis (EDA):</b> Kiểm toán chất lượng dữ liệu thô, '
            "thống kê mô tả (Skewness/Kurtosis/IQR), phát hiện ngoại lai Tukey 1.5×IQR, phân bố đơn biến 2×3 và ma trận tán xạ SPLOM.</div>",
            unsafe_allow_html=True,
        )
        e1, e2 = st.columns([1.05, 1.25])
        with e1:
            st.subheader("Kiểm toán Chất lượng Dữ liệu")
            st.dataframe(build_data_quality_audit(raw_df, clean_df), use_container_width=True, hide_index=True)
        with e2:
            out_summary, out_table = detect_iqr_outliers(clean_df, year=selected_co2_year, metric="co2_per_capita", top_n=8)
            st.subheader(f"Phát hiện Ngoại lai Tukey 1.5×IQR ({out_summary['outlier_count']} nước vượt {out_summary['upper_fence']} tấn/người)")
            st.dataframe(out_table, use_container_width=True, hide_index=True)

        st.subheader(f"Thống kê Mô tả 6 Biến Cốt lõi (Năm {latest_gdp})")
        st.dataframe(build_descriptive_stats_table(clean_df, year=latest_gdp), use_container_width=True, hide_index=True)

        with st.container(border=True):
            st.plotly_chart(build_univariate_eda_grid(clean_df, year=latest_gdp, vision_mode=vision_mode), use_container_width=True)
        with st.container(border=True):
            st.plotly_chart(build_eda_splom(clean_df, year=latest_gdp, vision_mode=vision_mode), use_container_width=True)

    with tab1:
        st.markdown(
            '<div class="insight-card"><b>User Story 1 (Chiến lược):</b> Đối chiếu trách nhiệm phát thải hiện tại vs tích lũy lịch sử, '
            "phân bố địa lý toàn cầu, hiệu ứng thương mại (sản xuất vs tiêu dùng) và vị thế Việt Nam trong ASEAN.</div>",
            unsafe_allow_html=True,
        )
        map_metric = st.segmented_control(
            "Chọn chỉ số bản đồ toàn cầu",
            options=["co2_per_capita", "renewables_share_elec"],
            default="co2_per_capita",
            format_func=lambda m: "CO₂ bình quân đầu người (tấn)" if m == "co2_per_capita" else "Tỷ trọng điện tái tạo (%)",
        )
        map_year = selected_co2_year if map_metric == "co2_per_capita" else min(selected_co2_year, latest_elec)

        col_l, col_r = st.columns([1.35, 1.0])
        with col_l:
            with st.container(border=True):
                st.plotly_chart(
                    build_global_choropleth(clean_df, year=map_year, metric=map_metric, focus_country=focus_country, vision_mode=vision_mode),
                    use_container_width=True,
                )
        with col_r:
            with st.container(border=True):
                st.plotly_chart(
                    build_top_countries_horizontal_bar(clean_df, year=selected_co2_year, metric="co2", top_n=top_n, focus_country=focus_country, vision_mode=vision_mode),
                    use_container_width=True,
                )

        with st.container(border=True):
            st.plotly_chart(
                build_annual_vs_cumulative_comparison(clean_df, year=selected_co2_year, top_n=top_n, vision_mode=vision_mode),
                use_container_width=True,
            )

        c_a, c_b = st.columns(2)
        with c_a:
            with st.container(border=True):
                st.plotly_chart(
                    build_emitters_bump_chart(clean_df, start_year=year_range[0], end_year=year_range[1], top_n=8, vision_mode=vision_mode),
                    use_container_width=True,
                )
        with c_b:
            with st.container(border=True):
                st.plotly_chart(
                    build_production_vs_consumption_co2(clean_df, vision_mode=vision_mode),
                    use_container_width=True,
                )

        st.subheader("Case Study: Việt Nam trong 6 nền kinh tế ASEAN (Small Multiples — Common Scale)")
        asean_metric = st.radio(
            "Chỉ số so sánh ASEAN",
            options=["co2_per_capita", "renewables_share_elec"],
            horizontal=True,
            format_func=lambda m: "CO₂/người (tấn)" if m == "co2_per_capita" else "Tỷ trọng điện tái tạo (%)",
        )
        with st.container(border=True):
            st.plotly_chart(
                build_asean_small_multiples(clean_df, metric=asean_metric, start_year=2000, vision_mode=vision_mode),
                use_container_width=True,
            )

    with tab2:
        with st.container(border=True):
            fig_ts, _ = build_emissions_timeseries_with_forecast(
                income_agg,
                world_df,
                year_range=year_range,
                horizon_years=10,
                vision_mode=vision_mode,
            )
            st.plotly_chart(fig_ts, use_container_width=True)

        col1, col2 = st.columns(2)
        with col1:
            with st.container(border=True):
                st.plotly_chart(
                    build_renewables_slopegraph(clean_df, start_year=2010, end_year=latest_elec, top_n=10, focus_country=focus_country, vision_mode=vision_mode),
                    use_container_width=True,
                )
        with col2:
            with st.container(border=True):
                st.plotly_chart(
                    build_fuel_and_electricity_mix(clean_df, world_df, focus_country=focus_country, start_year=2000, vision_mode=vision_mode),
                    use_container_width=True,
                )

        with st.container(border=True):
            st.plotly_chart(
                build_kaya_identity_small_multiples(clean_df, base_year=1995, end_year=latest_gdp, vision_mode=vision_mode),
                use_container_width=True,
            )

        with st.container(border=True):
            fig_fc, comp_table = build_forecast_comparison_and_residuals(world_df, fit_start_year=2000, horizon_years=10, vision_mode=vision_mode)
            st.plotly_chart(fig_fc, use_container_width=True)
            st.dataframe(comp_table, use_container_width=True, hide_index=True)

    with tab3:
        st.markdown(
            '<div class="insight-card"><b>User Story 2 (Thống kê & Đa biến):</b> Khảo sát độ nhạy binwidth, phân phối lệch phải, '
            "khoảng tin cậy Bootstrap 95% CI, kiểm định Kruskal-Wallis / Mann-Whitney U, quỹ đạo Decoupling và tọa độ song song 6 chiều.</div>",
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.plotly_chart(
                    build_distribution_violin_box(clean_df, year=selected_co2_year, metric="co2_per_capita", vision_mode=vision_mode),
                    use_container_width=True,
                )
        with c2:
            with st.container(border=True):
                fig_ci, _ = build_ci_error_bar_chart(clean_df, year=selected_co2_year, metric="co2_per_capita", vision_mode=vision_mode)
                st.plotly_chart(fig_ci, use_container_width=True)

        with st.container(border=True):
            st.plotly_chart(
                build_histogram_binwidth_sensitivity(clean_df, year=selected_co2_year, metric="co2_per_capita", vision_mode=vision_mode),
                use_container_width=True,
            )

        latest_slice = clean_df[
            (clean_df["year"] == selected_co2_year) & clean_df["income_group"].isin(INCOME_GROUP_ORDER)
        ]
        kw_res, posthoc_df = run_income_group_hypothesis_tests(
            latest_slice, group_col="income_group", value_col="co2_per_capita", group_order=INCOME_GROUP_ORDER
        )
        boot_df = bootstrap_group_ci(latest_slice, group_col="income_group", value_col="co2_per_capita", n_boot=1000)

        t1, t2 = st.columns(2)
        with t1:
            st.caption(f"Bootstrap 95% CI (1.000 lần lặp) — Năm {selected_co2_year}")
            st.dataframe(boot_df.round(2), use_container_width=True, hide_index=True)
        with t2:
            st.caption(f"Kiểm định Kruskal-Wallis: H = {kw_res['kruskal_h']:.2f}, p = {kw_res['kruskal_p']:.2e}")
            st.dataframe(posthoc_df, use_container_width=True, hide_index=True)

        m1, m2 = st.columns(2)
        with m1:
            with st.container(border=True):
                st.plotly_chart(
                    build_decoupling_trajectory(clean_df, start_year=1990, end_year=latest_gdp, vision_mode=vision_mode),
                    use_container_width=True,
                )
        with m2:
            with st.container(border=True):
                st.plotly_chart(
                    build_decoupling_bubble_loess(clean_df, year=latest_gdp, focus_country=focus_country, vision_mode=vision_mode),
                    use_container_width=True,
                )

        p1, p2 = st.columns([1.25, 1.0])
        with p1:
            with st.container(border=True):
                st.plotly_chart(
                    build_parallel_coordinates_multivariate(clean_df, year=latest_gdp, vision_mode=vision_mode),
                    use_container_width=True,
                )
        with p2:
            with st.container(border=True):
                st.plotly_chart(
                    build_correlation_matrix_seriated(clean_df, year=latest_gdp, vision_mode=vision_mode),
                    use_container_width=True,
                )

    with tab4:
        missing_matrix = compute_missingness_matrix(raw_df, columns=MISSING_EDA_COLUMNS, row_group_col="decade")
        col_m1, col_m2 = st.columns([1.35, 1.0])
        with col_m1:
            with st.container(border=True):
                st.plotly_chart(build_missingness_heatmap(missing_matrix, vision_mode=vision_mode), use_container_width=True)
        with col_m2:
            with st.container(border=True):
                st.plotly_chart(
                    build_missingness_by_income_bar(raw_df, columns=MISSING_EDA_COLUMNS, start_year=1990, vision_mode=vision_mode),
                    use_container_width=True,
                )

        st.subheader("Báo cáo Xử lý Dữ liệu Thiếu & Kiểm định Bảo toàn Phân phối (KS-Test)")
        st.dataframe(bundle.imputation_report, use_container_width=True, hide_index=True)

        st.subheader("Kiểm chứng Hệ màu HSL — 3 Chế độ Thị giác (Mục 2.1)")
        with st.container(border=True):
            st.plotly_chart(
                build_accessibility_3way_audit(clean_df, year=selected_co2_year, metric="co2_per_capita"),
                use_container_width=True,
            )
        st.dataframe(pd.DataFrame(get_hsl_palette_table()), use_container_width=True, hide_index=True)

        with st.expander("Từ điển dữ liệu (Phân loại 5 nhóm thang đo — Mục 1.1)"):
            st.dataframe(pd.DataFrame(DATA_DICTIONARY), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
