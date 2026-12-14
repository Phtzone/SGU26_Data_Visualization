from __future__ import annotations

import colorsys
from dataclasses import dataclass
from typing import Iterable

import plotly.graph_objects as go


@dataclass(frozen=True)
class HSLColor:
    """Color defined explicitly in HSL (Hue 0-360, Saturation 0-100, Lightness 0-100)."""

    h: float
    s: float
    l: float

    def to_hex(self) -> str:
        r, g, b = colorsys.hls_to_rgb(self.h / 360.0, self.l / 100.0, self.s / 100.0)
        return f"#{int(round(r * 255)):02x}{int(round(g * 255)):02x}{int(round(b * 255)):02x}"

    def to_css(self) -> str:
        return f"hsl({self.h:.0f}, {self.s:.0f}%, {self.l:.0f}%)"

    def to_rgba(self, alpha: float = 1.0) -> str:
        r, g, b = colorsys.hls_to_rgb(self.h / 360.0, self.l / 100.0, self.s / 100.0)
        return f"rgba({int(round(r * 255))}, {int(round(g * 255))}, {int(round(b * 255))}, {alpha:.3f})"

    def to_grayscale_hex(self) -> str:
        """Perceptual luminance conversion (Rec. 709) to audit print/grayscale readability."""
        r, g, b = colorsys.hls_to_rgb(self.h / 360.0, self.l / 100.0, self.s / 100.0)
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
        v = int(round(max(0.0, min(1.0, lum)) * 255))
        return f"#{v:02x}{v:02x}{v:02x}"


# =============================================================================
# HSL Design System (Colorblind-safe + Grayscale-distinguishable)
# =============================================================================
HSL_TOKENS: dict[str, HSLColor] = {
    "ink_primary": HSLColor(222, 47, 15),      # Deep slate for titles & primary text
    "ink_secondary": HSLColor(215, 16, 42),    # Muted slate for subtitles & axis labels
    "muted_context": HSLColor(214, 15, 76),    # Neutral gray for background context series
    "muted_light": HSLColor(214, 20, 88),      # Very light gray for subtle bands / grids
    "accent_primary": HSLColor(221, 83, 53),   # Vivid cobalt blue (primary focus / highlight)
    "accent_clean": HSLColor(199, 89, 38),     # Deep ocean cyan-blue (renewables / positive)
    "accent_warning": HSLColor(24, 92, 48),    # Burnt orange (high emissions / risk — colorblind-safe vs blue)
    "accent_purple": HSLColor(262, 58, 48),    # Distinct violet for secondary highlight
}

# Ordered income groups with monotonically decreasing Lightness (L: 72 -> 56 -> 42 -> 28)
# so they remain clearly distinguishable even in black-and-white print.
INCOME_GROUP_HSL: dict[str, HSLColor] = {
    "Thu nhập thấp (Low)": HSLColor(210, 22, 70),
    "Trung bình thấp (Lower-middle)": HSLColor(36, 85, 56),
    "Trung bình cao (Upper-middle)": HSLColor(24, 90, 46),
    "Thu nhập cao (High)": HSLColor(221, 80, 34),
}

INCOME_GROUP_ORDER: list[str] = [
    "Thu nhập cao (High)",
    "Trung bình cao (Upper-middle)",
    "Trung bình thấp (Lower-middle)",
    "Thu nhập thấp (Low)",
]

# Sequential scales (monochromatic HSL ramps — never rainbow/jet)
SEQUENTIAL_BLUE_SCALE: list[list[object]] = [
    [0.0, HSLColor(214, 45, 95).to_hex()],
    [0.25, HSLColor(214, 65, 80).to_hex()],
    [0.5, HSLColor(217, 78, 62).to_hex()],
    [0.75, HSLColor(221, 83, 45).to_hex()],
    [1.0, HSLColor(224, 85, 28).to_hex()],
]

SEQUENTIAL_ORANGE_SCALE: list[list[object]] = [
    [0.0, HSLColor(35, 75, 96).to_hex()],
    [0.25, HSLColor(32, 88, 80).to_hex()],
    [0.5, HSLColor(27, 92, 62).to_hex()],
    [0.75, HSLColor(22, 92, 46).to_hex()],
    [1.0, HSLColor(16, 88, 30).to_hex()],
]

SEQUENTIAL_GRAY_SCALE: list[list[object]] = [
    [0.0, "#f8fafc"],
    [0.25, "#cbd5e1"],
    [0.5, "#94a3b8"],
    [0.75, "#475569"],
    [1.0, "#0f172a"],
]


def color_hex(token: str, *, grayscale: bool = False) -> str:
    c = HSL_TOKENS[token]
    return c.to_grayscale_hex() if grayscale else c.to_hex()


def color_rgba(token: str, alpha: float = 1.0, *, grayscale: bool = False) -> str:
    c = HSL_TOKENS[token]
    if grayscale:
        r, g, b = colorsys.hls_to_rgb(c.h / 360.0, c.l / 100.0, c.s / 100.0)
        v = int(round((0.2126 * r + 0.7152 * g + 0.0722 * b) * 255))
        return f"rgba({v}, {v}, {v}, {alpha:.3f})"
    return c.to_rgba(alpha)


def income_color_map(*, grayscale: bool = False) -> dict[str, str]:
    return {
        label: (c.to_grayscale_hex() if grayscale else c.to_hex())
        for label, c in INCOME_GROUP_HSL.items()
    }


def sequential_scale(kind: str = "blue", *, grayscale: bool = False) -> list[list[object]]:
    if grayscale:
        return SEQUENTIAL_GRAY_SCALE
    if kind == "orange":
        return SEQUENTIAL_ORANGE_SCALE
    return SEQUENTIAL_BLUE_SCALE


def get_hsl_palette_table() -> list[dict[str, str]]:
    """Return structured HSL metadata for display in the Design & Accessibility section."""
    rows: list[dict[str, str]] = []
    labels = {
        "ink_primary": "Chữ chính / Tiêu đề",
        "ink_secondary": "Chú thích / Nhãn trục",
        "muted_context": "Dữ liệu bối cảnh (Nền xám)",
        "accent_primary": "Màu nhấn chính (Focus)",
        "accent_clean": "Tích cực / Năng lượng sạch",
        "accent_warning": "Cảnh báo / Phát thải cao",
    }
    for key, desc in labels.items():
        c = HSL_TOKENS[key]
        rows.append(
            {
                "Vai trò": desc,
                "Hệ màu HSL": c.to_css(),
                "Mã Hex": c.to_hex(),
                "Khi in trắng đen (Grayscale)": c.to_grayscale_hex(),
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
    x_title: str | None = None,
    y_title: str | None = None,
    x_grid: bool = False,
    y_grid: bool = True,
    margin_extra_bottom: int = 0,
) -> go.Figure:
    """Apply Storytelling with Data decluttering & visual hierarchy defaults to any Plotly figure."""
    ink = color_hex("ink_primary", grayscale=grayscale)
    sub_ink = color_hex("ink_secondary", grayscale=grayscale)
    grid_rgba = "rgba(148, 163, 184, 0.22)"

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
            y=0.97,
            yanchor="top",
            font=dict(size=16, color=ink),
        ),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0.0,
            title=None,
            font=dict(size=11, color=sub_ink),
        ),
        margin=dict(l=55, r=30, t=88 if subtitle else 62, b=58 + margin_extra_bottom),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor="#cbd5e1", font=dict(size=12, color=ink)),
    )

    fig.update_xaxes(
        title_text=x_title,
        showgrid=x_grid,
        gridcolor=grid_rgba,
        griddash="dot",
        showline=True,
        linecolor="#cbd5e1",
        zeroline=False,
        tickfont=dict(color=sub_ink, size=11),
        title_font=dict(color=sub_ink, size=12),
    )
    fig.update_yaxes(
        title_text=y_title,
        showgrid=y_grid,
        gridcolor=grid_rgba,
        griddash="dot",
        showline=False,
        zeroline=False,
        tickfont=dict(color=sub_ink, size=11),
        title_font=dict(color=sub_ink, size=12),
    )

    if source_note:
        fig.add_annotation(
            text=source_note,
            xref="paper",
            yref="paper",
            x=0.0,
            y=-0.16,
            showarrow=False,
            xanchor="left",
            yanchor="top",
            font=dict(size=10, color=sub_ink),
        )
    return fig


def inject_dashboard_css() -> str:
    return """
    <style>
    .stApp {
        background-color: #FAFAFA;
        color: #1E293B;
    }
    .hero-box {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 5px solid #2563EB;
        border-radius: 10px;
        padding: 1.15rem 1.4rem;
        margin-bottom: 1rem;
    }
    .hero-kicker {
        font-size: 0.78rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #64748B;
        font-weight: 600;
        margin-bottom: 0.25rem;
    }
    .hero-title {
        font-size: 1.75rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
        margin-bottom: 0.35rem;
    }
    .hero-sub {
        font-size: 0.95rem;
        color: #475569;
        margin: 0;
    }
    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.85rem 1rem;
    }
    .story-callout {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #0284C7;
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin: 0.6rem 0 1rem 0;
        font-size: 0.92rem;
        color: #334155;
    }
    </style>
    """
