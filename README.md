# SGU26 — Trực quan hóa Dữ liệu: Global Energy & CO₂ Transition (Our World in Data)

Đồ án học phần **Trực quan hóa Dữ liệu** phân tích xu hướng phát thải CO₂ toàn cầu, tốc độ chuyển dịch sang năng lượng tái tạo và chất lượng dữ liệu khí hậu từ nguồn mở chính thống **Our World in Data (OWID)** (`owid-co2-data.csv` & `owid-energy-data.csv`, >56.000 dòng dữ liệu thô, 200+ quốc gia, 1900–2025).

Thiết kế trực quan hóa tuân thủ hai nền tảng chuẩn mực:
- ***Storytelling with Data*** (Cole Nussbaumer Knaflic): Ngữ cảnh (*Who–What–How*), *Big Idea*, loại bỏ nhiễu (*Declutter* & 6 nguyên lý Gestalt), thuộc tính tiền chú ý (*Preattentive Attributes*), hệ màu **HSL** an toàn mù màu & in trắng đen, *Action Titles* và cấu trúc kể chuyện 3 hồi.
- ***Handbook of Data Visualization*** (Chen, Härdle, Unwin): Thiết kế chuẩn thống kê (*Scales*, *Effect Ordering / Seriation*), phân phối + cỡ mẫu $n$, khoảng tin cậy **95% CI**, dự báo **95% Prediction Interval**, đường mượt **LOESS**, và *Matrix Visualization* cho dữ liệu bị thiếu.

---

## Cấu trúc dự án

```text
SGU26_Data_Visualization/
├── notebooks/
│   └── SGU26_Global_Energy_CO2_Visualization.ipynb   # File đồ án chính (đã chạy & nhúng sẵn biểu đồ)
├── src/
│   ├── data_pipeline.py                              # Tải, gộp, phân loại 5 nhóm biến & xử lý missing data
│   ├── stats_utils.py                                # Tính 95% CI, Forecast 95% PI, LOESS, Missingness Matrix
│   ├── theme.py                                      # Hệ màu HSL, Grayscale Audit & layout chuẩn SWD
│   └── charts.py                                     # Thư viện 9 biểu đồ Plotly tương tác
├── scripts/
│   ├── fetch_owid_data.py                            # Tải trực tiếp CSV chính thống từ GitHub OWID
│   └── build_notebook.py                             # Sinh lại file notebook chuẩn nbformat v4
├── docs/
│   └── project_blueprint.md                          # Khung báo cáo Giữa kỳ & Cuối kỳ theo Final Project.docx
├── tests/
│   └── test_project.py                               # Bộ unit test tự động cho pipeline, thống kê & biểu đồ
├── Final Project.docx                                # Đề bài & tiêu chí chấm điểm của giảng viên
└── requirements.txt
```

---

## Hướng dẫn cài đặt & chạy nhanh

```powershell
# 1. Tạo môi trường ảo và cài thư viện
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Tải dữ liệu thật từ Our World in Data (tự động lưu vào data/raw/)
python scripts/fetch_owid_data.py

# 3. Chạy kiểm thử tự động
python -m unittest discover -s tests -v

# 4. Mở file đồ án chính bằng Jupyter / VS Code
# notebooks/SGU26_Global_Energy_CO2_Visualization.ipynb
```

---

## Đối chiếu nhanh với `Final Project.docx`

- **Mục 1.1 (Bối cảnh & Dữ liệu)**: 56.269 dòng thô (vượt chuẩn ≥ 1.000 dòng), phân loại đủ 5 thang đo (*Nominal, Ordinal, Ratio, Temporal, Spatial*).
- **Mục 1.2 (02 User Stories)**: *US1 — Hoạch định chính sách năng lượng (Chiến lược)* vs *US2 — Chuyên viên phân tích dữ liệu (Thống kê & EDA)*.
- **Mục 1.3 (Biểu đồ & Wireframe)**: Bảng ánh xạ biểu đồ ↔ Gestalt ↔ Preattentive Attributes + Wireframe bố cục theo mắt đọc chữ Z.
- **Mục 2.1 (Tối ưu thiết kế & Màu HSL)**: Minh họa trực tiếp *Before vs After Declutter Makeover*, bảng màu **HSL** an toàn mù màu và kiểm chứng **Grayscale Audit** cho in trắng đen.
- **Mục 2.2 (Thống kê & Biến thiên)**: Violin + Boxplot + Strip (thang log, kèm $n$), Dot Plot **95% CI** vs Median, Dự báo 2025–2035 kèm **95% Prediction Interval**, và Bubble Scatterplot + **LOESS**.
- **Mục 2.3 (EDA nâng cao)**: Missingness Matrix Heatmap (Seriation), tỷ lệ thiếu theo nhóm thu nhập (MAR), báo cáo Trước/Sau nội suy có giới hạn (`limit=2`), chuỗi thời gian, bản đồ Choropleth toàn cầu và đánh giá mức độ đáp ứng 02 User Stories.
