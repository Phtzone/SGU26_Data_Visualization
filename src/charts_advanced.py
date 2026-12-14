from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats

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
        title="Trung Quốc dẫn đầu phát thải hôm nay, nhưng Mỹ vẫn là nước chịu trách nhiệm tích lũy lớn nhất lịch sử",
        subtitle="So sánh Top 10 phát thải thường niên vs Tích lũy từ năm 1750 | Cam = Trung Quốc, Xanh = Mỹ, Xám = Các nước khác",
        height=440,
        show_legend=False,
        vision_mode=mode,
        x_grid=True,
        y_grid=False,
    )
    fig.update_yaxes(autorange="reversed", row=1, col=1)
    fig.update_yaxes(autorange="reversed", row=1, col=2)
    fig.update_xaxes(rangemode="tozero")
    fig.update_layout(margin=dict(l=115, r=45, t=105, b=58))
    return fig


def build_emitters_bump_chart(
    df: pd.DataFrame,
    *,
    start_year: int = 1990,
    end_year: int = 2025,
    top_n: int = 8,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """Bump Chart showing rank transitions among top emitters (1990 -> latest)."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    sample_years = sorted(set(list(range(start_year, end_year, 5)) + [end_year]))
    sub = df[df["year"].isin(sample_years) & df["co2"].notna()].copy()
    sub["rank"] = sub.groupby("year")["co2"].rank(ascending=False, method="first")

    top_latest = sub[sub["year"] == end_year].sort_values("rank").head(top_n)["country"].tolist()
    top_start = sub[sub["year"] == start_year].sort_values("rank").head(top_n)["country"].tolist()
    tracked = list(dict.fromkeys(top_latest + [c for c in top_start if c not in top_latest]))[: top_n + 2]

    highlight_colors = {
        "China": color_hex("accent_warning", vision_mode=mode),
        "United States": color_hex("accent_primary", vision_mode=mode),
        "India": color_hex("accent_purple", vision_mode=mode),
    }
    muted = color_hex("muted_context", vision_mode=mode)

    fig = go.Figure()
    for country in tracked:
        c_df = sub[sub["country"] == country].sort_values("year")
        if c_df.empty:
            continue
        is_hl = country in highlight_colors
        c_col = highlight_colors.get(country, muted)
        fig.add_trace(
            go.Scatter(
                x=c_df["year"],
                y=c_df["rank"],
                mode="lines+markers",
                name=country,
                line=dict(color=c_col, width=3.2 if is_hl else 1.5),
                marker=dict(size=7 if is_hl else 5, color=c_col),
                hovertemplate=f"<b>{country}</b><br>Năm %{{x}}: Hạng <b>#%{{y:.0f}}</b><extra></extra>",
            )
        )
        # End label
        end_row = c_df[c_df["year"] == end_year]
        if not end_row.empty and float(end_row["rank"].iloc[0]) <= top_n + 3:
            r_end = float(end_row["rank"].iloc[0])
            fig.add_annotation(
                x=end_year,
                y=r_end,
                text=f"  #{int(r_end)} {country}",
                showarrow=False,
                xanchor="left",
                font=dict(size=11 if is_hl else 10, color=c_col),
            )

    fig = apply_swd_layout(
        fig,
        title="Dịch chuyển quyền lực phát thải 1990–2025: Trung Quốc vượt Mỹ (2006), Ấn Độ vươn lên vị trí #3",
        subtitle="Bump Chart theo dõi thứ hạng tổng phát thải CO₂ (Hạng #1 ở trên cùng)",
        height=440,
        show_legend=False,
        vision_mode=mode,
        x_title="Năm",
        y_title="Thứ hạng phát thải toàn cầu",
        x_grid=True,
        y_grid=False,
    )
    fig.update_yaxes(autorange="reversed", tickvals=list(range(1, top_n + 3)), range=[top_n + 2.5, 0.5])
    fig.update_xaxes(range=[start_year - 1, end_year + 5])
    fig.update_layout(margin=dict(l=58, r=135, t=88, b=58))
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
        title="Kiểm chứng giả thuyết 'xuất khẩu ô nhiễm': Mỹ & Anh vẫn giảm phát thải ngay cả khi tính hàng nhập khẩu",
        subtitle="So sánh CO₂ sản xuất trong nước (nét liền xanh) vs CO₂ theo tiêu dùng đã điều chỉnh thương mại (nét đứt cam)",
        height=500,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_yaxes(title_text="Mt CO₂", col=1)
    fig.update_layout(margin=dict(l=65, r=30, t=105, b=58))
    return fig


def build_fuel_and_electricity_mix(
    df_countries: pd.DataFrame,
    world_df: pd.DataFrame,
    *,
    focus_country: str = "Vietnam",
    start_year: int = 2000,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """2-panel Stacked Area: Fossil fuel CO2 breakdown & Electricity generation mix for Focus Country vs World."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    vn = df_countries[(df_countries["country"] == focus_country) & (df_countries["year"] >= start_year)].sort_values("year")
    w = world_df[world_df["year"] >= start_year].sort_values("year")

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.12,
        subplot_titles=(
            f"Cơ cấu nguồn phát thải CO₂ của {focus_country} (Mt)",
            f"Cơ cấu nguồn phát điện của {focus_country} (%)",
        ),
    )

    fuel_map = [
        ("coal_co2", "Than đá (Coal)"),
        ("oil_co2", "Dầu mỏ (Oil)"),
        ("gas_co2", "Khí tự nhiên (Gas)"),
        ("cement_co2", "Xi măng (Cement)"),
    ]
    for col, label in fuel_map:
        if col in vn.columns:
            fig.add_trace(
                go.Scatter(
                    x=vn["year"],
                    y=vn[col].fillna(0.0),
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
    vn_elec = vn.dropna(subset=["fossil_share_elec"])
    for col, label in elec_map:
        if col in vn_elec.columns and vn_elec[col].fillna(0.0).max() > 0.1:
            fig.add_trace(
                go.Scatter(
                    x=vn_elec["year"],
                    y=vn_elec[col].fillna(0.0),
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

    fig = apply_swd_layout(
        fig,
        title=f"Nghịch lý chuyển dịch tại {focus_country}: điện mặt trời bùng nổ 2019–2021 nhưng nhiệt điện than vẫn chi phối CO₂",
        subtitle=f"Giai đoạn {start_year}–{int(vn['year'].max())} | Trái: CO₂ theo nhiên liệu (Mt) | Phải: Tỷ trọng nguồn điện (%)",
        height=440,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_yaxes(rangemode="tozero", row=1, col=1)
    fig.update_yaxes(range=[0, 100], row=1, col=2)
    fig.update_layout(margin=dict(l=60, r=30, t=105, b=58))
    return fig


def build_asean_small_multiples(
    df: pd.DataFrame,
    *,
    metric: str = "co2_per_capita",
    start_year: int = 2000,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """Trellis / Small Multiples (2x3, strict Common Scale) for 6 ASEAN countries with Vietnam highlighted."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    sub = df[(df["country"].isin(ASEAN_COUNTRIES)) & (df["year"] >= start_year) & df[metric].notna()].copy()
    ymax = float(sub[metric].max()) * 1.12 if not sub.empty else 10.0

    vn_col = color_hex("accent_primary", vision_mode=mode)
    other_col = color_hex("ink_secondary", vision_mode=mode)
    bg_col = color_rgba("muted_context", 0.35, vision_mode=mode)
    metric_label = COLUMN_LABELS_VI.get(metric, metric)

    fig = make_subplots(
        rows=2,
        cols=3,
        subplot_titles=ASEAN_COUNTRIES,
        shared_xaxes=True,
        shared_yaxes=True,
        horizontal_spacing=0.06,
        vertical_spacing=0.14,
    )

    for idx, country in enumerate(ASEAN_COUNTRIES):
        r, c = (idx // 3) + 1, (idx % 3) + 1
        # Background spaghetti of all other ASEAN peers for instant visual comparison
        for peer in ASEAN_COUNTRIES:
            if peer == country:
                continue
            p_df = sub[sub["country"] == peer].sort_values("year")
            fig.add_trace(
                go.Scatter(
                    x=p_df["year"],
                    y=p_df[metric],
                    mode="lines",
                    line=dict(color=bg_col, width=1.0),
                    hoverinfo="skip",
                    showlegend=False,
                ),
                row=r,
                col=c,
            )
        c_df = sub[sub["country"] == country].sort_values("year")
        is_vn = country == "Vietnam"
        fig.add_trace(
            go.Scatter(
                x=c_df["year"],
                y=c_df[metric],
                mode="lines",
                line=dict(color=vn_col if is_vn else other_col, width=3.0 if is_vn else 2.2),
                showlegend=False,
                hovertemplate=f"<b>{country}</b><br>%{{x}}: <b>%{{y:.2f}}</b><extra></extra>",
            ),
            row=r,
            col=c,
        )

    title = (
        "Việt Nam có tốc độ tăng CO₂/người nhanh nhất ASEAN từ 2010 nhưng vẫn thấp hơn Malaysia & Singapore"
        if metric == "co2_per_capita"
        else "Việt Nam dẫn đầu ASEAN về bứt phá tỷ trọng điện tái tạo giai đoạn 2019–2024"
    )
    fig = apply_swd_layout(
        fig,
        title=title,
        subtitle=f"Small Multiples (Trellis Display — Common Scale 0–{ymax:.1f}) cho 6 nước ASEAN | Nền mờ = 5 nước còn lại",
        height=490,
        show_legend=False,
        vision_mode=mode,
    )
    fig.update_yaxes(range=[0, ymax])
    fig.update_layout(margin=dict(l=55, r=25, t=95, b=55))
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
        fig.add_hline(y=100, line_dash="dot", line_color="#94a3b8", line_width=1, row=r, col=c)
        for col_name, label, col_hex, dash, width in factors:
            if col_name not in c_df.columns:
                continue
            valid = c_df[["year", col_name]].dropna()
            if valid.empty:
                continue
            base_val = float(valid[col_name].iloc[0])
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

    fig = apply_swd_layout(
        fig,
        title="Phân rã Kaya Identity (Gốc 1995 = 100): Hiệu suất năng lượng & khử carbon giúp Đức–Mỹ tách rời tăng trưởng",
        subtitle="CO₂ = Dân số × (GDP/người) × (Năng lượng/GDP) × (CO₂/Năng lượng) | Mốc ngang = 100",
        height=520,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_yaxes(title_text="Chỉ số (Gốc=100)", col=1)
    fig.update_layout(margin=dict(l=65, r=25, t=105, b=58))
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
            font=dict(size=11, color=col),
        )

    fig = apply_swd_layout(
        fig,
        title="Quỹ đạo 1990–2022: Mỹ, Đức, Anh đã rẽ xuống (Absolute Decoupling), trong khi Việt Nam & Trung Quốc vẫn đi lên",
        subtitle="Connected Scatterplot trên mặt phẳng GDP/người × CO₂/người (mũi tên đánh dấu năm mới nhất)",
        height=470,
        show_legend=False,
        vision_mode=mode,
        x_title="GDP bình quân đầu người (USD)",
        y_title="CO₂ bình quân đầu người (tấn/người)",
        x_grid=True,
        y_grid=True,
    )
    fig.update_layout(margin=dict(l=62, r=120, t=88, b=58))
    return fig


def build_parallel_coordinates_multivariate(
    df: pd.DataFrame,
    *,
    year: int = 2022,
    vision_mode: VisionMode = "normal",
    grayscale: bool = False,
) -> go.Figure:
    """6-Dimensional Parallel Coordinates Plot (Inselberg III.14 / Theus II.6) colored by Ordinal Income Group."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    dims = [
        ("gdp_per_capita", "GDP/người ($)"),
        ("co2_per_capita", "CO₂/người (tấn)"),
        ("energy_per_capita", "Năng lượng/người"),
        ("fossil_share_elec", "% Điện hóa thạch"),
        ("renewables_share_elec", "% Điện tái tạo"),
        ("carbon_intensity_elec", "gCO₂/kWh điện"),
    ]
    avail_cols = [c for c, _ in dims if c in df.columns]
    sub = df[(df["year"] == year) & df["income_group"].isin(INCOME_GROUP_ORDER)].dropna(subset=avail_cols).copy()
    if sub.empty:
        return apply_swd_layout(go.Figure(), title="Không đủ dữ liệu đa biến cho Parallel Coordinates", vision_mode=mode)

    # Encode income group as 0..3 ordinal integer
    order_map = {g: i for i, g in enumerate(reversed(INCOME_GROUP_ORDER))}
    sub["income_code"] = sub["income_group"].map(order_map)
    cmap = income_color_map(vision_mode=mode)
    colorscale = [
        [0.0, cmap["Thu nhập thấp (Low)"]],
        [0.33, cmap["Trung bình thấp (Lower-middle)"]],
        [0.67, cmap["Trung bình cao (Upper-middle)"]],
        [1.0, cmap["Thu nhập cao (High)"]],
    ]

    parcoords_dims = [
        dict(label=label, values=sub[col])
        for col, label in dims
        if col in sub.columns
    ]

    fig = go.Figure(
        data=go.Parcoords(
            line=dict(
                color=sub["income_code"],
                colorscale=colorscale,
                showscale=True,
                colorbar=dict(
                    title="Nhóm thu nhập",
                    tickvals=[0, 1, 2, 3],
                    ticktext=["Thấp", "TB Thấp", "TB Cao", "Cao"],
                    thickness=12,
                ),
            ),
            dimensions=parcoords_dims,
        )
    )

    return apply_swd_layout(
        fig,
        title=f"Đồ thị Tọa độ Song song 6 chiều ({year}, n={len(sub)} quốc gia): phân cụm rõ theo nhóm thu nhập",
        subtitle="Kéo chọn trực tiếp trên từng trục để lọc (Interactive Brushing — Handbook of Data Visualization II.6 & III.14)",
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
        "carbon_intensity_elec": "gCO₂/kWh",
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
            text=np.vectorize(lambda v: f"{v:+.2f}")(z),
            texttemplate="%{text}",
            textfont=dict(size=10),
            colorbar=dict(title="Spearman ρ", thickness=12),
            hovertemplate="%{y} × %{x}<br>Spearman ρ = <b>%{z:+.2f}</b><extra></extra>",
        )
    )

    fig = apply_swd_layout(
        fig,
        title=f"Ma trận tương quan Spearman ({year}) sắp xếp theo cụm (Seriation): 2 khối đối nghịch rõ rệt",
        subtitle="Khối (GDP, Năng lượng, CO₂) tương quan dương rất mạnh (+0.85..+0.96); % Điện tái tạo tương quan âm với cường độ carbon (-0.8+)",
        height=470,
        show_legend=False,
        vision_mode=mode,
        x_grid=False,
        y_grid=False,
        margin_extra_bottom=25,
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(margin=dict(l=115, r=30, t=92, b=75))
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
        subtitle=f"Cùng một dữ liệu (n={len(vals)} quốc gia, 0–25 tấn/người) dùng chung trục X: binwidth quá thô làm mờ đỉnh gần 0",
        height=540,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_xaxes(title_text="CO₂ bình quân đầu người (tấn/người)", row=3, col=1)
    fig.update_yaxes(title_text="Mật độ")
    fig.update_layout(margin=dict(l=65, r=30, t=100, b=58))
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
            "Chẩn đoán phần dư (Residuals = Thực tế − Mô hình) giai đoạn 2000–2025",
        ),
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
    fig.add_trace(
        go.Scatter(
            x=q_df["year"],
            y=q_df["forecast"],
            mode="lines",
            name="Dự báo Bậc 2 (Quadratic)",
            line=dict(color=quad_col, width=2.6, dash="dash"),
        ),
        row=1,
        col=1,
    )
    l_df = lin["forecast_df"]
    fig.add_trace(
        go.Scatter(
            x=l_df["year"],
            y=l_df["forecast"],
            mode="lines",
            name="Dự báo OLS Tuyến tính",
            line=dict(color=lin_col, width=2.2, dash="dot"),
        ),
        row=1,
        col=1,
    )

    # Residuals row
    fig.add_hline(y=0, line_color="#94a3b8", line_width=1, row=2, col=1)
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
        title="Mô hình Bậc 2 nắm bắt đà chững lại của CO₂ tốt hơn OLS tuyến tính (giảm sai số Backtest & phần dư)",
        subtitle=f"Huấn luyện {fit_start_year}–{int(fit_df['year'].max())} | Backtest 6 năm gần nhất | Dải mờ = 95% Prediction Interval",
        height=560,
        show_legend=True,
        vision_mode=mode,
    )
    fig.update_yaxes(title_text="Mt CO₂", row=1, col=1)
    fig.update_yaxes(title_text="Phần dư (Mt)", row=2, col=1)
    fig.update_layout(margin=dict(l=65, r=30, t=105, b=58))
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
        title="Kiểm chứng Tính tiếp cận 3 chiều: Bảng màu HSL vẫn phân bậc rõ nét với người mù màu & khi in trắng đen",
        subtitle=f"CO₂ bình quân đầu người trung bình theo 4 nhóm thu nhập ({year}) — độ sáng L% giảm đơn điệu từ Thấp → Cao",
        height=370,
        show_legend=False,
        x_grid=True,
        y_grid=False,
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(rangemode="tozero", range=[0, float(ci_df["mean"].max()) * 1.25])
    fig.update_layout(margin=dict(l=125, r=30, t=95, b=55))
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
        ("carbon_intensity_elec", "Cường độ carbon điện (gCO₂/kWh)"),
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
        p98 = float(np.percentile(vals, 98))
        vals_plot = vals[vals <= p98] if col in ("co2", "co2_per_capita", "gdp_per_capita", "energy_per_capita") else vals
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
        title=f"EDA Đơn biến ({year}): 4 biến kinh tế–phát thải lệch phải cực mạnh (Mean >> Median); % Điện tái tạo có dạng 2 đỉnh",
        subtitle="Đường cam liền = Trung vị (Median) | Đường đen nét đứt = Trung bình (Mean) | 4 biến lệch mạnh được cắt ngưỡng hiển thị tại phân vị 98%",
        height=540,
        show_legend=False,
        vision_mode=mode,
    )
    fig.update_yaxes(title_text="Số quốc gia", col=1)
    fig.update_layout(margin=dict(l=58, r=25, t=98, b=55))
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
                    dict(label="gCO₂/kWh điện", values=g["carbon_intensity_elec"]),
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
    fig.update_layout(margin=dict(l=90, r=25, t=100, b=65))
    return fig
