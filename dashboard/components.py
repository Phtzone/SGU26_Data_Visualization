import pandas as pd
import streamlit as st
from src.analysis_context import vi
from src.data_pipeline import OWIDDatasetBundle

def render_header(bundle: OWIDDatasetBundle, focus_country: str, vision_label: str) -> None:
    st.markdown(
        f"""
        <div class="bi-header">
            <div class="bi-header-left">
                <div class="bi-kicker">SGU26 · Executive Energy &amp; Carbon Analytics</div>
                <div class="bi-title">Phát thải CO₂ Toàn cầu và Chuyển dịch Năng lượng</div>
                <p class="bi-sub">
                    {vi(bundle.raw_full_row_count,0)} quan sát thô (Our World in Data) · Trọng tâm: <b>{focus_country}</b>
                </p>
            </div>
            <div class="bi-badge">Chế độ thị giác: {vision_label}</div>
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
    def delta(value, prior, column, unit, year, digits=2, relative=False):
        if prior.empty or pd.isna(prior[column].iloc[0]) or pd.isna(value):
            return None
        base = float(prior[column].iloc[0])
        if relative and base == 0:
            return None
        change = 100 * (value / base - 1) if relative else value - base
        return f"{'+' if change >= 0 else ''}{vi(change,digits)}{unit} so với {year}"

    for card, label, key, unit, digits in [
        (c1, "Tổng CO₂ toàn cầu", "co2", " Mt", 0),
        (c2, "CO₂/người toàn cầu", "co2_per_capita", " tấn", 2),
        (c3, f"CO₂/người · {focus_country}", "co2_per_capita", " tấn", 2),
        (c4, f"Điện tái tạo · {focus_country}", "renewables_share_elec", "%", 2),
    ]:
        year = elec_year if card is c4 else co2_year
        current = f_elec if card is c4 else f_now if card is c3 else w_now
        value = None if current.empty else current[key].iloc[0]
        title = f"{label} ({year})"
        if pd.isna(value):
            card.metric(title, "N/A")
            card.caption("Không có dữ liệu năm đã chọn")
            continue
        if card is c4:
            diff = delta(value, f_elec_2010, key, " điểm %", 2010) if year > 2010 else None
        elif card is c1:
            diff = delta(value, w_prev, key, "%", year-10, 1, relative=True)
        else:
            diff = delta(value, f_prev if card is c3 else w_prev, key, unit, year-10)
        card.metric(title, vi(value,digits)+unit, diff, delta_color="off")
