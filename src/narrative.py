"""One set of snapshot calculations and chapter copy for all three readers."""
from dataclasses import dataclass
from html import escape

import pandas as pd

from .analysis_context import story_changes, story_data, vi
from .data_pipeline import ASEAN_COUNTRIES
from .insights import VietnamEvidence, vietnam_evidence

COUNTRIES = {"Vietnam": "Việt Nam", "Thailand": "Thái Lan", "Philippines": "Philippines",
             "Indonesia": "Indonesia", "Singapore": "Singapore", "Malaysia": "Malaysia"}
LABELS = ("Việt Nam", "Đối chiếu", "Sản lượng", "Nguồn CO₂", "Kết luận")


@dataclass(frozen=True)
class StoryMetrics:
    evidence: VietnamEvidence
    trends: pd.DataFrame
    comparison: pd.DataFrame
    region: pd.DataFrame
    generation_factor: float | None
    growth_factor: float | None
    fossil_pct: float | None
    renewable_pct: float | None


@dataclass(frozen=True)
class StoryChapter:
    label: str
    title: str
    lead: str
    takeaway: str
    question: str
    figures: tuple[str, ...]
    target: str
    page: int
    note: str = ""


def positive_ratio(num, base):
    if pd.isna(num) or pd.isna(base) or base <= 1e-9 or num < 0:
        return None
    return float(num / base)


def story_metrics(bundle):
    evidence = vietnam_evidence(bundle.raw_countries)
    annual = evidence.annual
    trends = story_data(bundle)
    comp = story_changes(trends)
    df = bundle.clean_countries
    region = df[df.country.isin(ASEAN_COUNTRIES) & df.year.isin([2010, 2024])]
    region = region.pivot(index="country", columns="year", values="renewables_share_elec")
    region = region.reindex(index=ASEAN_COUNTRIES, columns=[2010, 2024]).rename(index=COUNTRIES)
    region["Thay đổi (điểm %)"] = region[2024] - region[2010]
    power = evidence.generation_change
    total = power.electricity_generation
    fossil = positive_ratio(power.fossil_electricity, total)
    renewable = positive_ratio(power.renewables_electricity, total)
    if fossil is None or renewable is None or abs(fossil + renewable - 1) > .0001:
        fossil = renewable = None
    return StoryMetrics(evidence, trends, comp, region,
        positive_ratio(annual.at[2024,"renewables_electricity"], annual.at[2010,"renewables_electricity"]),
        positive_ratio(comp.iloc[0,1], comp.iloc[1,1]),
        fossil * 100 if fossil is not None else None,
        renewable * 100 if renewable is not None else None)


def signed(value, unit=""):
    if pd.isna(value):
        return "N/A"
    return ("+" if value > 0 else "") + vi(value) + unit


def movement(value, unit="%"):
    if pd.isna(value):
        return "chưa xác định được biến động"
    if value == 0:
        return "không đổi"
    return ("tăng " if value > 0 else "giảm ") + vi(abs(value)) + unit


def cards(m, closing=False):
    a = m.evidence.annual
    if closing:
        share = m.evidence.breakdown.at["Than đá","Đóng góp (%)"]
        return [
            ("Tỷ trọng điện tái tạo", signed(m.comparison.iloc[0,0], " điểm %"), "Chênh lệch tỷ trọng"),
            ("Sản lượng điện hóa thạch", signed(m.evidence.generation_change.fossil_electricity, " TWh"), "Chênh lệch sản lượng"),
            ("CO₂ từ than đá", vi(share, 1)+"%" if pd.notna(share) else "N/A", "So với biến động CO₂ ròng"),
        ]
    result = []
    for col, label, unit in [("renewables_electricity","Sản lượng điện tái tạo"," TWh"),
                             ("renewables_share_elec","Tỷ trọng điện tái tạo","%"),
                             ("co2","Tổng CO₂ lãnh thổ"," Mt")]:
        result.append((label, vi(a.at[2024,col])+unit, "2010 · "+vi(a.at[2010,col])+unit))
    result.append(("Thay đổi tổng CO₂", signed(m.comparison.iloc[0,1], "%"), "So với năm 2010"))
    return result


def chapters(m):
    e = m.evidence
    power = e.generation_change
    vn, world = m.comparison.iloc[:,1]
    title = "Điện tái tạo và phát thải CO₂ thay đổi thế nào?"
    if m.generation_factor is not None and m.generation_factor > 1 and vn > 0:
        title = (f"Sản lượng điện tái tạo gấp {vi(m.generation_factor,2)} lần. "
                 f"Vì sao CO₂ vẫn tăng {vi(vn)}%?")
    lead = f"CO₂ Việt Nam {movement(vn)}, thế giới {movement(world)}."
    if m.growth_factor is not None and m.growth_factor > 1:
        lead += f" Tốc độ tăng của Việt Nam gấp {vi(m.growth_factor,1)} lần mức tăng toàn cầu."
    region = m.region
    result = "Chưa đủ hai mốc để xếp hạng sáu nước."
    if not region.isna().any().any():
        leaders = region.index[region[2024].eq(region[2024].max())]
        fast = region.iloc[:,2]
        result = (f"{', '.join(leaders)} đứng đầu sáu nước về tỷ trọng năm 2024 ({vi(region[2024].max())}%). "
                  f"{', '.join(fast.index[fast.eq(fast.max())])} có thay đổi lớn nhất ({signed(fast.max(),' điểm %')}).")
    split = "Đối chiếu mức thay đổi sản lượng của từng nguồn điện."
    if m.fossil_pct is not None:
        split = f"Cứ 100 TWh điện tăng thêm, khoảng {vi(m.fossil_pct,0)} TWh đến từ nguồn hóa thạch."
    share = e.breakdown.at["Than đá","Đóng góp (%)"]
    net = e.annual.co2.loc[2024] - e.annual.co2.loc[2010]
    coal = e.breakdown.at["Than đá","Thay đổi (Mt)"]
    coal_text = f"CO₂ từ than đá {movement(coal, ' Mt')}. Tổng CO₂ {movement(net,' Mt')}."
    if net > 0 and pd.notna(share) and share > 0:
        coal_text = f"CO₂ từ than đá tăng {vi(coal,3)} Mt, tương đương {vi(share,1)}% mức tăng ròng {vi(net,3)} Mt."
        if 74 <= share <= 76:
            coal_text += " Cứ 4 tấn CO₂ tăng thêm, khoảng 3 tấn đến từ than đá."
    intensity = e.intensity_change
    closing = "Khi tỷ trọng điện tái tạo thay đổi, hãy đối chiếu sản lượng điện hóa thạch và tổng CO₂."
    if m.comparison.iloc[0,0] > 0 and power.fossil_electricity > 0 and net > 0:
        closing = ("Việt Nam đã tạo ra nhiều điện tái tạo hơn. Cùng kỳ, điện hóa thạch và tổng CO₂ đều tăng. "
                   "Muốn biết quá trình chuyển dịch đã giúp giảm phát thải đến đâu, cần theo dõi cả ba chỉ tiêu.")
    return (
        StoryChapter(LABELS[0], title, "Việt Nam · So sánh năm 2024 với năm 2010",
            "TWh đo sản lượng điện. Mt là triệu tấn. Tỷ trọng cho biết phần điện tái tạo trong tổng sản lượng, còn CO₂ lãnh thổ bao gồm cả các ngành ngoài điện.",
            "Việt Nam có đi cùng xu hướng thế giới và khu vực?", ("trends",), "part-0", 0),
        StoryChapter(LABELS[1], "Việt Nam đứng ở đâu trong khu vực?", lead,
            result, "Khi tỷ trọng thay đổi, sản lượng điện hóa thạch có giảm?",
            ("world","asean"), "asean", 1,
            "Điểm phần trăm là hiệu giữa hai tỷ trọng. Tốc độ tăng CO₂ tính trên quy mô ban đầu khác nhau. Mẫu chỉ gồm sáu nước ASEAN."),
        StoryChapter(LABELS[2], "Phần điện tăng thêm đến từ đâu?", split,
            f"Tổng sản lượng điện {movement(power.electricity_generation,' TWh')}. Điện tái tạo {movement(power.renewables_electricity,' TWh')}, điện hóa thạch {movement(power.fossil_electricity,' TWh')}.",
            "Trên toàn nền kinh tế, nguồn nào đóng góp nhiều nhất vào biến động CO₂?",
            ("mix",), "power", 1),
        StoryChapter(LABELS[3], "Nguồn nào làm thay đổi tổng CO₂?", coal_text,
            f"Cường độ điện năm 2024 {movement(intensity[2019])} so với 2019 và {movement(intensity[2010])} so với 2010. Đơn vị g CO₂e/kWh đo khí nhà kính quy đổi trong vòng đời sản xuất điện.",
            "Muốn đánh giá chuyển dịch năng lượng, cần theo dõi những gì?",
            ("coal","intensity"), "coal", 2,
            "Phân rã này tính than trên toàn nền kinh tế. Cần dữ liệu theo ngành để xác định riêng phần của nhiệt điện than."),
        StoryChapter(LABELS[4], "Ba con số cần nhớ", "Việt Nam · Thay đổi trong giai đoạn 2010–2024",
            closing,
            "", (), "part-13", 1),
    )


ACTIONS = (
    "Đối chiếu tỷ trọng với sản lượng từng nguồn điện để biết điện hóa thạch có thực sự giảm.",
    "Đọc cường độ carbon điện cùng tổng CO₂ để phân biệt hiệu quả mỗi kWh với phát thải cả nền kinh tế.",
    "Tách phát thải than theo ngành để xác định nơi cần phân tích sâu.",
)


def split_html(m):
    power = m.evidence.generation_change
    sides = [("Hóa thạch", m.fossil_pct, power.fossil_electricity, "#344358"),
             ("Tái tạo", m.renewable_pct, power.renewables_electricity, "#07665e")]
    blocks = []
    for label, pct, amount, color in sides:
        width = pct if pct is not None else 50
        text = vi(pct)+"%" if pct is not None else ""
        blocks.append(f'<div style="flex:{width};padding:12px 4px;text-align:center;background:{color};color:white">'
                      f'{label} <b>{text}</b><br>{signed(amount," TWh")}</div>')
    if m.fossil_pct is None:
        return '<table><caption>Biến động sản lượng điện</caption>' + ''.join(
            f'<tr><th>{label}</th><td>{signed(value," TWh")}</td></tr>' for label, _, value, _ in sides) + '</table>'
    return (f'<div><b>Phần điện tăng thêm · {vi(power.electricity_generation)} TWh</b>'
            '<div style="display:flex;margin:8px 0;border-radius:8px;overflow:hidden;gap:2px">' + ''.join(blocks) + '</div></div>')


def kpi_html(m, closing=False):
    cells = ''.join(f'<td style="background:#eef4fa;color:#142944;padding:12px;border:3px solid white;text-align:left">'
                    f'{escape(label)}<br><strong style="font-size:22px">{escape(value)}</strong><br>{escape(detail)}</td>'
                    for label, value, detail in cards(m, closing))
    return f'<table class="story-kpi" style="width:100%"><tr>{cells}</tr></table>'
