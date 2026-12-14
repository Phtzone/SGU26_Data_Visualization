from dataclasses import dataclass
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
