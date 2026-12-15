from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats

from src.narrative import COUNTRIES
from src.analysis_context import vi
from src.data_pipeline import (
    ASEAN_COUNTRIES,
    COLUMN_LABELS_VI,
    CORRELATION_COLUMNS,
    DECOUPLING_BENCHMARKS,
)
from src.stats_utils import (
    compare_forecast_models,
    compute_group_ci,
    compute_seriated_correlation_matrix,
)
from src.theme import (
    ELEC_COLORS_HSL,
    FUEL_COLORS_HSL,
    INCOME_GROUP_ORDER,
    VisionMode,
    apply_swd_layout,
    label_heatmap,
    color_hex,
    color_rgba,
    diverging_scale,
    income_color_map,
    resolve_vision_mode,
)


def build_annual_vs_cumulative_comparison(
    df: pd.DataFrame,
    *,
    year: int,
    top_n: int = 10,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """OWID iconic contrast: Who emits the most TODAY vs Who caused HISTORICAL cumulative CO2?"""
    mode = resolve_vision_mode(vision_mode, grayscale)
    sub = df[df["year"] == year].copy()
    top_ann = sub.dropna(subset=["co2"]).sort_values("co2", ascending=False).head(top_n)
    top_cum = sub.dropna(subset=["cumulative_co2"]).sort_values("cumulative_co2", ascending=False).head(top_n)

    warn = color_hex("accent_warning", vision_mode=mode)
    prim = color_hex("accent_primary", vision_mode=mode)
    muted = color_hex("muted_context", vision_mode=mode)

    def bar_colors(countries: pd.Series) -> list[str]:
        out: list[str] = []
        for c in countries:
            if c == "China":
                out.append(warn)
            elif c == "United States":
                out.append(prim)
            else:
                out.append(muted)
        return out

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.18,
        subplot_titles=(
            f"Phát thải thường niên năm {year} (Triệu tấn)",
            f"Phát thải tích lũy lịch sử đến {year} (Tỷ tấn)",
        ),
    )

    fig.add_trace(
        go.Bar(
            x=top_ann["co2"],
            y=top_ann["country"],
            orientation="h",
            marker=dict(color=bar_colors(top_ann["country"])),
            text=top_ann["co2"].map(lambda v: f"{v:,.0f}"),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Năm " + str(year) + ": <b>%{x:,.0f} Mt</b><extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=top_cum["cumulative_co2"] / 1000.0,
            y=top_cum["country"],
            orientation="h",
            marker=dict(color=bar_colors(top_cum["country"])),
            text=(top_cum["cumulative_co2"] / 1000.0).map(lambda v: f"{v:,.0f} Gt"),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Tích lũy lịch sử: <b>%{x:,.1f} Tỷ tấn</b><extra></extra>",
        ),
        row=1,
        col=2,
    )

    fig = apply_swd_layout(
        fig,
        title=f"{year} · {top_ann.country.iloc[0]} dẫn đầu năm, {top_cum.country.iloc[0]} dẫn đầu tích lũy" if len(top_ann) and len(top_cum) else f"{year} · Thiếu dữ liệu xếp hạng",
        subtitle=f"Top {top_n} • CO₂ theo lãnh thổ trong năm và tích lũy đến {year}",
        height=440,
        show_legend=False,
        vision_mode=mode,
        x_grid=True,
        y_grid=False,
    )
    fig.update_yaxes(autorange="reversed", row=1, col=1)
    fig.update_yaxes(autorange="reversed", row=1, col=2)
    fig.update_xaxes(rangemode="tozero")
    fig.update_layout(margin=dict(l=115, r=45, t=105, b=90))
    return fig


def build_emitters_bump_chart(
    df: pd.DataFrame, *, start_year: int = 1990, end_year: int = 2025,
    top_n: int = 10, focus_country: str = "Vietnam",
    vision_mode: VisionMode = "normal", grayscale: bool = False,
) -> go.Figure:
    """Show observed years in the top N. Missing ranks never create entry or exit events."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    years = list(range(start_year, end_year + 1))
    rows = df.loc[df.year.between(start_year, end_year)].dropna(subset=["co2"]).sort_values("country").copy()
    rows["rank"] = rows.groupby("year").co2.rank(ascending=False, method="first")
    visible = rows[rows["rank"] <= top_n]
    fig = go.Figure()
    if visible.empty:
        return apply_swd_layout(fig, title="Không có dữ liệu thứ hạng", vision_mode=mode)
    labels = {"China": "accent_warning", "United States": "global_blue", focus_country: "accent_primary"}
    for country in visible.country.unique():
        series = rows[rows.country.eq(country)].set_index("year").reindex(years)
        rank = series["rank"]
        inside = rank.le(top_n)
        entered = inside & rank.shift().gt(top_n)
        left = inside & rank.shift(-1).gt(top_n)
        status = np.select([entered & left, entered, left],
                           ["Vào và rời sau năm này", "Vào nhóm", "Rời nhóm năm sau"], default="")
        color = color_hex(labels.get(country, "muted_context"), vision_mode=mode)
        fig.add_trace(go.Scatter(
            name=country, x=years, y=[int(r) if r <= top_n else None for r in rank],
            customdata=[[None if pd.isna(val) else val, msg] for val, msg in zip(series.co2, status)],
            mode="lines+markers", connectgaps=False,
            line=dict(color=color, width=3 if country in labels else 1.4,
                      dash="dash" if country == "United States" else "solid"),
            marker=dict(size=np.where(entered | left, 10, 5),
                        symbol=np.select([entered & left, entered, left],
                                         ["diamond", "triangle-up", "triangle-down"], default="circle")),
            hovertemplate=f"<b>{country}</b> · %{{x}} · #%{{y}}<br>%{{customdata[0]:,.1f}} Mt · %{{customdata[1]}}<extra></extra>"))
        for year, anchor in [(start_year, "right"), (end_year, "left")]:
            if inside.at[year] and (start_year != end_year or anchor == "left"):
                fig.add_annotation(x=year, y=int(rank.at[year]), text=f"#{int(rank.at[year])} {country}",
                                   xanchor=anchor, xshift=7 if anchor=="left" else -7,
                                   font=dict(size=12, color=color_hex("ink_primary", vision_mode=mode)), showarrow=False)
    comparison = rows[rows.country.isin(["China","United States"])].pivot(index="year", columns="country", values="co2")
    if {"China","United States"}.issubset(comparison):
        gap = (comparison.China - comparison["United States"]).reindex(years)
        events = gap.index[gap.gt(0) & gap.shift().le(0)]
        if len(events):
            fig.add_vline(x=int(events[0]), line_dash="dot", line_width=1,
                          line_color=color_hex("ink_secondary",vision_mode=mode),
                          annotation_text=f"{events[0]} · Trung Quốc vượt Mỹ", annotation_position="top")
    last = visible[visible.year.eq(end_year)].sort_values("rank")
    leader = f"{last.country.iloc[0]} đứng đầu" if not last.empty else "Thiếu năm cuối"
    apply_swd_layout(fig, title=f"{start_year}–{end_year} · {leader} trong Top {top_n}",
                     subtitle="▲ Vào nhóm   ▼ Rời nhóm năm sau   ◆ Cả hai   •   Năm thiếu để trống",
                     height=max(450, 27*top_n+175), show_legend=False, vision_mode=mode, y_grid=False)
    fig.update_yaxes(autorange=False, tickmode="linear", dtick=1, range=[top_n+.5,.5], showticklabels=False)
    fig.update_xaxes(range=[start_year-.5,end_year+.5], tickformat="d", dtick=max(1, len(years)//6))
    fig.update_layout(margin=dict(l=155, r=155, t=105, b=90))
    return fig


def build_production_vs_consumption_co2(
    df: pd.DataFrame,
    *,
    countries: list[str] | None = None,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """2x2 Small Multiples testing the 'Offshoring Myth': Production (territorial) vs Consumption CO2."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    targets = countries or ["United States", "United Kingdom", "China", "Vietnam"]
    sub = df[(df["country"].isin(targets)) & (df["year"] >= 1990)].copy()

    prod_col = color_hex("accent_primary", vision_mode=mode)
    cons_col = color_hex("accent_warning", vision_mode=mode)

    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=targets,
        horizontal_spacing=0.1,
        vertical_spacing=0.16,
    )

    for idx, country in enumerate(targets[:4]):
        r, c = (idx // 2) + 1, (idx % 2) + 1
        c_df = sub[sub["country"] == country].sort_values("year")
        fig.add_trace(
            go.Scatter(
                x=c_df["year"],
                y=c_df["co2"],
                mode="lines",
                name="Phát thải sản xuất (Territorial)",
                line=dict(color=prod_col, width=2.4),
                showlegend=(idx == 0),
                hovertemplate=f"<b>{country}</b> (Sản xuất)<br>%{{x}}: %{{y:,.0f}} Mt<extra></extra>",
            ),
            row=r,
            col=c,
        )
        c_cons = c_df.dropna(subset=["consumption_co2"])
        fig.add_trace(
            go.Scatter(
                x=c_cons["year"],
                y=c_cons["consumption_co2"],
                mode="lines",
                name="Phát thải tiêu dùng (Consumption-based)",
                line=dict(color=cons_col, width=2.2, dash="dash"),
                showlegend=(idx == 0),
                hovertemplate=f"<b>{country}</b> (Tiêu dùng)<br>%{{x}}: %{{y:,.0f}} Mt<extra></extra>",
            ),
            row=r,
            col=c,
        )

    fig = apply_swd_layout(
        fig,
        title="CO₂ theo lãnh thổ và tiêu dùng thay đổi khác nhau ra sao?",
        subtitle="So sánh CO₂ sản xuất trong nước (nét liền) vs CO₂ theo tiêu dùng đã điều chỉnh thương mại (nét đứt)",
        height=500,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_yaxes(title_text="Mt CO₂", col=1)
    fig.update_layout(margin=dict(l=65, r=30, t=105, b=148))
    return fig


def build_fuel_and_electricity_mix(
    df_countries: pd.DataFrame,
    world_df: pd.DataFrame,
    *,
    focus_country: str = "Vietnam",
    start_year: int = 2000,
    end_year: int | None = None,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """2-panel Stacked Area: Fossil fuel CO2 breakdown & Electricity generation mix for Focus Country vs World."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    end_year = end_year if end_year is not None else int(df_countries.year.max())
    vn = df_countries[(df_countries["country"] == focus_country) & df_countries.year.between(start_year,end_year)].sort_values("year")
    if vn.empty or not vn[["coal_co2", "oil_co2", "gas_co2", "fossil_share_elec"]].notna().any().any():
        return apply_swd_layout(go.Figure(), title=f"{focus_country} · Không có dữ liệu cơ cấu", vision_mode=mode)

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.12,
        subplot_titles=(
            f"Cơ cấu nguồn phát thải CO₂ của {focus_country} (Mt)",
            f"Cơ cấu nguồn phát điện của {focus_country} (%)",
        ),
    )

    display_name = COUNTRIES.get(focus_country, focus_country)
    fig.layout.annotations[0].text = f"CO₂ theo nguồn tại {display_name} (Mt)"
    fig.layout.annotations[1].text = f"Cơ cấu điện tại {display_name} (%)"
    fuel_map = [
        ("coal_co2", "Than đá (Coal)"),
        ("oil_co2", "Dầu mỏ (Oil)"),
        ("gas_co2", "Khí tự nhiên (Gas)"),
        ("cement_co2", "Xi măng (Cement)"),
    ]
    for col, label in fuel_map:
        if col in vn.columns and vn[col].notna().any():
            fig.add_trace(
                go.Scatter(
                    x=vn["year"],
                    y=vn[col],
                    mode="lines",
                    stackgroup="fuel",
                    name=label,
                    line=dict(width=0.6, color=FUEL_COLORS_HSL[label].to_hex(mode)),
                    fillcolor=FUEL_COLORS_HSL[label].to_rgba(0.82, mode),
                    hovertemplate=f"<b>{label}</b><br>%{{x}}: %{{y:,.1f}} Mt<extra></extra>",
                ),
                row=1,
                col=1,
            )

    elec_map = [
        ("fossil_share_elec", "Điện hóa thạch (Fossil)"),
        ("hydro_share_elec", "Thủy điện (Hydro)"),
        ("solar_share_elec", "Điện mặt trời (Solar)"),
        ("wind_share_elec", "Điện gió (Wind)"),
        ("nuclear_share_elec", "Điện hạt nhân (Nuclear)"),
    ]
    vn_elec = vn
    for col, label in elec_map:
        if col in vn_elec.columns and vn_elec[col].max() > 0.1:
            fig.add_trace(
                go.Scatter(
                    x=vn_elec["year"],
                    y=vn_elec[col],
                    mode="lines",
                    stackgroup="elec",
                    name=label,
                    line=dict(width=0.6, color=ELEC_COLORS_HSL[label].to_hex(mode)),
                    fillcolor=ELEC_COLORS_HSL[label].to_rgba(0.85, mode),
                    hovertemplate=f"<b>{label}</b><br>%{{x}}: %{{y:.1f}}%<extra></extra>",
                ),
                row=1,
                col=2,
            )

    if not vn_elec["fossil_share_elec"].notna().any():
        fig.add_annotation(x=.8,y=.5, xref="paper",yref="paper",text="Thiếu số liệu điện",showarrow=False)
    fig = apply_swd_layout(
        fig,
        title=(f"Điện hóa thạch chiếm {vi(vn.fossil_share_elec.iloc[-1],1)}% sản lượng điện {display_name} năm {end_year}"
               if vn.year.iloc[-1] == end_year and pd.notna(vn.fossil_share_elec.iloc[-1])
               else f"{display_name} · Nguồn phát thải và cơ cấu điện từ {start_year}"),
        subtitle=f"Giai đoạn {start_year}–{int(vn['year'].max())} | Trái: CO₂ theo nhiên liệu (Mt) | Phải: các nguồn điện chính (%), không bao gồm mọi nguồn",
        height=440,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_yaxes(rangemode="tozero", row=1, col=1)
    fig.update_yaxes(range=[0, 100], row=1, col=2)
    for trace in fig.data:
        trace.legend = "legend2" if trace.stackgroup == "elec" else "legend"
        trace.name = trace.name.split(" (")[0]
        if trace.name in ("Than đá", "Điện hóa thạch"):
            trace.fillpattern = dict(shape="/", solidity=.15, size=9)
    for col, field, label in [(1,"coal_co2","Than đá"), (2,"fossil_share_elec","Hóa thạch")]:
        if field in vn and vn[field].notna().any() and vn[field].iloc[-1] > 0:
            fig.add_annotation(x=vn.year.iloc[-1], y=vn[field].iloc[-1]/2, text=label,
                               xanchor="right", showarrow=False, bgcolor="white",
                               font=dict(size=12, color=color_hex("ink_primary", vision_mode=mode)),
                               row=1, col=col)
    fig.update_layout(margin=dict(l=60, r=30, t=105, b=148),
                      legend=dict(x=0, y=-.14, traceorder="normal"),
                      legend2=dict(x=.56, y=-.14, orientation="h", traceorder="normal",
                                   font=dict(size=12, color=color_hex("ink_primary",vision_mode=mode))))
    return fig


def build_asean_small_multiples(
    df: pd.DataFrame, *, metric: str = "co2_per_capita", start_year: int = 2010,
    end_year: int | None = None, focus_country: str = "Vietnam",
    vision_mode: VisionMode = "normal", grayscale: bool = False,
) -> go.Figure:
    from src.analysis_context import resolve_analysis_period, vi

    mode = resolve_vision_mode(vision_mode, grayscale)
    if end_year is None:
        end_year = resolve_analysis_period(df, metric).year
    years = list(range(start_year, end_year+1))
    subset = df[df.country.isin(ASEAN_COUNTRIES) & df.year.between(start_year, end_year)]
    if not years or subset[metric].dropna().empty:
        return apply_swd_layout(go.Figure(), title="Không có số liệu ASEAN cho kỳ đã chọn", vision_mode=mode)
    values = subset.pivot(index="year",columns="country",values=metric).reindex(index=years,columns=ASEAN_COUNTRIES)
    complete = values.iloc[[0,-1]].notna().all()
    ymax = max(1, float(values.max().max()) * 1.14)
    titles = []
    for country in ASEAN_COUNTRIES:
        a, b = values[country].iloc[[0,-1]]
        change = ("+" if b>=a else "") + vi(b-a, 1) if complete[country] else "N/A"
        titles.append(f"{COUNTRIES.get(country,country)} · {vi(b,1)}" + (f" ({change})" if len(years)>1 else ""))
    fig = make_subplots(rows=2,cols=3,subplot_titles=titles,shared_xaxes=True,shared_yaxes=True,
                        horizontal_spacing=.06,vertical_spacing=.21)
    for idx,country in enumerate(ASEAN_COUNTRIES):
        for name in [n for n in ASEAN_COUNTRIES if n!=country]+[country]:
            active = name == country
            focus = country == focus_country
            token = "accent_primary" if focus else "global_blue" if country=="Malaysia" else "ink_secondary"
            color = color_hex(token,vision_mode=mode) if active else color_rgba("muted_context",.25,vision_mode=mode)
            fig.add_trace(go.Scatter(
                x=years, y=[None if pd.isna(v) else v for v in values[name]], name=name,
                mode="lines+markers" if active else "lines", connectgaps=False,
                line=dict(color=color,width=3 if active else 1,dash="dash" if active and name=="Malaysia" and not focus else "solid"),
                marker=dict(size=[8 if yr in (start_year,end_year) else 0 for yr in years],
                            symbol="circle" if focus else "square"),
                hoverinfo=None if active else "skip", showlegend=False,
                hovertemplate=f"<b>{COUNTRIES.get(name,name)}</b> · %{{x}} · %{{y:.2f}}<extra></extra>" if active else None
            ),row=idx//3+1,col=idx%3+1)
    unit = "điểm %" if metric=="renewables_share_elec" else "tấn/người"
    title = "Tỷ trọng điện tái tạo (%)" if metric=="renewables_share_elec" else "CO₂ bình quân (tấn/người)"
    desc = f"Cuối kỳ (thay đổi, {unit}) • {complete.sum()}/6 nước đủ hai mốc" if len(years)>1 else "Một mốc quan sát"
    if metric == "renewables_share_elec" and complete.all() and len(years)>1:
        last = values.iloc[-1]
        change = last - values.iloc[0]
        if change.max()>0 and (change==change.max()).sum()==1 and (last==last.max()).sum()==1:
            title = f"{COUNTRIES[last.idxmax()]} dẫn đầu tỷ trọng, {COUNTRIES[change.idxmax()]} tăng nhiều nhất"
            desc = "Điện tái tạo (%) · " + desc
    apply_swd_layout(fig,title=f"{title} · ASEAN chọn lọc · {start_year}–{end_year}",
                     subtitle=desc+" • Đường nhạt là năm nước đối chiếu",height=520,
                     show_legend=False,vision_mode=mode)
    fig.update_yaxes(range=[0,ymax],nticks=4)
    fig.update_xaxes(range=[start_year-.5,end_year+.5],tickvals=sorted({start_year,end_year}))
    fig.update_annotations(font_size=13)
    fig.update_layout(margin=dict(l=50,r=30,t=106,b=90))
    return fig


def build_kaya_identity_small_multiples(
    df: pd.DataFrame,
    *,
    countries: list[str] | None = None,
    base_year: int = 1995,
    end_year: int = 2022,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """
    Indexed Kaya Identity Decomposition (Base = 100 at base_year) in 2x2 Small Multiples:
    CO2 = Population * (GDP/Pop) * (Energy/GDP) * (CO2/Energy).
    Applies Unwin (Handbook II.2) index-to-100 baseline principle.
    """
    mode = resolve_vision_mode(vision_mode, grayscale)
    targets = countries or ["Germany", "United States", "China", "Vietnam"]
    sub = df[(df["country"].isin(targets)) & (df["year"] >= base_year) & (df["year"] <= end_year)].copy()

    factors = [
        ("gdp_per_capita", "GDP / người", color_hex("accent_clean", vision_mode=mode), "solid", 2.0),
        ("co2", "Tổng CO₂", color_hex("accent_warning", vision_mode=mode), "solid", 2.8),
        ("energy_per_gdp", "Năng lượng / GDP", color_hex("accent_purple", vision_mode=mode), "dot", 1.8),
        ("co2_per_unit_energy", "CO₂ / Năng lượng", color_hex("accent_primary", vision_mode=mode), "dash", 1.8),
        ("population", "Dân số", color_hex("muted_context", vision_mode=mode), "solid", 1.4),
    ]

    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=[f"{c} (Gốc {base_year} = 100)" for c in targets[:4]],
        horizontal_spacing=0.1,
        vertical_spacing=0.16,
    )

    for idx, country in enumerate(targets[:4]):
        r, c = (idx // 2) + 1, (idx % 2) + 1
        c_df = sub[sub["country"] == country].sort_values("year")
        fig.add_hline(y=100, line_dash="dot", line_color=color_hex("muted_context", vision_mode=mode), line_width=1, row=r, col=c)
        for col_name, label, col_hex, dash, width in factors:
            if col_name not in c_df.columns:
                continue
            valid = c_df[["year", col_name]].dropna()
            if valid.empty:
                continue
            if base_year not in valid.year.values:
                continue
            base_val = float(valid.loc[valid.year == base_year, col_name].iloc[0])
            if base_val <= 0:
                continue
            indexed = (valid[col_name] / base_val) * 100.0
            fig.add_trace(
                go.Scatter(
                    x=valid["year"],
                    y=indexed,
                    mode="lines",
                    name=label,
                    line=dict(color=col_hex, width=width, dash=dash),
                    showlegend=(idx == 0),
                    hovertemplate=f"<b>{country} — {label}</b><br>%{{x}}: <b>%{{y:.0f}}</b> (gốc=100)<extra></extra>",
                ),
                row=r,
                col=c,
            )

    kaya_title = f"Các nhân tố Kaya và tổng CO₂ · {base_year} = 100"
    if "Vietnam" in targets[:4] and "energy_per_gdp" in sub:
        vn_ratio = sub.loc[sub.country.eq("Vietnam")].set_index("year").energy_per_gdp
        if vn_ratio.get(base_year,0)>0 and vn_ratio.get(end_year,0)>0:
            kaya_title = f"Năng lượng/GDP Việt Nam năm {end_year} bằng {vi(vn_ratio[end_year]/vn_ratio[base_year],2)} lần năm {base_year}"
    fig = apply_swd_layout(
        fig,
        title=kaya_title,
        subtitle="CO₂ = Dân số × (GDP/người) × (Năng lượng/GDP) × (CO₂/Năng lượng) | Mốc ngang = 100",
        height=520,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_yaxes(title_text="Chỉ số (Gốc=100)", col=1)
    fig.update_layout(margin=dict(l=65, r=25, t=105, b=148))
    return fig


def build_decoupling_trajectory(
    df: pd.DataFrame,
    *,
    countries: list[str] | None = None,
    start_year: int = 1990,
    end_year: int = 2022,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """Connected Scatterplot tracking historical path (1990 -> 2022) in (GDP/capita, CO2/capita) space."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    targets = countries or DECOUPLING_BENCHMARKS
    sub = df[
        (df["country"].isin(targets))
        & (df["year"] >= start_year)
        & (df["year"] <= end_year)
        & df["gdp_per_capita"].notna()
        & df["co2_per_capita"].notna()
    ].copy()

    palette = {
        "Vietnam": color_hex("accent_primary", vision_mode=mode),
        "China": color_hex("accent_warning", vision_mode=mode),
        "Germany": color_hex("accent_clean", vision_mode=mode),
        "United States": color_hex("accent_purple", vision_mode=mode),
        "United Kingdom": color_hex("ink_primary", vision_mode=mode),
        "India": color_hex("muted_context", vision_mode=mode),
    }

    fig = go.Figure()
    for country in targets:
        c_df = sub[sub["country"] == country].sort_values("year")
        if len(c_df) < 3:
            continue
        col = palette.get(country, color_hex("muted_context", vision_mode=mode))
        is_focus = country in ("Vietnam", "Germany", "China", "United States")
        fig.add_trace(
            go.Scatter(
                x=c_df["gdp_per_capita"],
                y=c_df["co2_per_capita"],
                mode="lines+markers",
                name=country,
                line=dict(color=col, width=2.8 if is_focus else 1.8),
                marker=dict(
                    size=[5] * (len(c_df) - 1) + [11],
                    symbol=["circle"] * (len(c_df) - 1) + ["triangle-right"],
                    color=col,
                ),
                text=c_df["year"],
                hovertemplate=(
                    f"<b>{country}</b> (%{{text}})<br>"
                    "GDP/người: <b>$%{x:,.0f}</b><br>"
                    "CO₂/người: <b>%{y:.2f} tấn</b><extra></extra>"
                ),
            )
        )
        fig.add_annotation(
            x=float(c_df["gdp_per_capita"].iloc[-1]),
            y=float(c_df["co2_per_capita"].iloc[-1]),
            text=f"  {country} ({int(c_df['year'].iloc[-1])})",
            showarrow=False,
            xanchor="left",
            font=dict(size=12, color=col),
        )

    fig = apply_swd_layout(
        fig,
        title=f"GDP và CO₂ bình quân đầu người · {start_year}–{end_year}",
        subtitle="Connected Scatterplot trên mặt phẳng GDP/người × CO₂/người (nhãn ở cuối chuỗi)",
        height=470,
        show_legend=False,
        vision_mode=mode,
        x_title="GDP bình quân đầu người (USD)",
        y_title="CO₂ bình quân đầu người (tấn/người)",
        x_grid=True,
        y_grid=True,
    )
    fig.update_layout(margin=dict(l=62, r=120, t=88, b=90))
    return fig


def build_parallel_coordinates_multivariate(
    df: pd.DataFrame,
    *,
    year: int = 2022,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """6-Dimensional Parallel Coordinates Plot (Inselberg III.14 / Theus II.6) with four country benchmarks."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    dims = [
        ("gdp_per_capita", "GDP/người ($)"),
        ("co2_per_capita", "CO₂/người (tấn)"),
        ("energy_per_capita", "Năng lượng/người"),
        ("fossil_share_elec", "% Điện hóa thạch"),
        ("renewables_share_elec", "% Điện tái tạo"),
        ("carbon_intensity_elec", "g CO₂e/kWh điện"),
    ]
    avail_cols = [c for c, _ in dims if c in df.columns]
    sub = df[(df["year"] == year) & df["income_group"].isin(INCOME_GROUP_ORDER)].dropna(subset=avail_cols).copy()
    if sub.empty:
        return apply_swd_layout(go.Figure(), title="Không đủ dữ liệu đa biến cho Parallel Coordinates", vision_mode=mode)

    focus = {"Vietnam": 1, "China": 2, "Germany": 3, "United States": 4}
    sub["highlight"] = sub.country.map(focus).fillna(0)
    sub = sub.sort_values("highlight", kind="stable")
    colorscale = [[i / 4, color_hex(token, vision_mode=mode)] for i, token in enumerate(
        ["muted_light", "accent_primary", "global_blue", "accent_clean", "accent_purple"])]

    parcoords_dims = [
        dict(label=label, values=sub[col])
        for col, label in dims
        if col in sub.columns
    ]

    fig = go.Figure(
        data=go.Parcoords(
            line=dict(
                color=sub["highlight"], cmin=0, cmax=4,
                colorscale=colorscale,
                showscale=True,
                colorbar=dict(
                    title="Đối chiếu",
                    tickvals=[0, 1, 2, 3, 4],
                    ticktext=["Khác", "Việt Nam", "Trung Quốc", "Đức", "Mỹ"],
                    thickness=12,
                ),
            ),
            dimensions=parcoords_dims,
        )
    )

    return apply_swd_layout(
        fig,
        title=f"Việt Nam và ba nước đối chiếu trên sáu chỉ tiêu ({year}, n={len(sub)} quốc gia)",
        subtitle="Kéo trên trục GDP/người để lọc · Bốn nước đối chiếu nổi bật trên nền xám",
        height=460,
        show_legend=False,
        vision_mode=mode,
        x_grid=False,
        y_grid=False,
    )


def build_correlation_matrix_seriated(
    df: pd.DataFrame,
    *,
    year: int = 2022,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """Cluster-ordered (Seriated) Spearman Correlation Matrix with colorblind-safe Diverging scale."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    sub = df[df["year"] == year].copy()
    corr = compute_seriated_correlation_matrix(sub, columns=CORRELATION_COLUMNS, method="spearman")
    if corr.empty:
        return apply_swd_layout(go.Figure(), title="Không đủ biến cho ma trận tương quan", vision_mode=mode)

    short_labels = {
        "gdp_per_capita": "GDP/người",
        "co2_per_capita": "CO₂/người",
        "energy_per_capita": "NL/người",
        "co2_per_unit_energy": "CO₂/NL",
        "renewables_share_elec": "% Điện tái tạo",
        "fossil_share_elec": "% Điện hóa thạch",
        "carbon_intensity_elec": "g CO₂e/kWh",
        "consumption_co2_per_capita": "CO₂ tiêu dùng",
    }
    labels = [short_labels.get(c, c) for c in corr.columns]
    z = corr.to_numpy(dtype=float)

    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=labels,
            y=labels,
            zmin=-1,
            zmax=1,
            colorscale=diverging_scale(vision_mode=mode),
            customdata=(sub[corr.columns].notna().astype(int).T @ sub[corr.columns].notna().astype(int)).values,
            text=np.vectorize(lambda v: f"{v:+.2f}" if np.isfinite(v) else "")(z),
            texttemplate="%{text}",
            textfont=dict(size=12),
            colorbar=dict(title="Spearman ρ", thickness=12),
            hovertemplate="%{y} × %{x}<br>Spearman ρ = <b>%{z:+.2f}</b> · n=%{customdata}<extra></extra>",
        )
    )

    fig = apply_swd_layout(
        fig,
        title=f"Ma trận tương quan Spearman ({year}) sắp xếp theo cụm (Seriation)",
        subtitle="Di chuột để xem số cặp hợp lệ. Ô trống là hệ số không xác định.",
        height=470,
        show_legend=False,
        vision_mode=mode,
        x_grid=False,
        y_grid=False,
        margin_extra_bottom=25,
    )
    label_heatmap(fig)
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(margin=dict(l=115, r=30, t=92, b=90))
    return fig


def build_histogram_binwidth_sensitivity(
    df: pd.DataFrame,
    *,
    year: int = 2025,
    metric: str = "co2_per_capita",
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """Antony Unwin (Handbook II.2): 3 aligned histograms with different binwidths + KDE overlay."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    vals = df[(df["year"] == year) & df[metric].notna()][metric].to_numpy(dtype=float)
    excluded = int(((vals < 0) | (vals > 25)).sum())
    vals = vals[(vals >= 0) & (vals <= 25)]  # Focus on 0..25 t/capita covering ~97% countries
    if len(vals) < 10:
        return apply_swd_layout(go.Figure(), title="Không đủ dữ liệu vẽ thí nghiệm binwidth", vision_mode=mode)

    bar_col = color_rgba("accent_primary", 0.55, vision_mode=mode)
    kde_col = color_hex("accent_warning", vision_mode=mode)
    binwidths = [(0.5, "Binwidth = 0.5 (Chi tiết — lộ cụm nhỏ & độ nhọn gần 0)"),
                 (2.0, "Binwidth = 2.0 (Cân bằng — thấy rõ phân phối lệch phải)"),
                 (5.0, "Binwidth = 5.0 (Quá thô — che mất cấu trúc chi tiết)")]

    x_grid = np.linspace(0, 25, 250)
    kde_y = stats.gaussian_kde(vals)(x_grid)

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.1,
        subplot_titles=[label for _, label in binwidths],
    )
    for row_idx, (bw, _) in enumerate(binwidths, start=1):
        fig.add_trace(
            go.Histogram(
                x=vals,
                xbins=dict(start=0, end=25, size=bw),
                histnorm="probability density",
                marker=dict(color=bar_col, line=dict(color="#ffffff", width=0.5)),
                showlegend=False,
                hovertemplate="Khoảng: %{x}<br>Mật độ: %{y:.3f}<extra></extra>",
            ),
            row=row_idx,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=x_grid,
                y=kde_y,
                mode="lines",
                line=dict(color=kde_col, width=2.0),
                name="Đường mật độ KDE",
                showlegend=(row_idx == 1),
                hoverinfo="skip",
            ),
            row=row_idx,
            col=1,
        )

    fig = apply_swd_layout(
        fig,
        title=f"Thí nghiệm độ nhạy Binwidth (Handbook of Data Visualization II.2) — CO₂/người năm {year}",
        subtitle=f"Cùng một dữ liệu (n={len(vals)} quốc gia, 0–25 tấn/người, ngoài miền: {excluded}) dùng chung trục X: binwidth quá thô làm mờ đỉnh gần 0",
        height=540,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_xaxes(title_text="CO₂ bình quân đầu người (tấn/người)", row=3, col=1)
    fig.update_yaxes(title_text="Mật độ")
    fig.update_layout(margin=dict(l=65, r=30, t=100, b=148))
    return fig


def build_forecast_comparison_and_residuals(
    world_df: pd.DataFrame,
    *,
    fit_start_year: int = 2000,
    horizon_years: int = 10,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> tuple[go.Figure, pd.DataFrame]:
    """2-row chart comparing OLS Linear vs Quadratic Trend (+ Backtest + 95% PI) and Residual Diagnostics."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    comp = compare_forecast_models(
        world_df,
        fit_start_year=fit_start_year,
        backtest_years=6,
        horizon_years=horizon_years,
    )
    fit_df = comp["fit_df"]
    lin = comp["linear"]
    quad = comp["quadratic"]

    ink = color_hex("ink_primary", vision_mode=mode)
    lin_col = color_hex("accent_warning", vision_mode=mode)
    quad_col = color_hex("accent_primary", vision_mode=mode)

    fig = make_subplots(
        rows=2,
        cols=1,
        row_heights=[0.68, 0.32],
        shared_xaxes=False,
        vertical_spacing=0.16,
        subplot_titles=(
            "So sánh quỹ đạo dự báo CO₂ Toàn cầu (OLS Tuyến tính vs Bậc 2 + 95% PI)",
            f"Phần dư · {fit_start_year}–{int(fit_df.year.max())}",
        ),
    )

    last_year = int(fit_df["year"].iloc[-1])
    last_actual = float(fit_df["co2"].iloc[-1])

    # Vertical boundary separating observed period from forecast horizon
    fig.add_vline(
        x=last_year,
        line_dash="dot",
        line_width=1,
        line_color=color_hex("muted_context", vision_mode=mode),
        row=1,
        col=1,
    )
    fig.add_annotation(
        x=last_year,
        y=1.0,
        yref="y domain",
        text=f"Ranh giới dự báo ({last_year})",
        showarrow=False,
        xanchor="right",
        xshift=-6,
        yanchor="top",
        font=dict(size=10.5, color=color_hex("ink_secondary", vision_mode=mode)),
        row=1,
        col=1,
    )

    naive = comp["naive"]["forecast_df"]
    naive_x = pd.concat([pd.Series([last_year]), naive["year"]], ignore_index=True)
    naive_y = pd.concat([pd.Series([last_actual]), naive["forecast"]], ignore_index=True)
    fig.add_trace(
        go.Scatter(
            x=naive_x,
            y=naive_y,
            mode="lines",
            name="Giữ nguyên",
            line=dict(color=color_hex("ink_secondary", vision_mode=mode), dash="dot", width=1.6),
        ),
        row=1,
        col=1,
    )
    # In-sample fitted curves (2000–last_year) connecting seamlessly to forecasts
    fig.add_trace(
        go.Scatter(
            x=fit_df["year"],
            y=quad["fitted"],
            mode="lines",
            name="Đường khớp Bậc 2",
            line=dict(color=color_rgba("accent_primary", 0.45, vision_mode=mode), width=1.6),
            showlegend=False,
            hovertemplate="Khớp Bậc 2 (%{x}): %{y:,.0f} Mt<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=fit_df["year"],
            y=lin["fitted"],
            mode="lines",
            name="Đường khớp OLS",
            line=dict(color=color_rgba("accent_warning", 0.45, vision_mode=mode), width=1.4),
            showlegend=False,
            hovertemplate="Khớp OLS Tuyến tính (%{x}): %{y:,.0f} Mt<extra></extra>",
        ),
        row=1,
        col=1,
    )
    # Actual
    fig.add_trace(
        go.Scatter(
            x=fit_df["year"],
            y=fit_df["co2"],
            mode="lines+markers",
            name="Thực tế (Actual)",
            line=dict(color=ink, width=2.4),
            marker=dict(size=4.5, color=ink),
        ),
        row=1,
        col=1,
    )
    # Quadratic 95% PI ribbon
    q_df = quad["forecast_df"]
    fig.add_trace(
        go.Scatter(
            x=pd.concat([q_df["year"], q_df["year"][::-1]]),
            y=pd.concat([q_df["pi_high"], q_df["pi_low"][::-1]]),
            fill="toself",
            fillcolor=color_rgba("accent_primary", 0.16, vision_mode=mode),
            line=dict(color="rgba(0,0,0,0)"),
            name="95% PI (Bậc 2)",
            hoverinfo="skip",
        ),
        row=1,
        col=1,
    )
    q_x = pd.concat([pd.Series([last_year]), q_df["year"]], ignore_index=True)
    q_y = pd.concat([pd.Series([float(quad["fitted"][-1])]), q_df["forecast"]], ignore_index=True)
    fig.add_trace(
        go.Scatter(
            x=q_x,
            y=q_y,
            mode="lines",
            name="Dự báo Bậc 2 (Quadratic)",
            line=dict(color=quad_col, width=2.6, dash="dash"),
        ),
        row=1,
        col=1,
    )
    l_df = lin["forecast_df"]
    l_x = pd.concat([pd.Series([last_year]), l_df["year"]], ignore_index=True)
    l_y = pd.concat([pd.Series([float(lin["fitted"][-1])]), l_df["forecast"]], ignore_index=True)
    fig.add_trace(
        go.Scatter(
            x=l_x,
            y=l_y,
            mode="lines",
            name="Dự báo OLS Tuyến tính",
            line=dict(color=lin_col, width=2.2, dash="dot"),
        ),
        row=1,
        col=1,
    )

    # Residuals row
    fig.add_hline(y=0, line_color=color_hex("muted_context", vision_mode=mode), line_width=1, row=2, col=1)
    fig.add_trace(
        go.Bar(
            x=fit_df["year"],
            y=quad["residuals"],
            name="Phần dư (Bậc 2)",
            marker=dict(color=color_rgba("accent_primary", 0.65, vision_mode=mode)),
            showlegend=False,
        ),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=fit_df["year"],
            y=lin["residuals"],
            mode="lines+markers",
            name="Phần dư (OLS)",
            line=dict(color=lin_col, width=1.6),
            marker=dict(size=4),
            showlegend=False,
        ),
        row=2,
        col=1,
    )

    fig = apply_swd_layout(
        fig,
        title=f"MAE trên các kỳ kiểm tra chọn mô hình {comp[comp['selected']]['label']}",
        subtitle=f"Huấn luyện {fit_start_year}–{int(fit_df['year'].max())} | Kiểm tra cuốn chiếu 1, 3, 6 năm | Dải mờ = PI 95% bậc hai",
        height=560,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_yaxes(title_text="Mt CO₂", row=1, col=1)
    fig.update_yaxes(title_text="Phần dư (Mt)", row=2, col=1)
    fig.update_layout(margin=dict(l=65, r=30, t=105, b=148))
    return fig, comp["comparison_table"]


def build_accessibility_3way_audit(
    df: pd.DataFrame,
    *,
    year: int = 2025,
    metric: str = "co2_per_capita",
) -> go.Figure:
    """Side-by-side 3-way accessibility check: Normal HSL vs Deuteranopia (CVD) vs Grayscale Rec. 709."""
    slice_df = df[(df["year"] == year) & df["income_group"].isin(INCOME_GROUP_ORDER)].copy()
    ci_df = compute_group_ci(slice_df, group_col="income_group", value_col=metric)
    ci_df["order"] = ci_df["income_group"].map({g: i for i, g in enumerate(INCOME_GROUP_ORDER)})
    ci_df = ci_df.sort_values("order").reset_index(drop=True)
    short_y = ci_df["income_group"].map(lambda s: s.split(" (")[0])

    modes: list[tuple[VisionMode, str]] = [
        ("normal", "1. Hệ màu HSL Chuẩn"),
        ("deuteranopia", "2. Mù màu (Deuteranopia)"),
        ("grayscale", "3. In trắng đen (Grayscale)"),
    ]

    fig = make_subplots(
        rows=1,
        cols=3,
        shared_yaxes=True,
        horizontal_spacing=0.06,
        subplot_titles=[label for _, label in modes],
    )

    for col_idx, (mode, _) in enumerate(modes, start=1):
        cmap = income_color_map(vision_mode=mode)
        colors = [cmap[g] for g in ci_df["income_group"]]
        fig.add_trace(
            go.Bar(
                x=ci_df["mean"],
                y=short_y,
                orientation="h",
                marker=dict(color=colors),
                text=ci_df["mean"].map(lambda v: f"{v:.1f}"),
                textposition="outside",
                cliponaxis=False,
                showlegend=False,
            ),
            row=1,
            col=col_idx,
        )

    fig = apply_swd_layout(
        fig,
        title="So sánh màu gốc, mô phỏng deuteranopia và bản in xám",
        subtitle=f"CO₂ bình quân đầu người trung bình theo 4 nhóm thu nhập ({year}) — độ sáng L% giảm đơn điệu từ Thấp → Cao",
        height=370,
        show_legend=False,
        x_grid=True,
        y_grid=False,
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(rangemode="tozero", range=[0, float(ci_df["mean"].max()) * 1.25])
    fig.update_layout(margin=dict(l=125, r=30, t=95, b=90))
    return fig


def build_univariate_eda_grid(
    df: pd.DataFrame,
    *,
    year: int = 2022,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """2x3 Small Multiples Univariate EDA Grid (Histogram + Mean/Median reference lines) for 6 key ratio variables."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    sub = df[df["year"] == year].copy()
    metrics = [
        ("co2", "Tổng CO₂ (Mt)"),
        ("co2_per_capita", "CO₂/người (tấn)"),
        ("gdp_per_capita", "GDP/người (USD)"),
        ("energy_per_capita", "Năng lượng/người (kWh)"),
        ("renewables_share_elec", "% Điện tái tạo"),
        ("carbon_intensity_elec", "Cường độ carbon điện (g CO₂e/kWh)"),
    ]

    bar_col = color_rgba("accent_primary", 0.58, vision_mode=mode)
    med_col = color_hex("accent_warning", vision_mode=mode)
    mean_col = color_hex("ink_primary", vision_mode=mode)

    fig = make_subplots(
        rows=2,
        cols=3,
        subplot_titles=[label for _, label in metrics],
        horizontal_spacing=0.08,
        vertical_spacing=0.18,
    )

    for idx, (col, label) in enumerate(metrics):
        r, c = (idx // 3) + 1, (idx % 3) + 1
        vals = pd.to_numeric(sub[col], errors="coerce").dropna().to_numpy(dtype=float)
        if len(vals) < 5:
            continue
        # Clip display at 98th percentile for heavily skewed totals so distribution shape stays readable
        vals_plot = vals
        med = float(np.median(vals))
        mean = float(np.mean(vals))

        fig.add_trace(
            go.Histogram(
                x=vals_plot,
                nbinsx=22,
                marker=dict(color=bar_col, line=dict(color="#ffffff", width=0.5)),
                showlegend=False,
                hovertemplate=f"<b>{label}</b><br>Khoảng: %{{x}}<br>Số quốc gia: %{{y}}<extra></extra>",
            ),
            row=r,
            col=c,
        )
        fig.add_vline(x=med, line_color=med_col, line_width=2.0, line_dash="solid", row=r, col=c)
        fig.add_vline(x=mean, line_color=mean_col, line_width=1.8, line_dash="dash", row=r, col=c)

    fig = apply_swd_layout(
        fig,
        title=f"Phân phối sáu chỉ số kinh tế và năng lượng · {year}",
        subtitle="Đường liền = Trung vị (Median) | Đường đen nét đứt = Trung bình (Mean) | Giữ toàn bộ quan sát hợp lệ",
        height=540,
        show_legend=False,
        vision_mode=mode,
    )
    fig.update_yaxes(title_text="Số quốc gia", col=1)
    fig.update_layout(margin=dict(l=58, r=25, t=98, b=90))
    return fig


def build_eda_splom(
    df: pd.DataFrame,
    *,
    year: int = 2022,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """Scatterplot Matrix (SPLOM — Handbook of Data Visualization III.6) across 4 log/ratio variables by income group."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    cols = ["gdp_per_capita", "co2_per_capita", "renewables_share_elec", "carbon_intensity_elec"]
    sub = df[(df["year"] == year) & df["income_group"].isin(INCOME_GROUP_ORDER)].dropna(subset=cols).copy()
    sub = sub[(sub["gdp_per_capita"] > 0) & (sub["co2_per_capita"] > 0)].copy()
    if sub.empty:
        return apply_swd_layout(go.Figure(), title="Không đủ dữ liệu vẽ SPLOM", vision_mode=mode)

    sub["log_gdp"] = np.log10(sub["gdp_per_capita"])
    sub["log_co2_pc"] = np.log10(sub["co2_per_capita"])

    cmap = income_color_map(vision_mode=mode)
    fig = go.Figure()
    for grp in INCOME_GROUP_ORDER:
        g = sub[sub["income_group"] == grp]
        if g.empty:
            continue
        fig.add_trace(
            go.Splom(
                dimensions=[
                    dict(label="log₁₀(GDP/người)", values=g["log_gdp"]),
                    dict(label="log₁₀(CO₂/người)", values=g["log_co2_pc"]),
                    dict(label="% Điện tái tạo", values=g["renewables_share_elec"]),
                    dict(label="g CO₂e/kWh điện", values=g["carbon_intensity_elec"]),
                ],
                name=grp.split(" (")[0],
                text=g["country"],
                diagonal_visible=False,
                showupperhalf=False,
                marker=dict(color=cmap[grp], size=5.5, opacity=0.72, line=dict(color="#ffffff", width=0.4)),
                hovertemplate="<b>%{text}</b><br>%{xaxis.title.text}: %{x:.2f}<br>%{yaxis.title.text}: %{y:.2f}<extra></extra>",
            )
        )

    fig = apply_swd_layout(
        fig,
        title=f"EDA Đa biến — Scatterplot Matrix (SPLOM, {year}, n={len(sub)}): quan hệ cặp giữa 4 biến cốt lõi",
        subtitle="Áp dụng Handbook of Data Visualization (III.6): biến đổi log₁₀ cho GDP & CO₂/người để tuyến tính hóa tương quan",
        height=620,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_layout(margin=dict(l=90, r=25, t=100, b=148))
    return fig
