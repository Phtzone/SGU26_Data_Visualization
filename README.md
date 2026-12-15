# SGU26 · Chuyển dịch năng lượng và phát thải CO₂

**Điện sạch hơn có đi cùng CO₂ thấp hơn?** Tại Việt Nam, điện tái tạo tăng từ 31,20% lên 42,28% sản lượng điện trong 2010–2024. Cùng kỳ, tổng CO₂ theo lãnh thổ tăng từ 141 lên 357 triệu tấn. Cả sản lượng điện tái tạo và điện hóa thạch đều tăng. Trên toàn nền kinh tế, CO₂ từ than đá tăng 162,916 Mt, tương đương 75,3% mức tăng ròng. Xem mục 8.2–8.5 để đối chiếu sản lượng, đóng góp và hai năm gốc.

[Notebook tương tác offline](notebooks/SGU26_Global_Energy_CO2_Visualization.html) · [Mã notebook](notebooks/SGU26_Global_Energy_CO2_Visualization.ipynb) · [Kịch bản 5 phút](demo/README.md) · [25 câu phản biện](demo/QA.md)

## Cách đọc

Streamlit mở **Câu chuyện** Việt Nam 2010–2024. Bốn KPI so với 2010 và hai hình đầu dùng cùng khoảng thời gian. Tiếp tục với đối chiếu thế giới và sáu nước ASEAN, sản lượng điện tăng thêm, nguồn CO₂ và ba con số kết luận. Nút **Tìm hiểu sâu hơn** dẫn tới trang Khám phá liên quan. Chọn **Khám phá dữ liệu** để đổi quốc gia, năm, khoảng thời gian và Top N. Khi quay lại, ứng dụng giữ bộ lọc trong phiên. **Đặt lại bộ lọc** đưa về Việt Nam, năm 2024 và kỳ 2010–2024.

HTML mở ở **Câu chuyện 5 phút**. Chọn **Xem bằng chứng** để tới phần tương ứng hoặc **Phân tích chuyên sâu** để đọc đầy đủ. Nút **Câu chuyện 5 phút** đưa bạn về đúng hồi đang xem. Dùng **Thị giác** để đổi màu biểu đồ. Dùng mục lục để đến từng phần. Bộ lọc dữ liệu nằm trong Streamlit. Trên màn hình nhỏ có thể mở thanh bên và cuộn ngang bên trong các biểu đồ nhiều ô.

## Bàn giao

| Giai đoạn | Báo cáo | Trình chiếu |
|---|---|---|
| Giữa kỳ | [DOCX](reports/midterm/midterm.docx) · [PDF 15 trang](reports/midterm/midterm.pdf) | [PPTX](slides/midterm.pptx) · [PDF 12 slide](slides/midterm.pdf) |
| Cuối kỳ | [DOCX](reports/final/final.docx) · [PDF 33 trang](reports/final/final.pdf) | [PPTX](slides/final.pptx) · [PDF 16 slide](slides/final.pdf) |

- [Đề bài](Final%20Project.docx) và [ma trận đối chiếu](docs/project_blueprint.md).
- [Wireframe](docs/wireframe.pdf), [30 biểu đồ](docs/figures) và [ảnh demo](demo).
- [Từ điển](docs/dictionary.md) · [CSV](docs/dictionary.csv) · [Độ phủ theo nhóm và năm](docs/coverage.csv) · [Kiểm thử](docs/verification.md).
- [Power BI bổ trợ](powerbi/POWERBI_GUIDE.md) gồm sáu bảng CSV, theme JSON và DAX. Không cần Power BI để chạy dự án.

## Chạy nhanh trên Windows

Bản HTML mở trực tiếp bằng Chrome hoặc Edge sau khi tải về, có sẵn Plotly và bản đồ. Để chạy Streamlit, dùng Python 3.14.6 và PowerShell tại thư mục gốc. Lần cài thư viện cần mạng.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-lock.txt
.venv/Scripts/python -m src.data_quality --restore
.venv/Scripts/python -m unittest discover -s tests -v
.venv/Scripts/python -m streamlit run app.py
```

Lệnh restore giải nén hai CSV từ bản lưu và kiểm tra SHA-256. Nếu đã có CSV khác phiên bản, sao lưu riêng trước khi khôi phục. Dữ liệu tải thử từ scripts/fetch_owid_data.py nằm trong .tmp/latest-owid. Cập nhật nguồn cần tạo snapshot mới và đánh giá lại các kết luận.

## Tạo lại sản phẩm phân tích

```powershell
.venv/Scripts/python scripts/build_notebook.py
.venv/Scripts/python -m nbconvert --to notebook --execute --inplace notebooks/SGU26_Global_Energy_CO2_Visualization.ipynb --ExecutePreprocessor.timeout=180
.venv/Scripts/python scripts/export_html.py
.venv/Scripts/python scripts/export_powerbi_dataset.py
```

Notebook có 77 ô, gồm 41 ô mã và 36 ô Markdown, chia thành phần tóm tắt và 14 phần nội dung. Bản HTML có mục lục tương tác và 30 biểu đồ. Tệp sinh notebook là nguồn chỉnh sửa chính. Lệnh đầu ghi lại notebook chưa thực thi, cần chạy đủ các lệnh trước khi kiểm thử. Báo cáo và slide dùng nội dung đã biên tập cho bản lưu 14/12/2026, không tự cập nhật khi thay dữ liệu. Script xuất Word dùng python-docx và Pillow. Script PPTX dùng Node với @oai/artifact-tool. Các tệp Office và PDF đã có sẵn, không cần các công cụ xuất bản để chạy phân tích.

## Dữ liệu và cách đọc

[OWID CO₂](https://github.com/owid/co2-data) gồm 56.269 dòng, [OWID Energy](https://github.com/owid/energy-data) gồm 23.377 dòng. Mẫu phân tích có 8.028 dòng, 223 mã quốc gia và vùng lãnh thổ trong 1990–2025. Nguồn, đơn vị và nhà cung cấp từng biến nằm trong hai codebook tại data/reference. Xem [manifest](data/manifest.json).

- Phân nhóm theo [World Bank API](https://api.worldbank.org/v2/country?format=json&per_page=400) tại ngày lưu, áp dụng cùng tập thành viên cho lịch sử. Có 17 mã chưa phân nhóm. World là chuỗi riêng.
- Chọn năm theo độ phủ, CO₂ năm 2025, điện năm 2024 và GDP năm 2022. So sánh ASEAN chỉ gồm sáu nền kinh tế. Thay năm CO₂ không thay kỳ GDP.
- Dự báo 2026–2035 dựa trên chuỗi toàn cầu từ 2000. Kiểm tra cuốn chiếu 1, 3 và 6 năm. MAE bậc hai 1.216 Mt, giữ nguyên 1.315 Mt, tuyến tính 2.237 Mt. Thay năm bắt đầu có thể thay mô hình.
- Bảng EDA giữ riêng số liệu gốc và cờ nội suy. Kết quả KS trên hai mẫu chồng lấp chỉ dùng mô tả. Số liệu về trung bình quốc gia khác kết quả chia tổng lượng cho tổng dân số.

![Trang tổng quan](demo/overview-1366.png)
