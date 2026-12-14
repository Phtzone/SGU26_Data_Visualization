from dataclasses import dataclass

import pandas as pd

from .data_pipeline import DECOUPLING_BENCHMARKS


@dataclass(frozen=True)
class Insight:
    finding: str
    scope: str
    limitation: str


def changes(df, start=1990, end=2022):
    sample = df[df.country.isin(DECOUPLING_BENCHMARKS)]
    cols = ["gdp", "co2", "consumption_co2"]
    def at(year):
        return sample[sample.year == year].set_index("country")[cols]
    delta = (at(end)/at(start)-1)*100
    for metric in cols[1:]:
        delta["decoupling_"+metric] = ((delta.gdp > 0) & (delta[metric] < 0)).where(
            delta.gdp.notna() & delta[metric].notna())
    return delta.round(2)


def kaya_check(df):
    d = df[df.country.isin(DECOUPLING_BENCHMARKS) & df.year.between(1995, 2022)].copy()
    d["reconstructed"] = d.population * d.gdp_per_capita * d.energy_per_gdp * d.co2_per_unit_energy / 1e12
    d["error_pct"] = (d.reconstructed / d.co2.where(d.co2 > 0)-1)*100
    return d[["country", "year", "co2", "reconstructed", "error_pct"]]


def vietnam(df):
    vn = df.loc[df.iso_code.eq("VNM")].set_index("year").renewables_share_elec
    return Insight(f"Việt Nam tăng {vn[2024]-vn[2010]:.2f} điểm phần trăm, từ {vn[2010]:.2f}% lên {vn[2024]:.2f}%.",
                   "Điện tái tạo 2010–2024", "Tỷ trọng điện khác tỷ trọng trong tổng năng lượng sơ cấp.")


SOURCES = {"coal_co2": "Than đá", "oil_co2": "Dầu mỏ", "cement_co2": "Xi măng",
           "gas_co2": "Khí tự nhiên", "flaring_co2": "Đốt bỏ khí"}
POWER = ["electricity_generation", "renewables_electricity", "fossil_electricity"]


@dataclass(frozen=True)
class VietnamEvidence:
    annual: pd.DataFrame
    breakdown: pd.DataFrame
    generation_change: pd.Series
    intensity_change: pd.Series


def vietnam_evidence(raw):
    """Use reported observations only. The power balance check applies to Vietnam in 2010–24."""
    years = [2010, 2019, 2024]
    fields = [*POWER, "carbon_intensity_elec", "renewables_share_elec", "co2", *SOURCES]
    vn = raw.loc[raw.iso_code.eq("VNM")].set_index("year")
    if not vn.index.is_unique:
        raise ValueError("Trùng năm trong chuỗi Việt Nam.")
    annual = vn.reindex(index=range(2010, 2025), columns=fields)
    if annual.loc[years].isna().any().any():
        raise ValueError("Thiếu dữ liệu Việt Nam ở mốc 2010, 2019 hoặc 2024. Kiểm tra bản lưu OWID.")
    balance = annual.electricity_generation - annual.renewables_electricity - annual.fossil_electricity
    if balance.abs().gt(.02).any():
        raise ValueError("Cần đối chiếu thêm nguồn điện ngoài tái tạo và hóa thạch tại Việt Nam.")
    delta = annual.loc[2024] - annual.loc[2010]
    changes = delta[list(SOURCES)].rename(index=SOURCES)
    remainder = delta.co2 - changes.sum()
    if abs(remainder) > 1e-9:
        label = "Làm tròn" if abs(remainder) <= .006 else "Chưa phân bổ"
        changes.loc[label] = remainder
    table = changes.to_frame("Thay đổi (Mt)")
    table["Đóng góp (%)"] = changes * 100 / delta.co2 if abs(delta.co2) > 1e-9 else float("nan")
    intensity = annual.carbon_intensity_elec
    bases = intensity.loc[[2010, 2019]]
    pct = 100 * (intensity.loc[2024] / bases.where(bases.ne(0)) - 1)
    return VietnamEvidence(annual, table, delta[POWER], pct)
