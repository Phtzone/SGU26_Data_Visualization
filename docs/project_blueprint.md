# Khung Tài liệu Báo cáo Giữa kỳ & Cuối kỳ — Global Energy & CO₂ Transition (Bản Nâng cấp Chuyên sâu)

Tài liệu này tóm tắt cấu trúc chuẩn để đưa trực tiếp vào **Báo cáo & Slide Giữa kỳ** và **Báo cáo Cuối kỳ** theo đúng yêu cầu trong [Final Project.docx](file:///c:/Users/Phtzone/Downloads/GIt/SGU26_Data_Visualization/Final%20Project.docx).

---

## 1. Báo cáo Giữa kỳ

### 1.1 Bối cảnh, Dữ liệu & Quy trình
- **Lĩnh vực**: Năng lượng & Biến đổi khí hậu toàn cầu (Case Study trọng tâm: **Việt Nam & 6 nước ASEAN**).
- **Nguồn dữ liệu**: Our World in Data (`owid-co2-data.csv` & `owid-energy-data.csv`), gồm **56.269 dòng dữ liệu thô** (220+ quốc gia, 1900–2025), vượt xa mốc tối thiểu 1.000 dòng.
- **Phân loại đủ 5 nhóm biến**:
  - *Định danh (Nominal)*: `country`, nguồn nhiên liệu (`Coal, Oil, Gas, Cement`), nguồn điện (`Solar, Wind, Hydro, Nuclear, Fossil`).
  - *Thứ tự (Ordinal)*: `income_group` (`Low → Lower-middle → Upper-middle → High`).
  - *Tỉ lệ (Ratio)*: `co2`, `cumulative_co2`, `consumption_co2`, `co2_per_capita`, `gdp_per_capita`, `energy_per_gdp`, `co2_per_unit_energy`, `renewables_share_elec`, `carbon_intensity_elec`.
  - *Thời gian (Temporal)*: `year` (1950–2025 cho Missing Data EDA; 1990–2025 cho phân tích chính; 2026–2035 cho dự báo).
  - *Không gian (Spatial)*: `iso_code` (bản đồ Choropleth toàn cầu).

### 1.2 Hai User Stories
1. **User Story 1 (Cấp Quản lý / Hoạch định chính sách — Chiến lược)**:
   *"Là Chuyên gia hoạch định chính sách năng lượng, tôi muốn theo dõi trách nhiệm phát thải hiện tại vs lịch sử, bản đồ phân bố địa lý, hiệu ứng thương mại (sản xuất vs tiêu dùng), tốc độ chuyển dịch điện tái tạo của Việt Nam trong khu vực ASEAN và dự báo CO₂ đến 2035 để ưu tiên nguồn lực chuyển dịch xanh."*
2. **User Story 2 (Cấp Chuyên viên Phân tích Dữ liệu — Vận hành & Thống kê)**:
   *"Là Chuyên viên phân tích dữ liệu, tôi muốn phân rã động lực phát thải bằng phương trình Kaya Identity, khảo sát quỹ đạo tách rời tăng trưởng (Decoupling), kiểm định thống kê chênh lệch giữa 4 nhóm thu nhập (Kruskal-Wallis, Bootstrap 95% CI), so sánh mô hình dự báo (Backtest & Phần dư) và đánh giá cơ chế dữ liệu bị thiếu (MAR) để đảm bảo kết luận chính sách vững chắc về mặt thống kê."*

### 1.3 Nguyên lý Gestalt & Thuộc tính tiền chú ý áp dụng
- **Closure & Continuity**: Xóa khung viền, nền xám mặc định, bỏ trục dọc thừa ở Horizontal Bar Chart.
- **Enclosure**: Vùng tô nền tách biệt giai đoạn Dự báo (2025–2035) khỏi Thực tế.
- **Proximity & Similarity**: Direct Labeling cuối đường chuỗi thời gian & Bump Chart cùng màu với đường dữ liệu.
- **Preattentive Attributes (≤10% nhấn)**: Nền bối cảnh tông xám trung tính (`hsl(214, 15%, 76%)`), chỉ tô màu nhấn cho `Vietnam` và đối tượng trọng tâm.

---

## 2. Báo cáo Cuối kỳ

### 2.1 Hệ màu HSL & Kiểm chứng Tiếp cận 3 chiều
- Thiết kế hoàn toàn trên hệ màu **HSL** ([theme.py](file:///c:/Users/Phtzone/Downloads/GIt/SGU26_Data_Visualization/src/theme.py)): cặp đối lập an toàn mù màu **Xanh dương (`H=199–221°`) vs Cam cháy (`H=24°`)**, 4 nhóm thu nhập có độ sáng $L\%$ giảm đơn điệu (`70% → 56% → 46% → 34%`).
- **Kiểm chứng 3 chế độ thị giác** (*HSL Chuẩn | Mù màu Deuteranopia theo Viénot/Machado | In trắng đen Grayscale Rec. 709*) tích hợp cả trong Notebook lẫn công tắc trực tiếp trên Dashboard `app.py`.

### 2.2 Thống kê Chuyên sâu, Đa biến & Dự báo
- **Thí nghiệm độ nhạy `binwidth`** (3 Histogram chung trục X + KDE theo *Antony Unwin, Handbook II.2*).
- **Violin + Boxplot + Strip** (thang log, $\alpha$-blending, cỡ mẫu $n$) + **Bootstrap 95% CI (2.000 lần lặp)** cho Mean & Median.
- **Kiểm định phi tham số**: **Kruskal-Wallis H-test** ($p < 0.001$) + **Mann-Whitney U hậu kiểm hiệu chỉnh Bonferroni**.
- **Đa biến chuẩn Handbook**: **Kaya Identity 2×2 (Base = 100)**, **Connected Trajectory Decoupling (1990–2022)**, **Parallel Coordinates 6D**, và **Seriated Spearman Correlation Matrix**.
- **So sánh 2 mô hình Dự báo (OLS Linear vs Quadratic Trend)** kèm **Backtesting 6 năm (MAE/RMSE/MAPE)**, **Residual Diagnostics** và **95% Prediction Interval** đến 2035.

### 2.3 EDA Dữ liệu bị thiếu & Sản phẩm Tương tác
- **Missingness Matrix Heatmap (Seriation)** + **Horizontal Bar theo Nhóm thu nhập** phát hiện cơ chế thiếu **MAR**.
- **Kiểm định KS-test** xác nhận nội suy tuyến tính có giới hạn (`limit=2`) bảo toàn nguyên vẹn phân phối gốc ($p > 0.05$).
- **Hai sản phẩm bàn giao**: Notebook chính đã thực thi ([SGU26_Global_Energy_CO2_Visualization.ipynb](file:///c:/Users/Phtzone/Downloads/GIt/SGU26_Data_Visualization/notebooks/SGU26_Global_Energy_CO2_Visualization.ipynb)) + Dashboard BI tương tác kiểu Power BI ([app.py](file:///c:/Users/Phtzone/Downloads/GIt/SGU26_Data_Visualization/app.py)).
