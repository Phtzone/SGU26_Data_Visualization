from __future__ import annotations

from pathlib import Path
import streamlit as st

from dashboard.filters import PAGES, DashboardFilters
from dashboard.components import render_header, render_kpi_strip
from dashboard.views import render
from dashboard.story import STEPS, render_story
from src.analysis_context import resolve_analysis_period
from src.data_pipeline import OWIDDatasetBundle, build_owid_bundle
from src.theme import VisionMode, inject_dashboard_css


st.set_page_config(
    page_title="SGU26 · Chuyển dịch Năng lượng & Phát thải CO₂",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)



@st.cache_data(show_spinner="Đang tải & chuẩn hóa dữ liệu Our World in Data...")
def load_bundle(version: tuple) -> OWIDDatasetBundle:
    return build_owid_bundle(analysis_start_year=1990)


VISION_LABELS: dict[str, VisionMode] = {
    "Hệ màu HSL Chuẩn": "normal",
    "Mô phỏng Mù màu (Deuteranopia)": "deuteranopia",
    "Kiểm tra In trắng đen (Grayscale)": "grayscale",
}


def main() -> None:
    try:
        source = Path(__file__).parent / "data"
        version = tuple((f.name, f.stat().st_mtime_ns) for f in sorted(source.rglob("*"))
                        if f.suffix in {".csv", ".json", ".gz"})
        bundle = load_bundle(version)
    except (ValueError, FileNotFoundError) as exc:
        st.error(str(exc))
        st.info("Dùng `python -m src.data_quality --restore` để khôi phục tệp còn thiếu từ bản lưu.")
        return

    clean_df = bundle.clean_countries
    latest = {col: resolve_analysis_period(clean_df,col).year
              for col in ("co2_per_capita","renewables_share_elec","gdp_per_capita")}
    state = st.session_state
    defaults = dict(page=PAGES[0],focus_country="Vietnam",selected_co2_year=2024,
                    year_range=(2010,2024),top_n=10,map_metric="co2_per_capita",
                    asean_metric="renewables_share_elec")
    state.setdefault("saved_filters", defaults.copy())
    state.setdefault("story_index",0)
    if "qp_applied" not in state:
        qp_route = st.query_params.get("route")
        qp_page = st.query_params.get("page")
        if qp_route == "explore":
            state["route"] = "Khám phá"
        if qp_page is not None and str(qp_page).isdigit():
            idx_p = int(qp_page)
            if 0 <= idx_p < len(PAGES):
                state.saved_filters["page"] = PAGES[idx_p]
                state["page"] = PAGES[idx_p]
        state["qp_applied"] = True

    def explore(page_index=None):
        if page_index is not None:
            state.saved_filters["page"] = PAGES[page_index]
        state.pop("shown_story", None)
        state["route"] = "Khám phá"

    def reset():
        state.saved_filters = defaults.copy()
        state.pop("year_range", None)
        state.update({k:v for k,v in defaults.items() if k != "year_range"})

    with st.sidebar:
        st.markdown('<div class="sidebar-brand">SGU26 <span>/</span> ENERGY &amp; CO₂</div>', unsafe_allow_html=True)
        route = st.radio("Chế độ", ["Câu chuyện","Khám phá"], key="route", horizontal=True)
        if route == "Câu chuyện":
            selected = st.radio("Hành trình", STEPS, key="step",index=state.story_index)
            state.story_index = STEPS.index(selected)
            st.caption("Phạm vi cố định trong câu chuyện")
            st.text_input("Trọng tâm", "Việt Nam · ASEAN · Thế giới", disabled=True)
            st.text_input("Giai đoạn", "2010–2024", disabled=True)
            st.button("Khám phá dữ liệu",on_click=explore,type="primary",width="stretch")
        else:
            for key,value in state.saved_filters.items():
                if key not in state and key != "year_range":
                    state[key] = value
            page = st.radio("Phân tích", PAGES, key="page")
            st.button("Đặt lại bộ lọc",on_click=reset)
            focus = st.selectbox("Quốc gia trọng tâm", sorted(clean_df.country.unique()), key="focus_country")
            year = st.slider("Năm CO₂ và kiểm định", 1995, latest["co2_per_capita"], key="selected_co2_year")
            period = st.slider("Giai đoạn xu hướng và ASEAN", 1990, latest["co2_per_capita"],
                               value=state.saved_filters["year_range"],key="year_range")
            top = st.slider("Top N",6,15,key="top_n")
            st.caption("GDP, Kaya và dự báo có kỳ riêng. Xem mốc trên từng hình.")
        st.divider()
        with st.expander("Kiểm chứng tiếp cận màu sắc", expanded=False):
            vision_label = st.radio("Chế độ thị giác", list(VISION_LABELS), key="vision_label")
        mode = VISION_LABELS[vision_label]
        if route == "Khám phá":
            subset = clean_df[clean_df.country.eq(focus) & clean_df.year.between(*period)]
            st.download_button("Tải quốc gia trong kỳ", subset.to_csv(index=False).encode("utf-8-sig"),
                               f"{focus}_{period[0]}_{period[1]}.csv", "text/csv")
            st.download_button("Tải toàn bộ CSV", clean_df.to_csv(index=False).encode("utf-8-sig"),
                               f"owid_{clean_df.year.min()}_{clean_df.year.max()}.csv","text/csv")

    st.markdown(inject_dashboard_css(mode), unsafe_allow_html=True)
    if route == "Câu chuyện":
        render_story(bundle, state.story_index, mode, explore)
    else:
        electricity = resolve_analysis_period(clean_df,"renewables_share_elec",year)
        render_header(bundle, focus, vision_label)
        render_kpi_strip(bundle,co2_year=year,elec_year=electricity.year,focus_country=focus)
        if electricity.notice:
            st.caption("Điện tái tạo · " + electricity.notice)
        render(PAGES.index(page),bundle,DashboardFilters(focus,year,period,top,mode),
               latest["co2_per_capita"],latest["gdp_per_capita"],latest["renewables_share_elec"])
        state.saved_filters.update({k:state[k] for k in defaults if k in state})
    st.caption("Nguồn · Our World in Data, CO₂ và Energy • World Bank, phân nhóm cố định tháng 12/2026 • N/A là thiếu số liệu.")


if __name__ == "__main__":
    main()
