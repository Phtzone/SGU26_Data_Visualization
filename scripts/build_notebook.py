from __future__ import annotations

from pathlib import Path

import nbformat as nbf

PROJECT_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = PROJECT_ROOT / "notebooks" / "SGU26_Global_Energy_CO2_Visualization.ipynb"


def md(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(text.strip() + "\n")


def code(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(text.strip() + "\n")


def build_notebook(output: Path = NOTEBOOK_PATH) -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3 (.venv)",
        "language": "python",
        "name": "python3",
    }
    nb.metadata["language_info"] = {"name": "python", "version": "3.14"}

    cells = [
        md(
            r"""
# Chuyển dịch Năng lượng và Phát thải CO₂ Toàn cầu (1990–2025): Nghiên cứu Trường hợp Nghịch lý Điện sạch tại Việt Nam

**Học phần:** Trực quan hóa Dữ liệu (SGU26)  
**Nguồn dữ liệu thực nghiệm:** Our World in Data (CO₂ & Energy Datasets) và Ngân hàng Thế giới (World Bank Country API)  

---

## Tóm tắt nghiên cứu (Abstract)

**Khi điện tái tạo tăng, tổng phát thải CO₂ có giảm theo?** Tại Việt Nam, từ năm 2010 đến 2024, tỷ trọng điện tái tạo tăng từ 31,20% lên 42,28%. Cùng kỳ, lượng CO₂ phát thải trên lãnh thổ tăng từ 140,98 lên 357,45 triệu tấn.

Nhóm đối chiếu Việt Nam với thế giới và năm nước ASEAN khác, sử dụng dữ liệu của Our World in Data và phân nhóm thu nhập của Ngân hàng Thế giới. Bộ dữ liệu gồm 8.028 quan sát theo quốc gia và năm trong giai đoạn 1990–2025. Nhóm chọn năm 2024 để so sánh điện và CO₂ trên cùng khoảng thời gian.

Trong 14 năm, sản lượng điện tái tạo đạt gấp 4,48 lần mức ban đầu. Tổng sản lượng điện tăng 211,86 TWh, trong đó điện hóa thạch tăng 112,12 TWh. Như vậy, tỷ trọng điện hóa thạch giảm dù sản lượng vẫn tăng. Trên toàn nền kinh tế, mức tăng CO₂ từ than tương đương 75,3% mức tăng ròng CO₂. Phép phân rã này bao gồm cả than dùng ngoài ngành điện. Để đánh giá chuyển dịch năng lượng, cần xem đồng thời cơ cấu nguồn điện, sản lượng từng nguồn và tổng phát thải.

**Từ khóa:** *Trực quan hóa dữ liệu, phát thải $\text{CO}_2$, chuyển dịch năng lượng, đồng nhất thức Kaya, tách rời tăng trưởng, kiểm định phi tham số, dự báo chuỗi thời gian, Việt Nam.*

---

<a id="muc-luc"></a>

## Cấu trúc báo cáo nghiên cứu

**Đọc nhanh**  [Việt Nam và ASEAN](#viet-nam) → [Kết luận](#chuong-8) → [Tài liệu tham khảo](#tai-lieu)

Nếu chạy lại phân tích, hãy thực thi các ô theo thứ tự từ đầu.

| Chương | Nội dung chính | Câu hỏi / Mục tiêu trọng tâm |
|---|---|---|
| [**Chương 1**](#chuong-1) | Đặt vấn đề và Câu hỏi Nghiên cứu | Xác lập bài toán thực tiễn và hệ thống 5 câu hỏi nghiên cứu ($Q_1$–$Q_5$) |
| [**Chương 2**](#chuong-2) | Dữ liệu và Phương pháp luận | Nguồn dữ liệu, kiểm định toàn vẹn SHA-256, phân loại thang đo và quy tắc lọc mốc thời gian |
| [**Chương 3**](#chuong-3) | Phân tích Khám phá Dữ liệu (EDA) và Độ tin cậy | Thống kê mô tả, ngoại lai Tukey, cấu trúc dữ liệu khuyết và phân tích độ nhạy nội suy |
| [**Chương 4**](#chuong-4) | Cơ sở Thiết kế Trực quan hóa và Khả năng Tiếp cận | Đặc tả 02 User Stories, lựa chọn biểu đồ, nguyên lý Gestalt, hệ màu HSL và đối chiếu độ tương phản với WCAG |
| [**Chương 5**](#chuong-5) | Phát thải Toàn cầu và Nghiên cứu Trường hợp Việt Nam ($Q_1$, $Q_2$) | Xếp hạng hiện tại vs. tích lũy, thương mại carbon, đối chiếu ASEAN-6 và phân rã nguồn $\text{CO}_2$ |
| [**Chương 6**](#chuong-6) | Động lực Phát thải và Phân tích Đa biến ($Q_3$) | Kiểm chứng đồng nhất thức Kaya, tách rời tuyệt đối, làm mượt LOESS và tương quan đa biến |
| [**Chương 7**](#chuong-7) | Suy luận Thống kê và Dự báo Chuỗi thời gian ($Q_4$, $Q_5$) | Độ nhạy histogram, khoảng tin cậy $t$/Bootstrap, kiểm định nhóm thu nhập và dự báo 2026–2035 |
| [**Chương 8**](#chuong-8) | Đánh giá Mức độ Đáp ứng, Kết luận và Hàm ý Chính sách | Nghiệm thu theo User Stories, tổng hợp kết quả $Q_1$–$Q_5$, giới hạn và khuyến nghị |
"""
        ),
        code(
            r"""
from pathlib import Path
import sys

PROJECT_ROOT = Path.cwd().resolve()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from IPython.display import Markdown, display

from src.analysis_context import resolve_analysis_period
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
from src.charts_story import (
    build_vietnam_indicators,
    build_vietnam_trends,
    build_vietnam_waterfall,
    build_world_comparison,
)
from src.data_pipeline import (
    ASEAN_COUNTRIES,
    CORRELATION_COLUMNS,
    DATA_DICTIONARY,
    MISSING_EDA_COLUMNS,
    build_owid_bundle,
)
from src.data_quality import quality_report, verify_snapshot
from src.eda_utils import (
    build_data_quality_audit,
    build_descriptive_stats_table,
    detect_iqr_outliers,
)
from src.forecasting import compare_forecast_models
from src.insights import changes, kaya_check
from src.narrative import ACTIONS, cards, chapters, story_metrics
from src.stats_utils import (
    bootstrap_group_ci,
    compute_missingness_matrix,
    run_income_group_hypothesis_tests,
)
from src.theme import HSL_TOKENS, INCOME_GROUP_HSL, INCOME_GROUP_ORDER

pio.renderers.default = "plotly_mimetype+notebook"
pd.set_option("display.max_columns", 25)
pd.set_option("display.width", 140)

FOCUS_COUNTRY = "Vietnam"
COUNTRIES_VI = {
    "United States": "Hoa Kỳ",
    "United Kingdom": "Vương quốc Anh",
    "Germany": "Đức",
    "China": "Trung Quốc",
    "Vietnam": "Việt Nam",
    "Thailand": "Thái Lan",
    "India": "Ấn Độ",
}


def vi(value: float, places: int = 2) -> str:
    return f"{value:,.{places}f}".translate(str.maketrans(",.", ".,"))


def render_finding(text: str) -> None:
    for name, label in COUNTRIES_VI.items():
        text = text.replace(name, label)
    display(Markdown(text))


manifest = verify_snapshot(restore=True)
bundle = build_owid_bundle(analysis_start_year=1990)

raw_countries = bundle.raw_countries
clean_countries = bundle.clean_countries
income_agg = bundle.income_aggregates
world_df = bundle.world_series

LATEST_CO2_YEAR, LATEST_ELEC_YEAR, LATEST_GDP_YEAR = [
    resolve_analysis_period(clean_countries, col).year
    for col in ("co2_per_capita", "renewables_share_elec", "gdp_per_capita")
]
df = clean_countries
vn = df.loc[df.iso_code.eq("VNM")].set_index("year")
metrics = story_metrics(bundle)
steps = chapters(metrics)
story, compare, evidence = metrics.trends, metrics.comparison, metrics.evidence
power_delta = evidence.generation_change
"""
        ),
        md(
            r"""
[↑ Mục lục](#muc-luc)

<a id="chuong-1"></a>

## Chương 1. Đặt vấn đề và Câu hỏi Nghiên cứu

### 1.1. Bối cảnh thực tiễn và khoảng trống nhận thức

Trong đánh giá tiến độ chuyển dịch năng lượng quốc gia, tỷ trọng điện tái tạo (%) thường được sử dụng như chỉ báo đại diện cho mức độ khử carbon của hệ thống năng lượng. Tuy nhiên, tại các nền kinh tế đang phát triển có tốc độ công nghiệp hóa và điện khí hóa cao, tổng nhu cầu năng lượng mở rộng nhanh có thể khiến cả sản lượng điện tái tạo lẫn sản lượng điện hóa thạch cùng gia tăng đồng thời. Khi chỉ quan sát sự cải thiện của một chỉ số tỷ trọng đơn lẻ mà tách rời khỏi **quy mô tuyệt đối**, **cường độ phát thải** và **cơ cấu tiêu thụ nhiên liệu toàn nền kinh tế**, nhà hoạch định chính sách có nguy cơ đánh giá chưa đầy đủ áp lực phát thải thực tế.

Nghiên cứu này đặt bài toán chuyển dịch năng lượng của Việt Nam trong khung tham chiếu toàn cầu và khu vực ASEAN nhằm kiểm chứng mối liên hệ thực nghiệm giữa cơ cấu điện năng, tăng trưởng kinh tế và phát thải $\text{CO}_2$.

| Điện gió ngoài khơi Bạc Liêu — Mở rộng năng lượng tái tạo | Nhiệt điện than Mông Dương (Quảng Ninh) — Quy mô điện hóa thạch |
|---|---|
| ![Điện gió Bạc Liêu](../assets/images/vietnam_wind_baclieu.jpg) | ![Nhiệt điện than Mông Dương](../assets/images/vietnam_coal_mongduong.png) |

*Hình 1.1: Bối cảnh thực tiễn của "Nghịch lý điện sạch" tại Việt Nam — năng lượng tái tạo mở rộng nhanh song song với quy mô nhiệt điện than vẫn giữ vai trò phụ tải nền. Nguồn ảnh: Wikimedia Commons (CC BY-SA 3.0 / CC BY-SA 4.0).*

### 1.2. Hệ thống câu hỏi nghiên cứu

| Ký hiệu | Câu hỏi nghiên cứu | Biến số, đơn vị và phạm vi đối chiếu |
|---|---|---|
| **$Q_1$** | Quốc gia dẫn đầu về phát thải thường niên có đồng thời là quốc gia dẫn đầu về trách nhiệm phát thải tích lũy lịch sử hay không? | Tổng $\text{CO}_2$ lãnh thổ năm 2025 (Mt) và $\text{CO}_2$ tích lũy lịch sử đến 2025 (Gt); phân tích dịch chuyển thứ hạng Top 10 (1990–2025). |
| **$Q_2$** | Vị thế chuyển dịch điện tái tạo của Việt Nam trong nhóm ASEAN-6 ra sao, và vì sao sự gia tăng mạnh về tỷ trọng điện tái tạo vẫn đi kèm với mức tăng lớn của tổng phát thải $\text{CO}_2$? | Sáu nền kinh tế ASEAN, sản lượng điện theo nguồn (TWh), phân rã nguồn phát thải $\text{CO}_2$ (Mt) và cường độ carbon điện ($\text{g CO}_2\text{e/kWh}$) giai đoạn 2010–2024. |
| **$Q_3$** | Tăng trưởng GDP thực có thể đồng thời đi kèm với giảm tổng phát thải $\text{CO}_2$ trên cả hai chuẩn hạch toán lãnh thổ và tiêu dùng hay không? | Đồng nhất thức Kaya, biến động tổng GDP thực, $\text{CO}_2$ lãnh thổ và $\text{CO}_2$ tiêu dùng giai đoạn 1990–2022 trên sáu nền kinh tế chuẩn so sánh. |
| **$Q_4$** | Phân phối phát thải $\text{CO}_2$ bình quân đầu người khác biệt ở mức độ nào giữa bốn nhóm thu nhập của Ngân hàng Thế giới? | Phân phối mật độ, trung vị, khoảng tin cậy 95% ($t$-CI và Bootstrap) và kiểm định phi tham số Kruskal–Wallis kèm hậu kiểm Bonferroni năm 2025. |
| **$Q_5$** | Kết quả dự báo phát thải $\text{CO}_2$ toàn cầu đến năm 2035 có độ ổn định đến đâu khi đánh giá ngoài mẫu và thay đổi cửa sổ huấn luyện? | Kiểm định cuốn chiếu kỳ hạn 1, 3, 6 năm (MAE, RMSE, MAPE), khoảng dự báo 95% (PI) và phân tích độ nhạy theo năm bắt đầu huấn luyện (1995, 2000, 2005). |

**Đơn vị quan sát và giới hạn suy luận:** Đơn vị quan sát cơ sở là cặp *(mã quốc gia/vùng lãnh thổ ISO-3, năm)*. Các phân tích trong nghiên cứu mang bản chất mô tả định lượng, phân rã kế toán và suy luận thống kê trên dữ liệu quan sát; do đó không hàm ý xác định quan hệ nhân quả trực tiếp của từng chính sách đơn lẻ.

---

[↑ Mục lục](#muc-luc)

<a id="chuong-2"></a>

## Chương 2. Dữ liệu và Phương pháp luận

### 2.1. Nguồn dữ liệu và quy trình tích hợp

Nghiên cứu sử dụng bản lưu dữ liệu được cố định ngày 14/12/2026 và xác thực toàn vẹn bằng hàm băm mật mã SHA-256 trong `data/manifest.json`.

| Nguồn dữ liệu | Chuỗi thời gian gốc | Quy mô thô | Vai trò trong nghiên cứu |
|---|---:|---:|---|
| Our World in Data — $\text{CO}_2$ Dataset | 1750–2025 | 56.269 dòng | Phát thải lãnh thổ, phát thải tiêu dùng, phân rã theo nhiên liệu, GDP, dân số và tổng tích lũy |
| Our World in Data — Energy Dataset | 1900–2025 | 23.377 dòng | Sản lượng điện theo nguồn (TWh), tỷ trọng điện tái tạo/hóa thạch (%) và cường độ carbon điện |
| World Bank Country API | Bản lưu 14/12/2026 | 296 thực thể | Ánh xạ mã ISO-3 sang bốn nhóm thu nhập cố định (High, Upper-middle, Lower-middle, Low) |

Quy trình tiền xử lý được tự động hóa hoàn toàn trong `src/data_pipeline.py` theo bốn bước:

1. **Xác thực toàn vẹn và hợp nhất dữ liệu:** Kiểm tra SHA-256 của các tệp nguồn, thực hiện phép ghép trái (*left join*) từ bảng $\text{CO}_2$ sang bảng năng lượng theo khóa kép `(country, year)` sau khi xác minh tính duy nhất của khóa ở cả hai bảng.
2. **Tách biệt thực thể tổng hợp:** Giữ riêng chuỗi toàn cầu (`World`) và loại bỏ các vùng tổng hợp của OWID khỏi bảng cấp quốc gia; chỉ giữ các mã ISO-3 hợp lệ gồm ba ký tự nhằm tránh sai số cộng trùng.
3. **Kiểm soát dữ liệu khuyết và nội suy có giới hạn:** Khảo sát cấu trúc thiếu dữ liệu trên cửa sổ dài (1950–2025). Trong mẫu phân tích chính (1990–2025), chỉ áp dụng nội suy tuyến tính nội bộ cho các khoảng trống kéo dài **tối đa 2 năm liên tiếp** có đủ hai đầu mút quan sát trong cùng một mã quốc gia; mọi giá trị ước lượng đều được gắn cờ theo dõi riêng và không thay thế giá trị thiếu bằng 0.
4. **Cố định phân nhóm thu nhập:** Giữ nguyên tập thành viên của bốn nhóm thu nhập theo phân loại Ngân hàng Thế giới tại thời điểm lưu trữ để đảm bảo tính nhất quán khi theo dõi biến động theo thời gian (lưu ý rằng cách thiết kế này không tái hiện sự chuyển hạng thu nhập lịch sử của từng quốc gia qua từng năm).

**Quy tắc xác định mốc năm đại diện:** Thay vì chọn năm tùy ý, nghiên cứu tự động xác định năm mới nhất thỏa mãn ngưỡng độ phủ tối thiểu: $\ge 150$ mã quốc gia có dữ liệu hợp lệ cho $\text{CO}_2$/người và tỷ trọng điện tái tạo, và $\ge 120$ mã cho GDP/người. Mọi phép so sánh giữa hai chỉ tiêu theo thời gian đều sử dụng chung cửa sổ năm mà cả hai chỉ tiêu đều đạt độ phủ.

![Sơ đồ quy trình dữ liệu và kiểm định SGU26](../assets/images/diagram_data_pipeline.svg)

*Hình 2.1: Kiến trúc quy trình tích hợp, xác thực SHA-256, kiểm toán chất lượng và phân tích ba tầng của nghiên cứu.*
"""
        ),
        code(
            r"""
years = {
    "co2_per_capita": LATEST_CO2_YEAR,
    "renewables_share_elec": LATEST_ELEC_YEAR,
    "gdp_per_capita": LATEST_GDP_YEAR,
}
render_finding(
    f"**Tổng quan mẫu phân tích chính (1990–2025):** Gồm **{vi(len(df), 0)}** quan sát hợp lệ trên "
    f"**{df.iso_code.nunique()}** mã quốc gia và vùng lãnh thổ, trong đó có **{quality_report(bundle)['unclassified']}** mã "
    "chưa có phân loại nhóm thu nhập từ Ngân hàng Thế giới."
)
coverage_summary = pd.DataFrame(
    [
        [label, year, int(df.loc[df.year.eq(year), col].count()), int(len(df.loc[df.year.eq(year)]))]
        for label, (col, year) in zip(
            ["CO₂ bình quân đầu người", "Tỷ trọng điện tái tạo", "GDP bình quân đầu người"],
            years.items(),
        )
    ],
    columns=["Chỉ tiêu đại diện", "Năm phân tích", "Số mã có dữ liệu", "Tổng số mã trong mẫu"],
).set_index("Chỉ tiêu đại diện")
display(coverage_summary)
"""
        ),
        md(
            r"""
### 2.2. Từ điển biến số và phân loại thang đo

Việc xác định chính xác thang đo (*định danh, thứ tự, tỉ lệ, thời gian, không gian*) quyết định trực tiếp phép toán thống kê và kênh mã hóa thị giác hợp lệ. Cần phân biệt rõ giữa **thay đổi tuyệt đối theo điểm phần trăm** (ví dụ từ 30% lên 40% là $+10$ điểm phần trăm) và **tốc độ tăng tương đối** ($+33{,}3\%$), cũng như lưu ý rằng thang thứ tự của bốn nhóm thu nhập không hàm ý khoảng cách đều nhau giữa các bậc liền kề.
"""
        ),
        code(
            r"""
pd.DataFrame(DATA_DICTIONARY)
"""
        ),
        md(
            r"""
---

[↑ Mục lục](#muc-luc)

<a id="chuong-3"></a>

## Chương 3. Phân tích Khám phá Dữ liệu (EDA) và Đánh giá Độ tin cậy

### 3.1. Kiểm toán chất lượng và thống kê mô tả

Năm 2022 là mốc gần nhất đảm bảo đồng thời độ phủ cho GDP bình quân đầu người, phát thải $\text{CO}_2$ và cơ cấu năng lượng. Khi diễn giải thống kê mô tả cấp quốc gia, cần phân biệt giữa **trung bình không trọng số giữa các quốc gia** (mỗi quốc gia có trọng số bằng nhau) và **giá trị bình quân toàn cầu** (tổng phát thải chia cho tổng dân số thế giới).
"""
        ),
        code(
            r"""
display(build_data_quality_audit(raw_countries, clean_countries))
render_finding(f"**Bảng thống kê mô tả sáu biến số cốt lõi tại mốc chung năm {LATEST_GDP_YEAR}:**")
display(build_descriptive_stats_table(clean_countries, year=LATEST_GDP_YEAR))
"""
        ),
        md(
            r"""
### 3.2. Phân tích độ lệch phân phối và điểm ngoại lai

Để nhận diện các quan sát cực trị ở đuôi phải của phân phối $\text{CO}_2$ bình quân đầu người, nghiên cứu áp dụng tiêu chuẩn Tukey với ngưỡng trên:

$$\text{Upper Fence} = Q_3 + 1{,}5 \times \text{IQR}, \quad \text{với } \text{IQR} = Q_3 - Q_1$$

Trong dữ liệu phát thải quốc gia, các điểm vượt ngưỡng Tukey thường thuộc về các nền kinh tế có quy mô dân số nhỏ kết hợp ngành công nghiệp khai khoáng hoặc dầu khí phát triển cao. Đây là đặc trưng cấu trúc có thật chứ không phải lỗi đo lường; do đó nghiên cứu **giữ nguyên các quan sát ngoại lai** trong mẫu phân tích và bổ sung **trung vị (median)** cùng **khoảng tứ phân vị (IQR)** song song với trung bình số học.
"""
        ),
        code(
            r"""
out_summary, out_table = detect_iqr_outliers(
    clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita", top_n=10
)
display(out_table)
pc = df.loc[df.year.eq(LATEST_CO2_YEAR), "co2_per_capita"].dropna()
render_finding(
    f"**Nhận định định lượng (năm {LATEST_CO2_YEAR}):** Có **{out_summary['outlier_count']} / {len(pc)}** mã quốc gia "
    f"vượt ngưỡng trên Tukey ({vi(out_summary['upper_fence'])} tấn/người). Do ảnh hưởng của đuôi phải kéo dài, "
    f"giá trị trung bình ({vi(pc.mean())} tấn/người) cao hơn đáng kể so với trung vị ({vi(pc.median())} tấn/người)."
)
"""
        ),
        code(
            r"""
build_univariate_eda_grid(clean_countries, year=LATEST_GDP_YEAR).show()
"""
        ),
        md(
            r"""
Biểu đồ phân bố đơn biến khẳng định tính lệch phải mạnh (*positive skewness*) ở các chỉ tiêu GDP bình quân đầu người, tiêu thụ năng lượng trên người và $\text{CO}_2$ bình quân đầu người. Để khảo sát đồng thời cấu trúc tương quan giữa các cặp biến mà không bị nén phân bố bởi các giá trị cực đại, ma trận biểu đồ tán xạ (SPLOM) dưới đây áp dụng phép biến đổi logarit cho các biến dương có độ trải rộng lớn.
"""
        ),
        code(
            r"""
build_eda_splom(clean_countries, year=LATEST_GDP_YEAR).show()
"""
        ),
        md(
            r"""
Ma trận tán xạ cho thấy mối liên hệ đồng biến rõ nét giữa $\log(\text{GDP/người})$, $\log(\text{Năng lượng/người})$ và $\log(\text{CO}_2\text{/người})$, đồng thời ghi nhận độ phân tán đáng kể về cường độ phát thải ngay trong cùng một dải thu nhập. Mối quan hệ này sẽ được kiểm định sâu hơn theo phương pháp phân rã Kaya và tách rời tăng trưởng ở Chương 6.

### 3.3. Cấu trúc dữ liệu khuyết theo thời gian và nhóm thu nhập

Khảo sát mẫu hình khuyết thiếu dữ liệu (missingness pattern) trên hai chiều *thập kỷ (1950–2025)* và *nhóm thu nhập (từ 1990)* giúp phát hiện thiên lệch chọn mẫu tiềm ẩn trước khi tiến hành suy luận thống kê.
"""
        ),
        code(
            r"""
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
            r"""
**Hệ quả phương pháp luận:** Mức độ phủ dữ liệu khác biệt rõ rệt giữa các nhóm biến (ví dụ `consumption_co2` và `renewables_share_energy` có tỷ lệ thiếu cao hơn đáng kể so với `co2` lãnh thổ và `renewables_share_elec`). Nếu áp dụng loại bỏ toàn dòng (*listwise deletion*) cho toàn bộ tập dữ liệu, mẫu nghiên cứu sẽ bị thu hẹp nghiêm trọng và lệch về các nước thu nhập cao. Vì vậy, nghiên cứu thực hiện **lọc theo biến cần thiết tại từng phép phân tích** (*pairwise / task-specific filtering*). Đồng thời, quan sát trực quan từ bản đồ nhiệt chỉ phản ánh sự tập trung khoảng trống theo thời gian và nhóm thu nhập, chưa đủ cơ sở để khẳng định cơ chế thiếu ngẫu nhiên có điều kiện (MAR).

### 3.4. Đánh giá độ nhạy của bước nội suy nội bộ
"""
        ),
        code(
            r"""
audit = bundle.imputation_report.set_index("Tên cột")
display(audit[["Thiếu trước (%)", "Thiếu sau (%)", "Số ô khôi phục", "KS D"]].round(5))
filled = audit.loc[audit["Số ô khôi phục"].gt(0)]
display(filled[["mean trước", "mean sau", "50% trước", "50% sau"]].round(3))
render_finding(
    f"**Đánh giá tác động nội suy:** Tổng cộng chỉ có **{int(filled['Số ô khôi phục'].sum())}** ô dữ liệu được nội suy "
    "trong phạm vi khoảng trống ≤ 2 năm. Tỷ lệ khuyết sau xử lý của tỷ trọng năng lượng tái tạo sơ cấp vẫn giữ ở mức "
    f"{vi(audit.loc['renewables_share_energy', 'Thiếu sau (%)'])}%, so với "
    f"{vi(audit.loc['renewables_share_elec', 'Thiếu sau (%)'])}% ở tỷ trọng điện tái tạo, phản ánh nguyên tắc không ngoại suy "
    "các khoảng trống dài. Do hai mẫu trước và sau nội suy trùng lặp phần lớn quan sát, thống kê Kolmogorov–Smirnov ($D$) "
    "chỉ được sử dụng với vai trò chỉ số mô tả mức độ dịch chuyển phân phối chứ không dùng làm kiểm định tương đương độc lập."
)
"""
        ),
        md(
            r"""
---

[↑ Mục lục](#muc-luc)

<a id="chuong-4"></a>

## Chương 4. Cơ sở Thiết kế Trực quan hóa và Khả năng Tiếp cận

### 4.1. Đặc tả bài toán người dùng (User Stories) và ma trận ánh xạ biểu đồ

Hệ thống trực quan hóa được thiết kế xoay quanh hai vai trò đại diện cho hai cấp độ khai thác dữ liệu khác nhau trong cùng một bài toán:

* **User Story 1 (US1 — Cấp quản lý / Hoạch định chính sách):** *"Là người hoạch định chính sách năng lượng, tôi muốn đối chiếu phát thải hiện tại với trách nhiệm tích lũy lịch sử, so sánh tiến độ điện tái tạo của Việt Nam với khu vực ASEAN và theo dõi dải dự báo toàn cầu để xác định bộ chỉ tiêu giám sát trọng tâm."*
* **User Story 2 (US2 — Cấp chuyên viên phân tích / Nghiên cứu):** *"Là chuyên viên phân tích dữ liệu, tôi muốn kiểm toán độ phủ dữ liệu, kiểm chứng đồng nhất thức Kaya, định lượng chênh lệch giữa các nhóm thu nhập và đánh giá sai số ngoài mẫu của mô hình dự báo để xác định giới hạn tin cậy của từng kết luận."*

| Vai trò | Nhiệm vụ phân tích | Lựa chọn biểu đồ & Cơ sở lý thuyết | Tiêu chí kiểm chứng |
|---|---|---|---|
| **US1** | Đối chiếu phát thải thường niên và tích lũy lịch sử | Thanh ngang chung gốc 0 (*position along a common scale*) kết hợp Bump Chart theo dõi quỹ đạo thứ hạng | Xác định chính xác quốc gia dẫn đầu theo từng cửa sổ thời gian và đơn vị đo |
| **US1** | Đánh giá vị thế và tốc độ chuyển dịch điện tái tạo | Bản đồ Choropleth theo tỷ lệ/bình quân đầu người (bão hòa tại P95) kết hợp Small Multiples dùng chung trục tung | Phân biệt rõ mức đạt được cuối kỳ (%) với tốc độ thay đổi (điểm phần trăm) |
| **US1** | Đọc triển vọng phát thải dài hạn | Biểu đồ đường liền (quan sát) kết hợp nét đứt và dải băng bất định 95% PI (ngoại suy) | Đọc đồng thời giá trị trung tâm và biên độ bất định tại mốc 2035 |
| **US2** | Kiểm toán dữ liệu khuyết và cơ chế Kaya | Heatmap khuyết thiếu theo thập kỷ và đồ thị chỉ số hóa gốc $1995 = 100$ cho bốn nhân tố Kaya | Đối chiếu sai số tái tạo kế toán và tỷ lệ thiếu theo từng nhóm biến |
| **US2** | So sánh phân phối giữa các nhóm thu nhập | Violin + Boxplot (thang log) kết hợp đồ thị chấm và thanh sai số 95% CI | Đọc đồng thời cỡ mẫu $n$, trung vị, độ phân tán và độ rộng khoảng tin cậy |
| **US2** | Kiểm chứng độ ổn định của mô hình dự báo | Biểu đồ đối chiếu 3 mô hình, biểu đồ phần dư và bảng sai số cuốn chiếu theo kỳ hạn | Đánh giá mức nhạy của mô hình được chọn khi thay đổi năm bắt đầu |

### 4.2. Kiến trúc bố cục Dashboard tương tác (Streamlit)

Hệ thống Dashboard (`app.py`) tổ chức theo bố cục hai vùng: thanh điều khiển bộ lọc cố định bên trái (*sidebar*) và vùng nội dung phân tích chính bên phải xếp theo trục đọc từ tổng quan đến chi tiết. Hai bảng đặc tả dưới đây trình bày cấu trúc bố cục tương ứng với hai bài toán người dùng (US1 và US2); bên cạnh chế độ **Khám phá**, ứng dụng cung cấp chế độ **Câu chuyện** gồm 5 chương cố định (2010–2024) phục vụ trình bày tuyến tính phát hiện trung tâm.

![Phác thảo vị trí bộ lọc, chỉ số và biểu đồ theo vai trò](../docs/wireframe.png)

[Mở sơ đồ bố cục dạng PDF](../docs/wireframe.pdf)

**Bảng 4.1.** *Đặc tả kiến trúc bố cục cho luồng phân tích US1 (Cấp quản lý / Hoạch định chính sách)*

| Tầng hiển thị | Điều khiển tương tác (Thanh bên) | Thành phần hiển thị chính (Vùng nội dung) | Mục tiêu nhận thức |
|---|---|---|---|
| **Tầng 1 · Chỉ số tổng hợp** | Chọn chế độ, Quốc gia trọng tâm | 4 thẻ KPI: Tổng $\text{CO}_2$ toàn cầu; $\text{CO}_2$/người toàn cầu; $\text{CO}_2$/người quốc gia chọn; Tỷ trọng điện tái tạo | Nắm bắt nhanh quy mô hiện tại kèm biến động so với mốc tham chiếu |
| **Tầng 2 · Không gian & Xếp hạng** | Chọn năm $\text{CO}_2$, Chỉ tiêu bản đồ, Top $N$ | Bản đồ Choropleth toàn cầu đặt cạnh biểu đồ thanh ngang xếp hạng Top $N$ | Phân biệt đồng thời cường độ theo đầu người/tỷ trọng với tổng lượng phát thải |
| **Tầng 3 · Đối chiếu lịch sử** | Năm $\text{CO}_2$, Top $N$ | Biểu đồ song song: Phát thải thường niên vs. Phát thải tích lũy lịch sử | Nhận diện sự khác biệt giữa trách nhiệm hiện tại và trách nhiệm tích lũy |
| **Tầng 4 · Xu hướng & Triển vọng** | Giai đoạn phân tích | Chuỗi thời gian theo 4 nhóm thu nhập + Đường `World` và dải dự báo 2026–2035 (95% PI) | Đánh giá quỹ đạo dài hạn đi kèm biên độ bất định |
| **Tầng 5 · Khu vực & Cơ cấu** | Quốc gia trọng tâm, Giai đoạn | Bump Chart dịch chuyển thứ hạng Top $N$ → Small Multiples ASEAN-6 và cơ cấu nguồn điện | Đối chiếu tiến độ chuyển dịch của Việt Nam với khu vực trên cùng thang đo |

**Bảng 4.2.** *Đặc tả kiến trúc bố cục cho luồng phân tích US2 (Cấp chuyên viên phân tích / Nghiên cứu)*

| Phân hệ kiểm chứng | Tham số kiểm soát | Thành phần phân tích chính | Câu hỏi thẩm định |
|---|---|---|---|
| **EDA & Chất lượng dữ liệu** | Năm $\text{CO}_2$, Chế độ thị giác (HSL) | Bảng kiểm toán dữ liệu, ngoại lai Tukey ($1{,}5\times\text{IQR}$), phân bố đơn biến $2\times 3$, SPLOM | Dữ liệu có bị lệch mạnh, chứa ngoại lai cấu trúc hay lỗi đơn vị không? |
| **Độ phủ & Nội suy** | Giai đoạn lịch sử (1950–2025) | Bản đồ nhiệt khuyết thiếu theo thập kỷ, tỷ lệ thiếu theo nhóm thu nhập, bảng độ nhạy KS | Khoảng trống dữ liệu tập trung ở đâu và nội suy có làm biến dạng phân phối không? |
| **Động lực phát thải** | Quốc gia trọng tâm (mốc GDP 2022) | 4 đồ thị chỉ số Kaya ($1995 = 100$), bảng tách rời tuyệt đối, LOESS, trục song song và ma trận tương quan | Các nhân tố cấu trúc nào chi phối biến động $\text{CO}_2$ và sai số tái tạo bằng bao nhiêu? |
| **Suy luận thống kê** | Năm $\text{CO}_2$ | Histogram đa độ rộng khoảng chia, Violin + Boxplot, thanh sai số 95% CI, bảng Bootstrap 2.000 lần và Kruskal–Wallis / Bonferroni | Khác biệt giữa các nhóm thu nhập có ý nghĩa thống kê và bền vững trước ngoại lai không? |
| **Kiểm định dự báo** | Chuỗi toàn cầu (từ 2000) | Đồ thị so sánh 3 mô hình (Naive, Tuyến tính, Bậc hai), biểu đồ phần dư và bảng MAE/RMSE/MAPE cuốn chiếu | Mô hình nào ổn định nhất ngoài mẫu và kết quả nhạy ra sao với cửa sổ huấn luyện? |
"""
        ),
        md(
            r"""
### 4.3. Ứng dụng nguyên lý Gestalt, tỷ lệ dữ liệu–mực in và hệ màu HSL

Thiết kế thị giác tuân thủ khung lý thuyết *Storytelling with Data* (Knaflic, 2015) và *Handbook of Data Visualization* (Chen, Härdle, & Unwin, 2008):

| Nguyên lý thị giác | Triển khai thực tế trong hệ thống biểu đồ | Tác động nhận thức |
|---|---|---|
| **Gần kề (Proximity)** | Đặt trực tiếp mức thay đổi (delta) và năm gốc ngay bên dưới giá trị KPI | Giảm tải trí nhớ làm việc khi ghép chỉ số với mốc tham chiếu |
| **Tương đồng (Similarity)** | Cố định thứ tự và mã màu của bốn nhóm thu nhập trên toàn bộ các chương | Cho phép truy vết một nhóm thu nhập xuyên suốt nhiều biểu đồ khác nhau |
| **Bao đóng (Enclosure)** | Tách từng nền kinh tế ASEAN vào các khung *small multiples* riêng có cùng trục tung | Loại bỏ hiện tượng đường chồng chéo (*spaghetti chart*) mà vẫn bảo toàn so sánh độ lớn |
| **Liên tục (Continuity)** | Nối liền các quan sát thực nghiệm theo thời gian, tách biệt bằng nét đứt ở giai đoạn dự báo | Phân định rõ ranh giới giữa dữ liệu quan sát và ngoại suy mô hình |
| **Hình – Nền (Figure–Ground)** | Đẩy các chuỗi bối cảnh về xám trung tính, dành tối đa 1–2 màu nhấn cho đối tượng trọng tâm | Dẫn hướng điểm nhìn đầu tiên vào phát hiện chính (*preattentive processing*) |
| **Tỷ lệ dữ liệu–mực in** | Lược bỏ khung viền nặng, lưới đậm và chú giải rời; ưu tiên gán nhãn trực tiếp | Rút ngắn đường quét mắt và tăng mật độ thông tin hữu ích |

#### Kiểm chứng hệ màu HSL theo tiêu chuẩn tương phản WCAG 2.2

Kết quả chỉ áp dụng cho các cặp màu đã đo. Đánh giá toàn bộ giao diện còn cần kiểm tra bàn phím và trình đọc màn hình.

Hệ màu được định nghĩa tường minh trong không gian **HSL** (*Hue* phân tách vai trò ngữ nghĩa, *Saturation* kiểm soát độ nổi, *Lightness* tạo phân cấp độ sáng). Vì độ sáng $L$ trong HSL không tương đương với độ chói tương đối cảm nhận (*relative luminance*), bảng dưới đây tính trực tiếp tỷ lệ tương phản trên nền trắng từ các kênh sRGB đã tuyến tính hóa theo đặc tả W3C WCAG 2.2 (ngưỡng $\ge 4{,}5:1$ cho văn bản và $\ge 3{,}0:1$ cho thành phần đồ họa) trên cả ba chế độ: thị giác chuẩn, mô phỏng mù màu đỏ–lục (*Deuteranopia*, ma trận Viénot/Machado) và in trắng đen (*Grayscale*, chuẩn Rec. 709).
"""
        ),
        code(
            r"""
def white_contrast(hex_code: str) -> float:
    rgb = np.array([int(hex_code[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(1.05 / (0.05 + linear @ np.array([0.2126, 0.7152, 0.0722])))


colors = {**HSL_TOKENS, **INCOME_GROUP_HSL}
rows = []
for name, token in colors.items():
    if name == "muted_light":
        continue
    minimum = 4.5 if name.startswith("ink_") else 3.0
    rgb = token.to_hex("normal")
    ratios = [white_contrast(token.to_hex(mode)) for mode in ("normal", "deuteranopia", "grayscale")]
    rows.append([name, token.to_css(), rgb, *np.round(ratios, 2), minimum, "Đạt" if min(ratios) >= minimum else "Cần chỉnh"])

display(
    pd.DataFrame(
        rows,
        columns=["Token màu", "Hệ màu HSL", "Mã Hex", "Chuẩn", "Deuteranopia", "Grayscale", "Ngưỡng WCAG", "Đánh giá"],
    ).set_index("Token màu")
)
"""
        ),
        md(
            r"""
### 4.4. Thực nghiệm đối chứng thiết kế (Trước và sau tối ưu hóa)

Hai biểu đồ dưới đây sử dụng **cùng một tập dữ liệu, cùng mốc năm và cùng 8 quốc gia** nhằm cô lập tác động của các quyết định thiết kế: chuyển từ biểu đồ cột đứng nhiều màu cầu vồng, lưới đậm và nhãn xoay $45^\circ$ sang biểu đồ thanh ngang sắp xếp giảm dần, trục gốc bằng 0, nhãn giá trị trực tiếp và màu nhấn có chủ đích.
"""
        ),
        code(
            r"""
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
    title="Phiên bản đối chứng trước tối ưu (Bảng màu cầu vồng, lưới đậm, nhãn xoay 45°)",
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
    top_n=8,
    focus_country=FOCUS_COUNTRY,
)
fig_good.show()
"""
        ),
        md(
            r"""
### 4.5. Kiểm chứng khả năng đọc khi thông tin sắc độ bị suy giảm

Biểu đồ ba khung dưới đây mô phỏng đồng thời một chỉ số trên ba chế độ thị giác nhằm xác nhận rằng thứ tự độ lớn, nhãn định lượng và phân cấp nhóm vẫn được bảo toàn ngay cả trong điều kiện khiếm khuyết thị giác màu hoặc in ấn đơn sắc.
"""
        ),
        code(
            r"""
build_accessibility_3way_audit(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita").show()
"""
        ),
        md(
            r"""
---

[↑ Mục lục](#muc-luc)

<a id="chuong-5"></a>

## Chương 5. Phát thải Toàn cầu và Nghiên cứu Trường hợp Việt Nam – ASEAN ($Q_1$ & $Q_2$)

### 5.1. Tổng quan động thái phát thải toàn cầu và Việt Nam

Bảng dưới đây tổng hợp các chỉ tiêu nền tảng theo đúng đơn vị chuẩn hóa (phần trăm thay đổi cho tổng lượng, tấn/người cho chỉ tiêu bình quân và điểm phần trăm cho cơ cấu tỷ trọng).
"""
        ),
        code(
            r"""
world = world_df.set_index("year")
y, e = LATEST_CO2_YEAR, LATEST_ELEC_YEAR
kpis = []
for area, series in [("Toàn cầu", world), ("Việt Nam", vn)]:
    now, then = series.loc[y], series.loc[y - 10]
    kpis.extend(
        [
            [area, "Tổng CO₂ lãnh thổ", f"{y - 10}–{y}", vi(now.co2, 1) + " Mt", vi(100 * (now.co2 / then.co2 - 1), 1) + "%"],
            [area, "CO₂ bình quân đầu người", f"{y - 10}–{y}", vi(now.co2_per_capita) + " tấn", vi(now.co2_per_capita - then.co2_per_capita) + " tấn"],
        ]
    )
electric = vn.renewables_share_elec
kpis.append(
    ["Việt Nam", "Tỷ trọng điện tái tạo", f"2010–{e}", vi(electric[e]) + "%", vi(electric[e] - electric[2010]) + " điểm %"]
)
display(pd.DataFrame(kpis, columns=["Phạm vi", "Chỉ tiêu", "Giai đoạn", "Giá trị cuối kỳ", "Biến động"]).set_index(["Phạm vi", "Chỉ tiêu"]))
"""
        ),
        md(
            r"""
### 5.2. Trả lời $Q_1$: Trách nhiệm phát thải thường niên và tích lũy lịch sử

Xếp hạng phát thải phụ thuộc mạnh vào cửa sổ thời gian được lựa chọn. Biểu đồ song song dưới đây đối chiếu Top 10 quốc gia theo phát thải thường niên năm 2025 với tổng phát thải tích lũy lịch sử tính đến năm 2025 (chuỗi tích lũy của OWID đã bao gồm toàn bộ lịch sử công nghiệp trước năm 1990).
"""
        ),
        code(
            r"""
build_annual_vs_cumulative_comparison(clean_countries, year=LATEST_CO2_YEAR, top_n=10).show()
current = df.loc[df.year.eq(y)].set_index("country")
annual = current.co2.nlargest(2)
history = current.cumulative_co2.nlargest(2)
render_finding(
    f"**Kết quả định lượng ($Q_1$):** Tại năm {y}, **{annual.index[0]}** dẫn đầu phát thải thường niên và vượt "
    f"{annual.index[1]} khoảng **{vi(annual.iloc[0] - annual.iloc[1], 1)} Mt**. Ngược lại, xét theo tổng phát thải tích lũy "
    f"lịch sử tính đến năm {y}, **{history.index[0]}** dẫn đầu với **{vi(history.iloc[0] / 1000)} Gt**."
)
"""
        ),
        code(
            r"""
build_emitters_bump_chart(clean_countries, start_year=1990, end_year=LATEST_CO2_YEAR, top_n=10).show()
us_cn = df[df.iso_code.isin(["USA", "CHN"])].pivot(index="year", columns="iso_code", values="co2")
first = int(us_cn.index[us_cn.CHN.gt(us_cn.USA)].min())
render_finding(
    f"**Điểm đảo chiều thứ hạng:** Trong giai đoạn từ 1990 trở đi, năm **{first}** đánh dấu thời điểm Trung Quốc vượt "
    "Hoa Kỳ để trở thành quốc gia phát thải thường niên lớn nhất thế giới. Biểu đồ Bump Chart cho thấy sự dịch chuyển vị thế "
    "theo từng năm (ký hiệu tam giác đánh dấu điểm gia nhập và rời Top 10), nhưng không mã hóa độ lớn tuyệt đối của khoảng cách giữa các hạng."
)
"""
        ),
        md(
            r"""
### 5.3. Phân bố không gian toàn cầu và ranh giới hạch toán thương mại

Các bản đồ chuyên đề (*Choropleth*) dưới đây mã hóa chỉ tiêu đã chuẩn hóa theo quy mô dân số hoặc tỷ trọng (%) nhằm tránh thiên lệch diện tích lãnh thổ. Thang màu được chặn bão hòa tại phân vị thứ 95 ($P_{95}$) để bảo toàn độ phân giải thị giác cho đại đa số quốc gia, đồng thời vùng khuyết dữ liệu được giữ xám nhạt thay vì gán bằng 0.
"""
        ),
        code(
            r"""
build_global_choropleth(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita", focus_country=FOCUS_COUNTRY).show()
render_finding(
    f"**Phân bố cường độ bình quân (năm {y}):** **{current.co2_per_capita.idxmax()}** đạt mức $\\text{{CO}}_2$/người cao nhất "
    f"({vi(current.co2_per_capita.max())} tấn/người), hoàn toàn tách biệt với quốc gia dẫn đầu về tổng phát thải."
)
"""
        ),
        code(
            r"""
build_global_choropleth(clean_countries, year=LATEST_ELEC_YEAR, metric="renewables_share_elec", focus_country=FOCUS_COUNTRY).show()
elec = df.loc[df.year.eq(e), "renewables_share_elec"].dropna()
render_finding(
    f"**Phân bố tỷ trọng điện tái tạo (năm {e}):** Trong {len(elec)} mã quốc gia có dữ liệu hợp lệ, trung vị toàn cầu đạt "
    f"**{vi(elec.median())}%**, trong khi Việt Nam đạt **{vi(electric[e])}%**. Cần lưu ý rằng tỷ trọng cao không hàm ý quy mô "
    "sản lượng tuyệt đối lớn hay mức phát thải toàn nền kinh tế thấp."
)
"""
        ),
        md(
            r"""
**Ranh giới hạch toán sản xuất và tiêu dùng:** Phát thải theo lãnh thổ (*production-based*) đo lượng $\text{CO}_2$ phát sinh bên trong biên giới quốc gia; phát thải theo tiêu dùng (*consumption-based*) điều chỉnh thêm lượng carbon hàm chứa trong hàng hóa nhập khẩu và trừ đi phần xuất khẩu. Sự phân kỳ giữa hai đường phản ánh vai trò dịch chuyển phát thải thông qua thương mại quốc tế.

![Sơ đồ ranh giới hạch toán carbon sản xuất và tiêu dùng](../assets/images/diagram_carbon_boundary.svg)

*Hình 5.1: Cơ chế phân biệt ranh giới hạch toán $\text{CO}_2$ theo sản xuất (lãnh thổ) và theo tiêu dùng qua dòng thương mại quốc tế.*
"""
        ),
        code(
            r"""
build_production_vs_consumption_co2(clean_countries).show()
delta = changes(df, start=1990, end=LATEST_GDP_YEAR)
us = delta.loc["United States"]
render_finding(
    f"**Tác động của ranh giới hạch toán (1990–{LATEST_GDP_YEAR}):** Tại Hoa Kỳ, phát thải theo lãnh thổ giảm "
    f"**{vi(abs(us.co2))}%**, nhưng phát thải theo tiêu dùng lại tăng **+{vi(us.consumption_co2)}%**. Do đó, đánh giá "
    "tiến độ giảm phát thải của một nền kinh tế mở cần đối chiếu đồng thời cả hai chuẩn hạch toán."
)
"""
        ),
        md(
            r"""
<a id="viet-nam"></a>

### 5.4. Trả lời $Q_2$: Nghịch lý chuyển dịch điện sạch tại Việt Nam và đối chiếu ASEAN-6 (2010–2024)

Phần này phân tích có hệ thống câu hỏi trung tâm của nghiên cứu: tại sao tỷ trọng điện tái tạo tại Việt Nam gia tăng mạnh mẽ trong giai đoạn 2010–2024 nhưng tổng phát thải $\text{CO}_2$ vẫn tăng hơn gấp đôi?
"""
        ),
        code(
            r"""
render_finding(f"#### {steps[0].title}")
kpi_open = pd.DataFrame(cards(metrics, closing=False), columns=["Chỉ tiêu (Việt Nam)", "Giá trị năm 2024", "Đối chiếu mốc 2010"]).set_index("Chỉ tiêu (Việt Nam)")
display(kpi_open)
build_vietnam_trends(story).show()
render_finding(steps[0].takeaway)

build_world_comparison(story).show()
display(compare.round(2))
render_finding(f"{steps[1].lead} {steps[1].note}")
"""
        ),
        md(
            r"""
#### Vị thế của Việt Nam trong xu hướng quốc tế và nhóm ASEAN-6

Để tách bạch **mức đạt được cuối kỳ** khỏi **tốc độ cải thiện**, nghiên cứu sử dụng biểu đồ dốc (*Slopegraph*) cho nhóm các quốc gia quy mô dân số từ 10 triệu người trở lên và hệ biểu đồ nhiều ô (*Small Multiples*) cùng thang đo cho sáu nền kinh tế ASEAN.
"""
        ),
        code(
            r"""
build_renewables_slopegraph(
    clean_countries, start_year=2010, end_year=LATEST_ELEC_YEAR, top_n=5, focus_country=FOCUS_COUNTRY
).show()
shares = df.pivot(index="country", columns="year", values="renewables_share_elec")[[2010, e]]
major = shares.loc[shares.index.isin(df.loc[df.year.eq(e) & df.population.ge(10_000_000), "country"])]
increase = major[e].sub(major[2010]).dropna()
render_finding(
    f"**Mở rộng quốc tế (2010–{e}):** Trong nhóm các nền kinh tế có dân số cuối kỳ $\\ge 10$ triệu người, "
    f"**{increase.idxmax()}** ghi nhận mức tăng tỷ trọng điện tái tạo lớn nhất (**+{vi(increase.max())} điểm phần trăm**)."
)

build_asean_small_multiples(clean_countries, metric="renewables_share_elec", start_year=2010, end_year=e).show()
region = shares.loc[ASEAN_COUNTRIES].copy()
region["Thay đổi (điểm %)"] = region[e] - region[2010]
region = region.sort_values(e, ascending=False)
display(region.rename(index=COUNTRIES_VI).rename_axis("Quốc gia").round(3))
render_finding(f"{steps[1].takeaway} {steps[1].note}")
"""
        ),
        md(
            r"""
#### Giải mã nghịch lý: Tỷ trọng (%) so với sản lượng thực tế (TWh)

Mặc dù Việt Nam dẫn đầu nhóm ASEAN-6 về tỷ trọng điện tái tạo cuối kỳ, việc đối chiếu song song với phát thải bình quân đầu người và sản lượng điện tăng thêm cho thấy quy mô hệ thống điện đã mở rộng nhanh hơn nhiều so với tốc độ thay thế nguồn hóa thạch.
"""
        ),
        code(
            r"""
build_asean_small_multiples(clean_countries, metric="co2_per_capita", start_year=2010, end_year=e).show()
render_finding(
    f"Trong cùng giai đoạn 2010–{e}, phát thải bình quân đầu người của Việt Nam tăng từ "
    f"**{vi(vn.at[2010, 'co2_per_capita'])}** lên **{vi(vn.at[e, 'co2_per_capita'])} tấn/người**, "
    "xác nhận rằng mức tăng tổng phát thải không chỉ do gia tăng dân số mà phản ánh trực tiếp sự gia tăng cường độ phát thải trên mỗi người dân."
)

split_summary = pd.DataFrame(
    [
        ["Điện hóa thạch", f"+{vi(power_delta.fossil_electricity)} TWh", f"{vi(metrics.fossil_pct)}%"],
        ["Điện tái tạo", f"+{vi(power_delta.renewables_electricity)} TWh", f"{vi(metrics.renewable_pct)}%"],
        ["Tổng phần điện tăng thêm", f"+{vi(power_delta.electricity_generation)} TWh", "100,00%"],
    ],
    columns=["Nhóm nguồn điện", "Sản lượng tăng thêm (2010–2024)", "Tỷ trọng trong phần tăng thêm"],
).set_index("Nhóm nguồn điện")
display(split_summary)
build_fuel_and_electricity_mix(
    clean_countries, world_df, focus_country=FOCUS_COUNTRY, start_year=2010, end_year=e
).show()
milestones = evidence.annual.loc[[2010, 2019, 2024]]
display(
    milestones[power_delta.index]
    .rename(
        columns={
            "electricity_generation": "Tổng sản lượng điện (TWh)",
            "renewables_electricity": "Điện tái tạo (TWh)",
            "fossil_electricity": "Điện hóa thạch (TWh)",
        }
    )
    .rename_axis("Năm")
    .round(2)
)
render_finding(f"**Kết luận về cơ cấu sản lượng:** {steps[2].lead} {steps[2].takeaway}")
"""
        ),
        md(
            r"""
#### Phân rã nguồn phát thải $\text{CO}_2$ toàn nền kinh tế và phân tích độ nhạy năm gốc

Biểu đồ thác nước (*Waterfall*) dưới đây phân rã mức tăng ròng phát thải lãnh thổ của Việt Nam giai đoạn 2010–2024 theo từng nhóm nguồn nhiên liệu. Do phạm vi hạch toán bao trùm toàn bộ nền kinh tế (bao gồm cả công nghiệp nặng, vật liệu xây dựng và giao thông), kết quả đóng góp của than đá không nên bị đồng nhất trực tiếp với riêng phân ngành nhiệt điện than.
"""
        ),
        code(
            r"""
build_vietnam_waterfall(evidence).show()
display(evidence.breakdown.rename_axis("Nguồn phát thải").round(3))
render_finding(f"{steps[3].lead} {steps[3].note}")
if "Chưa phân bổ" in evidence.breakdown.index:
    render_finding("Phần chưa phân bổ phản ánh chênh lệch kế toán giữa tổng biến động ròng và năm nhóm nguồn được tách riêng trong dữ liệu OWID.")
"""
        ),
        md(
            r"""
Bên cạnh ranh giới ngành, **lựa chọn năm gốc so sánh** cũng có thể đảo ngược chiều kết luận về hiệu quả khử carbon của hệ thống điện. Chỉ số cường độ carbon điện ($\text{g CO}_2\text{e/kWh}$) đo phát thải khí nhà kính quy đổi trong vòng đời sản xuất một kWh điện, khác biệt về cả phạm vi lẫn đơn vị so với tổng $\text{CO}_2$ lãnh thổ (Mt).
"""
        ),
        code(
            r"""
build_vietnam_indicators(evidence).show()
cols = {
    "renewables_share_elec": "Tỷ trọng điện tái tạo (%)",
    "carbon_intensity_elec": "Cường độ carbon điện (g CO₂e/kWh)",
    "co2": "Tổng CO₂ lãnh thổ (Mt)",
}
display(milestones[list(cols)].rename(columns=cols).rename_axis("Năm").round(2))
for base, pct in evidence.intensity_change.items():
    change_co2 = milestones.co2.loc[2024] - milestones.co2.loc[base]
    direction = ("tăng " if pct >= 0 else "giảm ") + vi(abs(pct)) + "%" if pd.notna(pct) else "chưa xác định"
    render_finding(
        f"**Đối chiếu giai đoạn {base}–2024:** Cường độ carbon điện {direction}, trong khi tổng $\\text{{CO}}_2$ "
        f"lãnh thổ thay đổi {vi(change_co2)} Mt."
    )
"""
        ),
        md(
            r"""
---

[↑ Mục lục](#muc-luc)

<a id="chuong-6"></a>

## Chương 6. Động lực Phát thải và Phân tích Đa biến ($Q_3$)

### 6.1. Kiểm chứng đồng nhất thức Kaya

Để phân tách các động lực cấu trúc chi phối tổng phát thải $\text{CO}_2$, nghiên cứu sử dụng đồng nhất thức Kaya:

$$\text{CO}_2 = P \times \left(\frac{\text{GDP}}{P}\right) \times \left(\frac{E}{\text{GDP}}\right) \times \left(\frac{\text{CO}_2}{E}\right)$$

trong đó $P$ là dân số, $\text{GDP}/P$ là thu nhập bình quân đầu người, $E/\text{GDP}$ là cường độ năng lượng của nền kinh tế và $\text{CO}_2/E$ là cường độ carbon của nguồn năng lượng. Sau khi quy đổi đơn vị sang triệu tấn ($\text{Mt}$), bốn chuỗi nhân tố được chỉ số hóa về mốc $1995 = 100$ để so sánh tốc độ biến động tương đối trên cùng một thang đo.

![Sơ đồ phân rã đồng nhất thức Kaya cho Việt Nam 2010-2022](../assets/images/diagram_kaya_vietnam.svg)

*Hình 6.1: Phân rã định lượng bốn nhân tố đồng nhất thức Kaya đối với Việt Nam giai đoạn 2010–2022.*
"""
        ),
        code(
            r"""
build_kaya_identity_small_multiples(
    clean_countries,
    countries=["Germany", "United States", "China", "Vietnam"],
    base_year=1995,
    end_year=LATEST_GDP_YEAR,
).show()

check = kaya_check(df)
display(
    check.groupby("country")
    .error_pct.agg(["count", "min", "max"])
    .rename(index=COUNTRIES_VI)
    .rename(columns={"count": "Số năm kiểm chứng", "min": "Sai lệch nhỏ nhất (%)", "max": "Sai lệch lớn nhất (%)"})
    .round(4)
)
intensity = df.pivot(index="country", columns="year", values="energy_per_gdp")
render_finding(
    f"**Kiểm chứng tính nhất quán kế toán:** Trên toàn bộ **{len(check)}** quan sát thuộc sáu nền kinh tế chuẩn, sai số tái tạo "
    f"tuyệt đối lớn nhất chỉ ở mức **{vi(check.error_pct.abs().max(), 4)}%**. Tại năm 2022, cường độ năng lượng trên GDP của Đức "
    f"giảm xuống còn **{vi(100 * intensity.at['Germany', 2022] / intensity.at['Germany', 1995], 1)}%** so với mốc 1995, "
    f"trong khi Việt Nam đạt **{vi(100 * intensity.at['Vietnam', 2022] / intensity.at['Vietnam', 1995], 1)}%**."
)
"""
        ),
        md(
            r"""
### 6.2. Kiểm định tách rời tuyệt đối (Absolute Decoupling)

Một nền kinh tế chỉ được xác nhận đạt **tách rời tuyệt đối** trong giai đoạn khảo sát khi đồng thời thỏa mãn hai điều kiện: tổng GDP thực tăng ($\Delta\text{GDP} > 0$) và tổng phát thải $\text{CO}_2$ giảm ($\Delta\text{CO}_2 < 0$). Nghiên cứu đối chiếu tiêu chí này trên cả hai chuẩn hạch toán lãnh thổ và tiêu dùng trong giai đoạn 1990–2022.
"""
        ),
        code(
            r"""
build_decoupling_trajectory(clean_countries, start_year=1990, end_year=LATEST_GDP_YEAR).show()
outcomes = delta.rename(
    columns={
        "gdp": "Thay đổi GDP (%)",
        "co2": "CO₂ lãnh thổ (%)",
        "consumption_co2": "CO₂ tiêu dùng (%)",
        "decoupling_co2": "Tách rời (Lãnh thổ)",
        "decoupling_consumption_co2": "Tách rời (Tiêu dùng)",
    }
)
for col in outcomes.columns[3:]:
    outcomes[col] = outcomes[col].map({True: "Đạt", False: "Không đạt"}).fillna("Thiếu dữ liệu")
display(outcomes.rename(index=COUNTRIES_VI).rename_axis("Quốc gia"))
both = delta.index[delta.decoupling_co2 & delta.decoupling_consumption_co2]
render_finding(
    f"**Kết quả kiểm định ($Q_3$):** Trong sáu nền kinh tế chuẩn giai đoạn 1990–{LATEST_GDP_YEAR}, chỉ **{', '.join(both)}** "
    f"đạt tách rời tuyệt đối trên cả hai chuẩn hạch toán. Hoa Kỳ tăng trưởng GDP thực {vi(us.gdp)}% nhưng chỉ đạt tách rời "
    "theo ranh giới lãnh thổ, không đạt theo ranh giới tiêu dùng."
)
"""
        ),
        md(
            r"""
### 6.3. Quan hệ cắt ngang (LOESS / Spearman) và biểu diễn đa biến

Phân tích cắt ngang tại năm 2022 sử dụng hồi quy làm mượt cục bộ (LOESS) trên thang logarit và hệ số tương quan hạng Spearman ($\rho$) nhằm đánh giá mối liên hệ phi tuyến giữa thu nhập và phát thải giữa các quốc gia, đồng thời tránh nhầm lẫn giữa tương quan cắt ngang (*cross-sectional*) với quỹ đạo nội tại theo thời gian (*longitudinal*).
"""
        ),
        code(
            r"""
build_decoupling_bubble_loess(clean_countries, year=LATEST_GDP_YEAR, focus_country=FOCUS_COUNTRY).show()
cross = df.loc[df.year.eq(LATEST_GDP_YEAR)]
pairs = cross[["gdp_per_capita", "co2_per_capita"]].dropna()
rho = pairs.corr(method="spearman").iloc[0, 1]
render_finding(
    f"**Tương quan cắt ngang năm {LATEST_GDP_YEAR}:** Hệ số tương quan hạng Spearman đạt **$\\rho = {vi(rho, 3)}$** "
    f"($n = {len(pairs)}$ quốc gia), cho thấy xu hướng đồng biến mạnh giữa thu nhập bình quân và phát thải bình quân giữa các quốc gia. "
    "Tuy nhiên, kết quả tách rời của Đức và Vương quốc Anh ở Mục 6.2 khẳng định rằng quan hệ đồng biến cắt ngang không loại trừ khả năng giảm phát thải nội tại theo thời gian."
)
"""
        ),
        code(
            r"""
build_parallel_coordinates_multivariate(clean_countries, year=LATEST_GDP_YEAR).show()
profiles = df[df.year.eq(LATEST_GDP_YEAR) & df.country.isin(["Vietnam", "China", "Germany", "United States"])]
profile_cols = {
    "gdp_per_capita": "GDP/người ($)",
    "co2_per_capita": "CO₂/người (tấn)",
    "energy_per_capita": "Năng lượng/người (kWh)",
    "fossil_share_elec": "Điện hóa thạch (%)",
    "renewables_share_elec": "Điện tái tạo (%)",
    "carbon_intensity_elec": "Cường độ điện (g CO₂e/kWh)",
}
display(profiles.set_index("country")[list(profile_cols)].rename(index=COUNTRIES_VI, columns=profile_cols).round(2))
render_finding(
    f"**Hồ sơ đa biến năm {LATEST_GDP_YEAR}:** Trong bốn quốc gia tiêu biểu được làm nổi bật trên biểu đồ trục song song, "
    f"{profiles.loc[profiles.co2_per_capita.idxmax(), 'country']} có cường độ phát thải bình quân cao nhất "
    f"({vi(profiles.co2_per_capita.max())} tấn/người), trong khi Việt Nam ở mức {vi(vn.at[LATEST_GDP_YEAR, 'co2_per_capita'])} tấn/người."
)
"""
        ),
        md(
            r"""
Ma trận tương quan dưới đây sắp xếp lại thứ tự các biến bằng phân cụm phân cấp (*hierarchical seriation*) theo trị tuyệt đối của hệ số tương quan Spearman nhằm làm nổi bật các cụm biến có cấu trúc liên kết chặt chẽ, kèm theo bảng số cặp quan sát hợp lệ (*pairwise valid counts*).
"""
        ),
        code(
            r"""
build_correlation_matrix_seriated(clean_countries, year=LATEST_GDP_YEAR).show()
valid = clean_countries.query("year == @LATEST_GDP_YEAR")[CORRELATION_COLUMNS].notna().astype(int)
counts = valid.T @ valid
labels = ["GDP/người", "CO₂/người", "NL/người", "CO₂/NL", "Điện tái tạo", "Điện hóa thạch", "Cường độ điện", "CO₂ tiêu dùng"]
names = dict(zip(CORRELATION_COLUMNS, labels))
render_finding("**Ma trận số cặp quan sát hợp lệ** (đường chéo chính biểu thị cỡ mẫu của từng biến):")
display(counts.rename(index=names, columns=names))
power_corr = cross[["renewables_share_elec", "carbon_intensity_elec"]].dropna()
render_finding(
    f"Tương quan hạng giữa tỷ trọng điện tái tạo và cường độ carbon điện đạt "
    f"**$\\rho = {vi(power_corr.corr(method='spearman').iloc[0, 1], 3)}$** trên {len(power_corr)} cặp quan sát hợp lệ."
)
"""
        ),
        md(
            r"""
---

[↑ Mục lục](#muc-luc)

<a id="chuong-7"></a>

## Chương 7. Suy luận Thống kê và Dự báo Chuỗi thời gian ($Q_4$ & $Q_5$)

### 7.1. Phân tích độ nhạy khoảng chia (Binwidth Sensitivity) và cấu trúc phân phối

Hình dạng trực quan của biểu đồ tần suất (*histogram*) chịu ảnh hưởng trực tiếp từ lựa chọn độ rộng khoảng chia (*binwidth*). Ba khung hình dưới đây cố định cùng miền quan sát $[0, 25]$ tấn/người để khảo sát mức độ ổn định của đỉnh phân phối và cấu trúc đuôi phải.
"""
        ),
        code(
            r"""
build_histogram_binwidth_sensitivity(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita").show()
render_finding(
    f"**Nhận xét về độ nhạy binwidth:** Trong {len(pc)} quan sát năm {LATEST_CO2_YEAR}, có **{int((pc > 25).sum())}** quốc gia "
    "vượt ngưỡng 25 tấn/người (chỉ tách khỏi khung thí nghiệm độ rộng cột, vẫn giữ trong mọi kiểm định thống kê). Khoảng chia "
    "0,5 tấn làm lộ nhiễu cục bộ, khoảng chia 5 tấn che khuất cấu trúc vùng phát thải thấp, trong khi đặc trưng lệch phải duy trì nhất quán ở cả ba phương án."
)

build_distribution_violin_box(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita").show()
latest_slice = current.loc[current.income_group.isin(INCOME_GROUP_ORDER)].dropna(subset=["co2_per_capita"])
grouped = latest_slice.groupby("income_group").co2_per_capita
medians = grouped.median().reindex(INCOME_GROUP_ORDER)
render_finding(
    f"**Phân tầng theo nhóm thu nhập ($n = {len(latest_slice)}$):** Trung vị phát thải bình quân của nhóm thu nhập cao đạt "
    f"**{vi(medians.iloc[0], 3)} tấn/người**, gấp nhiều lần so với nhóm thu nhập thấp (**{vi(medians.iloc[-1], 3)} tấn/người**)."
)
"""
        ),
        md(
            r"""
### 7.2. Biểu diễn bất định: Khoảng tin cậy $t$ và Bootstrap phi tham số

Do phân phối phát thải lệch phải mạnh, nghiên cứu trình bày đồng thời khoảng tin cậy 95% theo phân phối Student-$t$ (cho trung bình) và khoảng tin cậy Bootstrap phi tham số theo phương pháp phân vị (*percentile bootstrap*, 2.000 lần lấy mẫu có hoàn lại trong từng nhóm, cố định `seed = 42`) cho cả **trung bình** và **trung vị** (Efron & Tibshirani, 1993).
"""
        ),
        code(
            r"""
fig_ci, _ = build_ci_error_bar_chart(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita")
fig_ci.show()

boot = (
    bootstrap_group_ci(latest_slice, group_col="income_group", value_col="co2_per_capita", n_boot=2000, seed=42)
    .set_index("income_group")
    .loc[INCOME_GROUP_ORDER]
)
summary = pd.DataFrame({"Cỡ mẫu (n)": boot.n, "Trung bình": boot["mean"].map(vi), "Trung vị": boot["median"].map(vi)})
for key, label in [("mean", "trung bình"), ("median", "trung vị")]:
    summary[f"CI 95% Bootstrap ({label})"] = [
        f"[{vi(a)} ; {vi(b)}]" for a, b in zip(boot[key + "_ci_low"], boot[key + "_ci_high"])
    ]
display(summary.rename_axis("Nhóm thu nhập"))
render_finding(
    f"**Diễn giải bất định ước lượng:** Tại nhóm thu nhập cao, trung bình số học vượt trung vị "
    f"**{vi(boot.iloc[0]['mean'] - boot.iloc[0]['median'])} tấn/người**. Khoảng tin cậy 95% phản ánh mức độ bất định của tham số "
    "ước lượng (trung bình/trung vị), không phải khoảng chứa 95% số quốc gia trong nhóm."
)
"""
        ),
        md(
            r"""
### 7.3. Trả lời $Q_4$: Kiểm định Kruskal–Wallis và so sánh hậu kiểm Bonferroni

Vì giả định phân phối chuẩn và phương sai đồng nhất của ANOVA cổ điển bị vi phạm, nghiên cứu sử dụng kiểm định phi tham số Kruskal–Wallis ở mức ý nghĩa $\alpha = 0{,}05$:

* **$H_0$:** Bốn nhóm thu nhập có cùng phân phối phát thải $\text{CO}_2$ bình quân đầu người.
* **$H_1$:** Tồn tại ít nhất một nhóm thu nhập có phân phối phát thải khác biệt.

Độ lớn hiệu ứng được báo cáo qua hệ số $\varepsilon^2 = \frac{H}{n - 1}$. Khi bác bỏ $H_0$, sáu cặp nhóm được kiểm định hậu kiểm bằng Mann–Whitney U hai phía với hiệu chỉnh Bonferroni ($p_{\text{adj}} = \min(6p, 1)$) kèm hệ số tương quan hạng song phân (*rank-biserial correlation*).
"""
        ),
        code(
            r"""
kw_res, posthoc_df = run_income_group_hypothesis_tests(
    latest_slice,
    group_col="income_group",
    value_col="co2_per_capita",
    group_order=INCOME_GROUP_ORDER,
)
p_value = kw_res["kruskal_p"]
decision = "Bác bỏ giả thuyết H₀" if p_value < 0.05 else "Chưa đủ cơ sở bác bỏ H₀"
render_finding(
    f"**Kết quả kiểm định tổng thể ($Q_4$):** **{decision}** với $H(3) = {vi(kw_res['kruskal_h'])}$, "
    f"$p = {p_value:.2e}$ và độ lớn hiệu ứng $\\varepsilon^2 = {vi(kw_res['epsilon_squared'], 3)}$."
)
if p_value < 0.05:
    display(posthoc_df)
    significant = int(posthoc_df["p-value (Bonferroni)"].astype(float).lt(0.05).sum())
    render_finding(
        f"**Hậu kiểm từng cặp:** **{significant} / {len(posthoc_df)} cặp nhóm** duy trì khác biệt có ý nghĩa thống kê "
        "ở mức 5% sau hiệu chỉnh Bonferroni. Cần thận trọng khi suy rộng vì các quốc gia có liên kết kinh tế–thương mại và không hình thành mẫu ngẫu nhiên độc lập."
    )
"""
        ),
        md(
            r"""
### 7.4. Trả lời $Q_5$: Dự báo chuỗi thời gian đến 2035 và kiểm định cuốn chiếu

Để đánh giá năng lực dự báo ngoài mẫu mà không gây rò rỉ thông tin tương lai (*data leakage*), nghiên cứu áp dụng phương pháp kiểm định cuốn chiếu mở rộng (*expanding-window time-series cross-validation*; Hyndman & Athanasopoulos, 2021) bắt đầu từ năm 2000 với tập huấn luyện tối thiểu 10 năm, đánh giá trên ba kỳ hạn $h \in \{1, 3, 6\}$ năm.

| Mô hình ứng viên | Giả định cấu trúc | Rủi ro khi ngoại suy dài hạn |
|---|---|---|
| **Giữ nguyên (Naive)** | Giá trị tương lai bằng quan sát cuối cùng ($\hat{y}_{T+h} = y_T$) | Không nắm bắt được xu hướng tăng/giảm dài hạn |
| **OLS tuyến tính** | Tốc độ biến động hàng năm không đổi theo thời gian | Có thể ngoại suy quá mức khi chuỗi bắt đầu tiệm cận bão hòa |
| **OLS bậc hai** | Tốc độ biến động thay đổi tuyến tính (cho phép độ cong) | Thành phần bậc hai có thể làm phân kỳ mạnh ở kỳ hạn xa |

Quy tắc chọn mô hình ưu tiên MAE trung bình thấp nhất trên ba kỳ hạn (trọng số bằng nhau); nếu mô hình phức tạp hơn không cải thiện MAE quá 1% so với mô hình đơn giản hơn, mô hình đơn giản được ưu tiên theo nguyên lý tiết kiệm (*parsimony*).

![Sơ đồ kiểm định cuốn chiếu và phân biệt CI với PI](../assets/images/diagram_expanding_backtest.svg)

*Hình 7.1: Thiết kế kiểm định cuốn chiếu mở rộng (Expanding-Window Backtesting) và sự khác biệt giữa Khoảng tin cậy (CI) với Khoảng dự báo (PI).*
"""
        ),
        code(
            r"""
fig_fc_comp, comp_table = build_forecast_comparison_and_residuals(
    world_df,
    fit_start_year=2000,
    horizon_years=10,
)
trials = []
for start in (1995, 2000, 2005):
    trial = compare_forecast_models(world_df, fit_start_year=start)
    chosen = trial[trial["selected"]]
    target = chosen["forecast_df"].set_index("year").loc[2035]
    trials.append([start, chosen["label"], target.forecast / 1000, target.pi_low / 1000, target.pi_high / 1000])
sensitivity = pd.DataFrame(trials, columns=["Năm bắt đầu", "Mô hình được chọn", "Dự báo 2035 (Gt)", "PI 95% dưới (Gt)", "PI 95% trên (Gt)"])

if sensitivity["Mô hình được chọn"].nunique() > 1:
    detail = fig_fc_comp.layout.title.text.partition("<br>")[2]
    fig_fc_comp.update_layout(
        title_text="<b>Kết quả lựa chọn mô hình dự báo CO₂ toàn cầu nhạy với năm bắt đầu huấn luyện</b><br>" + detail
    )
fig_fc_comp.show()

result = compare_forecast_models(world_df, fit_start_year=2000)
best = result[result["selected"]]
table = comp_table.copy()
table["Chọn"] = table["Chọn"].map({True: "Được chọn", False: "—"})
display(table.set_index("Mô hình").round(3))

validation = result["validation"]
scores = validation.groupby("Mô hình")["MAE (Mt)"].mean()
gain = 100 * (1 - scores[best["label"]] / scores[result["naive"]["label"]])
render_finding(
    f"**Hiệu năng ngoài mẫu (cửa sổ từ năm 2000):** Mô hình **{best['label']}** đạt MAE trung bình **{vi(scores[best['label']], 0)} Mt**, "
    f"giảm **{vi(gain, 1)}%** sai số so với mô hình giữ nguyên. Tuy nhiên, hệ số tự tương quan bậc nhất của phần dư $\\text{{ACF}}(1) \\approx 0{{,}}378$ "
    "cho thấy nhiễu phần dư chưa hoàn toàn độc lập, hàm ý khoảng dự báo OLS 95% có thể hẹp hơn bất định thực tế."
)
display(validation.pivot(index=["Kỳ hạn", "Số lượt"], columns="Mô hình", values="MAE (Mt)").round(1))
"""
        ),
        md(
            r"""
### 7.5. Quỹ đạo phát thải theo nhóm thu nhập và phân tích độ nhạy cửa sổ huấn luyện

Cần phân biệt rõ giữa **khoảng tin cậy (CI)** dùng cho tham số trung bình ở Mục 7.2 và **khoảng dự báo (PI)** dùng cho quan sát tương lai trong biểu đồ dưới đây (PI luôn rộng hơn vì bao gồm cả phương sai nhiễu ngẫu nhiên của quan sát mới).
"""
        ),
        code(
            r"""
fig_ts_inc, _ = build_emissions_timeseries_with_forecast(
    income_agg,
    world_df,
    year_range=(1990, LATEST_CO2_YEAR),
    horizon_years=10,
)
fig_ts_inc.show()

projection = best["forecast_df"].set_index("year")
display(
    (projection.loc[[2026, 2030, 2035]] / 1000)
    .rename(columns={"forecast": "Dự báo trung tâm (Gt)", "pi_low": "PI 95% dưới (Gt)", "pi_high": "PI 95% trên (Gt)"})
    .rename_axis("Năm")
    .round(2)
)
last = projection.loc[2035] / 1000
render_finding(
    f"**Ngoại suy tại mốc 2035:** Giá trị trung tâm đạt **{vi(last.forecast)} Gt** với khoảng dự báo 95% nằm trong đoạn "
    f"**[{vi(last.pi_low)} ; {vi(last.pi_high)}] Gt**. Vì mức phát thải thực tế năm 2025 ({vi(world.at[y, 'co2'] / 1000)} Gt) "
    "nằm trọn trong khoảng dự báo này, chưa có đủ cơ sở thống kê để khẳng định tổng phát thải toàn cầu sẽ suy giảm vào năm 2035."
)

display(sensitivity.set_index("Năm bắt đầu").round(2))
span = sensitivity["Dự báo 2035 (Gt)"].max() - sensitivity["Dự báo 2035 (Gt)"].min()
render_finding(
    f"**Độ nhạy mô hình ($Q_5$):** Khi dịch chuyển năm bắt đầu huấn luyện sang 1995 hoặc 2005, mô hình được chọn chuyển sang "
    f"*Giữ nguyên* và độ chênh giữa các giá trị dự báo trung tâm năm 2035 lên tới **{vi(span)} Gt**. Do đó, mọi ngoại suy đến 2035 "
    "chỉ nên được diễn giải như kịch bản có điều kiện kèm biên độ bất định."
)
"""
        ),
        md(
            r"""
---

[↑ Mục lục](#muc-luc)

<a id="chuong-8"></a>

## Chương 8. Đánh giá Mức độ Đáp ứng, Kết luận và Hàm ý Chính sách

### 8.1. Đánh giá mức độ đáp ứng hai User Stories

| Vai trò | Nhiệm vụ phân tích trọng tâm | Minh chứng trong hệ thống | Mức độ đáp ứng |
|---|---|---|---|
| **US1** | Phân biệt phát thải thường niên và tích lũy lịch sử | Biểu đồ đối chiếu Top 10 và Bump Chart (Mục 5.2) | Đáp ứng đầy đủ trong mẫu |
| **US1** | Định vị Việt Nam trong ASEAN-6 và giải mã nghịch lý điện sạch | Small Multiples ASEAN-6, phân tách sản lượng TWh và Waterfall nguồn $\text{CO}_2$ (Mục 5.4) | Đáp ứng đầy đủ cho nhóm ASEAN-6 |
| **US1** | Theo dõi triển vọng phát thải toàn cầu đến 2035 | Chuỗi thời gian + dải 95% PI và bảng độ nhạy cửa sổ huấn luyện (Mục 7.5) | Đáp ứng một phần (kỳ hạn kiểm chứng tối đa 6 năm) |
| **US2** | Kiểm toán độ phủ dữ liệu và tác động nội suy | Bảng kiểm toán, bản đồ nhiệt khuyết thiếu và phân tích độ nhạy KS (Chương 3) | Đáp ứng về mô tả định lượng |
| **US2** | Kiểm chứng đồng nhất thức Kaya và tách rời tăng trưởng | Bảng sai số tái tạo Kaya và kiểm định tách rời trên hai chuẩn hạch toán (Chương 6) | Đáp ứng đầy đủ về đối chiếu số học |
| **US2** | Suy luận thống kê giữa các nhóm thu nhập và kiểm chứng dự báo | Bootstrap 95% CI, Kruskal–Wallis, hậu kiểm Bonferroni, MAE/ACF (Chương 7) | Đáp ứng đầy đủ trong phạm vi mô hình |

*Lưu ý về đánh giá trải nghiệm người dùng:* Bảng nghiệm thu trên được xác lập dựa trên kiểm chứng chức năng và bộ kiểm thử tự động (`unittest`). Đánh giá thực nghiệm trên người dùng cuối (đo thời gian hoàn thành tác vụ và tỷ lệ diễn giải đúng với mẫu 3–5 người tham gia độc lập) là bước hoàn thiện cần thiết ở giai đoạn triển khai tiếp theo.

### 8.2. Tổng hợp kết quả nghiên cứu theo năm câu hỏi ($Q_1$–$Q_5$)
"""
        ),
        code(
            r"""
kpi_close = pd.DataFrame(cards(metrics, closing=True), columns=["Chỉ tiêu tổng kết (Việt Nam, 2010–2024)", "Giá trị định lượng", "Đơn vị / Phạm vi"]).set_index("Chỉ tiêu tổng kết (Việt Nam, 2010–2024)")
display(kpi_close)
render_finding(steps[4].takeaway)
render_finding("**Ba chỉ tiêu giám sát trọng tâm rút ra từ trường hợp Việt Nam:**\n\n" + "\n".join(f"{i}. {item}" for i, item in enumerate(ACTIONS, 1)))
"""
        ),
        md(
            r"""
1. **$Q_1$ (Trách nhiệm hiện tại và lịch sử):** Trung Quốc dẫn đầu phát thải thường niên năm 2025 (~12,42 Gt), trong khi Hoa Kỳ dẫn đầu về phát thải tích lũy lịch sử (~439,34 Gt). Mọi so sánh trách nhiệm phát thải đều cần nêu minh bạch khung thời gian tham chiếu.
2. **$Q_2$ (Nghịch lý chuyển dịch điện tại Việt Nam):** Trong giai đoạn 2010–2024, Việt Nam đạt tỷ trọng điện tái tạo cao nhất nhóm ASEAN-6 (42,28%), dù Malaysia có mức tăng điểm phần trăm cao hơn. Tuy nhiên, sản lượng điện hóa thạch vẫn tăng 112,12 TWh và mức tăng phát thải từ than đá trên toàn nền kinh tế tương đương 75,3% mức tăng ròng $\text{CO}_2$. Cường độ carbon điện năm 2024 giảm so với mốc 2019 nhưng vẫn cao hơn mốc 2010.
3. **$Q_3$ (Tách rời tăng trưởng):** Trong sáu nền kinh tế chuẩn giai đoạn 1990–2022, Đức và Vương quốc Anh đạt tách rời tuyệt đối trên cả hai chuẩn lãnh thổ và tiêu dùng; Hoa Kỳ giảm 1,25% theo lãnh thổ nhưng tăng 10,31% theo tiêu dùng.
4. **$Q_4$ (Phân tầng theo nhóm thu nhập):** Sự khác biệt phân phối $\text{CO}_2$/người giữa bốn nhóm thu nhập năm 2025 có ý nghĩa thống kê rất mạnh (trung vị nhóm cao 5,94 tấn/người so với 0,18 tấn/người ở nhóm thấp; $\varepsilon^2$ lớn).
5. **$Q_5$ (Độ ổn định của dự báo 2035):** Giá trị dự báo trung tâm thay đổi từ 36,83 Gt lên ~39,00 Gt tùy theo cửa sổ huấn luyện (1995, 2000 hoặc 2005), khẳng định sự cần thiết phải trình bày dự báo bằng khoảng bất định và phân tích kịch bản.

### 8.3. Hàm ý chính sách và giới hạn nghiên cứu

| Định hướng giám sát | Bộ chỉ tiêu cần theo dõi đồng thời | Dấu hiệu cảnh báo cần điều tra |
|---|---|---|
| **Giám sát song hành cơ cấu và quy mô điện** | Tỷ trọng tái tạo (%), sản lượng từng nguồn (TWh) và cường độ điện ($\text{g CO}_2\text{e/kWh}$) theo cả hai mốc 2010 và 2019 | Tỷ trọng điện tái tạo tăng nhưng sản lượng điện hóa thạch và cường độ điện không suy giảm |
| **Kiểm kê phát thải than theo phân ngành** | $\text{CO}_2$ từ than tách riêng giữa ngành điện, luyện kim, xi măng và công nghiệp khác | Than đá tiếp tục chiếm tỷ trọng áp đảo trong mức tăng phát thải ròng |
| **Đánh giá hiệu quả năng lượng toàn nền kinh tế** | Tổng $\text{CO}_2$, $\text{CO}_2$/người và cường độ năng lượng trên GDP ($E/\text{GDP}$) | Cường độ ngành điện cải thiện nhưng tổng phát thải toàn nền kinh tế vẫn đi lên |
| **Theo dõi ranh giới thương mại carbon** | $\text{CO}_2$ lãnh thổ song song $\text{CO}_2$ tiêu dùng tại các năm chung | Hai chuỗi biến động ngược chiều, phản ánh rủi ro dịch chuyển phát thải |

<p align="center">
  <img src="../assets/images/vietnam_solar_potential_solargis.png" alt="Bản đồ tiềm năng điện mặt trời Việt Nam (World Bank / Solargis)" width="480" />
</p>

*Hình 8.1: Bản đồ tiềm năng quang điện Việt Nam (PVOUT, 2007–2018). Bản đồ thể hiện tiềm năng theo vùng. Cần dữ liệu phụ tải, truyền tải và lưu trữ để đánh giá khả năng sử dụng điện thực tế. Nguồn: Global Solar Atlas 2.0 / World Bank Group – ESMAP – Solargis (CC BY 4.0).*

**Giới hạn và hướng nghiên cứu tiếp theo:** Chuỗi GDP trong bản dữ liệu hiện tại dừng ở năm 2022; phân nhóm thu nhập được cố định tại thời điểm lưu trữ; và dữ liệu hiện chưa tách chi tiết tiêu thụ than giữa phát điện với công nghiệp nặng. Các nghiên cứu kế tiếp nên tích hợp phân nhóm thu nhập biến thiên theo thời gian, bổ sung bảng cân đối năng lượng chi tiết theo ngành và tiến hành thực nghiệm đánh giá khả năng đọc hiểu trên người dùng thực tế.

---

<a id="tai-lieu"></a>

## Tài liệu tham khảo (References)

1. Chen, C., Härdle, W., & Unwin, A. (Eds.). (2008). *Handbook of data visualization*. Springer. https://doi.org/10.1007/978-3-540-33037-0
2. Efron, B., & Tibshirani, R. J. (1993). *An introduction to the bootstrap*. Chapman & Hall/CRC.
3. Hyndman, R. J., & Athanasopoulos, G. (2021). *Forecasting: Principles and practice* (3rd ed.). OTexts. https://otexts.com/fpp3/tscv.html
4. Knaflic, C. N. (2015). *Storytelling with data: A data visualization guide for business professionals*. John Wiley & Sons.
5. Our World in Data. (2026). *CO₂ and Greenhouse Gas Emissions* [Dataset, snapshot 2026-12-14]. https://github.com/owid/co2-data
6. Our World in Data. (2026). *Energy Data* [Dataset, snapshot 2026-12-14]. https://github.com/owid/energy-data
7. Virtanen, P., Gommers, R., Oliphant, T. E., Haberland, M., Reddy, T., Cournapeau, D., ... & SciPy 1.0 Contributors. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods*, 17(3), 261–272. https://doi.org/10.1038/s41592-019-0686-2
8. World Bank. (2026). *Countries API — Income level classification* [Dataset, snapshot 2026-12-14]. https://api.worldbank.org/v2/country?format=json&per_page=400
9. World Wide Web Consortium (W3C). (2023). *Web Content Accessibility Guidelines (WCAG) 2.2: Contrast (Minimum) & Non-text Contrast*. https://www.w3.org/TR/WCAG22/
"""
        ),
    ]

    nb.cells = cells
    nbf.validate(nb)
    output.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(nb, output)
    print(f"Generated {len(cells)} cells in {output}")
    return nb


if __name__ == "__main__":
    build_notebook()
