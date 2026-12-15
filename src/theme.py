from __future__ import annotations

import colorsys
from dataclasses import dataclass
from typing import Literal

import plotly.graph_objects as go

VisionMode = Literal["normal", "deuteranopia", "grayscale"]


def _hex_to_rgb01(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def _rgb01_to_hex(r: float, g: float, b: float) -> str:
    ri = int(round(max(0.0, min(1.0, r)) * 255))
    gi = int(round(max(0.0, min(1.0, g)) * 255))
    bi = int(round(max(0.0, min(1.0, b)) * 255))
    return f"#{ri:02x}{gi:02x}{bi:02x}"


def simulate_color_vision(hex_color: str, mode: VisionMode = "normal") -> str:
    """
    Simulate how a hex color appears under:
    - 'normal': original sRGB color
    - 'deuteranopia': Viénot / Machado red-green colorblindness matrix (most common CVD)
    - 'grayscale': Rec. 709 perceptual luminance (black-and-white print audit)
    """
    if mode == "normal":
        return hex_color
    r, g, b = _hex_to_rgb01(hex_color)
    if mode == "grayscale":
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
        return _rgb01_to_hex(lum, lum, lum)
    if mode == "deuteranopia":
        # Standard Viénot (1999) / Machado (2009) deuteranopia approximation in sRGB
        dr = 0.625 * r + 0.375 * g + 0.000 * b
        dg = 0.700 * r + 0.300 * g + 0.000 * b
        db = 0.000 * r + 0.300 * g + 0.700 * b
        return _rgb01_to_hex(dr, dg, db)
    return hex_color


@dataclass(frozen=True)
class HSLColor:
    """Color defined explicitly in HSL (Hue 0-360, Saturation 0-100, Lightness 0-100)."""

    h: float
    s: float
    l: float

    def to_hex(self, mode: VisionMode = "normal") -> str:
        r, g, b = colorsys.hls_to_rgb(self.h / 360.0, self.l / 100.0, self.s / 100.0)
        base = _rgb01_to_hex(r, g, b)
        return simulate_color_vision(base, mode)

    def to_css(self) -> str:
        return f"hsl({self.h:.0f}, {self.s:.0f}%, {self.l:.0f}%)"

    def to_rgba(self, alpha: float = 1.0, mode: VisionMode = "normal") -> str:
        hx = self.to_hex(mode)
        r, g, b = _hex_to_rgb01(hx)
        return f"rgba({int(round(r * 255))}, {int(round(g * 255))}, {int(round(b * 255))}, {alpha:.3f})"

    def to_grayscale_hex(self) -> str:
        return self.to_hex("grayscale")

    def to_deuteranopia_hex(self) -> str:
        return self.to_hex("deuteranopia")


# =============================================================================
# HSL Design System (Colorblind-safe + Grayscale-distinguishable)
# =============================================================================
HSL_TOKENS: dict[str, HSLColor] = {
    "global_blue": HSLColor(224, 76, 48),
    "ink_primary": HSLColor(222, 47, 15),      # Deep slate for titles & primary text
    "ink_secondary": HSLColor(215, 16, 42),    # Muted slate for subtitles & axis labels
    "muted_context": HSLColor(214, 15, 53),    # Neutral gray for background context series
    "muted_light": HSLColor(214, 20, 88),      # Very light gray for subtle bands / grids
    "accent_primary": HSLColor(26, 100, 35),   # Deep orange (primary focus / Vietnam)
    "accent_clean": HSLColor(174, 90, 26),     # Teal (renewables / positive)
    "accent_warning": HSLColor(8, 65, 36),    # Brick red (high emissions / risk — colorblind-safe vs blue)
    "accent_purple": HSLColor(262, 58, 48),    # Distinct violet for secondary highlight
    "accent_amber": HSLColor(42, 92, 34),      # Warm amber for solar / secondary contrast
}

# Ordered income groups with monotonically decreasing Lightness (L: 54 -> 35 -> 32 -> 24)
INCOME_GROUP_HSL: dict[str, HSLColor] = {
    "Thu nhập thấp (Low)": HSLColor(210, 22, 54),
    "Trung bình thấp (Lower-middle)": HSLColor(36, 85, 35),
    "Trung bình cao (Upper-middle)": HSLColor(24, 90, 32),
    "Thu nhập cao (High)": HSLColor(221, 80, 24),
}

INCOME_GROUP_ORDER: list[str] = [
    "Thu nhập cao (High)",
    "Trung bình cao (Upper-middle)",
    "Trung bình thấp (Lower-middle)",
    "Thu nhập thấp (Low)",
]

FUEL_COLORS_HSL: dict[str, HSLColor] = {
    "Than đá (Coal)": HSLColor(220, 20, 26),
    "Dầu mỏ (Oil)": HSLColor(24, 88, 48),
    "Khí tự nhiên (Gas)": HSLColor(38, 88, 58),
    "Xi măng (Cement)": HSLColor(214, 15, 72),
}

ELEC_COLORS_HSL: dict[str, HSLColor] = {
    "Điện hóa thạch (Fossil)": HSLColor(215, 16, 46),
    "Thủy điện (Hydro)": HSLColor(204, 82, 44),
    "Điện mặt trời (Solar)": HSLColor(42, 94, 52),
    "Điện gió (Wind)": HSLColor(186, 75, 40),
    "Điện hạt nhân (Nuclear)": HSLColor(262, 55, 52),
}


def resolve_vision_mode(vision_mode: VisionMode = "normal", grayscale: bool = False) -> VisionMode:
    if grayscale:
        return "grayscale"
    return vision_mode


def color_hex(token: str, *, grayscale: bool = False, vision_mode: VisionMode = "normal") -> str:
    mode = resolve_vision_mode(vision_mode, grayscale)
    return HSL_TOKENS[token].to_hex(mode)


def color_rgba(token: str, alpha: float = 1.0, *, grayscale: bool = False, vision_mode: VisionMode = "normal") -> str:
    mode = resolve_vision_mode(vision_mode, grayscale)
    return HSL_TOKENS[token].to_rgba(alpha, mode)


def income_color_map(*, grayscale: bool = False, vision_mode: VisionMode = "normal") -> dict[str, str]:
    mode = resolve_vision_mode(vision_mode, grayscale)
    return {label: c.to_hex(mode) for label, c in INCOME_GROUP_HSL.items()}


def sequential_scale(kind: str = "blue", *, grayscale: bool = False, vision_mode: VisionMode = "normal") -> list[list[object]]:
    mode = resolve_vision_mode(vision_mode, grayscale)
    if kind == "orange":
        stops = [
            (0.0, HSLColor(35, 75, 96)),
            (0.25, HSLColor(32, 88, 80)),
            (0.5, HSLColor(27, 92, 62)),
            (0.75, HSLColor(22, 92, 46)),
            (1.0, HSLColor(16, 88, 30)),
        ]
    elif kind == "teal":
        stops = [(i / 4, HSLColor(174, 70, lightness))
                 for i, lightness in enumerate((94, 76, 52, 31, 18))]
    else:
        stops = [
            (0.0, HSLColor(214, 45, 95)),
            (0.25, HSLColor(214, 65, 80)),
            (0.5, HSLColor(217, 78, 62)),
            (0.75, HSLColor(221, 83, 45)),
            (1.0, HSLColor(224, 85, 28)),
        ]
    return [[pos, c.to_hex(mode)] for pos, c in stops]


def diverging_scale(*, grayscale: bool = False, vision_mode: VisionMode = "normal") -> list[list[object]]:
    """Colorblind-safe diverging scale: Burnt Orange (-1) -> White (0) -> Cobalt Blue (+1)."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    stops = [
        (0.0, HSLColor(20, 90, 42)),
        (0.25, HSLColor(28, 88, 70)),
        (0.5, HSLColor(0, 0, 98)),
        (0.75, HSLColor(214, 78, 68)),
        (1.0, HSLColor(221, 83, 38)),
    ]
    return [[pos, c.to_hex(mode)] for pos, c in stops]


def label_heatmap(fig):
    """Pick black or white text per cell using its interpolated sRGB background."""
    from plotly.colors import sample_colorscale

    trace = fig.data[0]
    trace.texttemplate = None
    for y, values, labels in zip(trace.y, trace.z, trace.text):
        for x, value, label in zip(trace.x, values, labels):
            if not label or value != value:
                continue
            level = float((value - trace.zmin) / (trace.zmax - trace.zmin))
            rgb = sample_colorscale(list(map(list, trace.colorscale)), [level], colortype="tuple")[0]
            linear = [c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in rgb]
            luminance = sum(c*w for c, w in zip(linear, (.2126,.7152,.0722)))
            fig.add_annotation(x=x, y=y, text=str(label).replace(".", ","), showarrow=False,
                               name=f"cell-{level}", captureevents=False,
                               font=dict(size=12, color="#000000" if luminance > .179 else "#ffffff"))


def get_hsl_palette_table() -> list[dict[str, str]]:
    """Return structured HSL metadata for display in the Design & Accessibility section."""
    rows: list[dict[str, str]] = []
    labels = {
        "ink_primary": "Chữ chính / Tiêu đề",
        "ink_secondary": "Chú thích / Nhãn trục",
        "muted_context": "Dữ liệu bối cảnh (Nền xám)",
        "accent_primary": "Màu nhấn chính (Focus / Vietnam)",
        "accent_clean": "Tích cực / Năng lượng sạch",
        "accent_warning": "Cảnh báo / Phát thải cao",
    }
    for key, desc in labels.items():
        c = HSL_TOKENS[key]
        rows.append(
            {
                "Vai trò": desc,
                "Hệ màu HSL": c.to_css(),
                "Mã Hex (Chuẩn)": c.to_hex("normal"),
                "Mù màu (Deuteranopia)": c.to_deuteranopia_hex(),
                "In trắng đen (Grayscale)": c.to_grayscale_hex(),
                "Độ sáng (L%)": f"{c.l:.0f}%",
            }
        )
    return rows


def apply_swd_layout(
    fig: go.Figure,
    *,
    title: str,
    subtitle: str = "",
    source_note: str = "Nguồn: Our World in Data (CO₂ & Energy Datasets)",
    height: int = 440,
    show_legend: bool = False,
    grayscale: bool = False,
    vision_mode: VisionMode = "normal",
    x_title: str | None = None,
    y_title: str | None = None,
    x_grid: bool = False,
    y_grid: bool = True,
    margin_extra_bottom: int = 0,
) -> go.Figure:
    """Apply Storytelling with Data decluttering & visual hierarchy defaults to any Plotly figure."""
    mode = resolve_vision_mode(vision_mode, grayscale)
    ink = color_hex("ink_primary", vision_mode=mode)
    sub_ink = color_hex("ink_secondary", vision_mode=mode)
    grid_rgba = color_rgba("muted_context", 0.22, vision_mode=mode)

    title_html = f"<b>{title}</b>"
    if subtitle:
        title_html += f"<br><span style='font-size:13px;color:{sub_ink};font-weight:normal'>{subtitle}</span>"

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color=ink),
        title=dict(
            text=title_html,
            x=0.0,
            xanchor="left",
            y=0.98,
            yanchor="top",
            font=dict(size=18, color=ink),
        ),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.13,
            xanchor="left",
            x=0.0,
            title=None,
            font=dict(size=12, color=sub_ink),
        ),
        margin=dict(l=58, r=30, t=88 if subtitle else 62, b=(148 if show_legend else 90) + margin_extra_bottom),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=simulate_color_vision("#cbd5e1", mode), font=dict(size=12, color=ink)),
    )

    fig.update_xaxes(
        title_text=x_title,
        showgrid=x_grid,
        gridcolor=grid_rgba,
        griddash="dot",
        showline=True,
        linecolor=color_hex("muted_light", vision_mode=mode),
        zeroline=False,
        tickfont=dict(color=sub_ink, size=12),
        title_font=dict(color=sub_ink, size=12),
    )
    fig.update_yaxes(
        title_text=y_title,
        showgrid=y_grid,
        gridcolor=grid_rgba,
        griddash="dot",
        showline=False,
        zeroline=False,
        tickfont=dict(color=sub_ink, size=12),
        title_font=dict(color=sub_ink, size=12),
    )

    if source_note:
        fig.add_annotation(
            text=source_note,
            xref="paper",
            yref="paper",
            x=0.0,
            y=0, yshift=-120 if show_legend else -62, name="source",
            showarrow=False,
            xanchor="left",
            yanchor="top",
            font=dict(size=12, color=sub_ink),
        )
    fig.update_layout(separators=",.", colorway=[color_hex(k, vision_mode=mode)
                      for k in ("global_blue", "accent_warning", "accent_clean", "accent_primary")])
    for annotation in fig.layout.annotations:
        if not annotation.font.color:
            annotation.font.color = ink
    return fig


def inject_dashboard_css(mode: VisionMode = "normal") -> str:
    css = """
    <style>
    .stApp {
        background-color: #F0F2F5;
        color: #1E293B;
        font-family: "Segoe UI", "Inter", system-ui, -apple-system, sans-serif;
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #D8E0E8;
    }
    .sidebar-brand {
        font-size: 0.92rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        color: #1B365D;
        padding: 0.55rem 0.7rem;
        margin-bottom: 0.75rem;
        background: #EEF3F8;
        border-left: 4px solid #1B365D;
        border-radius: 2px;
    }
    .sidebar-brand span {
        color: #2E6DA4;
    }
    /* Executive Navy Masthead Banner (inspired by Power BI Executive Header) */
    .bi-header {
        background: #1B365D;
        color: #FFFFFF;
        border-radius: 4px;
        padding: 0.95rem 1.35rem;
        margin-bottom: 0.85rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.6rem;
        box-shadow: 0 1px 3px rgba(27, 54, 93, 0.16);
    }
    .bi-header-left {
        display: flex;
        flex-direction: column;
    }
    .bi-kicker {
        font-size: 0.7rem;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #A8C5E2;
        font-weight: 700;
        margin-bottom: 0.2rem;
    }
    .bi-title {
        font-size: clamp(1.22rem, 1.85vw, 1.65rem);
        font-weight: 700;
        color: #FFFFFF;
        line-height: 1.22;
        letter-spacing: -0.01em;
        margin: 0;
    }
    .bi-sub {
        font-size: 0.82rem;
        color: #D7E4F2;
        margin: 0.22rem 0 0 0;
        line-height: 1.35;
    }
    .bi-badge {
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.28);
        color: #FFFFFF;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 0.32rem 0.75rem;
        border-radius: 3px;
        white-space: nowrap;
    }
    /* Crisp Executive KPI Cards with Navy Top Rule */
    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #D8E0E8;
        border-top: 3px solid #1B365D;
        border-radius: 3px;
        padding: 0.75rem 0.95rem;
        min-height: 104px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="stMetricLabel"] p {
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.03em;
        text-transform: uppercase;
        color: #475569;
    }
    div[data-testid="stMetricValue"] {
        font-size: clamp(1.42rem, 1.75vw, 1.85rem);
        font-weight: 700;
        color: #0F172A;
        font-variant-numeric: tabular-nums;
    }
    div[data-testid="stMetricDelta"] {
        font-variant-numeric: tabular-nums;
        font-size: 0.8rem;
    }
    /* Story & Insight Callouts */
    .editorial-note, .insight-card {
        background: #FFFFFF;
        border: 1px solid #D8E0E8;
        border-left: 4px solid #2E6DA4;
        border-radius: 3px;
        padding: 0.7rem 0.95rem;
        margin: 0.45rem 0 0.75rem 0;
        font-size: 0.89rem;
        color: #1E293B;
        line-height: 1.5;
    }
    .editorial-warn {
        background: #FFF9F5;
        border: 1px solid #F0D6C6;
        border-left: 4px solid #B45309;
        border-radius: 3px;
        padding: 0.7rem 0.95rem;
        margin: 0.45rem 0 0.75rem 0;
        font-size: 0.89rem;
        color: #1E293B;
        line-height: 1.5;
    }
    .chart-heading {
        font-size: 0.96rem;
        font-weight: 700;
        color: #1B365D;
        margin: 0 0 0.1rem 0;
        line-height: 1.28;
    }
    .chart-subtitle {
        font-size: 0.8rem;
        color: #64748B;
        margin: 0 0 0.35rem 0;
        line-height: 1.35;
    }
    .whatif-title {
        font-size: 0.76rem;
        font-weight: 800;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #1B365D;
        margin-bottom: 0.25rem;
    }
    /* Crisp White Bento Cards on #F0F2F5 Canvas */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF;
        border-color: #D8E0E8 !important;
        border-radius: 4px !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    /* Executive Sub-Navigation Tabs */
    button[data-baseweb="tab"] {
        font-size: 0.88rem !important;
        font-weight: 600 !important;
        color: #475569 !important;
        padding: 0.45rem 0.95rem !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #1B365D !important;
        border-bottom-color: #1B365D !important;
    }
    div[data-testid="stProgress"] > div > div > div {
        background-color: #1B365D;
    }
    [data-testid="stPlotlyChart"] {
        overflow-x: auto;
        background: #FFFFFF;
    }
    [data-testid="stPlotlyChart"] .modebar {
        opacity: 0.15;
    }
    [data-testid="stPlotlyChart"]:focus-within .modebar,
    [data-testid="stPlotlyChart"]:hover .modebar {
        opacity: 1;
    }
    .stApp :focus-visible {
        outline: 2px solid #1B365D;
        outline-offset: 2px;
    }
    @media(max-width:1199px){
      .stMain [data-testid="stHorizontalBlock"] {flex-wrap:wrap}
      .stMain [data-testid="stColumn"] {flex:1 1 100%;min-width:0}
      .stMain [data-testid="stColumn"]:has([data-testid="stMetric"]) {flex:1 1 45%}
    }
    @media(max-width:767px){
      .stMain [data-testid="stColumn"]:has([data-testid="stMetric"]) {flex:1 1 185px}
      [data-testid="stPlotlyChart"] > div {min-width:520px}
    }
    </style>
    """
    import re
    return re.sub(r"#[0-9A-Fa-f]{6}", lambda m: simulate_color_vision(m[0], mode), css)
