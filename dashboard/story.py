"""The guided route presents the five-part Vietnam energy & CO₂ narrative."""
from html import escape
from pathlib import Path
import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets" / "images"

from dashboard.views import plot
from src.charts import build_asean_small_multiples, build_fuel_and_electricity_mix
from src.charts_story import (build_vietnam_trends, build_world_comparison,
                              build_vietnam_waterfall, build_vietnam_indicators)
from src.narrative import ACTIONS, LABELS, cards, chapters, split_html, story_metrics
from src.theme import simulate_color_vision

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
        st.html(f"""<script>/* step {idx} */
        requestAnimationFrame(()=>document.querySelector('[data-testid="stMain"]')?.scrollTo(0,0))
        </script>""", unsafe_allow_javascript=True)
    st.markdown(f'<div class="bi-header"><div class="bi-kicker">VIỆT NAM · 2010–2024 · CHƯƠNG {idx+1:02} / 05</div>'
                f'<div class="bi-title">{escape(step.title)}</div></div>', unsafe_allow_html=True)
    st.progress((idx+1)/5)
    if idx in (0,4):
        metrics = cards(m, closing=idx==4)
        for col, (label,value,detail) in zip(st.columns(len(metrics)),metrics):
            col.metric(label, value, detail, delta_color="off", delta_arrow="off")
        if idx == 0:
            wind_img = ASSETS_DIR / "vietnam_wind_baclieu.jpg"
            coal_img = ASSETS_DIR / "vietnam_coal_mongduong.png"
            if wind_img.exists() and coal_img.exists():
                p1, p2 = st.columns(2)
                p1.image(str(wind_img), caption="Điện gió ngoài khơi Bạc Liêu — Mở rộng năng lượng tái tạo (Wikimedia Commons, CC BY-SA 3.0)", width="stretch")
                p2.image(str(coal_img), caption="Nhiệt điện than Mông Dương, Quảng Ninh — Phụ tải nền hóa thạch (Wikimedia Commons, CC BY-SA 4.0)", width="stretch")
    else:
        st.markdown(f'<div class="editorial-note">{escape(step.lead)}</div>', unsafe_allow_html=True)
    e = m.evidence
    if idx == 2:
        strip = split_html(m)
        for color in ("#344358", "#07665e"):
            strip = strip.replace(color, simulate_color_vision(color, mode))
        st.html(strip)
    builders = {
        "trends": lambda: build_vietnam_trends(m.trends, mode),
        "world": lambda: build_world_comparison(m.trends, mode),
        "asean": lambda: build_asean_small_multiples(bundle.clean_countries, metric="renewables_share_elec",
                                                     start_year=2010, end_year=2024, vision_mode=mode),
        "mix": lambda: build_fuel_and_electricity_mix(bundle.clean_countries, bundle.world_series,
                        focus_country="Vietnam", start_year=2010, end_year=2024, vision_mode=mode),
        "coal": lambda: build_vietnam_waterfall(e, mode),
        "intensity": lambda: build_vietnam_indicators(e, mode),
    }
    for name in step.figures:
        with st.container(border=True):
            plot(builders[name]())
        if name == "coal":
            st.markdown(f'<div class="editorial-warn">{escape(step.note)}</div>', unsafe_allow_html=True)
    if idx == 1:
        st.caption(step.note)
    if idx == 4:
        solar_map = ASSETS_DIR / "vietnam_solar_potential_solargis.png"
        if solar_map.exists():
            col_act, col_map = st.columns([1.45, 1])
            with col_act:
                for i, action in enumerate(ACTIONS, 1):
                    st.markdown(f"**{i}.** {action}")
            with col_map:
                st.image(
                    str(solar_map),
                    caption="Tiềm năng quang điện Việt Nam — tập trung ở Nam Trung Bộ & Tây Nguyên (World Bank / ESMAP / Solargis, CC BY 4.0)",
                    width="stretch",
                )
        else:
            for i, action in enumerate(ACTIONS, 1):
                st.markdown(f"**{i}.** {action}")
    st.markdown(f'<div class="editorial-note">{escape(step.takeaway)}</div>', unsafe_allow_html=True)
    with st.expander("Xem số liệu và đơn vị"):
        if idx == 1:
            st.dataframe(m.comparison)
            st.dataframe(m.region.rename(columns=str))
        if idx in (3,4):
            st.dataframe(e.breakdown)
        if idx != 1:
            labels = {"renewables_electricity":"Tái tạo (TWh)", "fossil_electricity":"Hóa thạch (TWh)",
                      "electricity_generation":"Tổng điện (TWh)", "renewables_share_elec":"Tái tạo (%)",
                      "co2":"CO₂ (Mt)", "carbon_intensity_elec":"g CO₂e/kWh"}
            st.dataframe(e.annual.loc[[2010,2019,2024],list(labels)].rename(columns=labels))
    if step.question:
        st.markdown(f"**{step.question}**")
    back, deep, forward = st.columns(3)
    back.button("← Quay lại", on_click=move, args=(idx-1,), disabled=idx==0, width="stretch")
    deep.button("Tìm hiểu sâu hơn" if idx<4 else "Xem lại câu chuyện",
                on_click=explore if idx<4 else move, args=(step.page if idx<4 else 0,), width="stretch")
    forward.button("Tiếp theo →" if idx<4 else "Khám phá dữ liệu →",
                   on_click=move if idx<4 else explore, args=(idx+1,) if idx<4 else (),
                   type="primary", width="stretch")
