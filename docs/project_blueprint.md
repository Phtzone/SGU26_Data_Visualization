# Khung Tài liệu Báo cáo Giữa kỳ & Cuối kỳ — Global Energy & CO₂ Transition

Tài liệu này tóm tắt cấu trúc chuẩn để đưa trực tiếp vào **Báo cáo & Slide Giữa kỳ** và **Báo cáo Cuối kỳ** theo yêu cầu trong [Final Project.docx](file:///c:/Users/Phtzone/Downloads/GIt/SGU26_Data_Visualization/Final%20Project.docx).

---

## 1. Báo cáo Giữa kỳ

### 1.1 Bối cảnh, Dữ liệu & Quy trình
- **Lĩnh vực**: Năng lượng & Biến đổi khí hậu toàn cầu.
- **Nguồn dữ liệu**: Our World in Data (`owid-co2-data.csv` & `owid-energy-data.csv`), gồm **56.269 dòng dữ liệu thô** (>200 quốc gia, 1900–2025).
- **Phân loại 5 nhóm biến**:
  - *Định danh (Nominal)*: `country`, nguồn năng lượng (Coal, Oil, Gas, Solar, Wind, Hydro, Nuclear).
  - *Thứ tự (Ordinal)*: `income_group` (`Low → Lower-middle → Upper-middle → High`).
  - *Tỉ lệ (Ratio)*: `co2`, `co2_per_capita`, `gdp_per_capita`, `renewables_share_elec`, `carbon_intensity_elec`.
  - *Thời gian (Temporal)*: `year` (1950–2025 cho Missing EDA; 1990–2025 cho phân tích chính; 2026–2035 cho dự báo).
  - *Không gian (Spatial)*: `iso_code` (bản đồ Choropleth toàn cầu).

### 1.2 Hai User Stories
1. **User Story 1 (Cấp Quản lý / Hoạch định chính sách — Chiến lược)**:
   *"Là Chuyên gia hoạch định chính sách năng lượng, tôi muốn theo dõi bản đồ phát thải CO₂ toàn cầu, thứ hạng các quốc gia phát thải lớn, tốc độ chuyển dịch điện tái tạo (2010–2024) và quỹ đạo dự báo phát thải đến năm 2035 kèm khoảng bất định 95% để xác định nhóm quốc gia đang đi đúng hướng và khu vực cần ưu tiên nguồn lực chuyển dịch xanh."*
2. **User Story 2 (Cấp Chuyên viên Phân tích Dữ liệu — Vận hành & Thống kê)**:
   *"Là Chuyên viên phân tích dữ liệu, tôi muốn kiểm tra cơ chế dữ liệu bị thiếu theo thập kỷ và nhóm thu nhập, phân phối phát thải bình quân đầu người, khoảng tin cậy 95% CI giữa các nhóm thu nhập và mối quan hệ GDP–CO₂ (Decoupling) để đánh giá độ tin cậy của kết luận chính sách và đề xuất phương án xử lý dữ liệu phù hợp."*

### 1.3 Nguyên lý Gestalt & Thuộc tính tiền chú ý áp dụng
- **Closure & Continuity**: Xóa viền khung ngoài, xóa nền xám mặc định, bỏ trục dọc thừa ở Horizontal Bar Chart.
- **Enclosure**: Vùng tô nền nhạt tách biệt giai đoạn Dự báo (2025–2035) khỏi dữ liệu Thực tế.
- **Proximity & Similarity**: Gắn nhãn trực tiếp (*Direct Labeling*) cuối đường chuỗi thời gian cùng màu với đường dữ liệu, bỏ legend rời.
- **Preattentive Attributes**: Đẩy dữ liệu bối cảnh về tông xám trung tính (`hsl(214, 15%, 76%)`), chỉ nhấn nổi (≤10%) cho quốc gia trọng tâm (`Vietnam`) và vị trí dẫn đầu.

---

## 2. Báo cáo Cuối kỳ

### 2.1 Hệ màu HSL & Kiểm chứng Tính tiếp cận
- Xây dựng hoàn toàn trên hệ màu **HSL** trong [theme.py](file:///c:/Users/Phtzone/Downloads/GIt/SGU26_Data_Visualization/src/theme.py).
- Cặp đối lập an toàn mù màu đỏ–xanh lá: **Xanh dương** (`hsl(199, 89%, 38%)`) vs **Cam cháy** (`hsl(24, 92%, 48%)`).
- 4 nhóm thu nhập có độ sáng $L$ giảm đơn điệu (`70% → 56% → 46% → 34%`), đã kiểm chứng bằng **Grayscale Audit (Rec. 709)** ngay trong notebook.

### 2.2 Thống kê, Phân phối & Bất định
- **Violin + Boxplot + Strip** (thang log, $\alpha = 0.45$, hiển thị cỡ mẫu $n$).
- **Dot Plot + 95% CI Error Bars** đặt cạnh **Median** để phát hiện độ lệch phải mạnh ở nhóm nước thu nhập cao.
- **Mô hình dự báo OLS + 95% Prediction Interval** đến năm 2035 kèm $R^2$ và RMSE.
- **Bubble Scatterplot + LOESS Smoother** (thang log–log) minh họa hiện tượng *Decoupling*.

### 2.3 EDA Dữ liệu bị thiếu & Đánh giá
- **Missingness Matrix Heatmap (Seriation)** theo *Thập kỷ × Chỉ số* và **Horizontal Bar** theo *Nhóm thu nhập* phát hiện cơ chế thiếu **MAR**.
- Xử lý minh bạch: thu hẹp cửa sổ phân tích `1990–2025` + nội suy tuyến tính có giới hạn (`limit=2`, `limit_area='inside'`), không bịa số liệu cho chuỗi thiếu dài hạn.
