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
        # TITLE & EXECUTIVE SUMMARY (BIG IDEA)
        # =====================================================================
        md(
            """
# ĐỒ ÁN HỌC PHẦN: TRỰC QUAN HÓA DỮ LIỆU
## Chuyển dịch Năng lượng & Phát thải CO₂ Toàn cầu (Our World in Data, 1950–2025)

**Khung phương pháp luận áp dụng:**
- *Storytelling with Data* (Cole Nussbaumer Knaflic): Ngữ cảnh (*Who–What–How*), *Big Idea*, Loại bỏ nhiễu (*Declutter* & 6 nguyên lý Gestalt), Thuộc tính tiền chú ý (*Preattentive Attributes*), *Action Titles* và cấu trúc kể chuyện 3 hồi.
- *Handbook of Data Visualization* (Chen, Härdle, Unwin): Thiết kế chuẩn thống kê (*Scales*, *Common Scaling*, *Effect Ordering / Seriation*), phân phối + cỡ mẫu $n$, khoảng tin cậy **95% CI**, đường mượt **LOESS**, và trực quan hóa dữ liệu bị thiếu (*Matrix Visualization*).

> **Big Idea (Thông điệp cốt lõi):** Tỷ trọng điện tái tạo đang tăng tốc ở nhiều nền kinh tế lớn (trong đó có Việt Nam), nhưng tổng phát thải CO₂ toàn cầu vẫn chưa đảo chiều do đà tăng của nhóm nước thu nhập trung bình cao — đồng thời khoảng trống dữ liệu bị thiếu ở nhóm nước thu nhập thấp đang tạo ra rủi ro mù thông tin trong hoạch định chính sách khí hậu.
"""
        ),
        # =====================================================================
        # SETUP CELL
        # =====================================================================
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
    DATA_DICTIONARY,
    MISSING_EDA_COLUMNS,
    build_owid_bundle,
    save_processed_bundle,
)
from src.stats_utils import compute_missingness_matrix
from src.theme import (
    HSL_TOKENS,
    INCOME_GROUP_ORDER,
    color_hex,
    get_hsl_palette_table,
)
from src.charts import (
    build_ci_error_bar_chart,
    build_decoupling_bubble_loess,
    build_distribution_violin_box,
    build_emissions_timeseries_with_forecast,
    build_global_choropleth,
    build_missingness_by_income_bar,
    build_missingness_heatmap,
    build_renewables_slopegraph,
    build_top_countries_horizontal_bar,
)

pio.renderers.default = "plotly_mimetype+notebook_connected"
pd.set_option("display.max_columns", 20)
pd.set_option("display.width", 120)

FOCUS_COUNTRY = "Vietnam"
print(f"Project root: {PROJECT_ROOT}")
"""
        ),
        # =====================================================================
        # SECTION 1: CONTEXT & DATA (MIDTERM 1.1)
        # =====================================================================
        md(
            """
---
## Phần 1. Bối cảnh, Phân loại Dữ liệu & Quy trình Xử lý *(Mục 1.1)*

### 1.1 Bối cảnh bài toán
Biến đổi khí hậu và quá trình chuyển dịch từ nhiên liệu hóa thạch sang năng lượng tái tạo là một trong những bài toán kinh tế – môi trường quan trọng nhất hiện nay. Dự án sử dụng hai bộ dữ liệu mở chính thống của **Our World in Data (OWID)**: `owid-co2-data.csv` và `owid-energy-data.csv` (tổng hợp từ *Global Carbon Project*, *Energy Institute*, *Ember* và *World Bank*).

### 1.2 Quy trình xử lý từ dữ liệu thô đến trực quan hóa
`OWID GitHub Raw CSV (56.000+ dòng)` → `Gộp theo (country, year)` → `Tách Quốc gia thực (ISO-3) vs Nhóm thu nhập World Bank` → `Lưu bản Raw (1950–2025) cho Missing Data EDA` → `Làm sạch & Nội suy có giới hạn (1990–2025, limit=2)` → `Tính thống kê (95% CI, LOESS, Forecast 2035)` → `Trực quan hóa chuẩn SWD & HSL`.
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


def latest_complete_year(df: pd.DataFrame, col: str, min_countries: int = 120) -> int:
    counts = df.dropna(subset=[col]).groupby("year")["iso_code"].nunique()
    valid = counts[counts >= min_countries]
    return int(valid.index.max()) if not valid.empty else int(counts.index.max())


LATEST_CO2_YEAR = latest_complete_year(clean_countries, "co2_per_capita", min_countries=150)
LATEST_ELEC_YEAR = latest_complete_year(clean_countries, "renewables_share_elec", min_countries=150)
LATEST_GDP_YEAR = latest_complete_year(clean_countries, "gdp_per_capita", min_countries=120)

print(f"Tổng số dòng dữ liệu thô OWID CO2       : {bundle.raw_full_row_count:,} dòng (yêu cầu >= 1.000)")
print(f"Tập quốc gia thực (1950–2025, Raw EDA)  : {len(raw_countries):,} dòng × {raw_countries.shape[1]} cột")
print(f"Tập phân tích sạch (1990–2025, Clean)   : {len(clean_countries):,} dòng ({clean_countries['iso_code'].nunique()} quốc gia)")
print(f"Năm đủ dữ liệu mới nhất — CO₂: {LATEST_CO2_YEAR} | Điện tái tạo: {LATEST_ELEC_YEAR} | GDP/người: {LATEST_GDP_YEAR}")
"""
        ),
        md(
            """
### 1.3 Phân loại dữ liệu theo thang đo (Nominal, Ordinal, Ratio, Temporal, Spatial)
Bộ dữ liệu đáp ứng trọn vẹn **5 nhóm biến chuẩn khoa học dữ liệu**:
"""
        ),
        code(
            """
pd.DataFrame(DATA_DICTIONARY)
"""
        ),
        # =====================================================================
        # SECTION 2: 2 USER STORIES, CHART SELECTION & WIREFRAME (MIDTERM 1.2 & 1.3)
        # =====================================================================
        md(
            """
---
## Phần 2. Xây dựng 02 User Stories, Lựa chọn Biểu đồ & Thiết kế Wireframe *(Mục 1.2 & 1.3)*

### 2.1 Hai User Stories đại diện 2 vai trò khác nhau

1. **User Story 1 — Cấp Quản lý / Hoạch định Chính sách Năng lượng (Góc nhìn Chiến lược):**
   > *"Là Chuyên gia hoạch định chính sách năng lượng, tôi muốn theo dõi bản đồ phát thải CO₂ toàn cầu, thứ hạng các quốc gia phát thải lớn, tốc độ chuyển dịch điện tái tạo (2010–2024) và quỹ đạo dự báo phát thải đến năm 2035 kèm khoảng bất định 95% để xác định nhóm quốc gia đang đi đúng hướng và khu vực cần ưu tiên nguồn lực chuyển dịch xanh."*

2. **User Story 2 — Cấp Chuyên viên Phân tích Dữ liệu / Nghiên cứu Khí hậu (Góc nhìn Thống kê & EDA):**
   > *"Là Chuyên viên phân tích dữ liệu, tôi muốn kiểm tra cơ chế dữ liệu bị thiếu theo thập kỷ và nhóm thu nhập, phân phối phát thải bình quân đầu người, khoảng tin cậy 95% CI giữa các nhóm thu nhập và mối quan hệ GDP–CO₂ (Decoupling) để đánh giá độ tin cậy của kết luận chính sách và đề xuất phương án xử lý dữ liệu phù hợp."*

### 2.2 Bảng ánh xạ Biểu đồ, Nguyên lý Gestalt & Thuộc tính tiền chú ý

| User Story | Câu hỏi phân tích | Dạng biểu đồ chọn | Nguyên lý Gestalt & Preattentive Attributes áp dụng |
| :--- | :--- | :--- | :--- |
| **US1** | Khu vực nào phát thải/người cao nhất? | **Choropleth Map** (đơn sắc HSL) | **Similarity** (cường độ màu tỷ lệ giá trị), chặn phân vị 95% tránh ngoại lai làm mờ |
| **US1** | Nước nào dẫn đầu & Việt Nam đứng đâu? | **Horizontal Bar Chart** (trục gốc 0) | **Continuity** (bỏ trục Y thừa), **Preattentive Color** (nền xám + 1 màu nhấn cho `Vietnam` & #1) |
| **US1** | Xu hướng & dự báo đến 2035 ra sao? | **Line Chart + 95% Prediction Interval** | **Connection** (chuỗi thời gian), **Enclosure** (vùng nền tách Dự báo khỏi Thực tế), **Proximity** (Direct Labeling) |
| **US1** | Nước nào tăng điện tái tạo nhanh nhất? | **Slopegraph (2010 → 2024)** | **Connection + Orientation** (độ dốc thể hiện tốc độ chuyển dịch), nhấn Top 3 + `Vietnam` |
| **US2** | Phân phối phát thải lệch ra sao? | **Violin + Boxplot + Strip (log)** | **Enclosure + α-blending** giảm overplotting, hiển thị kèm cỡ mẫu $n$ ở mỗi nhóm |
| **US2** | Chênh lệch trung bình có ý nghĩa không? | **Dot Plot + 95% CI Error Bars + Median** | **Spatial Position** so sánh song song Mean ± 95% CI với Median để phát hiện độ lệch phải |
| **US2** | Giàu hơn có luôn phát thải nhiều hơn? | **Bubble Scatterplot + LOESS (log–log)** | **Size** (dân số) + **Connection** (đường mượt LOESS) + highlight `Vietnam` trên nền xám |
| **US2** | Dữ liệu thiếu tập trung ở đâu? | **Missingness Matrix Heatmap (Seriation)** | **Similarity** (cường độ cam đơn sắc) + sắp xếp cột theo tỷ lệ thiếu giảm dần (*Effect Ordering*) |

### 2.3 Phác thảo Wireframe bố cục trình bày (theo mắt đọc chữ Z)
```text
┌─────────────────────────────────────────────────────────────────────────┐
│ [Hồi 1: Bối cảnh] Action Title + Big Idea + 4 KPI Cards (kèm Delta)     │
├─────────────────────────────────────┬───────────────────────────────────┤
│ [US1 - Spatial]                     │ [US1 - Ranking]                   │
│ Bản đồ Choropleth CO2/người         │ Horizontal Bar Top 12 + Vietnam   │
├─────────────────────────────────────┴───────────────────────────────────┤
│ [US1 - Time Series & Forecast]                                          │
│ Xu hướng CO2 theo 4 nhóm thu nhập + Dự báo 2035 (95% PI, Enclosure)     │
├─────────────────────────────────────┬───────────────────────────────────┤
│ [US1 - Transition]                  │ [US2 - Distribution]              │
│ Slopegraph Điện tái tạo 2010→2024   │ Violin + Boxplot (log, kèm n)     │
├─────────────────────────────────────┼───────────────────────────────────┤
│ [US2 - Uncertainty]                 │ [US2 - Multivariate]              │
│ Dot Plot + 95% CI vs Median         │ Bubble GDP vs CO2 + LOESS         │
├─────────────────────────────────────┴───────────────────────────────────┤
│ [US2 - Missing Data EDA]                                                │
│ Missingness Heatmap (Thập kỷ × Chỉ số) + Bar theo Nhóm thu nhập         │
└─────────────────────────────────────────────────────────────────────────┘
```
"""
        ),
        # =====================================================================
        # SECTION 3: HSL COLOR SYSTEM & BEFORE/AFTER DECLUTTER (FINAL 2.1)
        # =====================================================================
        md(
            """
---
## Phần 3. Tối ưu Thiết kế, Hệ màu HSL & Tính Tiếp cận *(Mục 2.1)*

### 3.1 Phối màu chuẩn theo hệ HSL (An toàn mù màu & In trắng đen)
Thay vì dùng bảng màu cầu vồng mặc định (gây rối và không phân biệt được với ~8% nam giới mù màu đỏ–xanh lá), toàn bộ dự án dùng **hệ màu HSL** được thiết kế có chủ đích:
- **Nền bối cảnh**: Xám trung tính `hsl(214, 15%, 76%)` để đẩy dữ liệu phụ về sau.
- **Màu nhấn chính**: Xanh dương đậm `hsl(221, 83%, 53%)` (an toàn mù màu, độ đậm cao khi in trắng đen).
- **Cặp đối lập Tích cực / Cảnh báo**: Xanh dương `hsl(199, 89%, 38%)` vs Cam cháy `hsl(24, 92%, 48%)` (tránh cặp Đỏ – Xanh lá).
- **4 Nhóm thu nhập (Ordinal)**: Độ sáng $L$ giảm đơn điệu (`70% → 56% → 46% → 34%`) để khi in trắng đen vẫn nhận diện đúng thứ bậc.
"""
        ),
        code(
            """
pd.DataFrame(get_hsl_palette_table())
"""
        ),
        md(
            """
### 3.2 Minh họa Tối ưu Tỷ lệ Dữ liệu – Mực (Before vs. After Declutter Makeover)
Dưới đây là so sánh trực tiếp cùng một dữ liệu Top 8 quốc gia phát thải CO₂ lớn nhất:
- **Trước tối ưu (Bad Practice)**: Biểu đồ cột dọc mặc định, nhãn tên nước xoay nghiêng 45° (làm chậm tốc độ đọc 52%), nền xám + viền khung + lưới đậm, mỗi cột một màu cầu vồng không mang ý nghĩa, số thập phân `.00` dư thừa, tiêu đề mô tả chung chung.
- **Sau tối ưu (Chuẩn SWD + HSL)**: Chuyển sang **Horizontal Bar Chart** sắp xếp giảm dần, trục gốc `0`, bỏ viền/nền/lưới thừa, gắn nhãn số trực tiếp gọn gàng, đẩy bối cảnh về xám và chỉ tô màu nhấn cho vị trí số 1 + `Vietnam`, dùng **Action Title**.
"""
        ),
        code(
            """
# --- TRƯỚC TỐI ƯU (Ví dụ sai lầm thiết kế phổ biến) ---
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
    title="CO2 Emissions Chart",
    plot_bgcolor="#e5e7eb",
    paper_bgcolor="#f3f4f6",
    height=370,
    xaxis=dict(tickangle=-45, showgrid=True, gridcolor="#6b7280", gridwidth=1.2, linecolor="#000000", mirror=True),
    yaxis=dict(showgrid=True, gridcolor="#6b7280", gridwidth=1.2, tickformat=".2f", linecolor="#000000", mirror=True),
)
fig_bad.show()

# --- SAU TỐI ƯU (Chuẩn Storytelling with Data + HSL) ---
fig_good = build_top_countries_horizontal_bar(
    clean_countries,
    year=LATEST_CO2_YEAR,
    metric="co2",
    top_n=10,
    focus_country=FOCUS_COUNTRY,
    grayscale=False,
)
fig_good.show()
"""
        ),
        md(
            """
### 3.3 Kiểm chứng Tính tiếp cận khi In trắng đen (Grayscale Audit)
Áp dụng công thức độ chói chuẩn Rec. 709 ($Y = 0.2126R + 0.7152G + 0.0722B$) để kiểm tra xem biểu đồ có còn phân biệt rõ ràng giữa dữ liệu nhấn và bối cảnh khi in trắng đen hay không:
"""
        ),
        code(
            """
fig_gray_audit = build_top_countries_horizontal_bar(
    clean_countries,
    year=LATEST_CO2_YEAR,
    metric="co2",
    top_n=10,
    focus_country=FOCUS_COUNTRY,
    grayscale=True,
)
fig_gray_audit.update_layout(
    title=dict(
        text="<b>[Kiểm chứng In trắng đen — Grayscale Audit]</b> Vị trí số 1 & Vietnam vẫn tách biệt rõ nhờ độ sáng L% khác biệt"
    )
)
fig_gray_audit.show()
"""
        ),
        # =====================================================================
        # SECTION 4: USER STORY 1 — SPATIAL, TIME SERIES & FORECAST (2.2 & 2.3)
        # =====================================================================
        md(
            """
---
## Phần 4. Trực quan hóa Chiến lược: Không gian, Chuỗi thời gian & Dự báo *(User Story 1)*

### 4.1 Bức tranh KPI tổng quan (Simple Text + Ngữ cảnh so sánh 10 năm)
"""
        ),
        code(
            """
w_latest = world_df[world_df["year"] == LATEST_CO2_YEAR].iloc[0]
w_10y_ago = world_df[world_df["year"] == LATEST_CO2_YEAR - 10].iloc[0]
vn_co2 = clean_countries[(clean_countries["country"] == FOCUS_COUNTRY) & (clean_countries["year"] == LATEST_CO2_YEAR)].iloc[0]
vn_elec_now = clean_countries[(clean_countries["country"] == FOCUS_COUNTRY) & (clean_countries["year"] == LATEST_ELEC_YEAR)].iloc[0]
vn_elec_2010 = clean_countries[(clean_countries["country"] == FOCUS_COUNTRY) & (clean_countries["year"] == 2010)].iloc[0]

kpi_summary = pd.DataFrame(
    [
        {
            "Chỉ số chiến lược": f"Tổng phát thải CO₂ toàn cầu ({LATEST_CO2_YEAR})",
            "Giá trị hiện tại": f"{w_latest['co2']:,.1f} Mt",
            "So với 10 năm trước": f"{((w_latest['co2'] - w_10y_ago['co2']) / w_10y_ago['co2'] * 100):+.1f}%",
        },
        {
            "Chỉ số chiến lược": f"CO₂ bình quân toàn cầu ({LATEST_CO2_YEAR})",
            "Giá trị hiện tại": f"{w_latest['co2_per_capita']:.2f} tấn/người",
            "So với 10 năm trước": f"{(w_latest['co2_per_capita'] - w_10y_ago['co2_per_capita']):+.2f} tấn/người",
        },
        {
            "Chỉ số chiến lược": f"CO₂ bình quân của {FOCUS_COUNTRY} ({LATEST_CO2_YEAR})",
            "Giá trị hiện tại": f"{vn_co2['co2_per_capita']:.2f} tấn/người",
            "So với 10 năm trước": f"Tổng phát thải: {vn_co2['co2']:,.1f} Mt",
        },
        {
            "Chỉ số chiến lược": f"Tỷ trọng điện tái tạo của {FOCUS_COUNTRY} ({LATEST_ELEC_YEAR})",
            "Giá trị hiện tại": f"{vn_elec_now['renewables_share_elec']:.1f}%",
            "So với 10 năm trước": f"{(vn_elec_now['renewables_share_elec'] - vn_elec_2010['renewables_share_elec']):+.1f} điểm % so với 2010",
        },
    ]
)
kpi_summary
"""
        ),
        md(
            """
### 4.2 Trực quan hóa Dữ liệu Không gian (Spatial — Bản đồ Choropleth toàn cầu)
"""
        ),
        code(
            """
fig_map_co2 = build_global_choropleth(
    clean_countries,
    year=LATEST_CO2_YEAR,
    metric="co2_per_capita",
    focus_country=FOCUS_COUNTRY,
)
fig_map_co2.show()

fig_map_ren = build_global_choropleth(
    clean_countries,
    year=LATEST_ELEC_YEAR,
    metric="renewables_share_elec",
    focus_country=FOCUS_COUNTRY,
)
fig_map_ren.show()
"""
        ),
        md(
            """
### 4.3 Chuỗi thời gian & Dự báo Quỹ đạo Phát thải 2025–2035 kèm Khoảng dự báo 95% PI
Áp dụng nguyên lý **Gestalt Enclosure** (vùng nền nhạt tách biệt Thực tế và Dự báo), **Direct Labeling** (đặt nhãn ngay cuối đường, bỏ legend rời) và **Annotation** các mốc lịch sử (*Thỏa thuận Paris 2015*, *COVID-19 2020*).
"""
        ),
        code(
            """
fig_ts_forecast, forecast_metrics = build_emissions_timeseries_with_forecast(
    income_agg,
    world_df,
    year_range=(1990, LATEST_CO2_YEAR),
    horizon_years=10,
)
fig_ts_forecast.show()

print(
    f"Đánh giá mô hình xu hướng OLS (2005–{LATEST_CO2_YEAR}): "
    f"R² = {forecast_metrics['r2']:.3f} | "
    f"RMSE = {forecast_metrics['rmse']:,.1f} Mt | "
    f"Tốc độ tăng trung bình = {forecast_metrics['slope_per_year']:+,.1f} Mt/năm"
)
"""
        ),
        md(
            """
### 4.4 Chuyển dịch Điện tái tạo (Slopegraph 2010 → năm mới nhất)
Slopegraph giúp mắt đọc đồng thời **mức tuyệt đối** ở 2 đầu mốc và **tốc độ chuyển dịch** (độ dốc đường nối) cho các nền kinh tế lớn (dân số ≥ 10 triệu), nổi bật bước tiến mạnh mẽ của Việt Nam nhờ mở rộng điện mặt trời & điện gió.
"""
        ),
        code(
            """
fig_slope = build_renewables_slopegraph(
    clean_countries,
    start_year=2010,
    end_year=LATEST_ELEC_YEAR,
    top_n=10,
    focus_country=FOCUS_COUNTRY,
)
fig_slope.show()
"""
        ),
        # =====================================================================
        # SECTION 5: USER STORY 2 — STATISTICAL DISTRIBUTION, 95% CI & DECOUPLING (2.2)
        # =====================================================================
        md(
            """
---
## Phần 5. Trực quan hóa Thống kê, Phân phối & Sự không chắc chắn *(User Story 2 — Mục 2.2)*

### 5.1 Phân phối Phát thải CO₂ bình quân đầu người theo Nhóm thu nhập
Theo *Handbook of Data Visualization*, khi so sánh phân phối giữa các nhóm cần:
1. Dùng **thang log** khi dữ liệu lệch phải mạnh để nhìn rõ cấu trúc từng nhóm mà không bị vài nước ngoại lai (Qatar, Kuwait...) nén bẹp phần còn lại.
2. Hiển thị **cỡ mẫu $n$** ngay trên nhãn nhóm để đánh giá độ tin cậy.
3. Kết hợp **Violin + Boxplot + điểm quan sát ($\alpha$-blending)** để thấy đồng thời hình dạng mật độ, tứ phân vị và ngoại lai.
"""
        ),
        code(
            """
fig_dist = build_distribution_violin_box(
    clean_countries,
    year=LATEST_CO2_YEAR,
    metric="co2_per_capita",
)
fig_dist.show()
"""
        ),
        md(
            """
### 5.2 Biểu diễn Khoảng tin cậy 95% CI và Độ lệch giữa Trung bình & Trung vị
Biểu đồ dưới đây đặt **Trung bình ± 95% CI** cạnh **Trung vị (Median)**. Khoảng cách lớn giữa Trung bình và Trung vị ở nhóm *Thu nhập cao* chứng tỏ phân phối bị kéo lệch mạnh bởi một số quốc gia xuất khẩu dầu khí phát thải rất lớn — minh họa tại sao không bao giờ chỉ báo cáo mỗi giá trị trung bình.
"""
        ),
        code(
            """
fig_ci, ci_table = build_ci_error_bar_chart(
    clean_countries,
    year=LATEST_CO2_YEAR,
    metric="co2_per_capita",
)
fig_ci.show()

ci_display = ci_table[["income_group", "n", "mean", "median", "iqr", "ci_low", "ci_high"]].copy()
ci_display.columns = ["Nhóm thu nhập", "Số quốc gia (n)", "Trung bình", "Trung vị", "IQR", "95% CI Thấp", "95% CI Cao"]
ci_display.round(2)
"""
        ),
        md(
            """
### 5.3 Phân tích Đa biến & Tương quan GDP – CO₂ (Bubble Scatterplot + LOESS Smoother)
Phủ đường mượt phi tuyến **LOESS** lên thang log–log để kiểm tra giả thuyết *tách rời tăng trưởng kinh tế khỏi phát thải (Decoupling)* và định vị `Vietnam` trong bức tranh toàn cầu.
"""
        ),
        code(
            """
fig_bubble = build_decoupling_bubble_loess(
    clean_countries,
    year=LATEST_GDP_YEAR,
    focus_country=FOCUS_COUNTRY,
)
fig_bubble.show()
"""
        ),
        # =====================================================================
        # SECTION 6: MISSING DATA EDA & EVALUATION (FINAL 2.3)
        # =====================================================================
        md(
            """
---
## Phần 6. Phân tích Khám phá Dữ liệu bị thiếu (Missing Data EDA) & Đánh giá 02 User Stories *(Mục 2.3)*

### 6.1 Ma trận Dữ liệu bị thiếu (Matrix Visualization + Seriation)
Sử dụng **tập dữ liệu thô chưa qua xử lý (`raw_countries`, 1950–2025)** để phân tích cơ chế thiếu dữ liệu. Các cột được sắp xếp theo tỷ lệ thiếu giảm dần (*Effect Ordering / Seriation*).
"""
        ),
        code(
            """
missing_matrix = compute_missingness_matrix(
    raw_countries,
    columns=MISSING_EDA_COLUMNS,
    row_group_col="decade",
)
fig_miss_heat = build_missingness_heatmap(missing_matrix)
fig_miss_heat.show()

fig_miss_bar = build_missingness_by_income_bar(
    raw_countries,
    columns=MISSING_EDA_COLUMNS,
    start_year=1990,
)
fig_miss_bar.show()
"""
        ),
        md(
            """
### 6.2 Phương án xử lý dữ liệu bị thiếu (Minh bạch & Không làm sai lệch thống kê)
Qua 2 biểu đồ trên, ta phát hiện dữ liệu thiếu mang cơ chế **MAR (Missing At Random — phụ thuộc vào thời kỳ và năng lực thống kê của nhóm thu nhập)**, KHÔNG phải thiếu hoàn toàn ngẫu nhiên:
1. **Không điền `0` hay trung bình toàn cầu**: Điền `0` cho `renewables_share_energy` ở nhóm thu nhập thấp sẽ bóp méo nghiêm trọng tỷ trọng năng lượng sạch; điền trung bình toàn cầu sẽ phá vỡ sự phân tầng giữa các nhóm thu nhập.
2. **Thu hẹp cửa sổ phân tích chính về `1990–2025`**: Loại bỏ giai đoạn 1950–1989 thiếu dày đặc trên các chỉ số điện/tái tạo.
3. **Nội suy tuyến tính có giới hạn (`limit=2`, `limit_area='inside'`)**: Chỉ khôi phục các khoảng trống ngắn ≤ 2 năm nằm giữa hai năm có dữ liệu thật trong cùng quốc gia; giữ nguyên `NaN` với chuỗi thiếu dài hạn và báo cáo rõ cỡ mẫu $n$ trên mọi biểu đồ thống kê.
"""
        ),
        code(
            """
bundle.imputation_report
"""
        ),
        md(
            """
### 6.3 Đánh giá mức độ đáp ứng so với 02 User Stories ban đầu & Khuyến nghị (Call to Action)

| User Story | Mục tiêu ban đầu | Sản phẩm trực quan đáp ứng | Mức độ đáp ứng & Phát hiện chính |
| :--- | :--- | :--- | :--- |
| **User Story 1** *(Hoạch định chính sách)* | Theo dõi bức tranh toàn cầu, tốc độ chuyển dịch tái tạo & quỹ đạo dự báo đến 2035 | Choropleth Map, Horizontal Bar Top 10, Chuỗi thời gian + Dự báo 95% PI, Slopegraph 2010–2024 | **Đáp ứng đầy đủ (100%)** — Chỉ rõ nhóm *Trung bình cao* là động lực chính của tăng trưởng CO₂; Việt Nam tăng mạnh tỷ trọng điện tái tạo nhưng CO₂/người vẫn tăng cùng công nghiệp hóa. |
| **User Story 2** *(Chuyên viên phân tích)* | Kiểm tra dữ liệu thiếu, phân phối, khoảng tin cậy 95% CI & tương quan GDP–CO₂ | Violin + Boxplot (log, kèm $n$), Dot Plot 95% CI vs Median, Bubble + LOESS, Missingness Heatmap & Imputation Report | **Đáp ứng đầy đủ (100%)** — Chứng minh phân phối lệch phải mạnh (Mean > Median ở nhóm giàu), đường cong LOESS phẳng dần ở mức GDP rất cao (dấu hiệu *decoupling*), và nhóm thu nhập thấp có tỷ lệ thiếu dữ liệu cao nhất cần được đầu tư hạ tầng thống kê năng lượng. |

**Khuyến nghị hành động (Call to Action):**
1. **Ưu tiên hỗ trợ tài chính & công nghệ lưới điện** cho nhóm nước *Trung bình cao* và *Trung bình thấp* — nơi quyết định liệu quỹ đạo CO₂ toàn cầu giai đoạn 2025–2035 có đi vào nửa dưới của khoảng dự báo 95% PI hay không.
2. **Đầu tư hệ thống đo đạc & minh bạch dữ liệu năng lượng** tại các nước *Thu nhập thấp* nhằm xóa bỏ điểm mù thống kê (MAR) đã phát hiện ở Phần 6.
"""
        ),
    ]

    nb.cells = cells
    NOTEBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with NOTEBOOK_PATH.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"[OK] Generated notebook: {NOTEBOOK_PATH} ({len(cells)} cells)")
    return nb


if __name__ == "__main__":
    build_notebook()
