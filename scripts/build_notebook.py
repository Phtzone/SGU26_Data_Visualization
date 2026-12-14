from __future__ import annotations

from pathlib import Path

import nbformat as nbf

PROJECT_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = PROJECT_ROOT / "notebooks" / "SGU26_Global_Energy_CO2_Visualization.ipynb"


def md(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(text.strip() + "\n")


def code(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(text.strip() + "\n")


def build_notebook() -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3 (.venv)",
        "language": "python",
        "name": "python3",
    }
    nb.metadata["language_info"] = {"name": "python", "version": "3.14"}

    cells = [
        # =====================================================================
        # COVER & EXECUTIVE BIG IDEA
        # =====================================================================
        md(
            """
# ĐỒ ÁN HỌC PHẦN: TRỰC QUAN HÓA DỮ LIỆU
## Chuyển dịch Năng lượng & Phát thải CO₂ Toàn cầu (Our World in Data, 1950–2025)

**Nền tảng phương pháp luận & quy trình tham khảo:**
- ***Storytelling with Data*** (Cole Nussbaumer Knaflic): Ngữ cảnh (*Who–What–How*), *Big Idea*, loại bỏ nhiễu (*Declutter* & 6 nguyên lý Gestalt), thuộc tính tiền chú ý (*Preattentive Attributes*), hệ màu **HSL**, *Action Titles* và cấu trúc kể chuyện 3 hồi.
- ***Handbook of Data Visualization*** (Chen, Härdle, Unwin): Độ nhạy `binwidth` (*Unwin II.2*), đồ thị đa biến (*Parallel Coordinates*, *Trellis / Small Multiples Common Scale*, *Seriated Matrix Visualization*), làm mượt **LOESS**, kiểm định thống kê & khoảng bất định **95% CI / Prediction Interval**.
- **Quy trình kể chuyện kinh điển về bộ dữ liệu OWID** (*Hannah Ritchie & Max Roser — Our World in Data*): *Annual vs. Cumulative CO₂*, *Territorial vs. Consumption-Based CO₂*, *Kaya Identity Decomposition (Base = 100)*, và *Absolute vs. Relative Decoupling*.

> **Big Idea (Thông điệp cốt lõi):** Dù các nền kinh tế phát triển (Mỹ, Đức, Anh) đã chứng minh tăng trưởng GDP có thể tách rời khỏi phát thải (*Absolute Decoupling*) ngay cả khi tính lượng hàng nhập khẩu, tổng phát thải CO₂ toàn cầu vẫn chưa đảo chiều do đà công nghiệp hóa tại nhóm thu nhập trung bình cao — trong đó **Việt Nam** là điểm sáng về bứt phá điện mặt trời ASEAN nhưng vẫn đối mặt áp lực lớn từ nhiệt điện than, còn nhóm nước thu nhập thấp lại tồn tại **điểm mù dữ liệu bị thiếu (MAR)** đe dọa tính chính xác của chính sách khí hậu.
"""
        ),
        code(
            """
from pathlib import Path
import sys
import warnings

warnings.filterwarnings("ignore")

PROJECT_ROOT = Path.cwd().resolve()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

from src.data_pipeline import (
    ASEAN_COUNTRIES,
    DATA_DICTIONARY,
    DECOUPLING_BENCHMARKS,
    MISSING_EDA_COLUMNS,
    build_owid_bundle,
    latest_complete_year,
    save_processed_bundle,
)
from src.eda_utils import (
    build_data_quality_audit,
    build_descriptive_stats_table,
    detect_iqr_outliers,
)
from src.stats_utils import (
    bootstrap_group_ci,
    compute_missingness_matrix,
    run_income_group_hypothesis_tests,
)
from src.theme import INCOME_GROUP_ORDER, get_hsl_palette_table
from src.charts import (
    build_accessibility_3way_audit,
    build_annual_vs_cumulative_comparison,
    build_asean_small_multiples,
    build_ci_error_bar_chart,
    build_correlation_matrix_seriated,
    build_decoupling_bubble_loess,
    build_decoupling_trajectory,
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
    build_distribution_violin_box,
    build_univariate_eda_grid,
)

pio.renderers.default = "plotly_mimetype+notebook_connected"
pd.set_option("display.max_columns", 25)
pd.set_option("display.width", 140)

FOCUS_COUNTRY = "Vietnam"
"""
        ),
        # =====================================================================
        # PART 1: CONTEXT, DATA CLASSIFICATION & PIPELINE (MIDTERM 1.1)
        # =====================================================================
        md(
            """
---
## Phần 1. Bối cảnh, Phân loại Dữ liệu & Quy trình Xử lý *(Mục 1.1 Giữa kỳ)*

### 1.1 Nguồn dữ liệu & Quy trình xử lý
Bộ dữ liệu được hợp nhất trực tiếp từ 2 kho dữ liệu mở chính thống của **Our World in Data**:
1. `owid-co2-data.csv` (Global Carbon Project, Maddison Project GDP, phát thải sản xuất & tiêu dùng).
2. `owid-energy-data.csv` (Energy Institute, Ember — sản lượng & cơ cấu điện tái tạo/hóa thạch, cường độ carbon lưới điện).

Quy trình xử lý gồm 4 bước minh bạch:
`Raw CSV (56.269 dòng)` → `Gộp theo (country, year) & tạo biến dẫn xuất` → `Tách riêng Quốc gia thực (ISO-3) khỏi 4 Nhóm thu nhập World Bank để tránh đếm trùng` → `Lưu 2 phiên bản: Raw (1950–2025 cho Missing Data EDA) & Clean (1990–2025, nội suy nội bộ limit=2 có kiểm định KS-test)`.
"""
        ),
        code(
            """
bundle = build_owid_bundle(analysis_start_year=1990)
save_processed_bundle(bundle)

raw_countries = bundle.raw_countries
clean_countries = bundle.clean_countries
income_agg = bundle.income_aggregates
world_df = bundle.world_series

LATEST_CO2_YEAR = latest_complete_year(clean_countries, "co2_per_capita", min_countries=150)
LATEST_ELEC_YEAR = latest_complete_year(clean_countries, "renewables_share_elec", min_countries=150)
LATEST_GDP_YEAR = latest_complete_year(clean_countries, "gdp_per_capita", min_countries=120)

print(f"• Tổng số dòng dữ liệu thô OWID CO₂     : {bundle.raw_full_row_count:,} dòng (đạt chuẩn >= 1.000 dòng)")
print(f"• Tập quốc gia thực Raw (1950–2025)     : {len(raw_countries):,} dòng × {raw_countries.shape[1]} cột")
print(f"• Tập phân tích sạch Clean (1990–2025)  : {len(clean_countries):,} dòng ({clean_countries['iso_code'].nunique()} quốc gia)")
print(f"• Năm đại diện mới nhất đủ độ phủ       : CO₂={LATEST_CO2_YEAR} | Điện tái tạo={LATEST_ELEC_YEAR} | GDP/người={LATEST_GDP_YEAR}")
"""
        ),
        md(
            """
### 1.2 Phân loại dữ liệu theo 5 nhóm thang đo (Nominal, Ordinal, Ratio, Temporal, Spatial)
"""
        ),
        code("pd.DataFrame(DATA_DICTIONARY)"),
        # =====================================================================
        # PART 2: COMPREHENSIVE EXPLORATORY DATA ANALYSIS (EDA)
        # =====================================================================
        md(
            """
---
## Phần 2. Phân tích Khám phá Dữ liệu Toàn diện (Exploratory Data Analysis — EDA)

Theo nguyên tắc của *Storytelling with Data* (Ch.1) và *Handbook of Data Visualization* (I.1), quy trình luôn tách rõ **Khám phá (EDA — mở 100 con hàu)** trước khi sang **Trình bày (Explanatory Storytelling — trình bày các viên ngọc)**. Phần EDA này kiểm tra đầy đủ 5 trụ cột: **(1) Kiểm toán chất lượng dữ liệu**, **(2) Thống kê mô tả (Skewness/Kurtosis/IQR)**, **(3) Phát hiện ngoại lai (Tukey 1.5×IQR)**, **(4) Phân bố đơn biến (2×3 Grid)** và **(5) Quan hệ đa biến khám phá (SPLOM)**.

### 2.1 Kiểm toán chất lượng dữ liệu & Thống kê mô tả toàn diện
"""
        ),
        code(
            """
display(build_data_quality_audit(raw_countries, clean_countries))
print(f"\\nBảng thống kê mô tả 6 biến tỉ lệ cốt lõi (năm {LATEST_GDP_YEAR} — năm đủ GDP & Năng lượng mới nhất):")
display(build_descriptive_stats_table(clean_countries, year=LATEST_GDP_YEAR))
"""
        ),
        md(
            """
### 2.2 Phát hiện & Xử lý Ngoại lai (Outlier Detection — Quy tắc Tukey 1.5×IQR)
Thay vì xóa mù quáng ngoại lai (sẽ làm mất các quốc gia xuất khẩu dầu khí phát thải rất cao như Qatar, Kuwait, Bahrain hoặc các siêu cường phát thải như Trung Quốc, Mỹ), ta định lượng chính xác ngưỡng ngoại lai và xử lý bằng **thang đo logarit** (cho phân phối/tương quan) kết hợp **chặn thang màu tại phân vị 95%** (cho bản đồ Choropleth).
"""
        ),
        code(
            """
out_summary, out_table = detect_iqr_outliers(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita", top_n=10)
print(
    f"CO₂/người ({LATEST_CO2_YEAR}): Q1={out_summary['q1']} | Q3={out_summary['q3']} | "
    f"IQR={out_summary['iqr']} | Ngưỡng ngoại lai trên (Q3 + 1.5×IQR) = {out_summary['upper_fence']} tấn/người | "
    f"Phát hiện {out_summary['outlier_count']} quốc gia ngoại lai ({out_summary['outlier_pct']}%)"
)
display(out_table)
"""
        ),
        md(
            """
### 2.3 EDA Đơn biến (2×3 Distribution Grid) & EDA Đa biến (Scatterplot Matrix — SPLOM)
- **Lưới 2×3 đơn biến** xác nhận trực quan 4 biến (`co2`, `co2_per_capita`, `gdp_per_capita`, `energy_per_capita`) đều **lệch phải cực mạnh (`Skewness > 2`, `Mean >> Median`)**, trong khi `% Điện tái tạo` có **dạng 2 đỉnh (bimodal)** — một cụm nước gần như thuần hóa thạch (<10%) và một cụm nước giàu thủy điện/tái tạo (>70%).
- **SPLOM (Scatterplot Matrix — Handbook III.6)** trên thang `log₁₀` cho thấy ngay mối quan hệ gần tuyến tính giữa `log₁₀(GDP/người)` và `log₁₀(CO₂/người)` cùng sự phân tách rõ rệt giữa 4 nhóm thu nhập.
"""
        ),
        code(
            """
build_univariate_eda_grid(clean_countries, year=LATEST_GDP_YEAR).show()
build_eda_splom(clean_countries, year=LATEST_GDP_YEAR).show()
"""
        ),
        # =====================================================================
        # PART 3: 2 USER STORIES, CHART MAPPING & WIREFRAME (MIDTERM 1.2 & 1.3)
        # =====================================================================
        md(
            """
---
## Phần 3. Xây dựng 02 User Stories, Nguyên tắc Chọn Biểu đồ & Wireframe *(Mục 1.2 & 1.3 Giữa kỳ)*

### 2.1 Hai User Stories đại diện 2 tầng quyết định
1. **User Story 1 — Cấp Quản lý / Hoạch định Chính sách Năng lượng (Chiến lược):**
   > *"Là Chuyên gia hoạch định chính sách năng lượng, tôi muốn theo dõi trách nhiệm phát thải hiện tại vs lịch sử, bản đồ phân bố địa lý, hiệu ứng thương mại (sản xuất vs tiêu dùng), tốc độ chuyển dịch điện tái tạo của Việt Nam trong khu vực ASEAN và dự báo CO₂ đến 2035 để ưu tiên nguồn lực chuyển dịch xanh."*
2. **User Story 2 — Cấp Chuyên viên Phân tích Dữ liệu / Nghiên cứu Khí hậu (Thống kê & EDA):**
   > *"Là Chuyên viên phân tích dữ liệu, tôi muốn phân rã động lực phát thải bằng phương trình Kaya Identity, khảo sát quỹ đạo tách rời tăng trưởng (Decoupling), kiểm định thống kê chênh lệch giữa 4 nhóm thu nhập (Kruskal-Wallis, Bootstrap 95% CI), so sánh mô hình dự báo (Backtest & Phần dư) và đánh giá cơ chế dữ liệu bị thiếu (MAR) để đảm bảo kết luận chính sách vững chắc về mặt thống kê."*

### 2.2 Ánh xạ Biểu đồ ↔ Gestalt & Thuộc tính tiền chú ý (Preattentive Attributes)
- **Closure & Continuity**: Xóa khung viền, nền xám mặc định và trục Y thừa trên mọi Horizontal Bar.
- **Enclosure**: Vùng tô nền tách biệt giai đoạn Dự báo (2025–2035) khỏi Thực tế.
- **Proximity & Similarity**: Direct Labeling ngay cuối chuỗi thời gian cùng màu đường dữ liệu (bỏ legend rời).
- **Preattentive Color (≤10% nhấn)**: Đẩy bối cảnh về tông xám trung tính (`hsl(214, 15%, 76%)`), chỉ tô màu nhấn cho `Vietnam`, vị trí số 1 hoặc điểm gãy trọng tâm.

*(Ghi chú: Toàn bộ 4 trang tương tác kiểu Power BI được cài đặt trong `app.py` dùng chung thư viện biểu đồ với notebook này.)*
"""
        ),
        # =====================================================================
        # PART 3: HSL COLOR SYSTEM, DECLUTTER MAKEOVER & 3-WAY ACCESSIBILITY (FINAL 2.1)
        # =====================================================================
        md(
            """
---
## Phần 4. Hệ màu HSL, Tối ưu Data–Ink Ratio & Kiểm chứng Tiếp cận 3 chiều *(Mục 2.1 Cuối kỳ)*

### 3.1 Thiết kế bảng màu chuẩn trên hệ HSL
Toàn bộ màu sắc được định nghĩa rõ theo bộ 3 thông số **Hue (H) – Saturation (S%) – Lightness (L%)**:
- Tránh tuyệt đối cặp **Đỏ – Xanh lá** (gây khó phân biệt với ~8% nam giới mù màu *Deuteranopia*).
- Dùng cặp đối lập an toàn **Xanh dương (`H=199–221°`) vs Cam cháy (`H=24°`)**.
- Với 4 nhóm thu nhập (biến thứ tự *Ordinal*), độ sáng **L% giảm đơn điệu (`70% → 56% → 46% → 34%`)** để dù in trắng đen vẫn giữ nguyên thứ bậc trực quan.
"""
        ),
        code("pd.DataFrame(get_hsl_palette_table())"),
        md(
            """
### 3.2 Minh họa Tối ưu Tỷ lệ Dữ liệu – Mực (Before vs. After Declutter Makeover)
So sánh trực tiếp cùng tập Top quốc gia phát thải CO₂: từ biểu đồ mặc định nhiều rác thị giác (nền xám, viền đậm, chữ xoay 45° làm chậm đọc 52%, màu cầu vồng vô nghĩa, `.00` dư thừa) sang biểu đồ chuẩn *Storytelling with Data*.
"""
        ),
        code(
            """
top8 = (
    clean_countries[(clean_countries["year"] == LATEST_CO2_YEAR) & clean_countries["co2"].notna()]
    .sort_values("co2", ascending=False)
    .head(8)
)
rainbow_bad = ["#e6194b", "#f58231", "#ffe119", "#3cb44b", "#42d4f4", "#4363d8", "#911eb4", "#f032e6"]

fig_bad = go.Figure(
    go.Bar(
        x=top8["country"],
        y=top8["co2"],
        marker=dict(color=rainbow_bad, line=dict(color="#000000", width=1.5)),
        text=top8["co2"].map(lambda v: f"{v:.2f}"),
        textposition="outside",
    )
)
fig_bad.update_layout(
    title="TRƯỚC TỐI ƯU: CO2 Emissions Chart (Chartjunk + Rainbow + Chữ xoay 45°)",
    plot_bgcolor="#e5e7eb",
    paper_bgcolor="#f3f4f6",
    height=350,
    xaxis=dict(tickangle=-45, showgrid=True, gridcolor="#6b7280", gridwidth=1.2, linecolor="#000000", mirror=True),
    yaxis=dict(showgrid=True, gridcolor="#6b7280", gridwidth=1.2, tickformat=".2f", linecolor="#000000", mirror=True),
)
fig_bad.show()

fig_good = build_top_countries_horizontal_bar(
    clean_countries,
    year=LATEST_CO2_YEAR,
    metric="co2",
    top_n=10,
    focus_country=FOCUS_COUNTRY,
)
fig_good.show()
"""
        ),
        md(
            """
### 3.3 Kiểm chứng Tính tiếp cận 3 chiều: HSL Chuẩn vs Mù màu (Deuteranopia) vs In trắng đen (Grayscale)
Áp dụng ma trận chuyển đổi LMS (*Viénot / Machado*) cho mù màu xanh lá–đỏ và công thức độ chói chuẩn *Rec. 709* cho in trắng đen:
"""
        ),
        code(
            """
fig_access = build_accessibility_3way_audit(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita")
fig_access.show()
"""
        ),
        # =====================================================================
        # PART 4: USER STORY 1 — OWID STRATEGIC NARRATIVE & ASEAN CASE STUDY
        # =====================================================================
        md(
            """
---
## Phần 5. Bức tranh Chiến lược Toàn cầu & Case Study Việt Nam – ASEAN *(User Story 1)*

### 4.1 Bảng KPI điều hành (Simple Text + Ngữ cảnh so sánh 10 năm)
"""
        ),
        code(
            """
w_latest = world_df[world_df["year"] == LATEST_CO2_YEAR].iloc[0]
w_10y = world_df[world_df["year"] == LATEST_CO2_YEAR - 10].iloc[0]
vn_now = clean_countries[(clean_countries["country"] == FOCUS_COUNTRY) & (clean_countries["year"] == LATEST_CO2_YEAR)].iloc[0]
vn_10y = clean_countries[(clean_countries["country"] == FOCUS_COUNTRY) & (clean_countries["year"] == LATEST_CO2_YEAR - 10)].iloc[0]
vn_elec_now = clean_countries[(clean_countries["country"] == FOCUS_COUNTRY) & (clean_countries["year"] == LATEST_ELEC_YEAR)].iloc[0]
vn_elec_2010 = clean_countries[(clean_countries["country"] == FOCUS_COUNTRY) & (clean_countries["year"] == 2010)].iloc[0]

pd.DataFrame(
    [
        {"Chỉ số chiến lược": f"Tổng CO₂ toàn cầu ({LATEST_CO2_YEAR})", "Hiện tại": f"{w_latest['co2']:,.1f} Mt", "Biến động 10 năm": f"{((w_latest['co2']-w_10y['co2'])/w_10y['co2']*100):+.1f}%"},
        {"Chỉ số chiến lược": f"CO₂ bình quân toàn cầu ({LATEST_CO2_YEAR})", "Hiện tại": f"{w_latest['co2_per_capita']:.2f} tấn/người", "Biến động 10 năm": f"{(w_latest['co2_per_capita']-w_10y['co2_per_capita']):+.2f} tấn/người"},
        {"Chỉ số chiến lược": f"Tổng CO₂ của Việt Nam ({LATEST_CO2_YEAR})", "Hiện tại": f"{vn_now['co2']:,.1f} Mt", "Biến động 10 năm": f"{((vn_now['co2']-vn_10y['co2'])/vn_10y['co2']*100):+.1f}%"},
        {"Chỉ số chiến lược": f"CO₂ bình quân của Việt Nam ({LATEST_CO2_YEAR})", "Hiện tại": f"{vn_now['co2_per_capita']:.2f} tấn/người", "Biến động 10 năm": f"{(vn_now['co2_per_capita']-vn_10y['co2_per_capita']):+.2f} tấn/người"},
        {"Chỉ số chiến lược": f"Tỷ trọng điện tái tạo Việt Nam ({LATEST_ELEC_YEAR})", "Hiện tại": f"{vn_elec_now['renewables_share_elec']:.1f}%", "Biến động 10 năm": f"{(vn_elec_now['renewables_share_elec']-vn_elec_2010['renewables_share_elec']):+.1f} điểm % (so với 2010)"},
    ]
)
"""
        ),
        md(
            """
### 4.2 Ai chịu trách nhiệm? Phát thải Thường niên vs Tích lũy Lịch sử & Biến động Thứ hạng (1990–2025)
Một trong những phát hiện quan trọng nhất trong các báo cáo của *Our World in Data* là sự khác biệt giữa **ai phát thải nhiều nhất hôm nay** (Trung Quốc #1, Ấn Độ #3) và **ai đã đưa phần lớn CO₂ vào khí quyển kể từ Cách mạng Công nghiệp** (Mỹ #1 với quy mô vượt trội).
"""
        ),
        code(
            """
build_annual_vs_cumulative_comparison(clean_countries, year=LATEST_CO2_YEAR, top_n=10).show()
build_emitters_bump_chart(clean_countries, start_year=1990, end_year=LATEST_CO2_YEAR, top_n=8).show()
"""
        ),
        md(
            """
### 4.3 Bản đồ Không gian Toàn cầu (Spatial Choropleth) & Kiểm chứng giả thuyết "Xuất khẩu ô nhiễm"
- Hai bản đồ Choropleth cho thấy sự đối lập địa lý rõ nét giữa phát thải bình quân đầu người (tập trung ở Bắc Mỹ, Trung Đông, Úc) và tỷ trọng điện tái tạo (nổi bật ở Bắc Âu, Nam Mỹ, New Zealand).
- Biểu đồ 2×2 **Sản xuất (Territorial) vs Tiêu dùng (Consumption-based)** kiểm chứng trực tiếp luận điểm *Hannah Ritchie (OWID)*: Mỹ và Anh có phát thải tiêu dùng cao hơn sản xuất trong nước (nhập siêu hàng hóa thâm dụng carbon), nhưng **cả hai đường đều đã đạt đỉnh và giảm rõ rệt** — chứng tỏ việc giảm phát thải ở các nước phát triển là có thật, không chỉ là ảo giác chuyển nhà máy sang Trung Quốc hay Việt Nam.
"""
        ),
        code(
            """
build_global_choropleth(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita", focus_country=FOCUS_COUNTRY).show()
build_global_choropleth(clean_countries, year=LATEST_ELEC_YEAR, metric="renewables_share_elec", focus_country=FOCUS_COUNTRY).show()
build_production_vs_consumption_co2(clean_countries).show()
"""
        ),
        md(
            """
### 4.4 Chuyển dịch Điện tái tạo, Cơ cấu Nhiên liệu & Case Study Việt Nam trong ASEAN
Áp dụng **Slopegraph (2010 → 2024)**, **Stacked Area cơ cấu nhiên liệu/điện năng** và **Trellis / Small Multiples (Common Scale)** cho 6 nền kinh tế ASEAN (`Vietnam, Thailand, Indonesia, Malaysia, Philippines, Singapore`):
"""
        ),
        code(
            """
build_renewables_slopegraph(clean_countries, start_year=2010, end_year=LATEST_ELEC_YEAR, top_n=10, focus_country=FOCUS_COUNTRY).show()
build_fuel_and_electricity_mix(clean_countries, world_df, focus_country=FOCUS_COUNTRY, start_year=2000).show()
build_asean_small_multiples(clean_countries, metric="co2_per_capita", start_year=2000).show()
build_asean_small_multiples(clean_countries, metric="renewables_share_elec", start_year=2000).show()
"""
        ),
        # =====================================================================
        # PART 5: USER STORY 2 — KAYA IDENTITY, DECOUPLING & MULTIVARIATE ANALYSIS
        # =====================================================================
        md(
            """
---
## Phần 6. Phân tích Đa biến: Phương trình Kaya Identity, Quỹ đạo Decoupling & Tọa độ Song song *(User Story 2)*

### 5.1 Phân rã Kaya Identity (Chuẩn hóa gốc 1995 = 100)
Phương trình **Kaya Identity** phân tách tổng phát thải thành 4 đòn bẩy kinh tế – kỹ thuật:
$$\\text{CO}_2 = \\text{Population} \\times \\left(\\frac{\\text{GDP}}{\\text{Population}}\\right) \\times \\left(\\frac{\\text{Energy}}{\\text{GDP}}\\right) \\times \\left(\\frac{\\text{CO}_2}{\\text{Energy}}\\right)$$
Đưa cả 4 nhân tố về **cùng mốc 100 tại năm 1995** (theo nguyên tắc căn chuẩn chỉ số của *Antony Unwin, Handbook II.2*) giúp thấy ngay: Đức và Mỹ giảm được CO₂ bất chấp GDP tăng mạnh nhờ kéo giảm đồng thời **Cường độ năng lượng (`Energy/GDP`)** và **Cường độ carbon (`CO₂/Energy`)**; trong khi ở Việt Nam và Trung Quốc, tốc độ tăng trưởng GDP/người vượt xa tốc độ giảm cường độ carbon.
"""
        ),
        code(
            """
build_kaya_identity_small_multiples(
    clean_countries,
    countries=["Germany", "United States", "China", "Vietnam"],
    base_year=1995,
    end_year=LATEST_GDP_YEAR,
).show()
"""
        ),
        md(
            """
### 5.2 Quỹ đạo Tách rời Tăng trưởng (Connected Scatterplot 1990–2022) & Bubble LOESS Toàn cầu
"""
        ),
        code(
            """
build_decoupling_trajectory(clean_countries, start_year=1990, end_year=LATEST_GDP_YEAR).show()
build_decoupling_bubble_loess(clean_countries, year=LATEST_GDP_YEAR, focus_country=FOCUS_COUNTRY).show()
"""
        ),
        md(
            """
### 5.3 Đồ thị Tọa độ Song song 6 chiều (Parallel Coordinates) & Ma trận Tương quan (Seriation)
Áp dụng *Handbook of Data Visualization* (Chương II.6 *Martin Theus*, III.14 *Alfred Inselberg*, III.15 *Han-Ming Wu & Chun-Houh Chen*):
- **Parallel Coordinates 6 chiều** cho phép tương tác kéo lọc trực tiếp trên từng trục (*Interactive Brushing*) để khảo sát hồ sơ đa biến của từng nhóm thu nhập.
- **Ma trận tương quan Spearman** được sắp xếp theo phân cụm phân cấp (*Hierarchical Clustering Seriation*) giúp hiện rõ 2 khối tương quan đối nghịch.
"""
        ),
        code(
            """
build_parallel_coordinates_multivariate(clean_countries, year=LATEST_GDP_YEAR).show()
build_correlation_matrix_seriated(clean_countries, year=LATEST_GDP_YEAR).show()
"""
        ),
        # =====================================================================
        # PART 6: STATISTICAL RIGOR — BINWIDTH, HYPOTHESIS TESTS, BOOTSTRAP 95% CI & FORECASTING (2.2)
        # =====================================================================
        md(
            """
---
## Phần 7. Trực quan hóa Thống kê, Kiểm định Giả thuyết & So sánh Mô hình Dự báo *(Mục 2.2 Cuối kỳ)*

### 6.1 Thí nghiệm Độ nhạy `binwidth` của Histogram + KDE & Phân phối Violin/Boxplot
Theo *Antony Unwin (Handbook II.2)*, việc chọn độ rộng cột (`binwidth`) mặc định của phần mềm có thể che giấu hoàn toàn cấu trúc phân phối lệch phải và đỉnh tập trung gần `0` của các quốc gia đang phát triển.
"""
        ),
        code(
            """
build_histogram_binwidth_sensitivity(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita").show()
build_distribution_violin_box(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita").show()
"""
        ),
        md(
            """
### 6.2 Khoảng tin cậy 95% CI (Parametric t-CI & Non-parametric Bootstrap 2.000 lần) + Kiểm định Kruskal-Wallis & Mann-Whitney U
Vì phân phối CO₂/người lệch phải rất mạnh (Mean > Median rõ rệt ở nhóm thu nhập cao), ta kết hợp cả **Bootstrap 95% CI cho Trung vị** và **kiểm định phi tham số Kruskal-Wallis + Mann-Whitney U (hiệu chỉnh Bonferroni)** để chứng minh sự khác biệt giữa 4 nhóm thu nhập có ý nghĩa thống kê chặt chẽ ($p < 0.001$).
"""
        ),
        code(
            """
fig_ci, _ = build_ci_error_bar_chart(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita")
fig_ci.show()

latest_slice = clean_countries[
    (clean_countries["year"] == LATEST_CO2_YEAR) & clean_countries["income_group"].isin(INCOME_GROUP_ORDER)
]
boot_df = bootstrap_group_ci(latest_slice, group_col="income_group", value_col="co2_per_capita", n_boot=2000)
boot_df["order"] = boot_df["income_group"].map({g: i for i, g in enumerate(INCOME_GROUP_ORDER)})
boot_df = boot_df.sort_values("order").drop(columns=["order"])
boot_df.columns = ["Nhóm thu nhập", "n", "Mean", "Boot Mean CI Thấp", "Boot Mean CI Cao", "Median", "Boot Median CI Thấp", "Boot Median CI Cao"]
display(boot_df.round(2))

kw_res, posthoc_df = run_income_group_hypothesis_tests(
    latest_slice,
    group_col="income_group",
    value_col="co2_per_capita",
    group_order=INCOME_GROUP_ORDER,
)
print(f"Kiểm định Kruskal-Wallis tổng thể: H = {kw_res['kruskal_h']:.2f}, p-value = {kw_res['kruskal_p']:.2e}")
display(posthoc_df)
"""
        ),
        md(
            """
### 6.3 Chuỗi thời gian theo Nhóm thu nhập & So sánh 2 Mô hình Dự báo 2026–2035 (Backtesting + Phần dư + 95% PI)
Không dừng lại ở một đường hồi quy tuyến tính đơn giản, ta đánh giá **Backtesting 6 năm gần nhất (MAE, RMSE, MAPE)** và **chẩn đoán phần dư (Residuals)** giữa **OLS Tuyến tính** và **Xu hướng Bậc 2 (Quadratic)** để lượng hóa mức độ bất định của quỹ đạo phát thải đến năm 2035.
"""
        ),
        code(
            """
fig_ts_inc, _ = build_emissions_timeseries_with_forecast(
    income_agg,
    world_df,
    year_range=(1990, LATEST_CO2_YEAR),
    horizon_years=10,
)
fig_ts_inc.show()

fig_fc_comp, comp_table = build_forecast_comparison_and_residuals(
    world_df,
    fit_start_year=2000,
    horizon_years=10,
)
fig_fc_comp.show()
display(comp_table)
"""
        ),
        # =====================================================================
        # PART 7: MISSING DATA EDA, KS-TEST SENSITIVITY & EVALUATION (FINAL 2.3)
        # =====================================================================
        md(
            """
---
## Phần 8. EDA Dữ liệu bị thiếu (Missing Data), Kiểm định Độ nhạy & Đánh giá 02 User Stories *(Mục 2.3 Cuối kỳ)*

### 7.1 Trực quan hóa dữ liệu bị thiếu (Matrix Visualization + Cơ chế MAR)
"""
        ),
        code(
            """
missing_matrix = compute_missingness_matrix(
    raw_countries,
    columns=MISSING_EDA_COLUMNS,
    row_group_col="decade",
)
build_missingness_heatmap(missing_matrix).show()
build_missingness_by_income_bar(raw_countries, columns=MISSING_EDA_COLUMNS, start_year=1990).show()
"""
        ),
        md(
            """
### 7.2 Kiểm định Độ nhạy Xử lý Dữ liệu Thiếu (KS-Test Trước vs Sau nội suy `limit=2`)
Thay vì điền `0` hay trung bình toàn cầu (làm sai lệch mạnh phân phối MAR), ta chỉ nội suy tuyến tính các khoảng trống ngắn ≤ 2 năm nằm giữa hai mốc quan sát thật trong cùng quốc gia, và dùng kiểm định **Kolmogorov–Smirnov 2 mẫu (KS-test)** xác nhận toàn bộ phân phối đều được bảo toàn nguyên vẹn ($p > 0.05$).
"""
        ),
        code("bundle.imputation_report"),
        md(
            """
### 7.3 Tổng kết Đánh giá Mức độ Đáp ứng 02 User Stories & Khuyến nghị Hành động (Call to Action)

| User Story | Mục tiêu ban đầu | Hệ thống biểu đồ & kiểm chứng đã triển khai | Mức độ đáp ứng |
| :--- | :--- | :--- | :--- |
| **User Story 1** *(Cấp Quản lý / Hoạch định chính sách)* | Nắm trách nhiệm lịch sử vs hiện tại, bản đồ địa lý, thương mại, chuyển dịch ASEAN & dự báo 2035 | KPI Delta 10 năm, Annual vs Cumulative, Bump Chart 1990–2025, 2 Choropleth Maps, Production vs Consumption 2×2, Slopegraph, Cơ cấu nhiên liệu/điện Việt Nam, ASEAN Small Multiples, Chuỗi thời gian + Dự báo 95% PI | **Đáp ứng 100%** — Tách bạch rõ vai trò nhóm Trung bình cao & cơ hội chuyển dịch điện sạch của Việt Nam |
| **User Story 2** *(Cấp Chuyên viên Phân tích Dữ liệu)* | Phân rã Kaya Identity, Decoupling, phân phối, kiểm định thống kê 95% CI, so sánh dự báo & EDA dữ liệu thiếu | Kaya Identity 2×2 (Base=100), Connected Trajectory 1990–2022, Bubble+LOESS, Parallel Coordinates 6D, Clustered Correlation Matrix, Binwidth Sensitivity, Violin+Boxplot, Bootstrap 95% CI, Kruskal-Wallis/Mann-Whitney U, Backtest 2 mô hình dự báo, Missingness Heatmap + KS-test | **Đáp ứng 100%** — Cung cấp bằng chứng thống kê chặt chẽ ($p < 0.001$, Backtest MAE/MAPE, KS-test bảo toàn phân phối) |

**Khuyến nghị hành động (Call to Action):**
1. **Với Việt Nam & ASEAN**: Tận dụng đà tăng trưởng điện mặt trời/điện gió giai đoạn 2019–2024 kết hợp nâng cấp lưới truyền tải và lộ trình giảm dần nhiệt điện than để kéo giảm đồng thời 2 đòn bẩy Kaya (`Energy/GDP` và `CO₂/Energy`).
2. **Với chính sách khí hậu toàn cầu**: Ưu tiên tài chính chuyển dịch công bằng cho nhóm *Trung bình cao & Trung bình thấp* (nơi quyết định quỹ đạo CO₂ 2025–2035) và đầu tư hạ tầng thống kê năng lượng cho nhóm *Thu nhập thấp* nhằm xóa bỏ điểm mù dữ liệu MAR.
"""
        ),
    ]

    nb.cells = cells
    NOTEBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with NOTEBOOK_PATH.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"[OK] Generated upgraded notebook: {NOTEBOOK_PATH} ({len(cells)} cells)")
    return nb


if __name__ == "__main__":
    build_notebook()
