"""Generate minimalist academic SVG diagrams in LaTeX / TikZ monochrome style."""
from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "assets" / "images"

FONT = "'Cambria', 'Times New Roman', Georgia, serif"
SANS = "'Segoe UI', Arial, sans-serif"

WHITE = "#FFFFFF"
LIGHT = "#F5F6F7"
SHADE = "#E9ECEF"
ACCENT_FILL = "#EDF2F7"
ACCENT_LINE = "#2C5282"
INK = "#111827"
MUTED = "#4B5563"
LINE = "#1F2937"
FAINT = "#CBD5E1"


def svg_wrap(width: int, height: int, body: str, title: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{title}">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="{LINE}" />
    </marker>
    <marker id="arr-acc" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="{ACCENT_LINE}" />
    </marker>
    <pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1="0" y1="0" x2="0" y2="6" stroke="{ACCENT_LINE}" stroke-width="1.3" stroke-opacity="0.55"/>
    </pattern>
  </defs>
  <rect x="0" y="0" width="{width}" height="{height}" fill="{WHITE}"/>
  {body}
</svg>
"""


def build_data_pipeline_svg() -> str:
    w, h = 920, 260
    body = f"""
  <!-- Stage headers -->
  <text x="106" y="24" text-anchor="middle" font-family="{SANS}" font-size="11" font-weight="600" fill="{MUTED}">(1) Nguồn dữ liệu</text>
  <text x="336" y="24" text-anchor="middle" font-family="{SANS}" font-size="11" font-weight="600" fill="{MUTED}">(2) Xác thực &amp; Hợp nhất</text>
  <text x="566" y="24" text-anchor="middle" font-family="{SANS}" font-size="11" font-weight="600" fill="{MUTED}">(3) Kiểm toán &amp; Nội suy</text>
  <text x="804" y="24" text-anchor="middle" font-family="{SANS}" font-size="11" font-weight="600" fill="{MUTED}">(4) Ba tầng phân tích</text>

  <!-- Col 1: Sources -->
  <rect x="20" y="42" width="172" height="52" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="106" y="64" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="600" fill="{INK}">OWID CO₂</text>
  <text x="106" y="81" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">56.269 dòng (1990–2025)</text>

  <rect x="20" y="110" width="172" height="52" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="106" y="132" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="600" fill="{INK}">OWID Energy</text>
  <text x="106" y="149" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">23.377 dòng (1990–2024)</text>

  <rect x="20" y="178" width="172" height="52" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="106" y="200" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="600" fill="{INK}">World Bank API</text>
  <text x="106" y="217" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">4 nhóm thu nhập (ISO-3)</text>

  <!-- Connectors 1 -> 2 -->
  <line x1="192" y1="68" x2="220" y2="68" stroke="{LINE}" stroke-width="1.1"/>
  <line x1="192" y1="136" x2="246" y2="136" stroke="{LINE}" stroke-width="1.1" marker-end="url(#arr)"/>
  <line x1="192" y1="204" x2="220" y2="204" stroke="{LINE}" stroke-width="1.1"/>
  <line x1="220" y1="68" x2="220" y2="204" stroke="{LINE}" stroke-width="1.1"/>

  <!-- Col 2: Verify & Merge -->
  <rect x="248" y="54" width="176" height="164" rx="2" fill="{LIGHT}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="336" y="80" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="600" fill="{INK}">Tiền xử lý chuẩn hóa</text>
  <line x1="264" y1="90" x2="408" y2="90" stroke="{FAINT}" stroke-width="1"/>
  <text x="262" y="112" font-family="{SANS}" font-size="11" fill="{INK}">• Kiểm chứng SHA-256</text>
  <text x="262" y="132" font-family="{SANS}" font-size="11" fill="{INK}">• Khóa ghép (country, year)</text>
  <text x="262" y="152" font-family="{SANS}" font-size="11" fill="{INK}">• Lọc 218 mã ISO-3</text>
  <text x="262" y="172" font-family="{SANS}" font-size="11" fill="{INK}">• Tách chuỗi World</text>
  <text x="262" y="196" font-family="{SANS}" font-size="10" fill="{MUTED}">CO₂/Điện: 2024 · GDP: 2022</text>

  <!-- Connector 2 -> 3 -->
  <line x1="424" y1="136" x2="476" y2="136" stroke="{LINE}" stroke-width="1.1" marker-end="url(#arr)"/>

  <!-- Col 3: Audit -->
  <rect x="478" y="54" width="176" height="164" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="566" y="80" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="600" fill="{INK}">Kiểm toán dữ liệu</text>
  <line x1="494" y1="90" x2="638" y2="90" stroke="{FAINT}" stroke-width="1"/>
  <text x="492" y="112" font-family="{SANS}" font-size="11" fill="{INK}">• Ngoại lai Tukey 1,5×IQR</text>
  <text x="492" y="132" font-family="{SANS}" font-size="11" fill="{INK}">• Bản đồ khuyết (1950–2025)</text>
  <text x="492" y="152" font-family="{SANS}" font-size="11" fill="{INK}">• Nội suy nội bộ ≤ 2 năm</text>
  <text x="492" y="172" font-family="{SANS}" font-size="11" fill="{INK}">• Đối chứng KS mô tả</text>
  <text x="492" y="196" font-family="{SANS}" font-size="10" fill="{MUTED}">Gắn cờ riêng, không gán 0</text>

  <!-- Connectors 3 -> 4 -->
  <line x1="654" y1="136" x2="682" y2="136" stroke="{LINE}" stroke-width="1.1"/>
  <line x1="682" y1="68" x2="682" y2="204" stroke="{LINE}" stroke-width="1.1"/>
  <line x1="682" y1="68" x2="708" y2="68" stroke="{LINE}" stroke-width="1.1" marker-end="url(#arr)"/>
  <line x1="682" y1="136" x2="708" y2="136" stroke="{LINE}" stroke-width="1.1" marker-end="url(#arr)"/>
  <line x1="682" y1="204" x2="708" y2="204" stroke="{LINE}" stroke-width="1.1" marker-end="url(#arr)"/>

  <!-- Col 4: Outputs -->
  <rect x="710" y="42" width="188" height="52" rx="2" fill="{ACCENT_FILL}" stroke="{ACCENT_LINE}" stroke-width="1.2"/>
  <text x="804" y="64" text-anchor="middle" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">Toàn cầu &amp; Việt Nam</text>
  <text x="804" y="81" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">Phát thải, ASEAN-6, cơ cấu điện</text>

  <rect x="710" y="110" width="188" height="52" rx="2" fill="{ACCENT_FILL}" stroke="{ACCENT_LINE}" stroke-width="1.2"/>
  <text x="804" y="132" text-anchor="middle" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">Động lực &amp; Đa biến</text>
  <text x="804" y="149" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">Kaya, tách rời, LOESS, Spearman</text>

  <rect x="710" y="178" width="188" height="52" rx="2" fill="{ACCENT_FILL}" stroke="{ACCENT_LINE}" stroke-width="1.2"/>
  <text x="804" y="200" text-anchor="middle" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">Suy luận &amp; Dự báo 2035</text>
  <text x="804" y="217" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">Kruskal–Wallis, Bootstrap, Backtest</text>
"""
    return svg_wrap(w, h, body, "Sơ đồ quy trình dữ liệu và kiểm định")


def build_carbon_boundary_svg() -> str:
    w, h = 900, 235
    body = f"""
  <!-- Top equation -->
  <rect x="45" y="16" width="810" height="36" rx="2" fill="{LIGHT}" stroke="{FAINT}" stroke-width="1"/>
  <text x="450" y="39" text-anchor="middle" font-family="{FONT}" font-size="13.5" fill="{INK}">
    CO₂ (Hàng hóa sử dụng)  =  CO₂ (Sản xuất trong nước)  +  CO₂ tạo ra hàng nhập khẩu  −  CO₂ tạo ra hàng xuất khẩu
  </text>

  <!-- Left box: Manufacturing / Exporting country -->
  <rect x="30" y="76" width="295" height="136" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.2"/>
  <rect x="30" y="76" width="295" height="28" fill="{SHADE}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="177" y="95" text-anchor="middle" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">Nước gia công / xuất khẩu hàng hóa</text>
  <text x="46" y="126" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">VD: Trung Quốc, Việt Nam, Ấn Độ</text>
  <text x="46" y="148" font-family="{SANS}" font-size="11" fill="{MUTED}">• Nhà máy trong nước gánh khí thải hàng xuất khẩu</text>
  <text x="46" y="168" font-family="{SANS}" font-size="11" fill="{MUTED}">• CO₂ sản xuất trong nước &gt; CO₂ hàng sử dụng</text>
  <text x="46" y="194" font-family="{SANS}" font-size="11" font-style="italic" fill="{ACCENT_LINE}">→ Thước đo sản xuất cao hơn nhu cầu nội địa</text>

  <!-- Center arrows -->
  <line x1="332" y1="126" x2="564" y2="126" stroke="{LINE}" stroke-width="1.5" marker-end="url(#arr)"/>
  <text x="448" y="116" text-anchor="middle" font-family="{SANS}" font-size="11" font-weight="600" fill="{INK}">Hàng hóa kèm khí thải sản xuất</text>

  <line x1="568" y1="172" x2="336" y2="172" stroke="{MUTED}" stroke-width="1.2" stroke-dasharray="5,4" marker-end="url(#arr)"/>
  <text x="452" y="190" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">Đơn hàng mua sắm từ nước nhập khẩu</text>

  <!-- Right box: Importing / Consuming country -->
  <rect x="575" y="76" width="295" height="136" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.2"/>
  <rect x="575" y="76" width="295" height="28" fill="{ACCENT_FILL}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="722" y="95" text-anchor="middle" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">Nước nhập khẩu / sử dụng hàng hóa</text>
  <text x="591" y="126" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">VD: Hoa Kỳ, Đức, Vương quốc Anh</text>
  <text x="591" y="148" font-family="{SANS}" font-size="11" fill="{MUTED}">• Mua hàng công nghiệp sản xuất ở nước ngoài</text>
  <text x="591" y="168" font-family="{SANS}" font-size="11" fill="{MUTED}">• CO₂ hàng sử dụng &gt; CO₂ sản xuất trong nước</text>
  <text x="591" y="194" font-family="{SANS}" font-size="11" font-style="italic" fill="{ACCENT_LINE}">→ Phải xét cả hai chuẩn mới thấy giảm thực</text>
"""
    return svg_wrap(w, h, body, "Sơ đồ ranh giới tính CO2 sản xuất trong nước và hàng hóa sử dụng")


def build_kaya_vietnam_svg() -> str:
    w, h = 920, 235
    body = f"""
  <!-- Equation nodes -->
  <!-- P -->
  <rect x="18" y="34" width="144" height="118" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="90" y="56" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">Dân số</text>
  <text x="90" y="84" text-anchor="middle" font-family="{FONT}" font-size="20" font-style="italic" font-weight="700" fill="{INK}">P</text>
  <line x1="36" y1="98" x2="144" y2="98" stroke="{FAINT}" stroke-width="1"/>
  <text x="90" y="120" text-anchor="middle" font-family="{SANS}" font-size="14" font-weight="700" fill="{INK}">+14,0%</text>
  <text x="90" y="138" text-anchor="middle" font-family="{SANS}" font-size="10" fill="{MUTED}">87,5 → 99,7 triệu</text>

  <text x="176" y="96" text-anchor="middle" font-family="{FONT}" font-size="18" fill="{MUTED}">×</text>

  <!-- GDP/P -->
  <rect x="190" y="34" width="154" height="118" rx="2" fill="{LIGHT}" stroke="{LINE}" stroke-width="1.6"/>
  <text x="267" y="56" text-anchor="middle" font-family="{SANS}" font-size="10.5" font-weight="600" fill="{INK}">Thu nhập / người</text>
  <text x="267" y="84" text-anchor="middle" font-family="{FONT}" font-size="19" font-weight="700" fill="{INK}">GDP / <tspan font-style="italic">P</tspan></text>
  <line x1="208" y1="98" x2="326" y2="98" stroke="{FAINT}" stroke-width="1"/>
  <text x="267" y="120" text-anchor="middle" font-family="{SANS}" font-size="14" font-weight="700" fill="{INK}">+76,8%</text>
  <text x="267" y="138" text-anchor="middle" font-family="{SANS}" font-size="10" fill="{MUTED}">Động lực tăng chính</text>

  <text x="358" y="96" text-anchor="middle" font-family="{FONT}" font-size="18" fill="{MUTED}">×</text>

  <!-- E/GDP -->
  <rect x="372" y="34" width="154" height="118" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.2"/>
  <text x="449" y="56" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{MUTED}">Cường độ năng lượng</text>
  <text x="449" y="84" text-anchor="middle" font-family="{FONT}" font-size="19" font-weight="700" fill="{INK}"><tspan font-style="italic">E</tspan> / GDP</text>
  <line x1="390" y1="98" x2="508" y2="98" stroke="{FAINT}" stroke-width="1"/>
  <text x="449" y="120" text-anchor="middle" font-family="{SANS}" font-size="14" font-weight="700" fill="{INK}">+18,8%</text>
  <text x="449" y="138" text-anchor="middle" font-family="{SANS}" font-size="10" fill="{MUTED}">1,31 → 1,55 kWh/USD</text>

  <text x="540" y="96" text-anchor="middle" font-family="{FONT}" font-size="18" fill="{MUTED}">×</text>

  <!-- CO2/E -->
  <rect x="554" y="34" width="154" height="118" rx="2" fill="{ACCENT_FILL}" stroke="{ACCENT_LINE}" stroke-width="1.3"/>
  <text x="631" y="56" text-anchor="middle" font-family="{SANS}" font-size="10.5" font-weight="600" fill="{ACCENT_LINE}">Cường độ carbon</text>
  <text x="631" y="84" text-anchor="middle" font-family="{FONT}" font-size="19" font-weight="700" fill="{INK}">CO₂ / <tspan font-style="italic">E</tspan></text>
  <line x1="572" y1="98" x2="690" y2="98" stroke="{FAINT}" stroke-width="1"/>
  <text x="631" y="120" text-anchor="middle" font-family="{SANS}" font-size="14" font-weight="700" fill="{ACCENT_LINE}">−4,2%</text>
  <text x="631" y="138" text-anchor="middle" font-family="{SANS}" font-size="10" fill="{MUTED}">Giảm nhờ điện tái tạo</text>

  <text x="724" y="96" text-anchor="middle" font-family="{FONT}" font-size="20" font-weight="700" fill="{INK}">=</text>

  <!-- Total CO2 -->
  <rect x="740" y="34" width="162" height="118" rx="2" fill="{SHADE}" stroke="{LINE}" stroke-width="1.6"/>
  <text x="821" y="56" text-anchor="middle" font-family="{SANS}" font-size="10.5" font-weight="600" fill="{INK}">Tổng phát thải</text>
  <text x="821" y="84" text-anchor="middle" font-family="{FONT}" font-size="20" font-weight="700" fill="{INK}">CO₂</text>
  <line x1="758" y1="98" x2="884" y2="98" stroke="{FAINT}" stroke-width="1"/>
  <text x="821" y="120" text-anchor="middle" font-family="{SANS}" font-size="15" font-weight="700" fill="{INK}">+129,4%</text>
  <text x="821" y="138" text-anchor="middle" font-family="{SANS}" font-size="10" fill="{MUTED}">141,0 → 323,4 Mt (2022)</text>

  <!-- Under-braces grouping scale vs carbon intensity -->
  <path d="M 24 162 L 24 172 L 520 172 L 520 162" fill="none" stroke="{LINE}" stroke-width="1"/>
  <text x="272" y="192" text-anchor="middle" font-family="{SANS}" font-size="11" fill="{INK}">Nhóm hiệu ứng quy mô &amp; công nghiệp hóa (cùng chiều tăng)</text>

  <path d="M 560 162 L 560 172 L 702 172 L 702 162" fill="none" stroke="{ACCENT_LINE}" stroke-width="1"/>
  <text x="631" y="192" text-anchor="middle" font-family="{SANS}" font-size="11" fill="{ACCENT_LINE}">Chưa đủ bù đắp</text>

  <text x="460" y="220" text-anchor="middle" font-family="{SANS}" font-size="10.5" font-style="italic" fill="{MUTED}">Số liệu Việt Nam 2010–2022 (năm cuối đủ GDP); đến năm 2024 tổng CO₂ đạt 357,5 Mt (+153,6% so với 2010).</text>
"""
    return svg_wrap(w, h, body, "Sơ đồ phân rã đồng nhất thức Kaya cho Việt Nam 2010-2022")


def build_expanding_backtest_svg() -> str:
    w, h = 920, 250
    rows = [
        ("Vòng 1", "2000–2019", "2020", 250),
        ("Vòng 2", "2000–2020", "2021", 285),
        ("Vòng 3", "2000–2021", "2022", 320),
        ("Vòng 4", "2000–2022", "2023", 355),
        ("Vòng 5", "2000–2023", "2024", 390),
    ]
    bars = []
    y0 = 42
    for i, (label, train_lbl, test_lbl, train_w) in enumerate(rows):
        y = y0 + i * 32
        bars.append(f'<text x="22" y="{y+16}" font-family="{SANS}" font-size="11" font-weight="600" fill="{INK}">{label}</text>')
        bars.append(f'<rect x="78" y="{y}" width="{train_w}" height="22" rx="1" fill="{SHADE}" stroke="{LINE}" stroke-width="1"/>')
        bars.append(f'<text x="{78 + train_w/2:.0f}" y="{y+15}" text-anchor="middle" font-family="{SANS}" font-size="10.5" fill="{INK}">Huấn luyện ({train_lbl})</text>')
        bars.append(f'<rect x="{78 + train_w + 4}" y="{y}" width="54" height="22" rx="1" fill="url(#hatch)" stroke="{ACCENT_LINE}" stroke-width="1.2"/>')
        bars.append(f'<text x="{78 + train_w + 31}" y="{y+15}" text-anchor="middle" font-family="{SANS}" font-size="10.5" font-weight="700" fill="{INK}">{test_lbl}</text>')
    bars_svg = "\n  ".join(bars)

    body = f"""
  <!-- Left: Expanding Window -->
  <text x="78" y="24" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">(a) Kiểm định cuốn chiếu mở rộng (không rò rỉ tương lai)</text>
  {bars_svg}

  <!-- Legend -->
  <rect x="78" y="212" width="16" height="12" fill="{SHADE}" stroke="{LINE}" stroke-width="1"/>
  <text x="100" y="222" font-family="{SANS}" font-size="10.5" fill="{MUTED}">Tập huấn luyện</text>
  <rect x="200" y="212" width="16" height="12" fill="url(#hatch)" stroke="{ACCENT_LINE}" stroke-width="1.2"/>
  <text x="222" y="222" font-family="{SANS}" font-size="10.5" fill="{MUTED}">Điểm kiểm định ngoài mẫu (h ∈ {{1, 3, 6}} năm)</text>

  <!-- Divider -->
  <line x1="560" y1="16" x2="560" y2="232" stroke="{FAINT}" stroke-width="1" stroke-dasharray="4,4"/>

  <!-- Right: CI vs PI schematic -->
  <text x="582" y="24" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{INK}">(b) Phân biệt Khoảng tin cậy (CI) &amp; Khoảng dự báo (PI)</text>

  <rect x="582" y="42" width="316" height="78" rx="2" fill="{WHITE}" stroke="{LINE}" stroke-width="1.1"/>
  <text x="596" y="64" font-family="{SANS}" font-size="12" font-weight="700" fill="{INK}">Khoảng tin cậy — 95% CI</text>
  <text x="596" y="84" font-family="{SANS}" font-size="11" fill="{MUTED}">• Đo bất định của giá trị trung bình / xu hướng.</text>
  <text x="596" y="102" font-family="{SANS}" font-size="11" fill="{MUTED}">• Hẹp hơn; dùng khi so sánh nhóm (Bootstrap CI).</text>

  <rect x="582" y="136" width="316" height="84" rx="2" fill="{ACCENT_FILL}" stroke="{ACCENT_LINE}" stroke-width="1.2"/>
  <text x="596" y="158" font-family="{SANS}" font-size="12" font-weight="700" fill="{ACCENT_LINE}">Khoảng dự báo — 95% PI</text>
  <text x="596" y="178" font-family="{SANS}" font-size="11" fill="{INK}">• Gồm sai số ước lượng mô hình + nhiễu tương lai.</text>
  <text x="596" y="196" font-family="{SANS}" font-size="11" fill="{INK}">• Luôn rộng hơn CI; bắt buộc dùng cho dự báo 2035.</text>
"""
    return svg_wrap(w, h, body, "Sơ đồ kiểm định cuốn chiếu và phân biệt CI với PI")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "diagram_data_pipeline.svg": build_data_pipeline_svg(),
        "diagram_carbon_boundary.svg": build_carbon_boundary_svg(),
        "diagram_kaya_vietnam.svg": build_kaya_vietnam_svg(),
        "diagram_expanding_backtest.svg": build_expanding_backtest_svg(),
    }
    for name, content in files.items():
        path = OUT_DIR / name
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path.relative_to(PROJECT_ROOT)} ({len(content):,} bytes)")


if __name__ == "__main__":
    main()
