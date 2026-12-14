"""Resolve the time basis before computing labels, values and comparisons."""
from dataclasses import dataclass

import pandas as pd

THRESHOLDS = {"co2_per_capita": 150, "renewables_share_elec": 150, "gdp_per_capita": 120}


@dataclass(frozen=True)
class AnalysisContext:
    metric: str
    requested: int
    year: int
    start: int
    available: int
    observed: int
    notice: str


def validate_time_coverage(df, metric):
    return df.dropna(subset=[metric]).groupby("year").iso_code.nunique().sort_index()


def resolve_analysis_period(df, metric, requested=None, start=1990):
    counts = validate_time_coverage(df, metric)
    threshold = THRESHOLDS[metric]
    eligible = counts[counts >= threshold]
    if eligible.empty:
        raise ValueError(f"Chưa có năm đạt ngưỡng {threshold} mã cho {metric}.")
    latest = int(eligible.index[-1])
    requested = latest if requested is None else int(requested)
    choices = counts.loc[:min(requested, latest)]
    if choices.empty:
        raise ValueError(f"Không có dữ liệu {metric} đến năm {requested}.")
    year = int(choices.index[-1])
    n = int(counts.at[year])
    notes = []
    if requested != year:
        notes.append(f"Năm chọn {requested} chỉ có {int(counts.get(requested, 0))} mã. "
                     f"Dùng {year} với {n} mã (ngưỡng {threshold}).")
    if n < threshold:
        notes.append(f"Năm {year} chỉ có {n} mã, dưới ngưỡng so sánh {threshold}.")
    return AnalysisContext(metric, requested, year, min(start, year), latest, n, " ".join(notes))


def resolve_common_year(df, metrics, end_year, countries):
    sample = df[df.country.isin(countries) & df.year.le(end_year)].dropna(subset=metrics)
    counts = sample.groupby("year").country.nunique()
    common = counts[counts == len(set(countries))]
    if common.empty:
        raise ValueError("Không có năm chung cho tất cả quốc gia và chỉ tiêu.")
    return int(common.index.max())


def story_data(bundle):
    cols = ["renewables_share_elec", "co2", "co2_per_capita", "carbon_intensity_elec"]
    data = pd.concat([bundle.clean_countries.query("iso_code == 'VNM'"), bundle.world_series])
    data = data.loc[data.year.between(2010, 2024), ["country", "year", *cols]]
    for year in [2010, 2024]:
        if resolve_common_year(data, cols[:2], year, ["Vietnam", "World"]) != year:
            raise ValueError(f"Thiếu quan sát cho so sánh năm {year}.")
    if data.co2.dropna().le(0).any():
        raise ValueError("Cần giá trị CO₂ dương để so sánh.")
    return data.set_index(["country", "year"])[cols].sort_index()


def story_changes(data):
    start, end = (data.xs(y, level="year") for y in (2010, 2024))
    return pd.DataFrame({
        "Điện tái tạo (điểm %)": end.renewables_share_elec - start.renewables_share_elec,
        "Tổng CO₂ (%)": 100 * (end.co2 / start.co2 - 1)
    }).rename(index={"Vietnam":"Việt Nam", "World":"Thế giới"}).rename_axis("Phạm vi")


def vi(value, decimals=2):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}".translate(str.maketrans(".,", ",."))

