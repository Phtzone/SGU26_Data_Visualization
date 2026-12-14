from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import json
import numpy as np
import pandas as pd
from scipy import stats

from src.theme import INCOME_GROUP_ORDER

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"

ASEAN_COUNTRIES: list[str] = [
    "Vietnam",
    "Thailand",
    "Indonesia",
    "Malaysia",
    "Philippines",
    "Singapore",
]

DECOUPLING_BENCHMARKS: list[str] = [
    "United States",
    "Germany",
    "United Kingdom",
    "China",
    "India",
    "Vietnam",
]

CO2_COLUMNS = [
    "country",
    "year",
    "iso_code",
    "population",
    "gdp",
    "co2",
    "co2_per_capita",
    "co2_per_gdp",
    "co2_per_unit_energy",
    "consumption_co2",
    "consumption_co2_per_capita",
    "coal_co2",
    "oil_co2",
    "gas_co2",
    "cement_co2",
    "flaring_co2",
    "share_global_co2",
    "cumulative_co2",
    "energy_per_gdp",
]

ENERGY_COLUMNS = [
    "electricity_generation", "renewables_electricity", "fossil_electricity",
    "country",
    "year",
    "iso_code",
    "primary_energy_consumption",
    "energy_per_capita",
    "renewables_share_energy",
    "renewables_share_elec",
    "fossil_share_energy",
    "fossil_share_elec",
    "coal_share_elec",
    "gas_share_elec",
    "oil_share_elec",
    "solar_share_elec",
    "wind_share_elec",
    "hydro_share_elec",
    "nuclear_share_elec",
    "carbon_intensity_elec",
]

MISSING_EDA_COLUMNS = [
    "co2",
    "co2_per_capita",
    "consumption_co2",
    "gdp",
    "population",
    "primary_energy_consumption",
    "renewables_share_energy",
    "renewables_share_elec",
    "fossil_share_elec",
    "carbon_intensity_elec",
]

CORRELATION_COLUMNS = [
    "gdp_per_capita",
    "co2_per_capita",
    "energy_per_capita",
    "co2_per_unit_energy",
    "renewables_share_elec",
    "fossil_share_elec",
    "carbon_intensity_elec",
    "consumption_co2_per_capita",
]

COLUMN_LABELS_VI: dict[str, str] = {
    "co2": "Tổng phát thải CO₂ (Mt)",
    "cumulative_co2": "CO₂ tích lũy lịch sử (Mt)",
    "consumption_co2": "CO₂ theo tiêu dùng (Mt)",
    "consumption_co2_per_capita": "CO₂ tiêu dùng/người (tấn)",
    "co2_per_capita": "CO₂ bình quân đầu người (tấn/người)",
    "co2_per_unit_energy": "Cường độ carbon năng lượng (gCO₂/kWh)",
    "energy_per_gdp": "Cường độ năng lượng GDP (kWh/$)",
    "gdp": "GDP (USD chuẩn hóa)",
    "gdp_per_capita": "GDP bình quân đầu người (USD)",
    "population": "Dân số",
    "primary_energy_consumption": "Tiêu thụ năng lượng sơ cấp (TWh)",
    "energy_per_capita": "Năng lượng/người (kWh)",
    "renewables_share_energy": "Tỷ trọng năng lượng tái tạo (%)",
    "renewables_share_elec": "Tỷ trọng điện tái tạo (%)",
    "fossil_share_elec": "Tỷ trọng điện hóa thạch (%)",
    "carbon_intensity_elec": "Cường độ carbon điện (g CO₂e/kWh)",
}

OWID_INCOME_ENTITIES: dict[str, str] = {
    "High-income countries": "Thu nhập cao (High)",
    "Upper-middle-income countries": "Trung bình cao (Upper-middle)",
    "Lower-middle-income countries": "Trung bình thấp (Lower-middle)",
    "Low-income countries": "Thu nhập thấp (Low)",
}

DATA_DICTIONARY: list[dict[str, str]] = [
    {"Biến / Trường": "electricity_generation", "Loại biến": "Tỉ lệ", "Đơn vị / Miền giá trị": "TWh", "Ý nghĩa phân tích": "Tổng sản lượng điện"},
    {"Biến / Trường": "renewables_electricity", "Loại biến": "Tỉ lệ", "Đơn vị / Miền giá trị": "TWh", "Ý nghĩa phân tích": "Sản lượng điện tái tạo"},
    {"Biến / Trường": "fossil_electricity", "Loại biến": "Tỉ lệ", "Đơn vị / Miền giá trị": "TWh", "Ý nghĩa phân tích": "Sản lượng điện hóa thạch"},
    {"Biến / Trường": "country", "Loại biến": "Định danh (Nominal)", "Đơn vị / Miền giá trị": "220+ quốc gia", "Ý nghĩa phân tích": "Định danh thực thể quốc gia"},
    {"Biến / Trường": "iso_code", "Loại biến": "Không gian (Spatial)", "Đơn vị / Miền giá trị": "Mã ISO-3 (VNM, USA, CHN...)", "Ý nghĩa phân tích": "Ánh xạ bản đồ địa lý toàn cầu (Choropleth)"},
    {"Biến / Trường": "income_group", "Loại biến": "Thứ tự (Ordinal)", "Đơn vị / Miền giá trị": "Low → Lower-middle → Upper-middle → High", "Ý nghĩa phân tích": "Phân tầng phát triển kinh tế (4 bậc)"},
    {"Biến / Trường": "year", "Loại biến": "Thời gian (Temporal)", "Đơn vị / Miền giá trị": "1900 – 2025 (phân tích sâu 1990 – 2025)", "Ý nghĩa phân tích": "Trục chuỗi thời gian, Kaya Identity & dự báo 2035"},
    {"Biến / Trường": "co2 / cumulative_co2", "Loại biến": "Tỉ lệ (Ratio)", "Đơn vị / Miền giá trị": "Triệu tấn CO₂ (Mt)", "Ý nghĩa phân tích": "So sánh trách nhiệm hiện tại vs tích lũy lịch sử"},
    {"Biến / Trường": "consumption_co2", "Loại biến": "Tỉ lệ (Ratio)", "Đơn vị / Miền giá trị": "Triệu tấn CO₂ (Mt)", "Ý nghĩa phân tích": "Phát thải điều chỉnh thương mại (xuất/nhập khẩu)"},
    {"Biến / Trường": "co2_per_capita", "Loại biến": "Tỉ lệ (Ratio)", "Đơn vị / Miền giá trị": "Tấn CO₂ / người", "Ý nghĩa phân tích": "Đo lường công bằng phát thải bình quân"},
    {"Biến / Trường": "gdp_per_capita", "Loại biến": "Tỉ lệ (Ratio)", "Đơn vị / Miền giá trị": "USD quốc tế / người", "Ý nghĩa phân tích": "Phân tích tách rời tăng trưởng (Decoupling)"},
    {"Biến / Trường": "energy_per_gdp & co2_per_unit_energy", "Loại biến": "Tỉ lệ (Ratio)", "Đơn vị / Miền giá trị": "kWh/$ & gCO₂/kWh", "Ý nghĩa phân tích": "2 đòn bẩy cốt lõi trong phương trình Kaya Identity"},
    {"Biến / Trường": "renewables_share_elec", "Loại biến": "Tỉ lệ (Ratio)", "Đơn vị / Miền giá trị": "% sản lượng điện (0–100%)", "Ý nghĩa phân tích": "Tốc độ chuyển dịch năng lượng sạch"},
    {"Biến / Trường": "carbon_intensity_elec", "Loại biến": "Tỉ lệ (Ratio)", "Đơn vị / Miền giá trị": "g CO₂e/kWh", "Ý nghĩa phân tích": "Cường độ phát thải vòng đời của điện"},
]


@dataclass
class OWIDDatasetBundle:
    raw_full_row_count: int
    raw_countries: pd.DataFrame
    clean_countries: pd.DataFrame
    income_aggregates: pd.DataFrame
    world_series: pd.DataFrame
    imputation_report: pd.DataFrame
    owid_aggregates: pd.DataFrame
    coverage: pd.DataFrame


def _read_selected_csv(path: Path, desired_columns: list[str]) -> pd.DataFrame:
    header = pd.read_csv(path, nrows=0).columns.tolist()
    cols = [c for c in desired_columns if c in header]
    return pd.read_csv(path, usecols=cols, low_memory=False)


def income_lookup():
    source = PROJECT_ROOT / "data/reference/worldbank.json"
    records = json.loads(source.read_bytes())[1]
    labels = dict(zip(["HIC", "UMC", "LMC", "LIC"], INCOME_GROUP_ORDER))
    return {item["id"]: labels[item["incomeLevel"]["id"]] for item in records
            if item["region"]["id"] != "NA" and item["incomeLevel"]["id"] in labels}


def fill_short_gaps(values, blocks):
    """Interpolate only complete interior gaps in consecutive country-year blocks."""
    previous = values.groupby(blocks).ffill(limit=2)
    following = values.groupby(blocks).bfill(limit=2)
    groups = [blocks, values.notna().cumsum()]
    gap = values.isna().groupby(groups)
    length = gap.transform("sum")
    estimate = previous + (following - previous) * gap.cumsum() / (length + 1)
    return values.mask(values.isna() & (length <= 2), estimate)


def _add_decade_label(years: pd.Series) -> pd.Series:
    decade_start = (years.astype(int) // 10) * 10
    return decade_start.astype(str) + "s"


def latest_complete_year(df: pd.DataFrame, col: str, min_countries: int = 120) -> int:
    counts = df.dropna(subset=[col]).groupby("year")["iso_code"].nunique()
    if counts.empty:
        return int(df["year"].max())
    valid = counts[counts >= min_countries]
    return int(valid.index.max()) if not valid.empty else int(counts.index.max())


def build_owid_bundle(
    raw_dir: Path = RAW_DATA_DIR,
    *,
    analysis_start_year: int = 1990,
) -> OWIDDatasetBundle:
    co2_path = raw_dir / "owid-co2-data.csv"
    energy_path = raw_dir / "owid-energy-data.csv"
    if not co2_path.exists() or not energy_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy dữ liệu OWID tại {raw_dir}. "
            "Hãy chạy: python -m src.data_quality --restore"
        )

    if raw_dir.resolve() == RAW_DATA_DIR.resolve():
        from src.data_quality import verify_snapshot
        verify_snapshot()
    co2_df = _read_selected_csv(co2_path, CO2_COLUMNS)
    energy_df = _read_selected_csv(energy_path, ENERGY_COLUMNS)

    raw_full_row_count = len(co2_df)

    energy_extra_cols = [c for c in energy_df.columns if c not in ("country", "year", "iso_code")]
    merged = co2_df.merge(
        energy_df[["country", "year"] + energy_extra_cols],
        on=["country", "year"],
        how="left", validate="one_to_one",
    )

    merged["gdp_per_capita"] = np.where(
        (merged["gdp"].notna()) & (merged["population"].notna()) & (merged["population"] > 0),
        merged["gdp"] / merged["population"],
        np.nan,
    )
    merged["decade"] = _add_decade_label(merged["year"])

    income_agg = merged[merged["country"].isin(OWID_INCOME_ENTITIES.keys())].copy()
    income_agg["income_group"] = income_agg["country"].map(OWID_INCOME_ENTITIES)
    income_agg = income_agg.sort_values(["income_group", "year"]).reset_index(drop=True)

    world_series = merged[merged["country"] == "World"].sort_values("year").reset_index(drop=True)

    iso_str = merged["iso_code"].fillna("").astype(str)
    is_real_country = iso_str.str.match(r"^[A-Z]{3}$")
    raw_countries = merged[is_real_country & (merged["year"] >= 1950)].copy()
    raw_countries["income_group"] = raw_countries["iso_code"].map(income_lookup()).fillna("Chưa phân loại")
    raw_countries = raw_countries.sort_values(["country", "year"]).reset_index(drop=True)

    clean_countries = raw_countries[raw_countries["year"] >= analysis_start_year].copy()
    if raw_countries.duplicated(["iso_code", "year"]).any():
        raise ValueError("Trùng khóa ISO và năm")
    impute_cols = [
        "co2",
        "co2_per_capita",
        "consumption_co2",
        "gdp",
        "gdp_per_capita",
        "primary_energy_consumption",
        "renewables_share_energy",
        "renewables_share_elec",
        "fossil_share_elec",
        "carbon_intensity_elec",
    ]
    imputation_rows: list[dict[str, Any]] = []
    blocks = clean_countries.groupby("iso_code").year.diff().ne(1).cumsum()
    for col in impute_cols:
        if col not in clean_countries.columns:
            continue
        before_series = clean_countries[col].dropna()
        missing_before = int(clean_countries[col].isna().sum())
        total_rows = len(clean_countries)
        clean_countries[col] = fill_short_gaps(clean_countries[col], blocks)
        after_series = clean_countries[col].dropna()
        missing_after = int(clean_countries[col].isna().sum())
        filled = missing_before - missing_after
        clean_countries[col + "_imputed"] = clean_countries[col].notna() & raw_countries.loc[clean_countries.index, col].isna()
        ks_p = (
            float(stats.ks_2samp(before_series, after_series).pvalue)
            if len(before_series) > 5 and len(after_series) > 5
            else 1.0
        )
        imputation_rows.append(
            {
                "Chỉ số": COLUMN_LABELS_VI.get(col, col),
                "Tên cột": col,
                "Thiếu trước (%)": round(missing_before / total_rows * 100.0, 2) if total_rows else 0.0,
                "Thiếu sau (%)": round(missing_after / total_rows * 100.0, 2) if total_rows else 0.0,
                "Số ô khôi phục": filled,
                "KS-test p-value": round(ks_p, 4),
                "KS D": stats.ks_2samp(before_series, after_series).statistic if len(before_series) else np.nan,
                "Nội suy (%)": 100 * filled / total_rows if total_rows else 0,
                **{f"{name} {stage}": value for stage, values in [("trước", before_series), ("sau", after_series)]
                   for name, value in values.describe().items()},
                "Ghi chú": "Mẫu chồng lấp, chỉ mô tả" if filled else "Không thay đổi",
            }
        )

    imputation_report = pd.DataFrame(imputation_rows)

    keys = ["income_group", "year"]
    classified = clean_countries[clean_countries.income_group.isin(INCOME_GROUP_ORDER)]
    grouped = classified.dropna(subset=["co2", "population"]).groupby(keys)
    totals = grouped[["co2", "population"]].sum(min_count=1).reset_index()
    totals["co2_per_capita"] = totals.co2 * 1e6 / totals.population.where(totals.population > 0)
    coverage = clean_countries.groupby(keys)[impute_cols].count()
    coverage["n"] = clean_countries.groupby(keys).size()
    return OWIDDatasetBundle(
        raw_full_row_count=raw_full_row_count,
        raw_countries=raw_countries,
        clean_countries=clean_countries,
        income_aggregates=totals, owid_aggregates=income_agg, coverage=coverage.reset_index(),
        world_series=world_series,
        imputation_report=imputation_report,
    )


def save_processed_bundle(bundle: OWIDDatasetBundle, out_dir: Path = PROCESSED_DATA_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    bundle.raw_countries.to_parquet(out_dir / "raw_countries.parquet", index=False)
    bundle.clean_countries.to_parquet(out_dir / "clean_countries.parquet", index=False)
    bundle.income_aggregates.to_parquet(out_dir / "income_aggregates.parquet", index=False)
    bundle.world_series.to_parquet(out_dir / "world_series.parquet", index=False)
    bundle.imputation_report.to_parquet(out_dir / "imputation_report.parquet", index=False)
