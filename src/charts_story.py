"""Charts shared by the guided dashboard and the notebook opening."""
from dataclasses import dataclass

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.analysis_context import story_changes, vi
from src.theme import apply_swd_layout, color_hex


@dataclass(frozen=True)
class ChartContext:
    title: str
    detail: str
    unit: str
    source: str = "OWID CO₂ và Energy · 2010–2024"

    def apply(self, fig, mode):
        return apply_swd_layout(fig, title=self.title, subtitle=self.detail,
                                height=460, show_legend=False, vision_mode=mode,
                                source_note=self.source)


def build_vietnam_trends(data, vision_mode="normal"):
    vn = data.loc["Vietnam"].reindex(range(2010, 2025))
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=.21,
                        subplot_titles=["Tỷ trọng điện tái tạo (%)", "Tổng CO₂ theo lãnh thổ (Mt)"])
    for i, (key, name, token, unit) in enumerate([
        ("renewables_share_elec", "Điện tái tạo", "accent_clean", "%"),
        ("co2", "CO₂", "accent_warning", " Mt")
    ], 1):
        series = vn[key]
        color = color_hex(token, vision_mode=vision_mode)
        fig.add_trace(go.Scatter(x=list(series.index), y=series.tolist(), name=name,
            mode="lines+markers", connectgaps=False, line=dict(color=color, width=3),
            marker=dict(size=[9]+[4]*13+[9], symbol="circle" if i==1 else "square"),
            hovertemplate=name+" · %{x} · %{y:.2f}"+unit+"<extra></extra>"), row=i, col=1)
        for year, anchor in [(2010,"right"),(2024,"left")]:
            fig.add_annotation(x=year, y=series[year], xanchor=anchor, showarrow=False,
                               xshift=-7 if year==2010 else 7, text=f"<b>{vi(series[year],1)}{unit}</b>",
                               font=dict(color=color, size=12), row=i, col=1)
    increase = (vn.co2.at[2024]/vn.co2.at[2010]-1)*100
    title = "Tỷ trọng điện tái tạo và tổng CO₂"
    if increase > 0 and vn.renewables_share_elec.at[2024] > vn.renewables_share_elec.at[2010]:
        title = f"Tỷ trọng tái tạo tăng, CO₂ cũng tăng {vi(increase)}%"
    ctx = ChartContext(title, "Việt Nam · Hai thang đo riêng, chung trục năm", "% và Mt")
    ctx.apply(fig, vision_mode)
    fig.update_xaxes(range=[2010,2024], tickvals=[2010,2014,2018,2022,2024])
    fig.update_yaxes(rangemode="tozero", nticks=4)
    fig.update_layout(hovermode="x unified", hoversubplots="axis", margin=dict(l=85,r=83,t=100,b=90))
    # Plotly links unified hover across stacked axes sharing one x reference.
    fig.data[0].xaxis = "x2"
    return fig


def build_world_comparison(data, vision_mode="normal"):
    changes = story_changes(data)
    fig = make_subplots(rows=2, cols=1, vertical_spacing=.24,
                        subplot_titles=["Điện tái tạo (điểm phần trăm)", "Tổng CO₂ (%)"])
    for row, metric in enumerate(changes.columns, 1):
        values = changes[metric].reindex(["Thế giới","Việt Nam"])
        colors = [color_hex(key, vision_mode=vision_mode) for key in ["global_blue","accent_primary"]]
        fig.add_trace(go.Bar(x=values.tolist(), y=values.index.tolist(), orientation="h",
              text=[("+" if v>=0 else "")+vi(v) for v in values], textposition="outside",
              marker=dict(color=colors,pattern_shape=["","/"]), cliponaxis=False,
              hovertemplate="%{y} · %{text}<extra>"+metric+"</extra>"), row=row, col=1)
        fig.update_xaxes(range=[min(0, values.min()*1.4), max(1,values.max()*1.4)], row=row,col=1)
    local, world = changes.iloc[:,1]
    title = "Việt Nam và thế giới thay đổi thế nào?"
    if local > world > 0:
        title = f"Tốc độ tăng CO₂ của Việt Nam gấp {vi(local/world,1)} lần thế giới"
    ctx = ChartContext(title, "Thay đổi từ 2010 đến 2024", "Điểm phần trăm và %")
    ctx.apply(fig,vision_mode)
    fig.update_xaxes(showticklabels=False)
    fig.update_yaxes(showgrid=False)
    fig.update_layout(margin=dict(l=82,r=24,t=100,b=90),bargap=.35)
    return fig



def build_vietnam_waterfall(evidence, vision_mode="normal"):
    table = evidence.breakdown
    observed = evidence.annual.co2
    pct = table.at["Than đá", "Đóng góp (%)"]
    title = ("CO₂ từ than đá tương đương " + vi(pct, 1) + "% mức tăng ròng"
             if observed.loc[2024] > observed.loc[2010] and pct > 0
             else "Biến động CO₂ theo nguồn tại Việt Nam")
    values = [observed.loc[2010], *table.iloc[:, 0], observed.loc[2024]]
    labels = [("+" if 0 < i < len(values)-1 and v > 0 else "") + vi(v, 3)
              for i, v in enumerate(values)]
    ink = color_hex("ink_primary", vision_mode=vision_mode)
    fig = go.Figure(go.Waterfall(
        x=["2010", *table.index, "2024"], y=[*values[:-1], 0],
        measure=["absolute"] + ["relative"] * len(table) + ["total"],
        text=labels, textposition="outside", textfont=dict(color=ink, size=13),
        cliponaxis=False, hovertemplate="%{x} · %{text} Mt CO₂<extra></extra>",
        increasing_marker_color=color_hex("accent_primary", vision_mode=vision_mode),
        decreasing_marker_color=color_hex("accent_clean", vision_mode=vision_mode),
        totals_marker_color=color_hex("global_blue", vision_mode=vision_mode),
        connector_line=dict(color=ink, dash="dot", width=1)))
    apply_swd_layout(fig, title=title,
                     subtitle="Việt Nam · CO₂ lãnh thổ trong toàn nền kinh tế · 2010–2024",
                     y_title="Triệu tấn CO₂", height=480, show_legend=False, vision_mode=vision_mode)
    fig.update_xaxes(type="category", tickangle=0)
    fig.update_yaxes(rangemode="tozero")
    return fig


def build_vietnam_indicators(evidence, vision_mode="normal"):
    annual = evidence.annual
    series = [("renewables_share_elec", "Tỷ trọng điện tái tạo (%)", "accent_clean", "circle"),
              ("carbon_intensity_elec", "Cường độ phát thải vòng đời của điện (g CO₂e/kWh)", "global_blue", "diamond"),
              ("co2", "CO₂ lãnh thổ (Mt)", "accent_warning", "square")]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=.16,
                        subplot_titles=[item[1] for item in series])
    marks = (2010, 2019, 2024)
    for row, (key, label, token, shape) in enumerate(series, 1):
        color = color_hex(token, vision_mode=vision_mode)
        fig.add_trace(go.Scatter(x=annual.index, y=annual[key], name=label,
            mode="lines+markers", connectgaps=False, line=dict(width=3, color=color),
            marker=dict(symbol=shape, size=[10 if y in marks else 4 for y in annual.index]),
            hovertemplate="%{x} · %{y:.2f}<extra></extra>"), row=row, col=1)
        for year in marks:
            value = annual.at[year, key]
            fig.add_annotation(x=year, y=value, text=f"<b>{vi(value)}</b>", showarrow=False,
                yshift=-19 if year == 2019 and row == 1 else 19,
                bgcolor="white", font=dict(size=12, color=color_hex("ink_primary", vision_mode=vision_mode)),
                row=row, col=1)
        low, high = annual[key].min(), annual[key].max()
        pad = max((high-low)*.55, 1)
        fig.update_yaxes(range=[max(0, low-pad), high+pad], nticks=4, row=row, col=1)
    title = ("Cường độ điện giảm so với 2019 nhưng vẫn cao hơn 2010"
             if evidence.intensity_change[2019] < 0 < evidence.intensity_change[2010]
             else "Ba chỉ tiêu của Việt Nam qua hai giai đoạn")
    apply_swd_layout(fig, title=title, subtitle="Việt Nam · Ba thang đo riêng · So năm 2024 với 2010 và 2019",
                     height=740, show_legend=False, vision_mode=vision_mode)
    fig.update_xaxes(range=[2009.45, 2024.55], tickvals=list(marks), showticklabels=True)
    fig.update_annotations(font_size=13)
    return fig
