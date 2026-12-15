from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.analysis_context import vi
from src.data_pipeline import COLUMN_LABELS_VI
from src.stats_utils import compute_group_ci, compute_loess_curve, forecast_series_with_ci
from src.theme import (
    INCOME_GROUP_ORDER,
    VisionMode,
    apply_swd_layout,
    label_heatmap,
    color_hex,
    color_rgba,
    income_color_map,
    resolve_vision_mode,
    sequential_scale,
)


def _inline_metric_label(label: str) -> str:
    if not label or label.startswith(("CO₂", "GDP")):
        return label
    return label[0].lower() + label[1:]


def build_global_choropleth(
    df: pd.DataFrame,
    *,
    year: int,
    metric: str = "co2_per_capita",
    focus_country: str | None = None,
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> go.Figure:
    """Spatial choropleth map using monochromatic HSL sequential scale (never rainbow)."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    slice_df = df[(df["year"] == year) & df[metric].notna()].copy()
    metric_label = COLUMN_LABELS_VI.get(metric, metric)
    scale_kind = "teal" if "renewables" in metric else "orange"

    # Cap color range at 95th percentile so extreme outliers (e.g., Qatar) don't wash out global contrast
    zmax = float(slice_df[metric].quantile(0.95)) if not slice_df.empty else 1.0
    zmax = max(zmax, 1.0)

    fig = go.Figure(
        data=go.Choropleth(
            locations=slice_df["iso_code"],
            z=slice_df[metric],
            text=slice_df["country"],
            colorscale=sequential_scale(scale_kind, vision_mode=mode),
            zmin=0,
            zmax=zmax,
            marker_line_color="#ffffff",
            marker_line_width=0.4,
            colorbar=dict(
                title=dict(text=metric_label, side="right"),
                thickness=12,
                len=0.75,
                outlinewidth=0,
            ),
            hovertemplate=(
                "<b>%{text}</b> (%{location})<br>"
                f"{metric_label}: <b>%{{z:.2f}}</b><extra></extra>"
            ),
        )
    )

    focus_row = slice_df.loc[slice_df.country.eq(focus_country)]
    if not focus_row.empty:
        val = float(focus_row[metric].iloc[0])
    subtitle = f"{len(slice_df)} mã · Xám nhạt là thiếu dữ liệu · Màu bão hòa từ P95 = {vi(zmax, 1)}" + (
        f" · {focus_country}: {vi(val, 2)}" if focus_country and not slice_df.empty and not focus_row.empty
        else f" · {focus_country}: N/A" if focus_country else "")
    title = f"{metric_label} · {year}"
    fig.update_geos(
        showframe=False,
        showcoastlines=True,
        coastlinecolor=color_hex("muted_light", vision_mode=mode),
        showland=True,
        landcolor=color_hex("muted_light", vision_mode=mode),
        projection_type="natural earth",
        bgcolor="rgba(0,0,0,0)",
    )
    return apply_swd_layout(
        fig,
        title=title,
        subtitle=subtitle,
        height=470,
        show_legend=False,
        vision_mode=mode,
        y_grid=False,
        margin_extra_bottom=8,
    )


def build_top_countries_horizontal_bar(
    df: pd.DataFrame,
    *,
    year: int,
    metric: str = "co2",
    top_n: int = 12,
    focus_country: str | None = None,
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> go.Figure:
    """Decluttered Horizontal Bar Chart (zero baseline, sorted descending, gray + strategic accent)."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    slice_df = df[(df["year"] == year) & df[metric].notna()].copy()
    top_df = slice_df.sort_values(metric, ascending=False).head(top_n).copy()

    if focus_country and focus_country not in top_df["country"].values:
        focus_row = slice_df[slice_df["country"] == focus_country]
        if not focus_row.empty:
            top_df = pd.concat([top_df, focus_row], ignore_index=True)

    metric_label = COLUMN_LABELS_VI.get(metric, metric)
    accent = color_hex("accent_clean" if "renewables" in metric else "accent_warning", vision_mode=mode)
    focus_col = color_hex("accent_primary", vision_mode=mode)
    muted = color_hex("muted_context", vision_mode=mode)

    colors: list[str] = []
    for idx, country in enumerate(top_df["country"]):
        if focus_country and country == focus_country:
            colors.append(focus_col)
        elif idx == 0:
            colors.append(accent)
        else:
            colors.append(muted)

    fig = go.Figure(
        go.Bar(
            x=top_df[metric],
            y=top_df["country"],
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=top_df[metric].map(lambda v: vi(v, 1)),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>" + metric_label + ": <b>%{x:,.2f}</b><extra></extra>",
        )
    )

    leader = top_df.iloc[0]["country"] if not top_df.empty else "N/A"
    leader_val = float(top_df.iloc[0][metric]) if not top_df.empty else 0.0
    title = f"{leader} dẫn đầu về {_inline_metric_label(metric_label)} năm {year} ({vi(leader_val, 1)})"
    subtitle = (
        f"Top {top_n} quốc gia (trục gốc = 0, sắp xếp giảm dần) | "
        + (f"Đánh dấu {focus_country}" if focus_country in top_df.country.values else "Màu nhấn đánh dấu vị trí số 1")
    )

    fig = apply_swd_layout(
        fig,
        title=title,
        subtitle=subtitle,
        height=440,
        show_legend=False,
        vision_mode=mode,
        x_title=metric_label,
        x_grid=True,
        y_grid=False,
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(rangemode="tozero")
    fig.update_layout(margin=dict(l=135, r=55, t=88, b=90))
    return fig


def build_emissions_timeseries_with_forecast(
    income_agg_df: pd.DataFrame,
    world_df: pd.DataFrame,
    *,
    year_range: tuple[int, int] = (1990, 2025),
    horizon_years: int = 10,
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> tuple[go.Figure, dict[str, float]]:
    """
    Time series by World Bank income group + World total forecast to +10 years with 95% Prediction Interval.
    Applies Gestalt Enclosure for forecast zone, Direct Labeling, and key historical annotations.
    """
    mode = resolve_vision_mode(vision_mode, grayscale)
    start_y, end_y = year_range
    inc_slice = income_agg_df[(income_agg_df["year"] >= start_y) & (income_agg_df["year"] <= end_y)].copy()
    world_slice = world_df[(world_df["year"] >= start_y) & (world_df["year"] <= end_y)].copy()

    cmap = income_color_map(vision_mode=mode)
    fig = go.Figure()

    # Plot each income group with direct end-of-line label (no separate legend needed)
    for group_label in INCOME_GROUP_ORDER:
        g = inc_slice[inc_slice["income_group"] == group_label].dropna(subset=["co2"]).sort_values("year")
        if g.empty:
            continue
        is_dominant = group_label == "Trung bình cao (Upper-middle)"
        line_color = cmap[group_label]
        fig.add_trace(
            go.Scatter(
                x=g["year"],
                y=g["co2"],
                mode="lines+markers" if len(g)==1 else "lines",
                name=group_label,
                line=dict(color=line_color, width=3.0 if is_dominant else 2.0),
                hovertemplate=f"<b>{group_label}</b><br>Năm %{{x}}: <b>%{{y:,.0f}} Mt CO₂</b><extra></extra>",
            )
        )
        last_x = int(g["year"].iloc[-1])
        last_y = float(g["co2"].iloc[-1])
        short_name = group_label.split(" (")[0]
        fig.add_annotation(
            x=last_x,
            y=last_y,
            text=f"  {short_name} ({last_y:,.0f})",
            showarrow=False,
            xanchor="left",
            font=dict(size=12, color=color_hex("ink_primary", vision_mode=mode)),
        )

    # Forecast World total CO2 with 95% Prediction Interval
    forecast_df, metrics = forecast_series_with_ci(
        world_df,
        year_col="year",
        value_col="co2",
        fit_start_year=2000,
        horizon_years=horizon_years,
    )

    if end_y < world_df.year.max():
        forecast_df = forecast_df.iloc[:0]
    world_ink = color_hex("ink_primary", vision_mode=mode)
    fig.add_trace(
        go.Scatter(
            x=world_slice["year"],
            y=world_slice["co2"],
            mode="lines+markers" if len(world_slice)==1 else "lines",
            name="Toàn cầu (Thực tế)",
            line=dict(color=world_ink, width=2.4, dash="solid"),
            hovertemplate="<b>Toàn cầu (Thực tế)</b><br>Năm %{x}: <b>%{y:,.0f} Mt CO₂</b><extra></extra>",
        )
    )

    if not forecast_df.empty:
        f_start = int(forecast_df["year"].min())
        f_end = int(forecast_df["year"].max())
        # Gestalt Enclosure: subtle shaded band separating Forecast from Actual
        fig.add_vrect(
            x0=f_start,
            x1=f_end,
            fillcolor=color_rgba("muted_light", 0.35, vision_mode=mode),
            line_width=0,
            annotation_text="DỰ BÁO (95% PI)",
            annotation_position="top left",
            annotation_font=dict(size=12, color=color_hex("ink_secondary", vision_mode=mode)),
        )
        # 95% Prediction Interval ribbon
        fig.add_trace(
            go.Scatter(
                x=pd.concat([forecast_df["year"], forecast_df["year"][::-1]]),
                y=pd.concat([forecast_df["pi_high"], forecast_df["pi_low"][::-1]]),
                fill="toself",
                fillcolor=color_rgba("accent_primary", 0.16, vision_mode=mode),
                line=dict(color="rgba(0,0,0,0)"),
                hoverinfo="skip",
                name="Khoảng dự báo 95% PI",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=forecast_df["year"],
                y=forecast_df["forecast"],
                mode="lines",
                name="Dự báo toàn cầu",
                line=dict(color=color_hex("accent_primary", vision_mode=mode), width=2.4, dash="dash"),
                hovertemplate="<b>Dự báo Toàn cầu</b><br>Năm %{x}: <b>%{y:,.0f} Mt CO₂</b><extra></extra>",
            )
        )
        end_pred = float(forecast_df["forecast"].iloc[-1])
        fig.add_annotation(
            x=f_end,
            y=end_pred,
            text=f"  Toàn cầu {f_end}: {end_pred:,.0f} Mt",
            showarrow=False,
            xanchor="left",
            font=dict(size=12, color=color_hex("ink_primary", vision_mode=mode)),
        )

    # Historical milestone annotations (Paris Agreement 2015, COVID-19 2020)
    for milestone_year, label in [(2015, "Thỏa thuận Paris"), (2020, "COVID-19")]:
        if start_y <= milestone_year <= end_y:
            fig.add_vline(
                x=milestone_year,
                line_dash="dot",
                line_color=color_hex("muted_context", vision_mode=mode),
                line_width=1,
            )
            fig.add_annotation(
                x=milestone_year,
                y=1.0,
                yref="paper",
                text=label,
                showarrow=False,
                yanchor="bottom",
                font=dict(size=12, color=color_hex("ink_secondary", vision_mode=mode)),
            )

    title = f"CO₂ toàn cầu và bốn nhóm thu nhập · {start_y}–{end_y}"
    subtitle = "Mt CO₂ • Nhóm World Bank cố định theo bản lưu 2026"
    if not forecast_df.empty:
        subtitle += f" • Dự báo {metrics['model']} từ chuỗi 2000–{end_y}, PI 95%"

    fig = apply_swd_layout(
        fig,
        title=title,
        subtitle=subtitle,
        height=470,
        show_legend=False,
        vision_mode=mode,
        x_title="Năm",
        y_title="Tổng phát thải CO₂ (Triệu tấn / năm)",
    )
    fig.update_layout(margin=dict(l=65, r=175, t=92, b=90))
    return fig, metrics


def build_renewables_slopegraph(
    df: pd.DataFrame,
    *,
    start_year: int = 2010,
    end_year: int = 2023,
    top_n: int = 10,
    focus_country: str | None = None,
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> go.Figure:
    """Slopegraph comparing renewables share of electricity between two milestone years."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    metric = "renewables_share_elec"
    sub = df[df["year"].isin([start_year, end_year]) & df[metric].notna()].copy()
    pivot = sub.pivot_table(index="country", columns="year", values=metric, aggfunc="mean").dropna()
    if start_year >= end_year or pivot.empty or not {start_year, end_year}.issubset(pivot.columns):
        return apply_swd_layout(go.Figure(), title="Không đủ dữ liệu để vẽ Slopegraph", vision_mode=mode)

    # Filter to substantial economies (population >= 10M in end_year) to avoid tiny island noise
    pop_end = df[(df["year"] == end_year) & (df["population"] >= 10_000_000)]["country"].unique()
    pivot_major = pivot[pivot.index.isin(pop_end)].copy()
    if pivot_major.empty:
        return apply_swd_layout(go.Figure(), title="Không đủ số liệu hai đầu kỳ", vision_mode=mode)
    pivot = pivot_major

    pivot["delta"] = pivot[end_year] - pivot[start_year]
    selected = pivot.sort_values("delta", ascending=False).head(top_n).copy()

    if focus_country and focus_country in pivot.index and focus_country not in selected.index:
        selected = pd.concat([selected, pivot.loc[[focus_country]]])

    def label_offsets(year):
        targets = selected.loc[(selected.index.isin(selected.head(6 if top_n <= 5 else 4).index)) | (selected.index == focus_country), year]
        offsets, last = {}, -100
        for country, val in targets.sort_values().items():
            last = max(val, last + max(selected[[start_year, end_year]].max()) * .065)
            offsets[country] = last - val
        return offsets

    left, right = label_offsets(start_year), label_offsets(end_year)
    clean_col = color_hex("accent_clean", vision_mode=mode)
    focus_col = color_hex("accent_primary", vision_mode=mode)
    muted = color_hex("muted_context", vision_mode=mode)

    fig = go.Figure()
    for idx, (country, row) in enumerate(selected.iterrows()):
        y0, y1, delta = float(row[start_year]), float(row[end_year]), float(row["delta"])
        if focus_country and country == focus_country:
            c = focus_col
            w = 3.2
        elif idx < 3:
            c = clean_col
            w = 2.6
        else:
            c = muted
            w = 1.6

        fig.add_trace(
            go.Scatter(
                x=[start_year, end_year],
                y=[y0, y1],
                mode="lines+markers",
                line=dict(color=c, width=w),
                marker=dict(size=7, color=c),
                hovertemplate=(
                    f"<b>{country}</b><br>"
                    f"{start_year}: {y0:.1f}% → {end_year}: {y1:.1f}% "
                    f"(<b>{delta:+.1f} điểm %</b>)<extra></extra>"
                ),
            )
        )
        # Direct labels on both ends for highlighted/top countries
        if top_n <= 5 or idx < 4 or (focus_country and country == focus_country):
            fig.add_annotation(
                x=start_year,
                y=y0 + left[country],
                text=f"{country} ({y0:.0f}%)  ",
                showarrow=False,
                xanchor="right",
                font=dict(size=12, color=color_hex("ink_primary", vision_mode=mode)),
            )
            fig.add_annotation(
                x=end_year,
                y=y1 + right[country],
                text=f"  {y1:.1f}% ({delta:+.1f} điểm %)".replace(".", ","),
                showarrow=False,
                xanchor="left",
                font=dict(size=12, color=color_hex("ink_primary", vision_mode=mode)),
            )

    top_mover = selected.index[0]
    top_delta = float(selected.iloc[0]["delta"])
    fig = apply_swd_layout(
        fig,
        title=f"{top_mover} bứt phá mạnh nhất về tỷ trọng điện tái tạo ({top_delta:+.1f} điểm % giai đoạn {start_year}–{end_year})",
        subtitle=f"Top {top_n} mức tăng trong nhóm dân số ≥ 10 triệu và nước trọng tâm nếu đủ dữ liệu",
        height=530,
        show_legend=False,
        vision_mode=mode,
        y_title="Tỷ trọng điện tái tạo (%)",
        x_grid=False,
        y_grid=True,
    )
    fig.update_xaxes(
        tickvals=[start_year, end_year],
        range=[start_year - (end_year - start_year) * 0.50, end_year + (end_year - start_year) * 0.50],
    )
    return fig


def build_distribution_violin_box(
    df: pd.DataFrame,
    *,
    year: int,
    metric: str = "co2_per_capita",
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> go.Figure:
    """Statistical distribution plot (Violin + Box + jittered points with alpha-blending) + sample size n."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    slice_df = df[
        (df["year"] == year)
        & df[metric].notna()
        & (df[metric] > 0)
        & df["income_group"].isin(INCOME_GROUP_ORDER)
    ].copy()

    cmap = income_color_map(vision_mode=mode)
    metric_label = COLUMN_LABELS_VI.get(metric, metric)
    fig = go.Figure()

    for grp in INCOME_GROUP_ORDER:
        sub = slice_df[slice_df["income_group"] == grp]
        if sub.empty:
            continue
        n = len(sub)
        short = grp.split(" (")[0]
        fig.add_trace(
            go.Violin(
                x=[f"{short}<br>(n={n})"] * n,
                y=sub[metric],
                name=short,
                box_visible=True,
                meanline_visible=True,
                points="all",
                jitter=0.35,
                pointpos=-1.5,
                marker=dict(size=4.5, opacity=0.45, color=cmap[grp]),
                line=dict(color=cmap[grp], width=1.6),
                fillcolor=cmap[grp],
                opacity=0.25,
                text=sub["country"],
                hovertemplate="<b>%{text}</b><br>" + metric_label + ": <b>%{y:.2f}</b><extra></extra>",
            )
        )

    title = f"Phân phối {_inline_metric_label(metric_label)} theo nhóm thu nhập ({year})"
    medians = slice_df.groupby("income_group")[metric].median()
    high, low = (medians.get(key) for key in (INCOME_GROUP_ORDER[0], INCOME_GROUP_ORDER[-1]))
    if metric=="co2_per_capita" and pd.notna(high) and pd.notna(low) and low>0:
        title = f"Trung vị CO₂/người nhóm thu nhập cao bằng {high/low:.1f} lần nhóm thấp ({year})".replace(".", ",")
    fig = apply_swd_layout(
        fig,
        title=title,
        subtitle="Violin + Boxplot + từng quốc gia (thang log để nhìn rõ độ lệch phải, kèm cỡ mẫu n ở mỗi nhóm)",
        height=450,
        show_legend=False,
        vision_mode=mode,
        y_title=f"{metric_label} (thang log)",
    )
    if metric in ("co2_per_capita", "co2", "gdp_per_capita"):
        fig.update_yaxes(type="log")
    return fig


def build_ci_error_bar_chart(
    df: pd.DataFrame,
    *,
    year: int,
    metric: str = "co2_per_capita",
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> tuple[go.Figure, pd.DataFrame]:
    """Dot plot with 95% Confidence Interval error bars per income group (Mục 2.2)."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    slice_df = df[(df["year"] == year) & df["income_group"].isin(INCOME_GROUP_ORDER)].copy()
    ci_df = compute_group_ci(slice_df, group_col="income_group", value_col=metric, confidence=0.95)
    if ci_df.empty:
        return apply_swd_layout(go.Figure(), title="Không đủ dữ liệu tính 95% CI", vision_mode=mode), ci_df

    ci_df["order"] = ci_df["income_group"].map({g: i for i, g in enumerate(INCOME_GROUP_ORDER)})
    ci_df = ci_df.sort_values("order").reset_index(drop=True)
    ci_df["label"] = ci_df.apply(lambda r: f"{r['income_group'].split(' (')[0]} (n={int(r['n'])})", axis=1)

    accent = color_hex("accent_primary", vision_mode=mode)
    median_col = color_hex("accent_warning", vision_mode=mode)
    metric_label = COLUMN_LABELS_VI.get(metric, metric)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=ci_df["mean"],
            y=ci_df["label"],
            mode="markers",
            name="Trung bình ± 95% CI",
            marker=dict(size=10, color=accent),
            error_x=dict(
                type="data",
                symmetric=False,
                array=ci_df["ci_high"] - ci_df["mean"],
                arrayminus=ci_df["mean"] - ci_df["ci_low"],
                color=accent,
                thickness=2.2,
                width=6,
            ),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Trung bình: <b>%{x:.2f}</b><br>"
                "95% CI: [%{customdata[0]:.2f}, %{customdata[1]:.2f}]<extra></extra>"
            ),
            customdata=ci_df[["ci_low", "ci_high"]].to_numpy(),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=ci_df["median"],
            y=ci_df["label"],
            mode="markers",
            name="Trung vị (Median)",
            marker=dict(size=8, symbol="diamond", color=median_col),
            hovertemplate="<b>%{y}</b><br>Trung vị: <b>%{x:.2f}</b><extra></extra>",
        )
    )

    fig = apply_swd_layout(
        fig,
        title=f"Khoảng tin cậy 95% CI của {_inline_metric_label(metric_label)} theo nhóm thu nhập ({year})",
        subtitle="Chấm tròn = Trung bình ± 95% CI | Hình thoi = Trung vị (khoảng cách giữa Trung bình & Trung vị cho thấy độ lệch phải)",
        height=390,
        show_legend=True,
        vision_mode=mode,
        x_title=metric_label,
        x_grid=True,
        y_grid=False,
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(rangemode="tozero")
    fig.update_layout(margin=dict(l=160, r=30, t=95, b=148))
    return fig, ci_df


def build_decoupling_bubble_loess(
    df: pd.DataFrame,
    *,
    year: int,
    focus_country: str | None = None,
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> go.Figure:
    """Multivariate Bubble Scatterplot (GDP/capita vs CO2/capita, size=population) with LOESS smoother."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    slice_df = df[
        (df["year"] == year)
        & df["gdp_per_capita"].notna()
        & df["co2_per_capita"].notna()
        & (df["gdp_per_capita"] > 0)
        & (df["co2_per_capita"] > 0)
        & df["population"].notna()
    ].copy()

    if slice_df.empty:
        return apply_swd_layout(go.Figure(), title="Không đủ dữ liệu GDP & CO₂ cho năm đã chọn", vision_mode=mode)

    cmap = income_color_map(vision_mode=mode)
    muted = color_hex("muted_context", vision_mode=mode)
    focus_col = color_hex("accent_primary", vision_mode=mode)
    loess_col = color_hex("ink_primary", vision_mode=mode)

    sizes = np.sqrt(slice_df["population"] / slice_df["population"].max()) * 42 + 6
    slice_df["bubble_size"] = sizes

    fig = go.Figure()
    for grp in INCOME_GROUP_ORDER:
        sub = slice_df[slice_df["income_group"] == grp]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub["gdp_per_capita"],
                y=sub["co2_per_capita"],
                mode="markers",
                name=grp.split(" (")[0],
                marker=dict(
                    size=sub["bubble_size"],
                    color=muted if focus_country else cmap[grp],
                    opacity=0.42 if focus_country else 0.72,
                    line=dict(color="#ffffff", width=0.6),
                ),
                text=sub["country"],
                customdata=sub["population"] / 1e6,
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "GDP/người: <b>$%{x:,.0f}</b><br>"
                    "CO₂/người: <b>%{y:.2f} tấn</b><br>"
                    "Dân số: %{customdata:,.1f} triệu<extra></extra>"
                ),
            )
        )

    # LOESS smoother in log10 space for clean nonlinear relationship
    lx, ly = compute_loess_curve(np.log10(slice_df["gdp_per_capita"]), np.log10(slice_df["co2_per_capita"]), frac=0.5)
    if len(lx) > 2:
        fig.add_trace(
            go.Scatter(
                x=10**lx,
                y=10**ly,
                mode="lines",
                name="Đường mượt LOESS",
                line=dict(color=loess_col, width=2.4, dash="dash"),
                hoverinfo="skip",
            )
        )

    # Highlight focused country on top (Linked Highlighting)
    if focus_country:
        f_row = slice_df[slice_df["country"] == focus_country]
        if not f_row.empty:
            fig.add_trace(
                go.Scatter(
                    x=f_row["gdp_per_capita"],
                    y=f_row["co2_per_capita"],
                    mode="markers+text",
                    name=f"Đang chọn: {focus_country}",
                    text=[focus_country],
                    textposition="top center",
                    textfont=dict(size=12, color=focus_col),
                    marker=dict(
                        size=f_row["bubble_size"] + 4,
                        color=focus_col,
                        opacity=0.95,
                        line=dict(color="#ffffff", width=1.5),
                    ),
                    hovertemplate=(
                        f"<b>{focus_country}</b><br>"
                        "GDP/người: <b>$%{x:,.0f}</b><br>"
                        "CO₂/người: <b>%{y:.2f} tấn</b><extra></extra>"
                    ),
                )
            )

    fig = apply_swd_layout(
        fig,
        title=f"Quan hệ GDP bình quân & CO₂/người năm {year}: phát thải tăng mạnh rồi chậm lại ở ngưỡng giàu",
        subtitle="Kích thước bong bóng = Dân số | Đường nét đứt = LOESS smoother trên thang log–log",
        height=470,
        show_legend=True,
        vision_mode=mode,
        x_title="GDP bình quân đầu người (USD, thang log)",
        y_title="CO₂ bình quân đầu người (tấn/người, thang log)",
        x_grid=True,
        y_grid=True,
    )
    fig.update_xaxes(type="log")
    fig.update_yaxes(type="log")
    return fig


def build_missingness_heatmap(
    missing_matrix: pd.DataFrame,
    *,
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> go.Figure:
    """Matrix Visualization (seriated by missing rate) showing % missing by Decade x Indicator."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    if missing_matrix.empty:
        return apply_swd_layout(go.Figure(), title="Không có dữ liệu thiếu", vision_mode=mode)

    compact = {
        "co2": "CO₂<br>lãnh thổ", "co2_per_capita": "CO₂<br>mỗi người",
        "consumption_co2": "CO₂<br>tiêu dùng", "gdp": "GDP", "population": "Dân số",
        "primary_energy_consumption": "Năng lượng<br>sơ cấp",
        "renewables_share_energy": "Tái tạo<br>năng lượng",
        "renewables_share_elec": "Điện<br>tái tạo", "fossil_share_elec": "Điện<br>hóa thạch",
        "carbon_intensity_elec": "Cường độ<br>điện",
    }
    pretty_cols = [compact.get(c, c) for c in missing_matrix.columns]
    full_labels = [COLUMN_LABELS_VI.get(c, c) for c in missing_matrix.columns]
    z = missing_matrix.to_numpy(dtype=float)

    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=pretty_cols,
            customdata=[full_labels] * len(missing_matrix),
            y=missing_matrix.index.tolist(),
            colorscale=sequential_scale("orange", vision_mode=mode),
            zmin=0,
            zmax=100,
            text=np.vectorize(lambda v: f"{v:.0f}%")(z),
            texttemplate="%{text}",
            textfont=dict(size=12),
            colorbar=dict(title="% Thiếu", thickness=12, len=0.8),
            hovertemplate="Thập kỷ: <b>%{y}</b><br>Chỉ số: <b>%{customdata}</b><br>Tỷ lệ thiếu: <b>%{z:.1f}%</b><extra></extra>",
        )
    )

    fig = apply_swd_layout(
        fig,
        title="Dữ liệu điện tái tạo và cường độ điện đầy đủ hơn từ năm 2000",
        subtitle="Tỷ lệ thiếu theo thập kỷ (%) · Các chỉ tiêu xếp từ thiếu nhiều đến thiếu ít",
        height=430,
        show_legend=False,
        vision_mode=mode,
        x_grid=False,
        y_grid=False,
        margin_extra_bottom=45,
    )
    label_heatmap(fig)
    fig.update_xaxes(tickangle=0, tickfont=dict(size=12))
    return fig


def build_missingness_by_income_bar(
    raw_countries: pd.DataFrame,
    *,
    columns: list[str],
    start_year: int = 1990,
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
) -> go.Figure:
    """Horizontal bar showing average missing rate across key indicators by income group (1990-2024)."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    sub = raw_countries[
        (raw_countries["year"] >= start_year) & raw_countries["income_group"].isin(INCOME_GROUP_ORDER)
    ].copy()
    avail = [c for c in columns if c in sub.columns]
    rates = (
        sub.groupby("income_group")[avail]
        .apply(lambda g: g.isna().mean().mean() * 100.0)
        .reset_index(name="missing_pct")
        .sort_values("missing_pct", ascending=False)
    )

    warn = color_hex("accent_warning", vision_mode=mode)
    muted = color_hex("muted_context", vision_mode=mode)
    colors = [warn if i == 0 else muted for i in range(len(rates))]

    fig = go.Figure(
        go.Bar(
            x=rates["missing_pct"],
            y=rates["income_group"].map(lambda s: s.split(" (")[0]),
            orientation="h",
            marker=dict(color=colors),
            text=rates["missing_pct"].map(lambda v: f"{v:.1f}%"),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Tỷ lệ thiếu trung bình: <b>%{x:.1f}%</b><extra></extra>",
        )
    )

    fig = apply_swd_layout(
        fig,
        title="Độ phủ từng chỉ tiêu theo nhóm thu nhập",
        subtitle=f"Tỷ lệ thiếu trung bình (%) trên {len(avail)} chỉ số cốt lõi giai đoạn {start_year} đến năm cuối của mẫu",
        height=340,
        show_legend=False,
        vision_mode=mode,
        x_title="Tỷ lệ dữ liệu bị thiếu (%)",
        x_grid=True,
        y_grid=False,
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(rangemode="tozero", range=[0, max(rates["missing_pct"].max() * 1.2, 10)])
    fig.update_layout(margin=dict(l=140, r=45, t=88, b=90))
    return fig


from src.charts_advanced import (  # noqa: E402, F401
    build_accessibility_3way_audit,
    build_annual_vs_cumulative_comparison,
    build_asean_small_multiples,
    build_correlation_matrix_seriated,
    build_decoupling_trajectory,
    build_eda_splom,
    build_emitters_bump_chart,
    build_forecast_comparison_and_residuals,
    build_fuel_and_electricity_mix,
    build_histogram_binwidth_sensitivity,
    build_kaya_identity_small_multiples,
    build_parallel_coordinates_multivariate,
    build_production_vs_consumption_co2,
    build_univariate_eda_grid,
)
