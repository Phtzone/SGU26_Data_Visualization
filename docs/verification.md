# Kiểm tra notebook và dashboard

Từ thư mục gốc, chạy các lệnh trong [README](../README.md) để chuẩn bị dữ liệu. Dùng `python -m unittest discover -s tests -v` trong môi trường dự án.

| Phạm vi | Điều cần kiểm tra |
|---|---|
| Notebook | 77 ô, 41 ô mã đã thực thi, không có đầu ra lỗi, 30 biểu đồ Plotly. |
| HTML | Mở khi ngoại tuyến, kiểm tra hai bản đồ, 15 liên kết mục lục, Câu chuyện 5 phút, Phân tích chuyên sâu và đổi màu. Hình so sánh ba chế độ giữ nguyên để đối chiếu. |
| Câu chuyện | Mở ở Việt Nam 2010–2024, lần lượt qua đối chiếu thế giới và ASEAN, sản lượng, nguồn CO₂ và kết luận. Thử mở bằng chứng rồi quay lại đúng bước. Đối chiếu KPI với bảng số liệu. |
| Khám phá | Kiểm tra năm 1995, năm 2025, kỳ một năm, quốc gia thiếu dữ liệu, lưu lựa chọn khi chuyển chế độ và đặt lại bộ lọc. |
| Việt Nam | Sản lượng hóa thạch tăng 112,12 TWh. Năm nguồn cộng lại tăng 216,473 Mt CO₂. Cường độ điện năm 2024 cao hơn 2010 và thấp hơn 2019. |
| Thời gian | CO₂ đến 2025, điện đến 2024 theo độ phủ, GDP đến 2022. So sánh Việt Nam với thế giới và sáu nước ASEAN dùng cùng hai mốc 2010 và 2024 trong câu chuyện. |
| Hiển thị | Kiểm tra ở 1920 × 1080, 1366 × 768, 1024 × 768 và 480 × 880. Cuộn ngang trong hình nhiều ô trên màn hình hẹp. |
| Màu sắc | Dùng nhãn và ký hiệu để theo dõi thứ hạng. Đối chiếu màu dải dự báo, nét đứt và viền ô thông tin. |

Kiểm tra tự động và mô phỏng màu chưa đánh giá đầy đủ trải nghiệm với trình đọc màn hình hoặc người dùng thực tế.

## Xuất lại ảnh biểu đồ

Sau khi tạo HTML, dùng `python scripts/export_figures.py` trong môi trường có Playwright và Google Chrome. Công cụ này chỉ cần cho bước xuất PNG. Các ảnh 00–25 giữ mã đã dùng trong tài liệu. Ảnh 26 và 27 mở đầu câu chuyện. Ảnh 28 phân rã phát thải và ảnh 29 so sánh ba chỉ tiêu theo hai năm gốc.
