from __future__ import annotations

from pathlib import Path
import streamlit as st

from dashboard.filters import PAGES, DashboardFilters
from dashboard.components import render_header, render_kpi_strip
from dashboard.views import render
from src.data_pipeline import OWIDDatasetBundle, build_owid_bundle, latest_complete_year
from src.theme import VisionMode, inject_dashboard_css


st.set_page_config(
    page_title="Global Energy & CO₂ Transition — Executive BI",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(inject_dashboard_css(), unsafe_allow_html=True)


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
    raw_df = bundle.raw_countries
    income_agg = bundle.income_aggregates
    world_df = bundle.world_series

    latest_co2 = latest_complete_year(clean_df, "co2_per_capita", min_countries=150)
    latest_elec = latest_complete_year(clean_df, "renewables_share_elec", min_countries=150)
    latest_gdp = latest_complete_year(clean_df, "gdp_per_capita", min_countries=120)

    all_countries = sorted(clean_df["country"].dropna().unique().tolist())
    default_idx = all_countries.index("Vietnam") if "Vietnam" in all_countries else 0

    with st.sidebar:
        page = st.radio("Phân tích", PAGES, key="page")
        st.caption("Năm áp dụng cho CO₂ và kiểm định. Khoảng thời gian điều khiển xu hướng và thứ hạng.")
        def reset():
            for key in list(st.session_state):
                if key != "page":
                    del st.session_state[key]
        st.button("Đặt lại bộ lọc", on_click=reset)
        focus_country = st.selectbox("Quốc gia trọng tâm (Linked Highlight)", options=all_countries, index=default_idx, key="focus_country")
        selected_co2_year = st.slider("Năm phân tích CO₂", min_value=1995, max_value=latest_co2, value=latest_co2, key="selected_co2_year")
        year_range = st.slider("Khoảng thời gian chuỗi xu hướng", min_value=1990, max_value=latest_co2, value=(1990, latest_co2), key="year_range")
        top_n = st.slider("Top quốc gia xếp hạng", min_value=6, max_value=15, value=10, key="top_n")

        st.divider()
        st.subheader("Kiểm chứng Thị giác (Mục 2.1)")
        vision_label = st.radio("Chế độ màu sắc", options=list(VISION_LABELS.keys()), index=0, key="vision_label")
        vision_mode: VisionMode = VISION_LABELS[vision_label]

        st.divider()
        csv_bytes = clean_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Tải dữ liệu sạch (.CSV cho Power BI)",
            data=csv_bytes,
            file_name=f"owid_{clean_df.year.min()}_{clean_df.year.max()}.csv",
            mime="text/csv",
            width="stretch",
        )

        filtered = clean_df[clean_df.country.eq(focus_country) & clean_df.year.between(*year_range)]
        st.download_button("Tải quốc gia trong giai đoạn", filtered.to_csv(index=False).encode("utf-8-sig"),
                           f"{focus_country}_{year_range[0]}_{year_range[1]}.csv", "text/csv")
    render_header(bundle, focus_country, vision_label)
    render_kpi_strip(bundle, co2_year=selected_co2_year, elec_year=latest_elec, focus_country=focus_country)


    render(PAGES.index(page), bundle, DashboardFilters(focus_country, selected_co2_year, year_range,
           top_n, vision_mode), latest_co2, latest_gdp, latest_elec)
    st.caption("Nguồn · OWID CO₂ và Energy • Phân nhóm World Bank theo bản lưu tháng 12/2026 • N/A là thiếu dữ liệu.")


if __name__ == "__main__":
    main()
