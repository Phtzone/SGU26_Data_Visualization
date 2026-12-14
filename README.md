# SGU26 — Trực quan hóa Dữ liệu: Global Energy & CO₂ Transition (Our World in Data)

Đồ án học phần **Trực quan hóa Dữ liệu** phân tích chuyên sâu về phát thải CO₂ toàn cầu, chuyển dịch năng lượng tái tạo, phương trình **Kaya Identity**, **Decoupling**, **Case Study Việt Nam – ASEAN** và chất lượng dữ liệu khí hậu từ nguồn mở chính thống **Our World in Data (OWID)** (`owid-co2-data.csv` & `owid-energy-data.csv`, **56.269 dòng dữ liệu thô**, 220+ quốc gia, 1900–2025).

Thiết kế bám sát 100% yêu cầu trong [Final Project.docx](Final%20Project.docx) và kết hợp hai nền tảng học thuật:
- ***Storytelling with Data*** (Cole Nussbaumer Knaflic): *Big Idea*, *Declutter* & 6 nguyên lý Gestalt, thuộc tính tiền chú ý (*Preattentive Attributes*), hệ màu **HSL** kiểm chứng 3 chế độ thị giác (*HSL Chuẩn / Mù màu Deuteranopia / In trắng đen Grayscale*), *Action Titles* và cấu trúc kể chuyện 3 hồi.
- ***Handbook of Data Visualization*** (Chen, Härdle, Unwin): Độ nhạy `binwidth` (*Unwin II.2*), *Trellis / Small Multiples Common Scale*, *Parallel Coordinates 6D*, *Seriated Correlation & Missingness Matrix*, làm mượt **LOESS**, **Bootstrap 95% CI**, kiểm định phi tham số (*Kruskal-Wallis + Mann-Whitney U Bonferroni*) và so sánh 2 mô hình dự báo (*Backtesting + Residual Diagnostics + 95% PI*).

---

## Hai sản phẩm song hành

1. **File Đồ án Chính (Jupyter Notebook đã thực thi 8 phần, 26 biểu đồ Plotly tương tác — có mục EDA toàn diện ở Phần 2)**:
   `notebooks/SGU26_Global_Energy_CO2_Visualization.ipynb`
2. **Dashboard Điều hành Tương tác kiểu Power BI (Streamlit + Plotly — 5 Tabs gồm Tab 0: Khám phá Dữ liệu EDA)**:
   `app.py` — Có bộ lọc tương tác (*Slicers*), Linked Highlighting theo quốc gia, chuyển đổi tức thì 3 chế độ thị giác (*HSL / Mù màu Deuteranopia / Trắng đen*), và nút tải CSV sạch để mở trực tiếp trong **Power BI Desktop** khi cần.

---

## Cấu trúc dự án

```text
SGU26_Data_Visualization/
├── app.py                                            # Dashboard BI tương tác (Streamlit + Plotly)
├── notebooks/
│   └── SGU26_Global_Energy_CO2_Visualization.ipynb   # File đồ án chính (7 phần, 38 cells, ~24 biểu đồ)
├── src/
│   ├── data_pipeline.py                              # Tải, gộp, phân loại 5 nhóm biến & kiểm định KS-test
│   ├── eda_utils.py                                  # Kiểm toán chất lượng, thống kê mô tả & ngoại lai Tukey IQR
│   ├── stats_utils.py                                # Bootstrap 95% CI, Kruskal-Wallis, Backtest, LOESS, Seriation
│   ├── theme.py                                      # Hệ màu HSL, mô phỏng Deuteranopia & Grayscale Rec. 709
│   ├── charts.py                                     # Thư viện biểu đồ cốt lõi chuẩn SWD
│   └── charts_advanced.py                            # 12 biểu đồ OWID & đa biến nâng cao
├── scripts/
│   ├── fetch_owid_data.py                            # Tải trực tiếp CSV chính thống từ GitHub OWID
│   └── build_notebook.py                             # Sinh lại file notebook chuẩn nbformat v4
├── docs/
│   └── project_blueprint.md                          # Khung báo cáo Giữa kỳ & Cuối kỳ theo Final Project.docx
├── tests/
│   └── test_project.py                               # Bộ unit test tự động toàn diện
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

# 4. Mở Dashboard BI tương tác kiểu Power BI trên trình duyệt
streamlit run app.py

# 5. Hoặc mở File Đồ án Chính bằng VS Code / Jupyter
# notebooks/SGU26_Global_Energy_CO2_Visualization.ipynb
```
