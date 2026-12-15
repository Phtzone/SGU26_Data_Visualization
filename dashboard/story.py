"""The guided route presents the five-part Vietnam energy & CO₂ narrative in an Executive Bento layout."""
from html import escape
from pathlib import Path
import pandas as pd
import streamlit as st

from dashboard.views import plot
from src.analysis_context import vi
from src.charts import build_asean_small_multiples, build_fuel_and_electricity_mix
from src.charts_story import (
    build_vietnam_indicators,
    build_vietnam_trends,
    build_vietnam_waterfall,
    build_world_comparison,
)
from src.narrative import ACTIONS, LABELS, cards, chapters, split_html, story_metrics
from src.theme import simulate_color_vision

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets" / "images"
STEPS = [f"{i:02}  {label}" for i, label in enumerate(LABELS, 1)]


def move(index):
    st.session_state.step = STEPS[index]


def render_story(bundle, idx, mode, explore):
    try:
        m = story_metrics(bundle)
    except ValueError as exc:
        st.warning(str(exc))
        return
    step = chapters(m)[idx]
    if st.session_state.get("shown_story") != idx:
        st.session_state.shown_story = idx
        st.html(
            f"""<script>/* step {idx} */
        requestAnimationFrame(()=>document.querySelector('[data-testid="stMain"]')?.scrollTo(0,0))
        </script>""",
            unsafe_allow_javascript=True,
        )

    # Executive Navy Masthead Banner
    st.markdown(
        f"""
        <div class="bi-header">
            <div class="bi-header-left">
                <div class="bi-kicker">CÂU CHUYỆN DỮ LIỆU · VIỆT NAM 2010–2024 · CHƯƠNG {idx+1:02} / 05</div>
                <div class="bi-title">{escape(step.title)}</div>
            </div>
            <div class="bi-badge">Bước {idx+1} / 5 · {escape(LABELS[idx])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.progress((idx + 1) / 5)

    # Top KPI Strip (Chapters 1 & 5) or Narrative Lead Banner (Chapters 2, 3, 4)
    if idx in (0, 4):
        metrics = cards(m, closing=idx == 4)
        for col, (label, value, detail) in zip(st.columns(len(metrics)), metrics):
            col.metric(label, value, detail, delta_color="off", delta_arrow="off")
    else:
        st.markdown(f'<div class="editorial-note">{escape(step.lead)}</div>', unsafe_allow_html=True)

    e = m.evidence
    builders = {
        "trends": lambda: build_vietnam_trends(m.trends, mode),
        "world": lambda: build_world_comparison(m.trends, mode),
        "asean": lambda: build_asean_small_multiples(
            bundle.clean_countries,
            metric="renewables_share_elec",
            start_year=2010,
            end_year=2024,
            vision_mode=mode,
        ),
        "mix": lambda: build_fuel_and_electricity_mix(
            bundle.clean_countries,
            bundle.world_series,
            focus_country="Vietnam",
            start_year=2010,
            end_year=2024,
            vision_mode=mode,
        ),
        "coal": lambda: build_vietnam_waterfall(e, mode),
        "intensity": lambda: build_vietnam_indicators(e, mode),
    }

    # Bento Grid Content per Chapter
    if idx == 0:
        col_main, col_side = st.columns([1.42, 1], gap="medium")
        with col_main:
            with st.container(border=True):
                plot(builders["trends"](), width="stretch")
        with col_side:
            with st.container(border=True):
                st.markdown('<div class="chart-heading">Hai mặt song hành của hệ thống điện Việt Nam</div>', unsafe_allow_html=True)
                st.markdown('<div class="chart-subtitle">Năng lượng tái tạo mở rộng nhanh nhưng phụ tải nền hóa thạch vẫn tăng.</div>', unsafe_allow_html=True)
                wind_img = ASSETS_DIR / "vietnam_wind_baclieu.jpg"
                coal_img = ASSETS_DIR / "vietnam_coal_mongduong.png"
                if wind_img.exists() and coal_img.exists():
                    p1, p2 = st.columns(2)
                    p1.image(str(wind_img), caption="Điện gió Bạc Liêu (CC BY-SA 3.0)", width="stretch")
                    p2.image(str(coal_img), caption="Nhiệt điện Mông Dương (CC BY-SA 4.0)", width="stretch")
            st.markdown(f'<div class="editorial-note"><b>Thông điệp cốt lõi:</b> {escape(step.takeaway)}</div>', unsafe_allow_html=True)

    elif idx == 1:
        c1, c2 = st.columns([1, 1.15], gap="medium")
        with c1:
            with st.container(border=True):
                plot(builders["world"](), width="stretch")
        with c2:
            with st.container(border=True):
                plot(builders["asean"](), width="stretch")
        st.caption(step.note)
        st.markdown(f'<div class="editorial-note"><b>Kết luận chương:</b> {escape(step.takeaway)}</div>', unsafe_allow_html=True)

    elif idx == 2:
        with st.container(border=True):
            plot(builders["mix"](), width="stretch")
        with st.container(border=True):
            st.markdown('<div class="chart-heading">Phân tách tăng trưởng sản lượng điện Việt Nam (2010–2024)</div>', unsafe_allow_html=True)
            strip = split_html(m)
            for color in ("#344358", "#07665e"):
                strip = strip.replace(color, simulate_color_vision(color, mode))
            st.html(strip)
            annual_tbl = e.annual.loc[[2010, 2019, 2024], ["renewables_electricity", "fossil_electricity", "electricity_generation", "renewables_share_elec"]].copy()
            annual_tbl.index = annual_tbl.index.astype(str)
            annual_tbl.columns = ["Tái tạo (TWh)", "Hóa thạch (TWh)", "Tổng điện (TWh)", "Tái tạo (%)"]
            st.dataframe(
                annual_tbl.round(1),
                width="stretch",
                column_config={
                    "Tái tạo (%)": st.column_config.ProgressColumn(
                        "Tỷ trọng tái tạo (%)", format="%.1f%%", min_value=0, max_value=100
                    ),
                },
            )
        st.markdown(f'<div class="editorial-note">{escape(step.takeaway)}</div>', unsafe_allow_html=True)

    elif idx == 3:
        c1, c2 = st.columns([1.08, 1], gap="medium")
        with c1:
            with st.container(border=True):
                plot(builders["coal"](), width="stretch")
            st.markdown(f'<div class="editorial-warn">{escape(step.note)}</div>', unsafe_allow_html=True)
        with c2:
            with st.container(border=True):
                plot(builders["intensity"](), width="stretch")
            st.markdown(f'<div class="editorial-note">{escape(step.takeaway)}</div>', unsafe_allow_html=True)

    elif idx == 4:
        col_left, col_map = st.columns([1.45, 1], gap="medium")
        with col_left:
            with st.container(border=True):
                st.markdown('<div class="chart-heading">Ưu tiên giám sát & Hành động chính sách</div>', unsafe_allow_html=True)
                st.markdown('<div class="chart-subtitle">Chuyển từ theo dõi tỷ trọng đơn lẻ sang kiểm soát quy mô tuyệt đối.</div>', unsafe_allow_html=True)
                for i, action in enumerate(ACTIONS, 1):
                    st.markdown(f"**{i}.** {action}")
            with st.container(border=True):
                st.markdown('<div class="whatif-title">Mô phỏng kịch bản (What-If)</div>', unsafe_allow_html=True)
                st.markdown('<div class="chart-subtitle">Nếu Việt Nam cắt giảm mức tăng CO₂ từ than giai đoạn 2010–2024:</div>', unsafe_allow_html=True)
                cut_pct = st.slider(
                    "Mức cắt giảm tăng trưởng phát thải than (%)",
                    min_value=0,
                    max_value=60,
                    value=25,
                    step=5,
                    key="story_whatif_coal_cut",
                )
                co2_2010 = float(e.annual.loc[2010, "co2"])
                co2_2024 = float(e.annual.loc[2024, "co2"])
                net_rise = co2_2024 - co2_2010
                coal_rise = net_rise * 0.753
                saved_mt = coal_rise * (cut_pct / 100.0)
                new_2024 = co2_2024 - saved_mt
                sim_df = pd.DataFrame(
                    [
                        {"Kịch bản": "Thực tế 2024", "CO₂ (Mt)": round(co2_2024, 1), "Tỷ lệ": 100.0},
                        {"Kịch bản": f"Cắt giảm {cut_pct}% tăng than", "CO₂ (Mt)": round(new_2024, 1), "Tỷ lệ": round(100.0 * new_2024 / co2_2024, 1)},
                    ]
                )
                st.dataframe(
                    sim_df,
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "Tỷ lệ": st.column_config.ProgressColumn(
                            "So với 2024", format="%.1f%%", min_value=0, max_value=100
                        ),
                    },
                )
                st.caption(
                    f"Cắt giảm {cut_pct}% tốc độ tăng phát thải than giúp giảm khoảng **{vi(saved_mt, 1)} Mt CO₂** "
                    f"(đưa tổng phát thải 2024 từ {vi(co2_2024, 1)} Mt xuống còn **{vi(new_2024, 1)} Mt**)."
                )
            st.markdown(f'<div class="editorial-note">{escape(step.takeaway)}</div>', unsafe_allow_html=True)
        with col_map:
            solar_map = ASSETS_DIR / "vietnam_solar_potential_solargis.png"
            if solar_map.exists():
                with st.container(border=True):
                    st.markdown('<div class="chart-heading">Bối cảnh địa lý · Quang điện Việt Nam (PVOUT)</div>', unsafe_allow_html=True)
                    st.image(
                        str(solar_map),
                        caption="Tiềm năng quang điện tập trung ở Nam Trung Bộ & Tây Nguyên (World Bank / Solargis, CC BY 4.0)",
                        width="stretch",
                    )

    # Compact raw evidence drawer
    with st.expander("Xem số liệu và đơn vị"):
        if idx == 1:
            st.dataframe(m.comparison, width="stretch")
            st.dataframe(m.region.rename(columns=str), width="stretch")
        if idx in (3, 4):
            st.dataframe(e.breakdown, width="stretch")
        if idx != 1:
            labels = {
                "renewables_electricity": "Tái tạo (TWh)",
                "fossil_electricity": "Hóa thạch (TWh)",
                "electricity_generation": "Tổng điện (TWh)",
                "renewables_share_elec": "Tái tạo (%)",
                "co2": "CO₂ (Mt)",
                "carbon_intensity_elec": "g CO₂e/kWh",
            }
            st.dataframe(e.annual.loc[[2010, 2019, 2024], list(labels)].rename(columns=labels), width="stretch")

    if step.question:
        st.markdown(f"**Câu hỏi chuyển tiếp:** {step.question}")
    back, deep, forward = st.columns(3)
    back.button("← Quay lại", on_click=move, args=(idx - 1,), disabled=idx == 0, width="stretch")
    deep.button(
        "Tìm hiểu sâu hơn" if idx < 4 else "Xem lại câu chuyện",
        on_click=explore if idx < 4 else move,
        args=(step.page if idx < 4 else 0,),
        width="stretch",
    )
    forward.button(
        "Tiếp theo →" if idx < 4 else "Khám phá dữ liệu →",
        on_click=move if idx < 4 else explore,
        args=(idx + 1,) if idx < 4 else (),
        type="primary",
        width="stretch",
    )
