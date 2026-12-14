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
# Điện sạch hơn có đi cùng phát thải thấp hơn?
**SGU26 · Trực quan hóa dữ liệu**

Phát thải CO₂ toàn cầu và chuyển dịch năng lượng tại Việt Nam, 1990–2025

## 0. Tóm tắt nghiên cứu

**Việt Nam tăng tỷ trọng điện tái tạo, nhưng tổng CO₂ vẫn tăng.** Sản lượng điện và lượng phát thải trên mỗi kWh đã thay đổi thế nào? Nguồn nào đóng góp nhiều nhất vào mức tăng CO₂ trên toàn nền kinh tế?

**Đọc nhanh trong 5 phút** · [Thế giới](#part-7) → [Việt Nam và ASEAN](#part-8) → [Động lực](#part-9) → [Triển vọng](#part-11) → [Khuyến nghị](#part-13). [Mục lục chuyên sâu](#contents)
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

from src.data_pipeline import (
    ASEAN_COUNTRIES,
    DATA_DICTIONARY,

    MISSING_EDA_COLUMNS,
    build_owid_bundle,
    CORRELATION_COLUMNS,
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
from src.theme import INCOME_GROUP_ORDER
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

pio.renderers.default = "plotly_mimetype+notebook"
pd.set_option("display.max_columns", 25)
pd.set_option("display.width", 140)

FOCUS_COUNTRY = "Vietnam"
from IPython.display import HTML, Markdown, display
from src.data_quality import verify_snapshot, quality_report
from src.insights import changes, kaya_check, vietnam_evidence
from src.charts_story import build_vietnam_waterfall, build_vietnam_indicators
from src.analysis_context import resolve_analysis_period, story_changes, story_data
from src.charts_story import build_vietnam_trends, build_world_comparison
from src.forecasting import compare_forecast_models

def vi(value, places=2):
    return f"{value:,.{places}f}".translate(str.maketrans(",.", ".,"))

countries_vi = {'United States':'Mỹ', 'United Kingdom':'Anh', 'Germany':'Đức', 'China':'Trung Quốc',
                'Vietnam':'Việt Nam', 'Thailand':'Thái Lan', 'India':'Ấn Độ'}

def note(text):
    for name, label in countries_vi.items():
        text = text.replace(name, label)
    display(Markdown(text))

manifest = verify_snapshot(restore=True)
"""
        ),
        code(
            r"""
bundle = build_owid_bundle(analysis_start_year=1990)


raw_countries = bundle.raw_countries
clean_countries = bundle.clean_countries
income_agg = bundle.income_aggregates
world_df = bundle.world_series

LATEST_CO2_YEAR, LATEST_ELEC_YEAR, LATEST_GDP_YEAR = [
    resolve_analysis_period(clean_countries, col).year
    for col in ('co2_per_capita','renewables_share_elec','gdp_per_capita')
]
df = clean_countries
vn = df.loc[df.iso_code.eq('VNM')].set_index('year')
story = story_data(bundle)
compare = story_changes(story)
evidence = vietnam_evidence(raw_countries)
power = evidence.generation_change
coal = evidence.breakdown.loc["Than đá"]
net = evidence.annual.co2.loc[2024] - evidence.annual.co2.loc[2010]
coal_share = vi(coal.iloc[1],1) + "%" if pd.notna(coal.iloc[1]) else "không xác định"
note(f"1. **Việt Nam và thế giới.** Trong 2010–2024, CO₂ lãnh thổ của Việt Nam tăng {vi(compare.iloc[0,1])}%, thế giới tăng {vi(compare.iloc[1,1])}%.\n"
     f"2. **Sản lượng điện.** Điện tái tạo tăng {vi(power.renewables_electricity)} TWh và điện hóa thạch tăng {vi(power.fossil_electricity)} TWh.\n"
     f"3. **Nguồn phát thải.** Trên toàn nền kinh tế Việt Nam, mức tăng CO₂ từ than đá tương đương {coal_share} mức tăng ròng.")
metrics = [
    ("Điện tái tạo", "renewables_share_elec", "%"),
    ("Tổng CO₂", "co2", " Mt"),
    ("CO₂/người", "co2_per_capita", " tấn"),
    ("Cường độ điện", "carbon_intensity_elec", " g CO₂e/kWh")
]
kpi_row = "".join(
    f'<td style="background:#eef4fa;color:#142944;padding:14px;border:3px solid white;text-align:left">'
    f'{label} · 2024<br><strong style="font-size:22px">{vi(vn.at[2024,key])}{unit}</strong>'
    f'<br>2010 · {vi(vn.at[2010,key])}{unit}</td>'
    for label,key,unit in metrics)
display(HTML(f'<table class="story-kpi" style="width:100%"><tr>{kpi_row}</tr></table>'))
build_vietnam_trends(story).show()
build_world_comparison(story).show()
display(compare.round(2))
note(f"**Cùng kỳ 2010–2024**, tổng CO₂ của Việt Nam tăng {vi(compare.iloc[0,1])}% "
     f"và của thế giới tăng {vi(compare.iloc[1,1])}%. Tỷ trọng điện tái tạo tăng lần lượt "
     f"{vi(compare.iloc[0,0])} và {vi(compare.iloc[1,0])} điểm phần trăm. "
     "Tốc độ tăng so với năm gốc không cho biết lượng đóng góp tuyệt đối vào tăng trưởng toàn cầu.")
"""
        ),
        md(
            r"""
<a id="contents"></a>

### Mục lục chuyên sâu

[1. Câu hỏi](#part-1) · [2. Dữ liệu](#part-2) · [3. EDA](#part-3) · [4. Người dùng](#part-4) · [5. Bố cục](#part-5) · [6. Thiết kế](#part-6) · [7. Thế giới](#part-7) · [8. Việt Nam](#part-8) · [9. Kaya](#part-9) · [10. Thống kê](#part-10) · [11. Dự báo](#part-11) · [12. Nghiệm thu](#part-12) · [13. Kết luận](#part-13) · [14. Nguồn](#part-14)

| Phần | Nội dung | Câu hỏi dẫn đường |
|---|---|---|
| 1–3 | Bối cảnh, dữ liệu và EDA | Có thể so sánh những năm và chỉ tiêu nào? |
| 4–6 | Người dùng, bố cục và màu sắc | Mỗi vai trò cần nhìn thấy điều gì trước? |
| 7–8 | Thế giới, Việt Nam và ASEAN | Thứ hạng thay đổi thế nào theo thước đo? |
| 9–11 | Kaya, thống kê và dự báo | Kết luận có đứng vững khi đổi cách tính? |
| 12–14 | Nghiệm thu, khuyến nghị và tài liệu | Có thể dùng kết quả cho quyết định nào? |

**Cách đọc.** Mở bản HTML để xem tương tác khi không có mạng. Khi chạy lại notebook, dùng môi trường trong README và chạy từ đầu theo thứ tự. Số trong văn bản dùng dấu phẩy thập phân. Một số trục và bảng tính giữ dấu chấm thập phân theo phần mềm. Mt là triệu tấn, Gt là tỷ tấn.
"""
        ),
        md(
            r"""
## 1. Bối cảnh và câu hỏi nghiên cứu

Một nước có thể sản xuất thêm điện tái tạo trong lúc nhu cầu điện và tiêu thụ nhiên liệu cùng tăng. Nếu chỉ nhìn tỷ trọng tái tạo, người lập kế hoạch có thể bỏ sót mức tăng phát thải tuyệt đối. Để đánh giá chuyển dịch, nghiên cứu đặt **quy mô**, **cường độ** và **cơ cấu** cạnh nhau.

| Mã | Câu hỏi | Thước đo và kỳ so sánh |
|---|---|---|
| Q1 | Nước dẫn đầu năm gần nhất có dẫn đầu trong lịch sử? | Tổng CO₂ năm 2025 và CO₂ tích lũy đến 2025 |
| Q2 | Việt Nam đứng ở đâu về mức đạt được và mức tăng điện tái tạo? | Tỷ trọng cuối kỳ và thay đổi 2010–2024 của sáu nước ASEAN |
| Q3 | GDP tăng có đi cùng tổng CO₂ giảm theo cả hai cách tính? | Biến động GDP thực, CO₂ lãnh thổ và CO₂ tiêu dùng 1990–2022 |
| Q4 | Phân phối CO₂/người khác nhau đến đâu giữa các nhóm thu nhập? | Trung vị, khoảng tin cậy và kiểm định hạng năm 2025 |
| Q5 | Ngoại suy đến 2035 ổn định đến đâu? | Sai số ngoài mẫu và độ nhạy với năm bắt đầu |

Đơn vị quan sát là một mã quốc gia hoặc vùng lãnh thổ trong một năm. So sánh mô tả không xác định tác động nhân quả của chính sách.
"""
        ),
        md(
            r"""
## 2. Nguồn, đơn vị và quy trình xử lý

| Nguồn | Độ dài chuỗi gốc | Quy mô | Vai trò |
|---|---|---:|---|
| OWID CO₂ | 1750–2025 | 56.269 dòng | Lãnh thổ, tiêu dùng, GDP, dân số và tổng lịch sử |
| OWID Energy | 1900–2025 | 23.377 dòng | Sản lượng, tỷ trọng và cường độ điện |
| World Bank Country API | Bản lưu 14/12/2026 | 296 thực thể trước lọc | Ánh xạ mã ISO sang nhóm thu nhập |

1. Đối chiếu SHA-256 với bản lưu trong kho. Ghép trái theo tên thực thể và năm, yêu cầu khóa duy nhất ở cả hai phía.
2. Giữ riêng chuỗi World và các tổng hợp OWID để tránh cộng trùng. Chọn mã ISO ba ký tự, kiểm tra lại khóa mã–năm.
3. Khảo sát độ phủ từ 1950. Trong mẫu chính từ 1990, chỉ nội suy khoảng trống dài tối đa hai năm liên tiếp có hai đầu quan sát trong cùng mã. Giữ cờ cho từng ô ước lượng.
4. Giữ thành viên nhóm thu nhập cố định theo bảng World Bank lưu năm 2026. Cách này cho phép theo dõi cùng tập thành viên qua thời gian nhưng không tái hiện nhóm lịch sử của từng năm.

**Quy tắc chọn năm.** Dùng năm cuối có ít nhất 150 mã quan sát được cho CO₂/người và tỷ trọng điện tái tạo, 120 mã cho GDP/người. Khi so sánh hai chỉ tiêu theo thời gian, dùng chung hai mốc có dữ liệu cho cả hai.
"""
        ),
        code(
            r"""
years = {'co2_per_capita': LATEST_CO2_YEAR, 'renewables_share_elec': LATEST_ELEC_YEAR,
         'gdp_per_capita': LATEST_GDP_YEAR}
note(f"**Mẫu phân tích** · {vi(len(df),0)} dòng, {df.iso_code.nunique()} mã, "
     f"{quality_report(bundle)['unclassified']} mã chưa phân nhóm thu nhập.")
display(pd.DataFrame([
    [label, year, df.loc[df.year.eq(year), col].count(), len(df.loc[df.year.eq(year)])]
    for label, (col, year) in zip(['CO₂/người', 'Điện tái tạo', 'GDP/người'], years.items())
], columns=['Chỉ tiêu','Năm so sánh','Có dữ liệu','Tổng mã']).set_index('Chỉ tiêu'))
"""
        ),
        md(
            r"""
### 2.1. Từ điển rút gọn

Định danh giúp ghép bảng, trường không gian đưa dữ liệu lên bản đồ. Thứ tự nhóm thu nhập không hàm ý khoảng cách giữa các nhóm bằng nhau. Tỷ trọng tăng từ 30% lên 40% tương ứng **10 điểm phần trăm**, hay mức tăng tương đối 33,3%.
"""
        ),
        code(
            r"""
pd.DataFrame(DATA_DICTIONARY)
"""
        ),
        md(
            r"""
## 3. Khám phá dữ liệu và đánh giá độ tin cậy

### 3.1. Độ phủ và thước đo trung tâm

Năm 2022 là mốc chung để xem GDP cùng năng lượng. Đọc số quan sát trước khi so sánh trung bình. Trung bình quốc gia cho mỗi mã trọng số bằng nhau, còn CO₂/người toàn cầu lấy tổng phát thải chia tổng dân số.
"""
        ),
        code(
            r"""
display(build_data_quality_audit(raw_countries, clean_countries))
note(f"**Thống kê mô tả sáu chỉ tiêu năm {LATEST_GDP_YEAR}**")
display(build_descriptive_stats_table(clean_countries, year=LATEST_GDP_YEAR))
"""
        ),
        md(
            r"""
### 3.2. Đuôi phân phối và điểm ngoại lai

Quy tắc Tukey đánh dấu quan sát vượt Q3 + 1,5 × IQR để kiểm tra. Nước có ngành khai thác lớn hoặc dân số nhỏ có thể nằm ở đuôi phải dù dữ liệu chính xác. Bảng liệt kê tối đa mười trường hợp cao nhất.
"""
        ),
        code(
            r"""
out_summary, out_table = detect_iqr_outliers(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita", top_n=10)
display(out_table)
pc = df.loc[df.year.eq(LATEST_CO2_YEAR), 'co2_per_capita'].dropna()
note(f"**{out_summary['outlier_count']} trong {len(pc)} mã** vượt ngưỡng {vi(out_summary['upper_fence'])} tấn/người. "
     f"Trung bình {vi(pc.mean())} cao hơn trung vị {vi(pc.median())}. "
     "Giữ các điểm này trong phân tích và báo cáo thêm trung vị để giảm ảnh hưởng khi diễn giải.")
"""
        ),
        code(
            r"""
build_univariate_eda_grid(clean_countries, year=LATEST_GDP_YEAR).show()
"""
        ),
        md(
            r"""
Các cột cao tập trung về bên trái ở GDP và CO₂/người. Khoảng cách giữa đường trung bình và trung vị phản ánh ảnh hưởng của các giá trị lớn. Để xem quan hệ giữa từng cặp biến, ma trận tiếp theo dùng thang log cho các đại lượng dương có độ trải lớn.
"""
        ),
        code(
            r"""
build_eda_splom(clean_countries, year=LATEST_GDP_YEAR).show()
"""
        ),
        md(
            r"""
GDP/người và CO₂/người có xu hướng tăng cùng nhau, nhưng những điểm có thu nhập gần nhau vẫn phân tán theo trục phát thải. Phần 9 định lượng mối liên hệ theo thứ hạng và kiểm tra xem xu hướng giữa các nước có giống thay đổi trong từng nước hay không.

### 3.3. Khoảng trống nằm ở đâu?

Bản đồ nhiệt gom theo thập kỷ để nhận ra các giai đoạn chưa có số liệu. Cột màu đậm kéo dài qua nhiều thập kỷ gợi ý giới hạn về phạm vi thu thập. So sánh theo thu nhập dùng cửa sổ ngắn hơn, từ 1990.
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
**Hệ quả khi chọn chỉ tiêu.** Độ phủ điện tái tạo và độ phủ năng lượng tái tạo sơ cấp khác nhau. Nếu chỉ giữ những dòng có đủ mọi biến, mẫu sẽ mất nhiều quốc gia có dữ liệu CO₂ hợp lệ. Vì vậy mỗi phép phân tích lọc theo đúng biến cần thiết. Hình dạng khoảng trống chưa đủ để khẳng định dữ liệu thiếu ngẫu nhiên có điều kiện (MAR).

### 3.4. Độ nhạy với nội suy
"""
        ),
        code(
            r"""
audit = bundle.imputation_report.set_index('Tên cột')
display(audit[['Thiếu trước (%)','Thiếu sau (%)','Số ô khôi phục','KS D']].round(5))
filled = audit.loc[audit['Số ô khôi phục'].gt(0)]
display(filled[['mean trước','mean sau','50% trước','50% sau']].round(3))
note(f"**{int(filled['Số ô khôi phục'].sum())} ô được nội suy.** "
     f"Tỷ trọng năng lượng tái tạo còn thiếu {vi(audit.loc['renewables_share_energy','Thiếu sau (%)'])}%, "
     f"so với {vi(audit.loc['renewables_share_elec','Thiếu sau (%)'])}% ở tỷ trọng điện tái tạo. "
     "Các khoảng trống dài vẫn được giữ. Hai mẫu chồng lấp nên chỉ dùng khoảng cách KS để mô tả thay đổi.")
"""
        ),
        md(
            r"""
## 4. Hai User Stories và lựa chọn biểu đồ

**US1 · Người hoạch định chính sách.** Là người hoạch định chính sách năng lượng, tôi muốn đối chiếu phát thải hiện tại với lịch sử, so sánh điện tái tạo Việt Nam với khu vực và đọc dải dự báo để chọn chỉ tiêu cần giám sát.

**US2 · Chuyên viên phân tích.** Là chuyên viên phân tích, tôi muốn kiểm tra độ phủ, động lực Kaya, chênh lệch thu nhập và sai số dự báo để xác định kết luận nào có đủ bằng chứng.

| Vai trò | Tác vụ | Biểu đồ và lý do chọn | Cách kiểm chứng |
|---|---|---|---|
| US1 | Xếp hạng hiện tại và lịch sử | Thanh ngang chung gốc 0 giúp so độ lớn, biểu đồ thứ hạng theo dõi đổi vị trí | Đọc hai nước dẫn đầu và đơn vị |
| US1 | Xác định vị trí và tốc độ chuyển dịch | Bản đồ tỷ lệ cho bối cảnh địa lý, sáu ô cùng thang đo cho quỹ đạo | So mức cuối kỳ và chênh lệch điểm phần trăm |
| US1 | Đọc triển vọng | Đường liền, nét đứt và dải dự báo phân tách quan sát với ngoại suy | Nêu mốc 2035 cùng khoảng bất định |
| US2 | Kiểm tra cơ chế và độ phủ | Chỉ số gốc 100 đặt các nhân tố khác đơn vị lên cùng thang, bản đồ nhiệt phát hiện khoảng trống | Đối chiếu sai số tái tạo và số cặp hợp lệ |
| US2 | So sánh phân phối | Violin kèm hộp mô tả độ phân tán, thanh sai số mô tả bất định của trung bình | Đọc n, trung vị, CI và hiệu ứng |
| US2 | Kiểm tra dự báo | Đồ thị phần dư và bảng sai số theo kỳ hạn cho thấy độ nhạy | Thay năm bắt đầu và so MAE |

## 5. Phác thảo hai luồng sử dụng

### 5.1. US1 · Từ bức tranh toàn cầu đến Việt Nam
"""
        ),
        code(
            r"""
from html import escape

def wireframe(title, controls, rows):
    # Sơ đồ không có dữ liệu giả. Mỗi hàng mô tả một vùng của màn hình.
    def block(label, span=1, side=False):
        bg, fg = ('#16344f', '#ffffff') if side else ('#e9f3f3', '#12314b')
        style = (f'background:{bg};color:{fg};padding:14px 10px;text-align:center;'
                 'border:3px solid white;font-size:14px;font-weight:600;white-space:normal')
        return f'<td colspan="{span}" style="{style}">{escape(label)}</td>'
    rows_html = []
    for pos, row in enumerate(rows):
        sidebar = block(controls[pos], side=True)
        content = ''.join(block(label, 4//len(row)) for label in row)
        rows_html.append('<tr>' + sidebar + content + '</tr>')
    display(HTML('<table class="wireframe" style="width:100%;table-layout:fixed;border-collapse:collapse">'
                 f'<caption style="color:#077568;text-align:left;font-weight:bold;padding:8px">{escape(title)}</caption>'
                 + ''.join(rows_html) + '</table>'))

wireframe('US1 · Khám phá sau khi xem câu chuyện Việt Nam',
          ['Bộ lọc', 'Quốc gia', 'Năm CO₂', 'Số nước', 'Giai đoạn'],
          [['CO₂ toàn cầu', 'CO₂/người', 'Nước đang xét', 'Điện tái tạo'],
           ['Bản đồ theo chỉ tiêu đang chọn', 'Top N theo năm'],
           ['Lượng trong năm', 'Tích lũy lịch sử'],
           ['Chuỗi lịch sử và dải dự báo'],
           ['Thay đổi thứ hạng → Việt Nam và ASEAN']])
"""
        ),
        md(
            r"""
| Thanh bên | Vùng chính của trang Tổng quan | Câu hỏi khi đọc |
|---|---|---|
| Quốc gia, năm CO₂ | **Tổng CO₂ → CO₂/người → Chỉ số nước chọn → Điện tái tạo** | Mốc quan sát có giống nhau? |
| Chỉ tiêu bản đồ | **Bản đồ thế giới** | Các nước có cường độ cao nằm ở đâu? |
| Số nước hiển thị | **Xếp hạng trong năm ⎮ Xếp hạng tích lũy** | Nước dẫn đầu có đổi không? |
| Khoảng thời gian | **Chuỗi thời gian và dự báo** | Xu hướng có ổn định không? |
| Chuyển sang Việt Nam và ASEAN | **Sáu ô cùng thang đo → Cơ cấu nguồn điện** | Thay đổi của Việt Nam khác khu vực ra sao? |

**Thử thao tác.** Chọn Khám phá. Đổi năm CO₂ từ 1995 sang 2025, đọc nước đứng đầu rồi mở Việt Nam và ASEAN. Năm điện theo năm chọn đến mốc đủ độ phủ gần nhất. Kiểm tra các mốc in ngay trên KPI trước khi so sánh.

### 5.2. US2 · Từ nghi vấn dữ liệu đến kiểm tra mô hình
"""
        ),
        code(
            r"""
wireframe('US2 · Kiểm tra dữ liệu và mô hình',
          ['Kiểm tra', 'Dữ liệu', 'Năm CO₂', 'Nhóm thu nhập', 'Đối chiếu'],
          [['Dữ liệu thiếu', 'Phân phối'],
           ['Số ô nội suy', 'Tương quan'],
           ['Kiểm định', 'Khoảng tin cậy'],
           ['Ba mô hình và dải dự báo'],
           ['Bootstrap', 'Kiểm định và so sánh cặp']])
"""
        ),
        md(
            r"""
| Điều hướng | Vùng trên | Vùng dưới | Quyết định |
|---|---|---|---|
| EDA và chất lượng dữ liệu | Thống kê, điểm bất thường | Bản đồ thiếu, bảng nội suy | Giữ hay giới hạn phạm vi so sánh? |
| Động lực phát thải | Bốn ô Kaya, bảng tổng lượng | Quỹ đạo, LOESS và tương quan | Đơn vị và mẫu số có nhất quán? |
| Thống kê và dự báo | Mô hình, dải PI và phần dư | Phân phối, CI, kiểm định cặp | Chênh lệch có ổn định? |

Đây là sơ đồ khái niệm. Chế độ Câu chuyện có năm bước cố định. Hai sơ đồ trên mô tả các trang Khám phá cho từng vai trò. Dashboard dùng một thanh bên chung và xếp các biểu đồ lớn theo chiều dọc để dành chỗ cho nhãn. Trong notebook, các phần 7–11 ghi lại một lượt phân tích ở các mốc đã chọn. Bộ lọc Streamlit không thay đổi kết quả lưu trong notebook.

## 6. Thiết kế thị giác và khả năng tiếp cận

| Nguyên lý | Cách áp dụng | Người đọc kiểm tra bằng cách nào? |
|---|---|---|
| Gần nhau (proximity) | Đặt giá trị bên cạnh kỳ đối chiếu | Ghép đúng KPI với mức thay đổi |
| Tương đồng (similarity) | Giữ thứ tự nhóm thu nhập giữa biểu đồ | Theo dõi một nhóm qua các hình |
| Vùng bao (enclosure) | Đặt riêng từng ô quốc gia | Phân biệt sáu quỹ đạo dùng chung thang |
| Liên tục (continuity) | Nối quan sát theo thời gian | Nhận ra đổi hướng và điểm gãy |
| Hình và nền (figure–ground) | Nhấn đường nước đang xét, giảm đậm các đường đối chiếu | Tìm đường chính trước khi đọc chú giải |
| Thuộc tính tiền chú ý | Độ dài, vị trí, độ đậm và kiểu nét | Phân biệt quan sát với dự báo ngay cả khi bỏ màu |
| Tỷ lệ dữ liệu trên mực in | Giảm viền và lưới, ghi nhãn trực tiếp | Đọc thứ hạng mà ít phải dò qua lại giữa trục và chú giải |

### 6.1. HSL và tương phản

Hue phân biệt vai trò màu, saturation điều chỉnh độ rực và lightness tạo phân cấp. Độ sáng HSL không bằng độ chói tương đối. Bảng sau tính tương phản trên nền trắng từ các kênh sRGB đã tuyến tính hóa theo hướng dẫn W3C [6]. Đối chiếu chữ chính và phụ với mốc 4,5 và các dấu đồ họa với mốc 3. Bảng kiểm tra màu đặc trên nền trắng, chưa đánh giá toàn bộ lớp màu chồng hoặc các vùng bán trong suốt.
"""
        ),
        code(
            r"""
from src.theme import HSL_TOKENS, INCOME_GROUP_HSL

def white_contrast(hex_code):
    rgb = np.array([int(hex_code[i:i+2], 16) / 255 for i in (1, 3, 5)])
    linear = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055)**2.4)
    return 1.05 / (0.05 + linear @ np.array([.2126, .7152, .0722]))

colors = {**HSL_TOKENS, **INCOME_GROUP_HSL}
rows = []
for name, token in colors.items():
    if name == 'muted_light':
        continue  # Lưới trang trí
    minimum = 4.5 if name.startswith('ink_') else 3.0
    rgb = token.to_hex('normal')
    ratios = [white_contrast(token.to_hex(mode)) for mode in ('normal','deuteranopia','grayscale')]
    rows.append([name, rgb, *np.round(ratios,2), minimum, 'Đạt' if min(ratios) >= minimum else 'Cần chỉnh'])
display(pd.DataFrame(rows, columns=['Vai trò','Mã màu','Gốc','Deuteranopia','In xám','Mốc kiểm tra','Kết quả']).set_index('Vai trò'))
"""
        ),
        md(
            r"""
### 6.2. Cùng tám nước, hai cách trình bày

Hãy thử đọc nước đứng đầu và khoảng cách với nước thứ hai ở cả hai phiên bản. Mẫu, năm và chỉ tiêu được giữ nguyên để tách riêng tác động của thiết kế.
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
    top_n=8,
    focus_country=FOCUS_COUNTRY,
)
fig_good.show()
"""
        ),
        md(
            r"""
**Ba thay đổi.** Thanh ngang cho phép đọc tên từ trái sang phải. Một màu nhấn thay cho tám màu cạnh tranh. Giá trị ở cuối thanh và nền nhẹ thay cho việc dò nhiều đường lưới. Có thể đọc trực tiếp chênh lệch, nhưng chưa có thử nghiệm đo thời gian đọc với người dùng.

### 6.3. Khi thông tin về màu bị suy giảm
"""
        ),
        code(
            r"""
fig_access = build_accessibility_3way_audit(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita")
fig_access.show()
"""
        ),
        md(
            r"""
Ở bản xám, tên hàng và chiều dài thanh vẫn cho biết nhóm nào có mức trung bình cao hơn. Hai nhóm gần màu dễ nhầm nếu chỉ nhìn sắc độ. Khi trình chiếu, đọc kèm số và nhãn. Mô phỏng deuteranopia là bước rà soát thiết kế, chưa phải xác nhận từ người dùng có khiếm khuyết thị giác.
"""
        ),
        md(
            r"""
## 7. Phát thải toàn cầu và trách nhiệm lịch sử

### 7.1. Quy mô và bình quân đầu người

Đọc thay đổi theo đúng đơn vị. Tổng lượng so bằng phần trăm, lượng trên người so bằng tấn/người, tỷ trọng điện so bằng điểm phần trăm. Cột thời gian cho biết từng hàng đang so với năm nào.
"""
        ),
        code(
            r"""
world = world_df.set_index('year')
y, e = LATEST_CO2_YEAR, LATEST_ELEC_YEAR
kpis = []
for area, series in [('Toàn cầu', world), ('Việt Nam', vn)]:
    now, then = series.loc[y], series.loc[y-10]
    kpis.extend([
        [area, 'Tổng CO₂', f'{y-10}–{y}', vi(now.co2, 1)+' Mt',
         vi(100*(now.co2 / then.co2 - 1), 1)+'%'],
        [area, 'CO₂/người', f'{y-10}–{y}', vi(now.co2_per_capita)+' tấn',
         vi(now.co2_per_capita - then.co2_per_capita)+' tấn']
    ])
electric = vn.renewables_share_elec
kpis.append(['Việt Nam','Điện tái tạo',f'2010–{e}',vi(electric[e])+'%',
             vi(electric[e] - electric[2010])+' điểm phần trăm'])
display(pd.DataFrame(kpis, columns=['Phạm vi','Chỉ tiêu','Giai đoạn','Cuối kỳ','Thay đổi']).set_index(['Phạm vi','Chỉ tiêu']))
"""
        ),
        md(
            r"""
Từ 2015 đến 2025, tổng CO₂ thế giới tăng khoảng 9,9% trong khi bình quân đầu người gần như đứng yên. Cùng kỳ, tổng CO₂ Việt Nam tăng khoảng 72,5%. Một nền kinh tế tăng nhanh từ mức xuất phát thấp vẫn có thể có CO₂/người dưới trung bình toàn cầu.

### 7.2. Q1 · Ai đứng đầu theo từng thước đo?
"""
        ),
        code(
            r"""
build_annual_vs_cumulative_comparison(clean_countries, year=LATEST_CO2_YEAR, top_n=10).show()
current = df.loc[df.year.eq(y)].set_index('country')
annual = current.co2.nlargest(2)
history = current.cumulative_co2.nlargest(2)
note(f"**Trong năm {y}**, {annual.index[0]} cao hơn {annual.index[1]} "
     f"{vi(annual.iloc[0]-annual.iloc[1],1)} Mt. **Tích lũy đến {y}**, "
     f"{history.index[0]} đứng đầu với {vi(history.iloc[0]/1000)} Gt. "
     "Tổng lịch sử lấy từ chuỗi OWID đã tích lũy trước khi lọc mẫu năm 1990.")
"""
        ),
        code(
            r"""
build_emitters_bump_chart(clean_countries, start_year=1990, end_year=LATEST_CO2_YEAR, top_n=10).show()
us_cn = df[df.iso_code.isin(['USA','CHN'])].pivot(index='year',columns='iso_code',values='co2')
first = us_cn.index[us_cn.CHN.gt(us_cn.USA)].min()
note(f"Trong cửa sổ từ 1990, **{first}** là năm đầu Trung Quốc vượt Mỹ về tổng CO₂. "
     "Biểu đồ dùng từng năm. Tam giác đánh dấu lúc vào và năm cuối trước khi rời Top 10. "
     "Đổi vị trí không cho biết độ lớn chênh lệch.")
"""
        ),
        md(
            r"""
### 7.3. Vị trí địa lý và giới hạn của thang màu

Mỗi vùng thể hiện một tỷ lệ hoặc giá trị trên đầu người. Diện tích quốc gia chỉ giúp định vị. Thang màu bão hòa ở phân vị 95 để giữ độ phân giải cho phần lớn quan sát. Dùng tooltip nếu cần phân biệt các nước trong đuôi trên.
"""
        ),
        code(
            r"""
build_global_choropleth(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita", focus_country=FOCUS_COUNTRY).show()
note(f"**{current.co2_per_capita.idxmax()}** có CO₂/người cao nhất mẫu năm {y} "
     f"({vi(current.co2_per_capita.max())} tấn/người). Nước này khác nước đứng đầu tổng lượng. "
     "Vùng thiếu dữ liệu không được tính là phát thải bằng 0.")
"""
        ),
        code(
            r"""
build_global_choropleth(clean_countries, year=LATEST_ELEC_YEAR, metric="renewables_share_elec", focus_country=FOCUS_COUNTRY).show()
elec = df.loc[df.year.eq(e),'renewables_share_elec'].dropna()
note(f"Trong {len(elec)} mã có số liệu điện năm {e}, trung vị là **{vi(elec.median())}%**. "
     f"Việt Nam đạt {vi(electric[e])}%. Tỷ lệ cao không cho biết sản lượng điện tuyệt đối lớn hay nhỏ.")
"""
        ),
        md(
            r"""
### 7.4. Sản xuất và tiêu dùng

Phát thải theo lãnh thổ ghi nhận nơi phát sinh CO₂. Hạch toán theo tiêu dùng cộng carbon hàm chứa trong nhập khẩu và trừ phần trong xuất khẩu. Đọc hai đường trong cùng một ô để xem kết luận có phụ thuộc ranh giới hạch toán hay không.
"""
        ),
        code(
            r"""
build_production_vs_consumption_co2(clean_countries).show()
delta = changes(df, start=1990, end=LATEST_GDP_YEAR)
us = delta.loc['United States']
note(f"**Mỹ, 1990–{LATEST_GDP_YEAR}.** CO₂ lãnh thổ thay đổi {vi(us.co2)}%, "
     f"còn CO₂ tiêu dùng thay đổi +{vi(us.consumption_co2)}%. "
     "Phần 9 kiểm tra thêm điều kiện GDP tăng trước khi kết luận về tách rời.")
"""
        ),
        md(
            r"""
## 8. Q2 · Việt Nam trong nhóm sáu nền kinh tế ASEAN

### 8.1. Tách mức đạt được khỏi tốc độ thay đổi

So sánh toàn cầu cho biết vị trí của Việt Nam. Trong khu vực, nước có tỷ trọng cao nhất có tăng nhanh nhất không?

Đồ thị dốc cho thấy hai mốc 2010 và 2024 ở các nền kinh tế có dân số cuối kỳ ít nhất 10 triệu người, kèm nước trọng tâm nếu đủ điều kiện. Điểm cuối cho biết tỷ trọng, còn chênh lệch hai đầu cho biết mức tăng. So sánh khu vực bên dưới dùng danh sách riêng, bao gồm Singapore.
"""
        ),
        code(
            r"""
build_renewables_slopegraph(clean_countries, start_year=2010, end_year=LATEST_ELEC_YEAR, top_n=5, focus_country=FOCUS_COUNTRY).show()
shares = df.pivot(index='country', columns='year', values='renewables_share_elec')[[2010,e]]
major = shares.loc[shares.index.isin(df.loc[df.year.eq(e) & df.population.ge(10_000_000),'country'])]
increase = major[e].sub(major[2010]).dropna()
note(f"{increase.idxmax()} tăng mạnh nhất trong nhóm đủ điều kiện, "
     f"**{vi(increase.max())} điểm phần trăm**. Đồ thị hai mốc chưa cho biết đường đi giữa hai năm.")
"""
        ),
        code(
            r"""
build_asean_small_multiples(clean_countries, metric="renewables_share_elec", start_year=2010, end_year=e).show()
region = shares.loc[ASEAN_COUNTRIES].copy()
region['Thay đổi (điểm phần trăm)'] = region[e] - region[2010]
region = region.sort_values(e, ascending=False)
display(region.rename(index=countries_vi).rename_axis('Quốc gia').round(3))
leader = region.iloc[:,2].idxmax()
note(f"**{region.index[0]} đứng đầu về tỷ trọng năm {e}** ({vi(region.iloc[0,1])}%). "
     f"**{leader} tăng nhiều nhất** ({vi(region.loc[leader].iloc[2])} điểm phần trăm). "
     f"Việt Nam tăng {vi(region.loc['Vietnam'].iloc[2])} điểm. "
     "Sáu nước được chọn để so sánh, không đại diện cho toàn ASEAN.")
"""
        ),
        md(
            r"""
### 8.2. Tỷ trọng tái tạo tăng, sản lượng điện hóa thạch có giảm?

Dùng cùng khoảng 2010–2024 để tách thay đổi về tỷ trọng điện khỏi biến động tổng phát thải. Các ô có chung trục tung để nhìn đúng chênh lệch về quy mô trên người.
"""
        ),
        code(
            r"""
build_asean_small_multiples(clean_countries, metric="co2_per_capita", start_year=2010, end_year=e).show()
note(f"CO₂/người Việt Nam tăng từ **{vi(vn.at[2010,'co2_per_capita'])}** lên "
     f"**{vi(vn.at[e,'co2_per_capita'])} tấn**. Như vậy, mức tăng tổng CO₂ đi cùng mức tăng trên người.")
"""
        ),
        code(
            r"""
build_fuel_and_electricity_mix(clean_countries, world_df, focus_country=FOCUS_COUNTRY, start_year=2010, end_year=e).show()
milestones = evidence.annual.loc[[2010, 2019, 2024]]
display(milestones[power.index].rename(columns={
    'electricity_generation':'Tổng điện (TWh)', 'renewables_electricity':'Tái tạo (TWh)',
    'fossil_electricity':'Hóa thạch (TWh)'}).rename_axis('Năm').round(2))
note(f"**Quy mô sản xuất** · Tổng điện tăng {vi(power.electricity_generation)} TWh. "
     f"Điện tái tạo tăng {vi(power.renewables_electricity)} TWh, điện hóa thạch tăng {vi(power.fossil_electricity)} TWh. "
     "Tỷ trọng hóa thạch giảm trong một hệ thống điện đang mở rộng. Sản lượng điện hóa thạch vẫn tăng.")
"""
        ),
        md(
            r"""
### 8.3. Nguồn nào đóng góp nhiều nhất vào mức tăng CO₂?

Đối chiếu lượng CO₂ theo nguồn trên toàn lãnh thổ, gồm cả hoạt động ngoài ngành điện. Mỗi bước là lượng năm 2024 trừ năm 2010. Chia chênh lệch từng nguồn cho thay đổi ròng để tính tỷ lệ đóng góp. Khi mẫu số bằng 0, tỷ lệ không xác định.
"""
        ),
        code(
            r"""
build_vietnam_waterfall(evidence).show()
display(evidence.breakdown.rename_axis('Nguồn').round(3))
note(f"CO₂ từ **than đá** tăng {vi(coal.iloc[0],3)} Mt trong tổng mức tăng {vi(net,3)} Mt, tương đương **{coal_share}**. "
     "Các nguồn có đóng góp âm bù một phần mức tăng. Cần dữ liệu theo ngành để tách phần của nhiệt điện than.")
if "Chưa phân bổ" in evidence.breakdown.index:
    note("Phần chưa phân bổ là chênh lệch giữa tổng thay đổi và năm nguồn quan sát được.")
"""
        ),
        md(
            r"""
### 8.4. Đổi năm gốc có thay đổi kết luận?

Cường độ điện đo khí nhà kính trong vòng đời sản xuất một kWh bằng CO₂ tương đương. CO₂ lãnh thổ chỉ tính CO₂ và bao quát nhiều ngành. Hai đại lượng khác cả phạm vi lẫn đơn vị.
"""
        ),
        code(
            r"""
build_vietnam_indicators(evidence).show()
cols = {'renewables_share_elec':'Điện tái tạo (%)', 'carbon_intensity_elec':'Cường độ điện (g CO₂e/kWh)',
        'co2':'CO₂ lãnh thổ (Mt)'}
display(milestones[list(cols)].rename(columns=cols).rename_axis('Năm').round(2))
for base, pct in evidence.intensity_change.items():
    change = milestones.co2.loc[2024] - milestones.co2.loc[base]
    direction = ("tăng " if pct >= 0 else "giảm ") + vi(abs(pct)) + "%" if pd.notna(pct) else "chưa xác định"
    note(f"**{base}–2024** · Cường độ điện {direction}. CO₂ lãnh thổ thay đổi {vi(change)} Mt.")
"""
        ),
        md(
            r"""
### 8.5. Việt Nam cần theo dõi thêm điều gì?

Theo dõi đồng thời tỷ trọng và sản lượng từng nguồn điện. Đối chiếu với cường độ điện theo cả hai mốc và kiểm kê than theo ngành. Phần tiếp theo phân tích mức tiêu thụ năng lượng trên một đơn vị GDP để đặt biến động này trong bối cảnh tăng trưởng kinh tế.

## 9. Q3 · Động lực tăng trưởng và phát thải

### 9.1. Kiểm tra phương trình Kaya

**CO₂ = dân số × GDP/người × năng lượng/GDP × CO₂/năng lượng.** Ba phép triệt tiêu đơn vị cho kết quả gram CO₂. Chia cho 10¹² để đổi sang Mt. Đồ thị đặt các chuỗi cùng mốc 1995 = 100, nên 120 nghĩa là cao hơn năm gốc 20%. Bốn nước được minh họa, còn kiểm tra số học dùng cả sáu nước chuẩn so sánh.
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
display(check.groupby('country').error_pct.agg(['count','min','max']).rename(
    columns={'count':'Số năm','min':'Sai lệch nhỏ nhất (%)','max':'Sai lệch lớn nhất (%)'}).round(4))
intensity = df.pivot(index='country',columns='year',values='energy_per_gdp')
note(f"**{len(check)} quan sát**, sai lệch tuyệt đối tương đối lớn nhất {vi(check.error_pct.abs().max(),4)}%. "
     f"Năm 2022, năng lượng/GDP của Đức bằng {vi(100*intensity.at['Germany',2022]/intensity.at['Germany',1995],1)}% "
     f"mức năm 1995, còn Việt Nam bằng {vi(100*intensity.at['Vietnam',2022]/intensity.at['Vietnam',1995],1)}%. "
     "Đồng nhất thức phân tách biến động về mặt kế toán, chưa xác định tác động nhân quả.")
"""
        ),
        md(
            r"""
### 9.2. Đường bình quân và phép thử tổng lượng

Trên đồ thị, dịch sang phải cho biết GDP/người tăng, đi xuống cho biết CO₂/người giảm. Để kết luận tách rời tuyệt đối cho cả nền kinh tế, kiểm tra đồng thời **tổng GDP thực tăng và tổng CO₂ giảm** trên cùng giai đoạn. Bảng dưới dùng phần trăm thay đổi từ 1990 đến 2022.
"""
        ),
        code(
            r"""
build_decoupling_trajectory(clean_countries, start_year=1990, end_year=LATEST_GDP_YEAR).show()
outcomes = delta.rename(columns={'gdp':'GDP (%)','co2':'Lãnh thổ (%)','consumption_co2':'Tiêu dùng (%)',
                                'decoupling_co2':'Đạt theo lãnh thổ','decoupling_consumption_co2':'Đạt theo tiêu dùng'})
for col in outcomes.columns[3:]:
    outcomes[col] = outcomes[col].map({True:'Có',False:'Không'}).fillna('Thiếu dữ liệu')
display(outcomes.rename(index=countries_vi).rename_axis('Quốc gia'))
both = delta.index[delta.decoupling_co2 & delta.decoupling_consumption_co2]
note(f"**{', '.join(both)}** đạt cả hai điều kiện hạch toán. "
     f"Mỹ tăng GDP {vi(us.gdp)}% nhưng chỉ đạt theo lãnh thổ. "
     "So sánh đầu và cuối kỳ không hàm ý mọi năm đều giảm.")
"""
        ),
        md(
            r"""
### 9.3. Tương quan giữa các nước và thay đổi trong một nước

LOESS ước lượng xu hướng cục bộ trên thang log. Dùng nó để đọc hình dạng quan hệ trong miền có dữ liệu. Hệ số Spearman đo mức đồng biến của thứ hạng và không yêu cầu đường xu hướng là đường thẳng.
"""
        ),
        code(
            r"""
build_decoupling_bubble_loess(clean_countries, year=LATEST_GDP_YEAR, focus_country=FOCUS_COUNTRY).show()
cross = df.loc[df.year.eq(LATEST_GDP_YEAR)]
pairs = cross[['gdp_per_capita','co2_per_capita']].dropna()
rho = pairs.corr(method='spearman').iloc[0,1]
note(f"**ρ = {vi(rho,3)} trên {len(pairs)} cặp**. Nước có GDP/người cao thường có CO₂/người cao hơn. "
     "Đây là so sánh giữa các nước năm 2022. Đức và Anh vẫn có thể tăng GDP và giảm CO₂ theo thời gian.")
"""
        ),
        md(
            r"""
### 9.4. Từ hồ sơ sáu chiều đến từng cặp chỉ tiêu

Kéo chọn một dải GDP/người trên trục song song, rồi xem các đường có hội tụ ở trục CO₂/người hay không. Việt Nam, Trung Quốc, Đức và Mỹ được tô đậm trên nền xám. Mỗi trục có đơn vị riêng. Độ dốc giữa hai trục không phải tốc độ thay đổi theo thời gian.
"""
        ),
        code(
            r"""
build_parallel_coordinates_multivariate(clean_countries, year=LATEST_GDP_YEAR).show()
profiles = df[df.year.eq(LATEST_GDP_YEAR) & df.country.isin(['Vietnam','China','Germany','United States'])]
profile_cols = {'gdp_per_capita':'GDP/người ($)', 'co2_per_capita':'CO₂/người (tấn)',
                'energy_per_capita':'kWh/người','fossil_share_elec':'Hóa thạch (%)',
                'renewables_share_elec':'Tái tạo (%)','carbon_intensity_elec':'g CO₂e/kWh'}
display(profiles.set_index('country')[list(profile_cols)].rename(index=countries_vi, columns=profile_cols).round(2))
note(f"Trong bốn nước năm {LATEST_GDP_YEAR}, {profiles.loc[profiles.co2_per_capita.idxmax(),'country']} có CO₂/người cao nhất "
     f"({vi(profiles.co2_per_capita.max())} tấn), Việt Nam ở mức {vi(vn.at[LATEST_GDP_YEAR,'co2_per_capita'])} tấn.")
"""
        ),
        md(
            r"""
Đồ thị song song chỉ giữ hồ sơ đầy đủ. Ma trận tiếp theo dùng các cặp quan sát hợp lệ và gom những biến có liên hệ mạnh theo trị tuyệt đối của hệ số. Đọc dấu và độ lớn trong từng ô. Hai ô gần nhau có thể tương quan trái chiều.
"""
        ),
        code(
            r"""
build_correlation_matrix_seriated(clean_countries, year=LATEST_GDP_YEAR).show()
valid = clean_countries.query('year == @LATEST_GDP_YEAR')[CORRELATION_COLUMNS].notna().astype(int)
counts = valid.T @ valid
labels = ['GDP/người','CO₂/người','NL/người','CO₂/NL','Điện tái tạo','Điện hóa thạch','Cường độ điện','CO₂ tiêu dùng']
names = dict(zip(['gdp_per_capita','co2_per_capita','energy_per_capita','co2_per_unit_energy',
                  'renewables_share_elec','fossil_share_elec','carbon_intensity_elec','consumption_co2_per_capita'],labels))
note("**Số cặp hợp lệ** · Các số trên đường chéo là số quan sát của từng biến.")
display(counts.rename(index=names, columns=names))
power = cross[['renewables_share_elec','carbon_intensity_elec']].dropna()
note(f"Giữa tỷ trọng điện tái tạo và cường độ carbon điện, **ρ = {vi(power.corr(method='spearman').iloc[0,1],3)}** "
     f"trên {len(power)} cặp. Các nguồn điện khác và cơ cấu nhiên liệu cũng có thể ảnh hưởng cường độ.")
"""
        ),
        md(
            r"""
## 10. Q4 · Khác biệt phát thải giữa các nhóm thu nhập

Mối liên hệ giữa GDP và CO₂/người gợi ra một câu hỏi về phân phối. Khoảng cách giữa các nhóm thu nhập có còn rõ khi xét cả các nước ở hai đầu phân phối?

### 10.1. Phân phối thay đổi thế nào khi đổi độ rộng cột?

Ba histogram giữ cùng miền 0–25 tấn/người và thay độ rộng cột. Miền này giúp quan sát vùng tập trung đông quốc gia. Các giá trị ngoài miền chỉ bị loại khỏi thí nghiệm độ rộng cột.
"""
        ),
        code(
            r"""
build_histogram_binwidth_sensitivity(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita").show()
note(f"Trong {len(pc)} quan sát, **{int((pc>25).sum())} mã vượt 25 tấn/người**. "
     "Khoảng 0,5 tấn làm rõ đỉnh gần 0 nhưng dễ tạo nhiều đỉnh nhỏ. "
     "Khoảng 5 tấn gom hầu hết phần thấp thành một cột. Đuôi phải vẫn hiện diện ở cả ba cách chia.")
"""
        ),
        code(
            r"""
build_distribution_violin_box(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita").show()
latest_slice = current.loc[current.income_group.isin(INCOME_GROUP_ORDER)].dropna(subset=['co2_per_capita'])
grouped = latest_slice.groupby('income_group').co2_per_capita
medians = grouped.median().reindex(INCOME_GROUP_ORDER)
note(f"**{len(latest_slice)} mã đủ điều kiện**. Trung vị nhóm cao là {vi(medians.iloc[0],3)} tấn/người, "
     f"nhóm thấp là {vi(medians.iloc[-1],3)}. "
     "Độ rộng violin mô tả mật độ, không biểu thị số nước. Xem cỡ mẫu bên dưới.")
"""
        ),
        md(
            r"""
### 10.2. Bất định của trung bình và trung vị

Biểu đồ dùng khoảng tin cậy theo phân phối t cho trung bình. Để kiểm tra độ ổn định khi số liệu lệch phải, lấy mẫu có hoàn lại trong mỗi nhóm 2.000 lần, giữ cỡ nhóm và dùng seed 42. Hai phân vị 2,5% và 97,5% tạo khoảng bootstrap theo phương pháp percentile [4].
"""
        ),
        code(
            r"""
fig_ci, _ = build_ci_error_bar_chart(clean_countries, year=LATEST_CO2_YEAR, metric="co2_per_capita")
fig_ci.show()


boot = bootstrap_group_ci(latest_slice, group_col='income_group', value_col='co2_per_capita',
                          n_boot=2000, seed=42).set_index('income_group').loc[INCOME_GROUP_ORDER]
summary = pd.DataFrame({'n':boot.n, 'Trung bình':boot['mean'].map(vi), 'Trung vị':boot['median'].map(vi)})
for key, label in [('mean','trung bình'),('median','trung vị')]:
    summary[f'CI 95% {label}'] = [f'[{vi(a)} – {vi(b)}]' for a,b in
                                    zip(boot[key+'_ci_low'], boot[key+'_ci_high'])]
display(summary.rename_axis('Nhóm thu nhập'))
note(f"Ở nhóm cao, trung bình vượt trung vị **{vi(boot.iloc[0]['mean'] - boot.iloc[0]['median'])} tấn/người**. "
     "Khoảng tin cậy phản ánh độ ổn định của ước lượng, không phải khoảng chứa 95% quốc gia.")
"""
        ),
        md(
            r"""
### 10.3. Kiểm định tổng thể và so sánh từng cặp

- **H₀** · Bốn nhóm có cùng phân phối CO₂/người. **H₁** · Ít nhất một nhóm có phân phối khác.
- Dùng Kruskal–Wallis với α = 0,05 vì dữ liệu lệch và có ngoại lai. Chỉ diễn giải như kiểm định vị trí nếu hình dạng phân phối tương tự [3].
- Khi bác bỏ H₀, so sánh sáu cặp bằng Mann–Whitney U hai phía. Bonferroni nhân p từng cặp với sáu và chặn tại 1. Hệ số rank-biserial dương nghĩa là giá trị của A có xu hướng lớn hơn B.
- Báo cáo ε² theo quy ước H/(n−1) để biểu diễn độ lớn khác biệt hạng. Đây không phải tỷ lệ CO₂ do thu nhập gây ra.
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

p_value = kw_res['kruskal_p']
decision = 'Bác bỏ H₀' if p_value < .05 else 'Chưa đủ bằng chứng bác bỏ H₀'
note(f"**{decision}** · H(3) = {vi(kw_res['kruskal_h'])}, p = {p_value:.2e}, "
     f"ε² = {vi(kw_res['epsilon_squared'],3)}.")
if p_value < .05:
    display(posthoc_df)
    significant = posthoc_df['p-value (Bonferroni)'].astype(float).lt(.05).sum()
    note(f"**{significant}/{len(posthoc_df)} cặp** còn khác biệt ở mức 5% sau hiệu chỉnh. "
         "Kết quả cho thấy phân hóa rõ về thứ hạng. Các nước có liên kết thương mại và mẫu "
         "không được chọn ngẫu nhiên, nên thận trọng khi suy rộng.")
"""
        ),
        md(
            r"""
## 11. Q5 · Kiểm tra dự báo đến 2035

Thứ hạng của các nước trong một năm không cho biết phát thải thế giới sẽ đi về đâu. Để đánh giá dự báo, hãy xem mô hình từng sai bao nhiêu khi chỉ được dùng dữ liệu quá khứ.

### 11.1. Thiết kế kiểm tra theo thời gian

Bắt đầu từ năm 2000 với tối thiểu 10 năm huấn luyện. Mỗi lượt mở rộng tập huấn luyện thêm một năm, dự báo trước 1, 3 và 6 năm khi còn quan sát kiểm tra [5]. Không trộn ngẫu nhiên dữ liệu quá khứ và tương lai.

| Mô hình | Giả định | Rủi ro khi ngoại suy |
|---|---|---|
| Giữ nguyên | Giá trị cuối là mốc dự báo | Bỏ qua xu hướng dài hạn |
| OLS tuyến tính | Tổng lượng thay đổi đều theo năm | Khó mô tả giai đoạn chững lại |
| OLS bậc hai | Tốc độ thay đổi có thể tăng hoặc giảm | Độ cong có thể chi phối dự báo xa |

MAE đo sai số tuyệt đối trung bình, RMSE phạt mạnh sai số lớn và MAPE biểu diễn sai số tương đối. Lấy trung bình MAE của ba kỳ hạn với trọng số bằng nhau. Nếu sai số nằm trong 1% của mức thấp nhất, ưu tiên mô hình đơn giản hơn.
"""
        ),
        code(
            r"""
fig_fc_comp, comp_table = build_forecast_comparison_and_residuals(
    world_df,
    fit_start_year=2000,
    horizon_years=10,
)
fig_fc_comp.show()

result = compare_forecast_models(world_df, fit_start_year=2000)
best = result[result['selected']]
table = comp_table.copy()
table['Chọn'] = table['Chọn'].map({True:'Có',False:'—'})
display(table.set_index('Mô hình').round(3))
validation = result['validation']
scores = validation.groupby('Mô hình')['MAE (Mt)'].mean()
gain = 100 * (1 - scores[best['label']] / scores[result['naive']['label']])
note(f"**{best['label']}** có MAE {vi(scores[best['label']],0)} Mt, "
     f"cải thiện {vi(gain,1)}% so với giữ nguyên. "
     "ACF(1) của phần dư bậc hai khoảng 0,378. Tự tương quan còn lại khiến khoảng dự báo OLS có thể quá hẹp.")
"""
        ),
        code(
            r"""
display(validation.pivot(index=['Kỳ hạn','Số lượt'], columns='Mô hình', values='MAE (Mt)').round(1))
by_horizon = validation.loc[validation.groupby('Kỳ hạn')['MAE (Mt)'].idxmin()]
note("**MAE thấp nhất theo kỳ hạn** · " + " · ".join(
    f"{h} năm → {model} ({vi(mae,0)} Mt)" for h, model, mae in
    by_horizon[['Kỳ hạn','Mô hình','MAE (Mt)']].values))
"""
        ),
        md(
            r"""
### 11.2. Dự báo và độ nhạy khi đổi năm bắt đầu

Đường World lấy trực tiếp từ OWID. Chuỗi nhóm cộng các mã được phân loại có cả CO₂ lẫn dân số. Độ phủ khác nhau nên tổng nhóm có thể khác World. Phần nét đứt và dải màu thể hiện dự báo toàn cầu từ 2026. PI dành cho quan sát tương lai, khác CI của trung bình ở phần 10.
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


projection = best['forecast_df'].set_index('year')
display((projection.loc[[2026,2030,2035]] / 1000).rename(columns={
    'forecast':'Dự báo (Gt)', 'pi_low':'PI 95% dưới (Gt)', 'pi_high':'PI 95% trên (Gt)'
}).rename_axis('Năm').round(2))
last = projection.loc[2035] / 1000
note(f"**Năm 2035** · {vi(last.forecast)} Gt, khoảng dự báo 95% từ {vi(last.pi_low)} đến "
     f"{vi(last.pi_high)} Gt. Mức năm 2025 ({vi(world.at[y,'co2']/1000)} Gt) "
     "nằm trong khoảng này. Chưa đủ cơ sở khẳng định tổng lượng sẽ giảm.")
"""
        ),
        code(
            r"""
trials = []
for start in (1995, 2000, 2005):
    trial = compare_forecast_models(world_df, fit_start_year=start)
    chosen = trial[trial['selected']]
    target = chosen['forecast_df'].set_index('year').loc[2035]
    trials.append([start, chosen['label'], target.forecast/1000, target.pi_low/1000, target.pi_high/1000])
sensitivity = pd.DataFrame(trials, columns=['Năm bắt đầu','Mô hình','2035 (Gt)','PI dưới (Gt)','PI trên (Gt)'])
display(sensitivity.set_index('Năm bắt đầu').round(2))
span = sensitivity['2035 (Gt)'].max() - sensitivity['2035 (Gt)'].min()
note(f"**Độ chênh giữa các dự báo trung tâm là {vi(span)} Gt.** "
     "Đổi năm bắt đầu sang 1995 hoặc 2005 làm mô hình giữ nguyên được chọn. "
     "Số lượt và giai đoạn kiểm tra cũng thay đổi, nên đây là kiểm tra độ nhạy của toàn quy trình.")
"""
        ),
        md(
            r"""
## 12. Đánh giá mức đáp ứng hai User Stories

| Vai trò | Nhiệm vụ có thể tái hiện | Bằng chứng | Mức đáp ứng |
|---|---|---|---|
| US1 | Phân biệt hiện tại với lịch sử | Hai xếp hạng và năm vượt ở 7.2 | Đạt trong mẫu |
| US1 | Chọn chỉ tiêu theo dõi cho Việt Nam | Bảng sáu nước và cơ cấu điện ở 8.1–8.2 | Đạt cho sáu nước được chọn |
| US1 | Đọc triển vọng dài hạn | Mốc trung tâm, dải PI và ba năm bắt đầu ở 11.2 | Một phần vì kỳ hạn kiểm tra dài nhất là sáu năm |
| US2 | Điều tra thiếu dữ liệu | Độ phủ, bản đồ nhiệt và thay đổi sau nội suy ở 3.3–3.4 | Đạt về mô tả, chưa xác định cơ chế thiếu |
| US2 | Kiểm tra tách rời tăng trưởng | Phép nhân Kaya, bảng tổng lượng và hai cách hạch toán ở 9.1–9.2 | Đạt về đối chiếu số học |
| US2 | Đánh giá chênh lệch nhóm và sai số | Cỡ mẫu, ε², kiểm định cặp, MAE và ACF ở 10–11 | Đạt trong phạm vi mô hình |
| US1 | Giải thích tỷ trọng và sản lượng | Bảng TWh và biểu đồ phân rã tại 8.2–8.3 | Đọc đúng hai chiều biến động và phạm vi than đá |
| US2 | Đổi mốc so sánh | Ba chuỗi ở 8.4 | Nêu đúng dấu thay đổi của cường độ điện theo hai mốc |

Đây là nghiệm thu theo chức năng. Chưa có thí nghiệm người dùng để đo thời gian tìm câu trả lời hoặc tỷ lệ hiểu đúng.

**Kịch bản thử với 3–5 người** · Mỗi người tự tìm nước dẫn đầu năm và tích lũy, so sánh sản lượng với tỷ trọng điện, giải thích đóng góp của than, tìm một vùng thiếu dữ liệu, đọc khoảng dự báo và đổi mốc so sánh. Ghi một dòng cho mỗi nhiệm vụ, tính tỷ lệ hoàn thành đúng sau khi thu thập. Không gợi ý trước đáp án.

| Mã người thử | Nhiệm vụ | Thời gian (giây) | Đúng / sai | Lỗi hiểu hoặc trở ngại |
|---|---|---|---|---|
| Chưa thu thập | — | — | — | — |

## 13. Kết luận và khuyến nghị

### Năm câu trả lời từ dữ liệu

1. **Q1 · Trách nhiệm hiện tại và lịch sử.** Trung Quốc dẫn đầu năm 2025 với khoảng 12,42 Gt, trong khi Mỹ dẫn đầu tích lũy với 439,34 Gt. Cần nêu rõ cửa sổ thời gian khi xếp hạng.
2. **Q2 · Việt Nam.** Việt Nam đứng đầu sáu nước về tỷ trọng tái tạo cuối kỳ. Malaysia tăng nhanh nhất. Cả điện tái tạo lẫn điện hóa thạch đều tăng sản lượng. Than đá đóng góp nhiều nhất vào mức tăng CO₂ toàn nền kinh tế. Cường độ điện giảm so với 2019 nhưng vẫn cao hơn 2010.
3. **Q3 · Tách rời.** Đức và Anh tăng GDP và giảm cả hai chỉ tiêu CO₂ trong 1990–2022. Mỹ giảm 1,25% theo lãnh thổ nhưng tăng 10,31% theo tiêu dùng.
4. **Q4 · Nhóm thu nhập.** Trên 204 mã có đủ dữ liệu năm 2025, trung vị nhóm cao khoảng 5,94 tấn/người so với 0,18 ở nhóm thấp. Khác biệt hạng lớn, nhưng phân nhóm không giải thích nguyên nhân.
5. **Q5 · Dự báo.** Mốc trung tâm năm 2035 đổi từ 36,83 lên khoảng 39,00 Gt khi thay cửa sổ huấn luyện. Nên trình bày kết quả bằng khoảng và kịch bản.

### Khuyến nghị cho Việt Nam

| Việc cần làm | Dữ liệu theo dõi | Tín hiệu cần điều tra |
|---|---|---|
| Theo dõi cơ cấu điện mỗi năm | Tỷ trọng, TWh từng nguồn và g CO₂e/kWh theo hai mốc 2010 và 2019 | Tỷ trọng tái tạo tăng nhưng cường độ carbon không giảm |
| Tách phát thải than theo ngành | CO₂ từ than trong điện, công nghiệp và các ngành khác | Than đóng góp lớn vào mức tăng ròng |
| Kiểm tra triển vọng | Khoảng dự báo và MAE theo kỳ hạn | Đổi năm huấn luyện làm đổi mô hình |
| Kiểm tra nhu cầu ngoài ngành điện | Tổng CO₂, CO₂/người và năng lượng/GDP | Cường độ điện giảm nhưng tổng phát thải tăng |
| Đối chiếu tác động thương mại | CO₂ lãnh thổ và tiêu dùng ở năm chung | Hai chuỗi đổi theo hướng ngược nhau |

**Giới hạn và hướng tiếp theo.** GDP dừng ở 2022, phân nhóm thu nhập cố định và dữ liệu thiếu không đều. Phân tích tiếp theo nên đối chiếu phân loại từng năm, đối chiếu sản lượng với nhu cầu điện và nhiên liệu theo ngành, kiểm tra ngoại suy dài hơn khi đủ quan sát, rồi thử hai luồng với người dùng thật.

## 14. Tài liệu và khả năng tái lập

### Dữ liệu

- Our World in Data. [CO₂ and Greenhouse Gas Emissions](https://github.com/owid/co2-data) và [Energy](https://github.com/owid/energy-data). Bản lưu dự án ngày 14/12/2026. Xem hai codebook trong `data/reference` để tra nhà cung cấp, đơn vị và phạm vi từng biến.
- World Bank. [Countries API](https://api.worldbank.org/v2/country?format=json&per_page=400). Trường incomeLevel của từng mã, giữ cố định theo bản lưu.

### Phương pháp

1. Knaflic, C. N. (2015). [Storytelling with Data](https://www.storytellingwithdata.com/books). Wiley. Áp dụng ở phần 4–6 về điểm nhấn và lược bỏ chi tiết thừa.
2. Chen, C., Härdle, W., & Unwin, A. (Eds.). (2008). [Handbook of Data Visualization](https://link.springer.com/book/10.1007/978-3-540-33037-0). Springer. Tham khảo về biểu đồ đa biến và phân phối ở phần 8–10.
3. SciPy. [Kruskal–Wallis](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.kruskal.html) và [Mann–Whitney U](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html). Kiểm định ở phần 10.3.
4. SciPy. [Bootstrap confidence intervals](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html). Phương pháp percentile ở phần 10.2 được triển khai bằng NumPy.
5. Hyndman, R. J., & Athanasopoulos, G. (2021). [Forecasting: Principles and Practice, 3rd ed.](https://otexts.com/fpp3/tscv.html). OTexts. Kiểm tra cuốn chiếu ở phần 11.
6. W3C. [Contrast minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) và [Non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html). Mốc kiểm tra tương phản ở phần 6.1.

### Tái lập

Dùng Python 3.14.6 và `requirements-lock.txt` theo README. Khởi động kernel ở thư mục dự án hoặc thư mục notebooks, sau đó chạy toàn bộ từ đầu. Bản lưu và mã kiểm tra nằm trong `data/manifest.json`. Các kết luận viết tay gắn với bản lưu này và cần rà lại nếu thay nguồn.
"""
        ),
    ]
    import re
    for cell in cells:
        if cell.cell_type == "markdown":
            cell.source = re.sub(r"^## (\d+)\.", lambda m:
                ("[↑ Mục lục](#contents)\n\n" if m[1] != "0" else "") +
                f'<a id="part-{m[1]}"></a>\n\n' + m[0], cell.source, flags=re.M)
    nb.cells = cells
    nbf.validate(nb)
    output.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(nb, output)
    print(f"Generated {len(cells)} cells in {output}")
    return nb


if __name__ == "__main__":
    build_notebook()
