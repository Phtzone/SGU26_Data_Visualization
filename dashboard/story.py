"""The guided route uses fixed windows, independent of exploration state."""
from dataclasses import dataclass

import streamlit as st

from dashboard.views import plot
from src.analysis_context import story_data, story_changes, vi
from src.charts import (
    build_global_choropleth, build_annual_vs_cumulative_comparison,
    build_asean_small_multiples, build_fuel_and_electricity_mix,
    build_kaya_identity_small_multiples, build_decoupling_trajectory,
    build_forecast_comparison_and_residuals,
)
from src.charts_story import build_vietnam_trends, build_world_comparison
from src.forecasting import compare_forecast_models
from src.insights import changes


@dataclass(frozen=True)
class StoryStep:
    label: str
    title: str
    period: str
    question: str


STEPS = [
    StoryStep("01  Việt Nam", "Điện tái tạo tăng, vì sao CO₂ vẫn tăng?", "2010–2024",
              "Việt Nam khác thế giới ở điểm nào?"),
    StoryStep("02  Thế giới", "Nước dẫn đầu năm có dẫn đầu lịch sử?", "2024",
              "Trong khu vực, nước nào chuyển dịch nhanh nhất?"),
    StoryStep("03  ASEAN", "Việt Nam dẫn đầu về tỷ trọng, Malaysia tăng nhiều nhất", "2010–2024",
              "Những nhân tố nào đi cùng tăng trưởng phát thải?"),
    StoryStep("04  Động lực", "Khi GDP tăng, phát thải có thể giảm?", "1990–2022",
              "Dự báo đến 2035 đáng tin đến đâu?"),
    StoryStep("05  Triển vọng", "Ba chỉ tiêu cần theo dõi cùng nhau", "2000–2025 • Dự báo 2026–2035",
              "Thử đổi năm, quốc gia và chỉ tiêu để kiểm chứng các kết luận."),
]


def move(index):
    st.session_state.step = STEPS[index].label


def render_story(bundle, idx, mode, explore):
    step = STEPS[idx]
    data = story_data(bundle)
    vn = data.loc["Vietnam"]
    comparison = story_changes(data)
    df = bundle.clean_countries
    st.markdown(f'<div class="bi-header"><div class="bi-kicker">SGU26   /   CÂU CHUYỆN {idx+1:02} — 05'
                f'　 •　{step.period}</div><div class="bi-title">{step.title}</div></div>',unsafe_allow_html=True)
    if idx==0:
        cards = [
            ("Điện tái tạo", "renewables_share_elec", "%", 2, " điểm %"),
            ("Tổng CO₂", "co2", " Mt", 2, " Mt"),
            ("CO₂/người", "co2_per_capita", " tấn", 2, " tấn"),
            ("Cường độ điện", "carbon_intensity_elec", " g CO₂e/kWh", 0, " g CO₂e/kWh"),
        ]
        cols = st.columns(4)
        for col, (label, key, unit, decimals, delta_unit) in zip(cols,cards):
            val = vn.at[2024,key]
            delta = val-vn.at[2010,key]
            col.metric(label+" · 2024", vi(val, decimals)+unit,
                       (("+" if delta>=0 else "")+vi(delta,decimals)+delta_unit+" từ 2010")
                       if delta==delta else None,delta_color="off")
        left,right = st.columns([1.25,1])
        with left:
            with st.container(border=True):
                plot(build_vietnam_trends(data, mode))
        with right:
            with st.container(border=True):
                plot(build_world_comparison(data, mode))
        st.info(f"CO₂ Việt Nam tăng {vi(comparison.iloc[0,1])}%, thế giới tăng {vi(comparison.iloc[1,1])}%. "
                "Tỷ trọng điện tái tạo chỉ đo cơ cấu điện. Tổng CO₂ còn bao gồm nhiên liệu ngoài ngành điện và xi măng.")
        with st.expander("Bảng so sánh và chuỗi dữ liệu"):
            st.dataframe(comparison)
            st.dataframe(data)
    elif idx==1:
        scope = df[df.year.eq(2024)]
        st.info(f"{scope.nlargest(1,'co2').country.iloc[0]} dẫn đầu CO₂ năm 2024. "
                f"{scope.nlargest(1,'cumulative_co2').country.iloc[0]} dẫn đầu tích lũy. "
                "Bản đồ đo lượng trên người để so sánh các nước khác quy mô.")
        plot(build_global_choropleth(df,year=2024,metric="co2_per_capita",focus_country="Vietnam",vision_mode=mode),
             config={"topojsonURL":"/app/static/"})
        plot(build_annual_vs_cumulative_comparison(df,year=2024,top_n=10,vision_mode=mode))
        with st.expander("Số liệu năm 2024 · Mt và tấn/người"):
            st.dataframe(scope[["country","co2","cumulative_co2","co2_per_capita"]])
    elif idx==2:
        plot(build_asean_small_multiples(df,metric="renewables_share_elec",start_year=2010,end_year=2024,vision_mode=mode))
        malaysia = df[df.iso_code.eq("MYS")].set_index("year").renewables_share_elec
        st.info(f"Trong sáu nước, Malaysia tăng {vi(malaysia[2024]-malaysia[2010])} điểm phần trăm. "
                f"Việt Nam tăng {vi(comparison.iloc[0,0])} điểm, đạt {vi(vn.at[2024,'renewables_share_elec'])}%.")
        plot(build_fuel_and_electricity_mix(df,bundle.world_series,start_year=2010,end_year=2024,vision_mode=mode))
        with st.expander("Dữ liệu điện tái tạo của sáu nước (%)"):
            from src.data_pipeline import ASEAN_COUNTRIES
            panel = df[df.country.isin(ASEAN_COUNTRIES) & df.year.between(2010, 2024)]
            st.dataframe(panel.pivot(index="year", columns="country", values="renewables_share_elec"))
    elif idx==3:
        st.caption("GDP dừng ở 2022. So sánh tổng lượng từ 1990, các nhân tố Kaya lấy 1995 bằng 100.")
        plot(build_kaya_identity_small_multiples(df,base_year=1995,end_year=2022,vision_mode=mode))
        st.info("Đức và Anh giảm cả CO₂ lãnh thổ và tiêu dùng khi GDP tăng. Mỹ chỉ đạt theo lãnh thổ. "
                "Phương trình Kaya mô tả biến động, chưa xác định nguyên nhân.")
        plot(build_decoupling_trajectory(df,start_year=1990,end_year=2022,vision_mode=mode))
        st.dataframe(changes(df))
    else:
        result = compare_forecast_models(bundle.world_series)
        forecast = result[result["selected"]]["forecast_df"].iloc[-1]
        st.info(f"CO₂ toàn cầu 2035 ước tính {vi(forecast.forecast/1000)} Gt • PI 95% từ "
                f"{vi(forecast.pi_low/1000)} đến {vi(forecast.pi_high/1000)} Gt. "
                "Kiểm tra ngoài mẫu dài nhất sáu năm. Đổi năm bắt đầu có thể đổi mô hình.")
        chart, table = build_forecast_comparison_and_residuals(bundle.world_series,fit_start_year=2000,vision_mode=mode)
        plot(chart)
        st.dataframe(table,hide_index=True)
        with st.expander("Dự báo và khoảng dự báo 95% (Mt)"):
            st.dataframe(result[result["selected"]]["forecast_df"], hide_index=True)
        st.markdown("**Việt Nam cần theo dõi đồng thời** tỷ trọng điện tái tạo, cường độ carbon điện và tổng CO₂. "
                    "Khi cường độ giảm mà tổng lượng vẫn tăng, hãy kiểm tra nhu cầu điện và tiêu thụ nhiên liệu ngoài ngành điện.")
    st.caption(step.question)
    back,forward=st.columns(2)
    back.button("← Quay lại",on_click=move,args=(idx-1,),disabled=idx==0,width="stretch")
    if idx+1 < len(STEPS):
        forward.button("Tiếp theo →",on_click=move,args=(idx+1,),width="stretch",type="primary")
    else:
        forward.button("Khám phá dữ liệu →",on_click=explore,width="stretch",type="primary")

