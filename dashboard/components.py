import pandas as pd
import streamlit as st
from src.data_pipeline import OWIDDatasetBundle

def render_header(bundle: OWIDDatasetBundle, focus_country: str, vision_label: str) -> None:
    st.markdown(
        f"""
        <div class="bi-header">
            <div class="bi-kicker">SGU26 Data Visualization • Executive BI Dashboard (Our World in Data)</div>
            <div class="bi-title">Chuyển dịch Năng lượng &amp; Phát thải CO₂ Toàn cầu (1990–2025)</div>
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

    if not f_now.empty and pd.notna(f_now.co2_per_capita.iloc[0]):
        f_pc = float(f_now["co2_per_capita"].iloc[0])
        f_pc_delta = (
            f"{f_pc - float(f_prev['co2_per_capita'].iloc[0]):+.2f} tấn vs 10 năm trước"
            if not f_prev.empty and pd.notna(f_prev["co2_per_capita"].iloc[0])
            else None
        )
        c3.metric(f"CO₂/người — {focus_country} ({co2_year})", f"{f_pc:.2f} tấn", f_pc_delta, delta_color="inverse")

    else:
        c3.metric(f"CO₂/người · {focus_country} ({co2_year})", "N/A")
        c3.caption("Không có dữ liệu năm đã chọn")
    if not f_elec.empty and pd.notna(f_elec["renewables_share_elec"].iloc[0]):
        e_val = float(f_elec["renewables_share_elec"].iloc[0])
        e_delta = (
            f"{e_val - float(f_elec_2010['renewables_share_elec'].iloc[0]):+.1f} điểm % vs 2010"
            if not f_elec_2010.empty and pd.notna(f_elec_2010["renewables_share_elec"].iloc[0])
            else None
        )
        c4.metric(f"Điện tái tạo — {focus_country} ({elec_year})", f"{e_val:.1f}%", e_delta)
    else:
        c4.metric(f"Điện tái tạo ({elec_year})", "N/A")
        c4.caption("Chưa có dữ liệu cho quốc gia này")
