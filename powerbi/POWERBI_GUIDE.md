# Hướng dẫn Dựng Dashboard Power BI Desktop (Global Energy & CO₂ Transition)

Thư mục `powerbi/` cung cấp đầy đủ bộ dữ liệu **Star Schema (UTF-8 BOM)** và **Theme JSON chuẩn HSL** để bạn dựng nhanh báo cáo Power BI Desktop hỗ trợ **02 User Stories** và mọi tiêu chí trong [Final Project.docx](../Final%20Project.docx).

---

## Bước 1 — Xuất / Cập nhật dữ liệu Star Schema

Chạy lệnh sau (đã có sẵn trong `powerbi/data/`):
```powershell
.\.venv\Scripts\python.exe scripts/export_powerbi_dataset.py
```

Bộ 6 bảng CSV xuất ra trong `powerbi/data/`:
1. `dim_country.csv` — Bảng chiều quốc gia (`iso_code`, `country`, `income_group`, `income_order`, `is_asean`, `is_decoupling_benchmark`)
2. `dim_year.csv` — Bảng chiều thời gian (`year`, `decade`, `is_forecast_period`)
3. `fact_country_emissions.csv` — Bảng sự kiện quốc gia 1990–2025 (CO₂, tích lũy, tiêu dùng, GDP, năng lượng, điện tái tạo)
4. `fact_income_forecast.csv` — Chuỗi thời gian 4 nhóm thu nhập + Toàn cầu + Dự báo mô hình được chọn 2026–2035 kèm `pi_low`, `pi_high`
5. `fact_missingness.csv` — Tỷ lệ dữ liệu bị thiếu (%) theo `decade × income_group × indicator` (từ dữ liệu thô 1950–2025)
6. `fact_group_ci_stats.csv` — Thống kê Trung bình, Trung vị & **Khoảng tin cậy 95% CI** (`ci_low`, `ci_high`) theo năm & nhóm thu nhập

---

## Bước 2 — Nạp Dữ liệu & Áp dụng Theme HSL

1. Mở **Power BI Desktop** → **Home → Get Data → Text/CSV** → nạp lần lượt 6 file trong `powerbi/data/` (Power BI tự nhận UTF-8 tiếng Việt có dấu).
2. Vào **View → Themes → Browse for themes** → chọn file `powerbi/owid_hsl_theme.json`.
   - Toàn bộ bảng màu an toàn mù màu (Xanh dương `#bd5200` vs Cam cháy `#EA580C`), font `Segoe UI`, nền xám nhạt `#F4F6F9` và card trắng bo góc sẽ tự động áp dụng.
3. Chọn bảng `dim_country` → chọn cột `income_group` → **Column tools → Sort by column → `income_order`** (để 4 nhóm thu nhập luôn xếp đúng thứ tự từ Cao → Thấp).

---

## Bước 3 — Nối Quan hệ (Model View — Star Schema)

Trong **Model View**, tạo 4 quan hệ `One-to-Many (1 → *)`:
- `dim_country[iso_code]` `1 → *` `fact_country_emissions[iso_code]`
- `dim_year[year]` `1 → *` `fact_country_emissions[year]`
- `dim_year[year]` `1 → *` `fact_income_forecast[year]`
- `dim_year[year]` `1 → *` `fact_group_ci_stats[year]`

---

## Bước 4 — Tạo bộ DAX Measures chuẩn (Copy & Paste)

Tạo một bảng trống tên `_Measures` (**Home → Enter data → đặt tên `_Measures`**), sau đó thêm các Measure sau:

```dax
Total CO2 (Mt) = SUM(fact_country_emissions[co2])

Avg CO2 per Capita = AVERAGE(fact_country_emissions[co2_per_capita])

Total Cumulative CO2 (Gt) =
VAR Y = MAX(dim_year[year])
RETURN CALCULATE(DIVIDE(SUM(fact_country_emissions[cumulative_co2]), 1000), dim_year[year] = Y)

Weighted CO2 per Capita =
VAR T = FILTER(fact_country_emissions, NOT ISBLANK(fact_country_emissions[co2]) && fact_country_emissions[population] > 0)
RETURN IF(HASONEVALUE(dim_year[year]), DIVIDE(1000000 * SUMX(T, fact_country_emissions[co2]), SUMX(T, fact_country_emissions[population])))

Avg Renewables Elec (%) = AVERAGE(fact_country_emissions[renewables_share_elec])

CO2 10Y Change (%) =
VAR CurrentYear = MAX(dim_year[year])
VAR CurrentCO2 = [Total CO2 (Mt)]
VAR PrevCO2 =
    CALCULATE(
        [Total CO2 (Mt)],
        REMOVEFILTERS(dim_year),
        dim_year[year] = CurrentYear - 10
    )
RETURN
    DIVIDE(CurrentCO2 - PrevCO2, PrevCO2)

Vietnam Highlight Color =
IF(SELECTEDVALUE(dim_country[country]) = "Vietnam", "#bd5200", "#94A3B8")

CI Mean CO2/Capita = AVERAGE(fact_group_ci_stats[mean])
CI Lower 95% = AVERAGE(fact_group_ci_stats[ci_low])
CI Upper 95% = AVERAGE(fact_group_ci_stats[ci_high])

Avg Missing Rate (%) = 100 * DIVIDE(SUM(fact_missingness[missing_count]), SUM(fact_missingness[total_rows]))
```

---

## Bước 5 — Dựng 3 Trang Báo cáo (Report View) theo 02 User Stories

### Trang 1: Chiến lược Toàn cầu & Việt Nam – ASEAN *(User Story 1)*
- **Hàng trên (Slicers + 4 KPI Cards)**:
  - Slicer `dim_year[year]` (Single/Between) & `dim_country[income_group]`.
  - 4 Card: `Total CO2 (Mt)`, `Avg CO2 per Capita`, `CO2 10Y Change (%)`, `Avg Renewables Elec (%)`.
- **Hàng giữa**:
  - Trái (60%): **Filled Map** — Location = `dim_country[iso_code]`, Color saturation = `Avg CO2 per Capita` (Conditional formatting dải cam nhạt → cam đậm).
  - Phải (40%): **Clustered Bar Chart** — Y = `dim_country[country]`, X = `Total CO2 (Mt)`, Top N = 10; bật **Conditional Formatting → Bars → Field value = `[Vietnam Highlight Color]`** để chỉ nhấn nổi màu xanh dương cho `Vietnam` trên nền xám!
- **Hàng dưới**:
  - **Line Chart (Small Multiples — 6 nước ASEAN)**: lọc `dim_country[is_asean] = TRUE`, X = `dim_year[year]`, Y = `Avg CO2 per Capita`, **Small multiples = `dim_country[country]`** (bật *Shared Y-axis* để đảm bảo Common Scale).

### Trang 2: Chuyển dịch Năng lượng, Thương mại & Dự báo 2035 *(User Story 1 & 2)*
- **Trên**: **Line Chart** từ `fact_income_forecast` — X = `dim_year[year]`, Y = `SUM(co2)`, Legend = `income_group`. Trong **Analytics Pane → Error bars**: chọn Upper bound = `MAX(pi_high)`, Lower bound = `MIN(pi_low)` và bật **Shade area** để vẽ dải **95% Prediction Interval** đến năm 2035!
- **Dưới trái**: **Scatter Chart (Decoupling)** — X = `AVERAGE(gdp_per_capita)` (Log scale), Y = `Avg CO2 per Capita` (Log scale), Size = `SUM(population)`, Legend = `dim_country[income_group]`, Values = `dim_country[country]`.
- **Dưới phải**: **Line Chart (Tỷ lệ từng nguồn điện Việt Nam)** — lọc `country = "Vietnam"`, X = `year`, Y = `fossil_share_elec`, `hydro_share_elec`, `solar_share_elec`, `wind_share_elec`.

### Trang 3: Thống kê 95% CI & EDA Dữ liệu bị thiếu *(User Story 2 — Mục 2.2 & 2.3)*
- **Trái**: **Clustered Bar Chart + Error Bars 95% CI** — Y = `fact_group_ci_stats[income_group]`, X = `[CI Mean CO2/Capita]`. Trong **Analytics Pane → Error bars**: gán Upper = `[CI Upper 95%]`, Lower = `[CI Lower 95%]` (kèm biểu đồ phụ hiển thị `AVERAGE(median)` để so sánh độ lệch phân phối).
- **Phải**: **Matrix Heatmap (Missing Data EDA)** từ `fact_missingness` — Rows = `decade`, Columns = `indicator_vi`, Values = `[Avg Missing Rate (%)]`. Bật **Cell elements → Background color** theo thang màu đơn sắc `#FFF7ED` (0%) → `#EA580C` (100%) để tái hiện chuẩn *Matrix Visualization*.
- **Dưới**: **Clustered Bar Chart** — Y = `fact_missingness[income_group]`, X = `[Avg Missing Rate (%)]` (lọc `decade >= "1990s"`) chứng minh cơ chế thiếu **MAR**.

## Đối soát
Chọn một năm khi đọc KPI. Avg Renewables Elec là trung bình tỷ lệ các nước, đơn vị 0–100. Không cộng các phần trăm. Dùng cả năm và nhóm làm bộ lọc cho CI. Chuỗi World đã gồm các quốc gia nên luôn lọc riêng và phân tách Actual với Forecast qua series_type. Phân nhóm cố định theo bảng World Bank ngày 14/12/2026. Tổng nhóm có thể khác World do độ phủ. Dữ liệu 2025 là thực tế, dự báo bắt đầu 2026.
