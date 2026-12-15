"""Build the SGU26 Final Defense Presentation (slides/final.pptx) in Minimalist IEA / McKinsey style."""
from __future__ import annotations

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "docs" / "figures"
IMG_DIR = ROOT / "assets" / "images"
DEMO_DIR = ROOT / "demo"
OUT_PATH = ROOT / "slides" / "final.pptx"

FONT = "Segoe UI"

# Minimalist IEA / McKinsey functional palette (color only for meaning)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SUBTLE = RGBColor(0xF8, 0xFA, 0xFC)     # Ultra-light neutral callout strip
LINE = RGBColor(0xE2, 0xE8, 0xF0)       # Hairline 0.5pt divider
INK = RGBColor(0x11, 0x18, 0x27)        # Deep charcoal primary text
SLATE = RGBColor(0x33, 0x41, 0x55)      # Dark slate secondary headings
BODY = RGBColor(0x47, 0x55, 0x69)       # Calm body text
MUTED = RGBColor(0x64, 0x74, 0x8B)      # Captions / footers
CLEAN = RGBColor(0x0F, 0x76, 0x6E)      # Functional accent: Renewables / Clean
ALERT = RGBColor(0xB4, 0x53, 0x09)      # Functional accent: CO2 / Coal warning


def set_bg(slide, color: RGBColor = WHITE) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_line(slide, x, y, w, h, color: RGBColor = LINE):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def add_rect(slide, x, y, w, h, fill_color: RGBColor, line_color: RGBColor | None = None, line_pt: float = 0.6):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_pt)
    return shape


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text: str,
    *,
    size: float = 13,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = INK,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def add_points(slide, x, y, w, h, items: list[tuple[str, str]], size: float = 12.5, space_after: float = 10):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for i, (lead, rest) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(space_after)
        r0 = p.add_run()
        r0.text = lead
        r0.font.name = FONT
        r0.font.size = Pt(size)
        r0.font.bold = True
        r0.font.color.rgb = INK
        r1 = p.add_run()
        r1.text = rest
        r1.font.name = FONT
        r1.font.size = Pt(size)
        r1.font.bold = False
        r1.font.color.rgb = BODY
    return tb


def add_image_fit(slide, path: Path, x, y, w, h) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Missing image: {path}")
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(w / iw, h / ih)
    fw, fh = iw * ratio, ih * ratio
    fx = x + (w - fw) / 2.0
    fy = y + (h - fh) / 2.0
    slide.shapes.add_picture(str(path), Inches(fx), Inches(fy), width=Inches(fw), height=Inches(fh))


def add_stat_block(slide, x, y, w, label: str, value: str, note: str, accent: RGBColor = INK) -> None:
    """Borderless IEA / McKinsey typographic stat callout with thin top hairline."""
    add_line(slide, x, y, w, 0.025, accent)
    add_text(slide, x, y + 0.08, w, 0.24, label.upper(), size=9.5, bold=True, color=MUTED)
    add_text(slide, x, y + 0.30, w, 0.56, value, size=30, bold=True, color=accent)
    add_text(slide, x, y + 0.88, w, 0.42, note, size=11, color=BODY)


def add_takeaway_strip(slide, y, text: str, accent: RGBColor = INK) -> None:
    """Subtle McKinsey bottom takeaway strip with thin left accent."""
    add_rect(slide, 0.55, y, 12.23, 0.64, SUBTLE)
    add_line(slide, 0.55, y, 0.05, 0.64, accent)
    add_text(slide, 0.74, y + 0.09, 11.90, 0.48, text, size=12, color=INK, valign=MSO_ANCHOR.MIDDLE)


def add_header(slide, num: int, section: str, action_title: str, sub_tracker: str, phase: int = 1) -> None:
    set_bg(slide, WHITE)
    # Ultra-clean top metadata row
    add_text(slide, 0.55, 0.16, 7.5, 0.24, f"SGU26   /   {section.upper()}", size=9.5, bold=True, color=MUTED)
    if 1 <= phase <= 5:
        for seg in range(1, 6):
            sx = 9.35 + (seg - 1) * 0.40
            scol = INK if seg == phase else (MUTED if seg < phase else LINE)
            add_line(slide, sx, 0.26, 0.32, 0.035, scol)
    tag = f"PHỤ LỤC {num - 16:02d}" if num > 16 else f"{num:02d} / 16"
    add_text(slide, 11.55, 0.16, 1.23, 0.24, tag, size=9.5, bold=True, color=INK, align=PP_ALIGN.RIGHT)
    add_line(slide, 0.55, 0.44, 12.23, 0.012, LINE)

    # Consulting-grade Action Title + Sub-tracker
    add_text(slide, 0.55, 0.54, 12.23, 0.52, action_title, size=20.5, bold=True, color=INK)
    add_text(slide, 0.55, 1.04, 12.23, 0.28, sub_tracker, size=11.5, color=MUTED)

    # Whisper-thin footer
    add_line(slide, 0.55, 7.12, 12.23, 0.01, LINE)
    add_text(
        slide,
        0.55,
        7.16,
        12.23,
        0.24,
        "Trường Đại học Sài Gòn · Khoa Toán – Ứng dụng   |   Nguồn: Our World in Data (CO₂ & Energy) & World Bank API (14/12/2026)",
        size=9,
        color=MUTED,
    )


def set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text.strip()


def build_deck() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ==================== SLIDE 1: MINIMALIST COVER ====================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, WHITE)
    add_line(s1, 0, 0, 0.10, 7.5, INK)
    if (IMG_DIR / "sgu_logo.png").exists():
        add_image_fit(s1, IMG_DIR / "sgu_logo.png", 0.55, 0.46, 0.80, 0.80)
    add_text(s1, 1.48, 0.50, 5.8, 0.30, "TRƯỜNG ĐẠI HỌC SÀI GÒN", size=13, bold=True, color=INK)
    add_text(s1, 1.48, 0.80, 5.8, 0.28, "KHOA TOÁN – ỨNG DỤNG  ·  BÁO CÁO ĐỒ ÁN CUỐI KỲ", size=10, bold=True, color=MUTED)
    add_line(s1, 0.55, 1.42, 6.65, 0.012, LINE)

    add_text(
        s1,
        0.55,
        1.78,
        6.75,
        2.30,
        "Chuyển dịch Năng lượng\nvà Phát thải CO₂ Toàn cầu\n(1990–2025)",
        size=32,
        bold=True,
        color=INK,
    )
    add_text(
        s1,
        0.55,
        4.15,
        6.60,
        0.72,
        "Nghiên cứu trường hợp Nghịch lý Điện sạch tại Việt Nam\ntrong bối cảnh ASEAN-6 và Thế giới",
        size=15,
        color=BODY,
    )
    add_line(s1, 0.55, 5.05, 6.65, 0.012, LINE)
    add_text(
        s1,
        0.55,
        5.24,
        6.65,
        1.55,
        "Nhóm thực hiện:  Phạm Hoàng Tiến (3123580051)  ·  Thạch Ngọc Thảo (3123580046)\n"
        "                         Nguyễn Thái Tú (3123580058)\n\n"
        "Giảng viên hướng dẫn: TS. Vũ Ngọc Thanh Sang   ·   TP. Hồ Chí Minh, 12/2026",
        size=11.5,
        color=BODY,
    )

    add_image_fit(s1, IMG_DIR / "vietnam_wind_baclieu.jpg", 7.60, 0.46, 5.25, 6.10)
    add_text(
        s1,
        7.60,
        6.65,
        5.25,
        0.38,
        "Điện gió ngoài khơi Bạc Liêu, Việt Nam  ·  Wikimedia Commons (CC BY-SA 3.0)",
        size=9.5,
        italic=True,
        color=MUTED,
        align=PP_ALIGN.RIGHT,
    )
    set_notes(s1, "[TV1: Phạm Hoàng Tiến | 0:00–0:30]\nChào Thầy và các bạn. Hôm nay nhóm trình bày đồ án cuối kỳ môn Trực quan hóa Dữ liệu với câu chuyện trọng tâm: Nghịch lý Điện sạch tại Việt Nam giai đoạn 2010–2024 đặt trong bức tranh toàn cầu 1990–2025.")

    # ==================== SLIDE 2: IEA 3-COLUMN HOOK + DIPTYCH ====================
    s2 = prs.slides.add_slide(blank)
    add_header(
        s2,
        2,
        "Đặt vấn đề",
        "Điện tái tạo Việt Nam tăng lên 42,28% — nhưng tổng CO₂ vẫn tăng +153,55%",
        "Việt Nam, giai đoạn 2010–2024  ·  Tỷ trọng (%) dễ gây ngộ nhận khi tách rời khỏi quy mô tuyệt đối",
        phase=1,
    )
    # 3-column IEA borderless stat strip
    add_stat_block(s2, 0.55, 1.50, 3.80, "Tỷ trọng điện tái tạo (2024)", "42,28%", "+11,08 điểm % so với 2010 · Dẫn đầu ASEAN-6", CLEAN)
    add_stat_block(s2, 4.76, 1.50, 3.80, "Tổng CO₂ lãnh thổ (2024)", "357,45 Mt", "+153,55% so với 140,98 Mt năm 2010", ALERT)
    add_stat_block(s2, 8.97, 1.50, 3.80, "Hệ thống câu hỏi", "Q1 – Q5", "Toàn cầu 1990–2025 · Việt Nam & ASEAN 2010–2024", INK)

    # Clean borderless diptych below with subtle center divider
    add_image_fit(s2, IMG_DIR / "vietnam_wind_baclieu.jpg", 0.55, 3.05, 5.88, 3.55)
    add_text(s2, 0.55, 6.66, 5.88, 0.32, "Mặt 1 · Năng lượng tái tạo mở rộng nhanh (sản lượng gấp 4,48 lần)", size=11.5, bold=True, color=CLEAN)

    add_line(s2, 6.66, 3.05, 0.012, 3.90, LINE)

    add_image_fit(s2, IMG_DIR / "vietnam_coal_mongduong.png", 6.90, 3.05, 5.88, 3.55)
    add_text(s2, 6.90, 6.66, 5.88, 0.32, "Mặt 2 · Nhiệt điện than vẫn tăng công suất gánh phụ tải nền (+112,12 TWh)", size=11.5, bold=True, color=ALERT)
    set_notes(s2, "[TV1: Phạm Hoàng Tiến | 0:30–1:15]\nMở đầu bằng nghịch lý thực tế: khi tỷ trọng điện tái tạo vượt 42%, phản xạ tự nhiên là nghĩ CO₂ sẽ giảm. Thực tế tổng CO₂ lãnh thổ tăng +153,55%. Đây là mạch chuyện xuyên suốt 5 câu hỏi Q1–Q5.")

    # ==================== SLIDE 3: FULL-WIDTH PIPELINE CANVAS ====================
    s3 = prs.slides.add_slide(blank)
    add_header(
        s3,
        3,
        "Dữ liệu & Phương pháp",
        "Quy trình tích hợp khóa SHA-256, lọc 218 quốc gia và chuẩn hóa 5 nhóm thang đo",
        "OWID CO₂ (56.269 dòng) + OWID Energy (23.377 dòng) + World Bank API (bản lưu 14/12/2026)",
        phase=1,
    )
    add_image_fit(s3, IMG_DIR / "diagram_data_pipeline.png", 0.55, 1.48, 12.23, 3.65)
    add_line(s3, 0.55, 5.26, 12.23, 0.012, LINE)

    # 3 clean horizontal columns below (IEA driver style)
    add_text(s3, 0.55, 5.42, 3.85, 0.28, "01 · ĐỦ 5 NHÓM THANG ĐO", size=10.5, bold=True, color=INK)
    add_text(s3, 0.55, 5.72, 3.85, 1.20, "Định danh (ISO-3), Thứ tự (4 nhóm thu nhập), Tỉ lệ (CO₂, TWh), Thời gian (1990–2025) và Không gian địa lý.", size=11.5, color=BODY)

    add_text(s3, 4.74, 5.42, 3.85, 0.28, "02 · MỐC NĂM THEO ĐỘ PHỦ", size=10.5, bold=True, color=INK)
    add_text(s3, 4.74, 5.72, 3.85, 1.20, "Tự động chọn năm mới nhất đạt ngưỡng: CO₂ năm 2025 (>=150 nước), Điện năm 2024 (>=150 nước), GDP năm 2022 (>=120 nước).", size=11.5, color=BODY)

    add_text(s3, 8.93, 5.42, 3.85, 0.28, "03 · CHỐNG CỘNG TRÙNG", size=10.5, bold=True, color=INK)
    add_text(s3, 8.93, 5.72, 3.85, 1.20, "Tách riêng chuỗi World và vùng tổng hợp; cố định nhóm thu nhập World Bank để loại trừ bước nhảy giả lịch sử.", size=11.5, color=BODY)
    set_notes(s3, "[TV1: Phạm Hoàng Tiến | 1:15–2:00]\nTrình bày quy trình từ dữ liệu thô đến 3 tầng phân tích. Nhấn mạnh kỷ luật tái lập bằng SHA-256 và quy tắc chọn mốc năm theo độ phủ thay vì ngoại suy GDP.")

    # ==================== SLIDE 4: MCKINSEY 30/70 SPLIT — EDA ====================
    s4 = prs.slides.add_slide(blank)
    add_header(
        s4,
        4,
        "Phân tích Khám phá (EDA)",
        "Phân phối lệch phải mạnh: giữ nguyên ngoại lai dầu khí, chỉ nội suy nội bộ <= 2 năm",
        "Kiểm toán dữ liệu khuyết theo thập kỷ (1950–2025) và hàng rào ngoại lai Tukey 1,5×IQR",
        phase=1,
    )
    # Left 30% Takeaway Sidebar
    add_stat_block(s4, 0.55, 1.54, 3.55, "Ngưỡng Tukey CO₂/người (2025)", "12,71 tấn", "Giữ nguyên ngoại lai thật (Qatar, Kuwait) và dùng trung vị.", INK)
    add_line(s4, 0.55, 3.05, 3.55, 0.012, LINE)
    add_points(
        s4,
        0.55,
        3.24,
        3.55,
        3.60,
        [
            ("Nội suy cực kỳ thận trọng\n", "Chỉ điền 7 ô khuyết nội bộ (<= 2 năm có đủ hai đầu mút), gắn cờ riêng, không gán 0.\n"),
            ("KS chỉ dùng mô tả\n", "Hai mẫu trước–sau trùng nhau phần lớn, nên không lạm dụng p-value để kết luận tương đương."),
        ],
        size=12,
        space_after=10,
    )
    add_line(s4, 4.30, 1.50, 0.012, 5.45, LINE)
    # Right 68% Borderless Hero Chart
    add_image_fit(s4, FIG_DIR / "02.png", 4.50, 1.50, 8.28, 5.45)
    set_notes(s4, "[TV1: Phạm Hoàng Tiến | 2:00–2:40]\nGiải thích 2 quyết định kỹ thuật quan trọng: không xóa ngoại lai thật của các nước dầu khí dân số nhỏ, và chỉ nội suy nội bộ tối đa 2 năm liên tiếp.")

    # ==================== SLIDE 5: CLEAN 2-ROW USER STORIES MATRIX ====================
    s5 = prs.slides.add_slide(blank)
    add_header(
        s5,
        5,
        "Thiết kế Hướng người dùng",
        "Hai User Stories tách biệt rõ luồng kể chuyện (US1) và luồng kiểm chứng (US2)",
        "Ánh xạ trực tiếp từ nhu cầu người dùng sang hai chế độ tương tác trên Dashboard Streamlit",
        phase=2,
    )
    # Row 1: US1
    add_line(s5, 0.55, 1.55, 12.23, 0.025, INK)
    add_text(s5, 0.55, 1.72, 2.70, 0.60, "01\nCẤP QUẢN LÝ", size=16, bold=True, color=INK)
    add_text(
        s5,
        3.40,
        1.72,
        5.15,
        1.95,
        "\"Là người hoạch định chính sách năng lượng, tôi muốn so sánh trách nhiệm phát thải hiện tại với tích lũy lịch sử, vị thế điện sạch Việt Nam trong ASEAN-6 và triển vọng 2035 để chọn ưu tiên giám sát.\"",
        size=13.5,
        italic=True,
        color=INK,
    )
    add_points(
        s5,
        8.80,
        1.72,
        3.95,
        2.10,
        [
            ("Biểu đồ: ", "4 KPI, Bản đồ P95, Thanh ngang Top N, ASEAN-6, Thác nước CO₂."),
            ("Streamlit: ", "Chế độ Câu chuyện (5 chương) + Mô phỏng What-If cắt giảm than."),
        ],
        size=12,
        space_after=10,
    )

    # Row 2: US2
    add_line(s5, 0.55, 4.20, 12.23, 0.025, SLATE)
    add_text(s5, 0.55, 4.38, 2.70, 0.60, "02\nCHUYÊN VIÊN", size=16, bold=True, color=SLATE)
    add_text(
        s5,
        3.40,
        4.38,
        5.15,
        1.95,
        "\"Là chuyên viên phân tích dữ liệu, tôi muốn kiểm chứng bốn nhân tố Kaya, đánh giá dữ liệu khuyết, kiểm định khác biệt nhóm thu nhập và đo sai số dự báo ngoài mẫu để xác định giới hạn khuyến nghị.\"",
        size=13.5,
        italic=True,
        color=INK,
    )
    add_points(
        s5,
        8.80,
        4.38,
        3.95,
        2.10,
        [
            ("Biểu đồ: ", "Kaya 4 nhân tố, Violin–Box & 95% CI, Dự báo 95% PI, Heatmap khuyết, SPLOM."),
            ("Streamlit: ", "Chế độ Khám phá (5 trang sub-tab toàn chiều rộng) + tải CSV đã lọc."),
        ],
        size=12,
        space_after=10,
    )
    set_notes(s5, "[TV1: Phạm Hoàng Tiến → Chuyển mic sang TV2: Thạch Ngọc Thảo | 2:40–3:20]\nHai User Stories là khung định hướng toàn bộ thiết kế. Sau đây bạn Thạch Ngọc Thảo trình bày phần tối ưu hóa thị giác, hệ màu HSL/WCAG và các phát hiện Q1–Q2.")

    # ==================== SLIDE 6: CENTER-DIVIDED BEFORE vs AFTER ====================
    s6 = prs.slides.add_slide(blank)
    add_header(
        s6,
        6,
        "Tối ưu hóa Thị giác (Gestalt & Data–Ink)",
        "Ba thay đổi thiết kế loại bỏ rác thị giác và giúp nhận diện nước dẫn đầu tức thì",
        "Đối chứng Trước – Sau theo nguyên lý Storytelling with Data trên Top 10 phát thải CO₂ năm 2025",
        phase=2,
    )
    add_text(s6, 0.55, 1.48, 5.80, 0.28, "TRƯỚC TỐI ƯU · NHIỄU MÀU & NHÃN XOAY 45°", size=10.5, bold=True, color=ALERT)
    add_image_fit(s6, FIG_DIR / "04.png", 0.55, 1.80, 5.85, 4.25)

    add_line(s6, 6.66, 1.50, 0.012, 4.55, LINE)

    add_text(s6, 6.90, 1.48, 5.80, 0.28, "SAU TỐI ƯU · THANH NGANG GỐC 0 & MÀU NHẤN CHỌN LỌC", size=10.5, bold=True, color=CLEAN)
    add_image_fit(s6, FIG_DIR / "05.png", 6.90, 1.80, 5.85, 4.25)

    add_takeaway_strip(
        s6,
        6.28,
        "3 nguyên lý áp dụng:  (1) Thanh ngang gốc 0 đọc tên quốc gia tự nhiên;  (2) Thuộc tính tiền chú ý — ngữ cảnh xám nhạt, chỉ nhấn trọng tâm;  (3) Nhãn số trực tiếp cuối thanh giảm chuyển mắt.",
        INK,
    )
    set_notes(s6, "[TV2: Thạch Ngọc Thảo | 3:20–3:55]\nChỉ ra 3 lỗi ở hình trái (màu cầu vồng cạnh tranh, nền lưới dày, nhãn nghiêng) và cách hình phải giải quyết triệt để để mắt người đọc nhận ra Trung Quốc (12.417,5 Mt) ngay lập tức.")

    # ==================== SLIDE 7: FULL-WIDTH WCAG 3-WAY ====================
    s7 = prs.slides.add_slide(blank)
    add_header(
        s7,
        7,
        "Hệ màu HSL & Tiếp cận WCAG 2.2",
        "Bảng màu HSL bảo toàn thông điệp trên cả mô phỏng mù màu và bản in trắng đen",
        "Kiểm chứng độ tương phản CR = (L₁ + 0,05) / (L₂ + 0,05) đạt chuẩn WCAG 2.2 AA (>= 4,5:1 cho chữ)",
        phase=2,
    )
    add_image_fit(s7, FIG_DIR / "06.png", 0.55, 1.48, 12.23, 4.62)
    add_takeaway_strip(
        s7,
        6.28,
        "Mã hóa kép (Dual Encoding):  Không bao giờ chỉ dựa vào sắc độ — luôn kết hợp thứ tự sắp xếp, chiều dài thanh, nhãn trực tiếp và nét liền/nét đứt.",
        CLEAN,
    )
    set_notes(s7, "[TV2: Thạch Ngọc Thảo | 3:55–4:30]\nĐáp ứng trực tiếp yêu cầu 2.1 của rubric: thiết kế màu trong không gian HSL kiểm soát độ sáng L% để khi in trắng đen hoặc người mù màu xanh–đỏ xem vẫn phân biệt rõ từng nhóm.")

    # ==================== SLIDE 8: MCKINSEY 70/30 — Q1 GLOBAL ====================
    s8 = prs.slides.add_slide(blank)
    add_header(
        s8,
        8,
        "Kết quả Q1 · Bức tranh Toàn cầu",
        "Trung Quốc dẫn đầu phát thải năm 2025, nhưng Hoa Kỳ dẫn đầu tích lũy lịch sử",
        "Top 10 quốc gia phát thải CO₂ lãnh thổ năm 2025 (Mt) so với tổng tích lũy lịch sử (Gt)",
        phase=3,
    )
    add_image_fit(s8, FIG_DIR / "07.png", 0.55, 1.48, 8.20, 5.45)
    add_line(s8, 8.92, 1.50, 0.012, 5.45, LINE)

    add_stat_block(s8, 9.15, 1.54, 3.62, "Phát thải năm 2025 · Trung Quốc", "12,42 Gt", "Gấp 2,47 lần Hoa Kỳ (5,04 Gt)", ALERT)
    add_stat_block(s8, 9.15, 3.05, 3.62, "Tích lũy lịch sử · Hoa Kỳ", "439,34 Gt", "Vượt xa Trung Quốc (298,48 Gt)", INK)
    add_line(s8, 9.15, 4.55, 3.62, 0.012, LINE)
    add_text(s8, 9.15, 4.72, 3.62, 0.26, "BẪY RANH GIỚI THƯƠNG MẠI", size=10, bold=True, color=SLATE)
    add_text(
        s8,
        9.15,
        5.02,
        3.62,
        1.85,
        "1990–2022: Hoa Kỳ giảm 1,25% CO₂ lãnh thổ nhưng TĂNG +10,31% nếu tính theo tiêu dùng (cộng carbon nhập khẩu).\n\nĐức & Anh giảm trên cả hai chuẩn.",
        size=11.5,
        color=BODY,
    )
    set_notes(s8, "[TV2: Thạch Ngọc Thảo | 4:30–5:10]\nTrả lời Q1: Tùy khung thời gian mà câu trả lời đảo ngược hoàn toàn. Đồng thời mở sang khía cạnh thương mại carbon (có slide phụ lục 17 nếu thầy hỏi sâu).")

    # ==================== SLIDE 9: CENTER-DIVIDED — Q2 VN & ASEAN-6 ====================
    s9 = prs.slides.add_slide(blank)
    add_header(
        s9,
        9,
        "Kết quả Q2 · Việt Nam & ASEAN-6",
        "Việt Nam dẫn đầu tỷ trọng điện tái tạo ASEAN-6, nhưng CO₂ tăng nhanh nhất",
        "Đối chiếu 6 nền kinh tế Đông Nam Á giai đoạn 2010–2024 trên cùng thang đo",
        phase=3,
    )
    add_image_fit(s9, FIG_DIR / "12.png", 0.55, 1.48, 5.88, 4.60)
    add_line(s9, 6.66, 1.50, 0.012, 4.55, LINE)
    add_image_fit(s9, FIG_DIR / "15.png", 6.90, 1.48, 5.88, 4.60)

    add_takeaway_strip(
        s9,
        6.28,
        "Phân biệt mức đạt được vs. tốc độ:  Việt Nam cao nhất cuối kỳ (42,28%), nhưng Malaysia tăng nhanh nhất (+14,27 đ%); Indonesia và Philippines giảm nhẹ do điện than.",
        INK,
    )
    set_notes(s9, "[TV2: Thạch Ngọc Thảo | 5:10–5:50]\nHình trái cho thấy 2 đường Việt Nam cùng đi lên; hình phải đặt Việt Nam trên cùng trục dọc với 5 nước ASEAN để tránh phóng đại.")

    # ==================== SLIDE 10: MCKINSEY 30/70 WATERFALL — Q2 EXPLAINED ====================
    s10 = prs.slides.add_slide(blank)
    add_header(
        s10,
        10,
        "Kết quả Q2 · Giải mã Nghịch lý",
        "Hệ thống điện mở rộng +211,86 TWh khiến điện hóa thạch và than đá đều tăng mạnh",
        "Phân rã mức tăng ròng phát thải CO₂ theo nguồn nhiên liệu tại Việt Nam (2010–2024)",
        phase=3,
    )
    # Left 30% key numbers
    add_stat_block(s10, 0.55, 1.52, 3.60, "Tổng điện tăng thêm", "+211,86 TWh", "91,72 → 303,58 TWh (gấp 3,31 lần)", INK)
    add_stat_block(s10, 0.55, 3.05, 3.60, "Điện hóa thạch tăng thêm", "+112,12 TWh", "Chiếm 52,92% sản lượng tăng mới", SLATE)
    add_stat_block(s10, 0.55, 4.58, 3.60, "Đóng góp của than đá", "75,3%", "+162,92 Mt trong +216,47 Mt tăng ròng", ALERT)
    add_text(s10, 0.55, 6.12, 3.60, 0.80, "*Số liệu than gồm cả điện than và công nghiệp (xi măng, thép), không quy toàn bộ cho ngành điện.", size=10, italic=True, color=MUTED)

    add_line(s10, 4.35, 1.50, 0.012, 5.45, LINE)
    # Right 68% Waterfall Hero
    add_image_fit(s10, FIG_DIR / "26.png", 4.55, 1.50, 8.23, 5.45)
    set_notes(s10, "[TV2: Thạch Ngọc Thảo → Chuyển mic sang TV3: Nguyễn Thái Tú | 5:50–6:35]\nĐây là cao trào giải mã nghịch lý: Dù điện tái tạo tăng 4,48 lần, nhu cầu điện tăng +211,86 TWh buộc điện hóa thạch tăng +112,12 TWh. Riêng than đá toàn nền kinh tế đóng góp 75,3% mức tăng ròng CO₂. Tiếp theo bạn Nguyễn Thái Tú trình bày Kaya, Q4–Q5 và Demo Streamlit.")

    # ==================== SLIDE 11: KAYA HERO DIAGRAM + SMALL MULTIPLES ====================
    s11 = prs.slides.add_slide(blank)
    add_header(
        s11,
        11,
        "Kết quả Q3 · Động lực Phát thải Kaya",
        "Ba lực đẩy quy mô kinh tế áp đảo hoàn toàn mức giảm −4,2% cường độ carbon",
        "Đồng nhất thức Kaya: Δln(CO₂) = Δln(P) + Δln(GDP/P) + Δln(E/GDP) + Δln(CO₂/E)  ·  Sai số tái tạo < 0,061%",
        phase=3,
    )
    add_image_fit(s11, IMG_DIR / "diagram_kaya_vietnam.png", 0.55, 1.46, 12.23, 2.45)
    add_line(s11, 0.55, 4.02, 12.23, 0.012, LINE)

    add_image_fit(s11, FIG_DIR / "16.png", 0.55, 4.12, 8.05, 2.86)
    add_line(s11, 8.78, 4.14, 0.012, 2.80, LINE)
    add_text(s11, 9.00, 4.18, 3.78, 0.28, "KIỂM ĐỊNH TÁCH RỜI (1990–2022)", size=10.5, bold=True, color=INK)
    add_points(
        s11,
        9.00,
        4.52,
        3.78,
        2.40,
        [
            ("Việt Nam (2010–2022): ", "GDP/người (+76,8%) và E/GDP (+18,8%) kéo CO₂ tăng +129,4%."),
            ("Đức & Anh: ", "Đạt tách rời tuyệt đối trên cả chuẩn lãnh thổ và tiêu dùng nhờ giảm sâu cả E/GDP lẫn CO₂/E."),
        ],
        size=11.5,
        space_after=10,
    )
    set_notes(s11, "[TV3: Nguyễn Thái Tú | 6:35–7:15]\nDùng sơ đồ Kaya tối giản ở trên để giải thích bản chất vĩ mô: muốn CO₂ giảm, tốc độ làm sạch phải thắng tổng tốc độ tăng dân số + tăng trưởng kinh tế.")

    # ==================== SLIDE 12: CENTER-DIVIDED — Q4 STATISTICS ====================
    s12 = prs.slides.add_slide(blank)
    add_header(
        s12,
        12,
        "Kết quả Q4 · Suy luận Thống kê",
        "Phân phối CO₂/người phân tầng rất mạnh giữa bốn nhóm thu nhập World Bank",
        "204 quốc gia đã phân loại năm 2025  ·  Kruskal–Wallis, Mann–Whitney U (Bonferroni) & Bootstrap 2.000 lần",
        phase=4,
    )
    add_image_fit(s12, FIG_DIR / "22.png", 0.55, 1.48, 5.88, 4.60)
    add_line(s12, 6.66, 1.50, 0.012, 4.55, LINE)
    add_image_fit(s12, FIG_DIR / "23.png", 6.90, 1.48, 5.88, 4.60)

    add_takeaway_strip(
        s12,
        6.28,
        "Kruskal–Wallis: H = 143,62 · p = 6,25 × 10⁻³¹ · ε² = 0,708 (ảnh hưởng rất lớn).  Trung vị nhóm Cao (5,94 tấn) gấp >32 lần nhóm Thấp (0,18 tấn); cả 6 cặp hậu kiểm đều có ý nghĩa.",
        INK,
    )
    set_notes(s12, "[TV3: Nguyễn Thái Tú | 7:15–7:55]\nChỉ rõ sự tách bạch giữa 2 câu hỏi: Violin (trái) đo độ phân tán giữa các nước, còn 95% CI & Bootstrap (phải) đo độ ổn định của trung bình ước lượng.")

    # ==================== SLIDE 13: MCKINSEY 70/30 — Q5 FORECAST 2035 ====================
    s13 = prs.slides.add_slide(blank)
    add_header(
        s13,
        13,
        "Kết quả Q5 · Dự báo 2035 & Backtesting",
        "Ngoại suy CO₂ toàn cầu 2035 nhạy với mốc huấn luyện — bắt buộc báo cáo 95% PI",
        "Kiểm định cuốn chiếu mở rộng (Expanding-Window, h ∈ {1, 3, 6} năm) · Đường khớp 2000–2025 nối liền mạch",
        phase=4,
    )
    add_image_fit(s13, FIG_DIR / "25.png", 0.55, 1.48, 8.20, 5.45)
    add_line(s13, 8.92, 1.50, 0.012, 5.45, LINE)

    add_stat_block(s13, 9.15, 1.52, 3.62, "Dự báo 2035 (Mốc 2000 · Bậc 2)", "36,83 Gt", "95% PI: 33,79 – 39,88 Gt · MAE = 1.216 Mt", INK)
    add_stat_block(s13, 9.15, 3.05, 3.62, "Độ nhạy mốc 1995 / 2005", "39,00 Gt", "Chọn mô hình Giữ nguyên (+2,16 Gt)", ALERT)
    add_line(s13, 9.15, 4.55, 3.62, 0.012, LINE)
    add_points(
        s13,
        9.15,
        4.74,
        3.62,
        2.15,
        [
            ("Tự tương quan phần dư: ", "ACF(1) ≈ 0,378 nên dải PI chuẩn OLS có thể hơi hẹp."),
            ("Nguyên tắc trung thực: ", "Luôn báo cáo 95% PI (không nhầm với CI) và không coi ngoại suy 10 năm là cam kết."),
        ],
        size=11.5,
        space_after=10,
    )
    set_notes(s13, "[TV3: Nguyễn Thái Tú | 7:55–8:40]\nNhấn mạnh đường khớp 2000–2025 nối liền mạch qua ranh giới 2025. Chứng minh rủi ro chọn mô hình khi đổi năm bắt đầu (chênh 2,16 Gt) — điểm rất ăn điểm học thuật.")

    # ==================== SLIDE 14: SOLARGIS + NUMBERED POLICY MATRIX ====================
    s14 = prs.slides.add_slide(blank)
    add_header(
        s14,
        14,
        "Hàm ý Chính sách & Địa lý",
        "Lệch pha không gian bức xạ đòi hỏi đầu tư đồng bộ lưới 500 kV và lưu trữ BESS",
        "Bản đồ tiềm năng quang điện Việt Nam (PVOUT, World Bank / ESMAP / Solargis, CC BY 4.0)",
        phase=4,
    )
    add_image_fit(s14, IMG_DIR / "vietnam_solar_potential_solargis.png", 0.55, 1.48, 4.95, 5.20)
    add_text(s14, 0.55, 6.72, 4.95, 0.28, "Global Solar Atlas 2.0 · World Bank / Solargis (CC BY 4.0)", size=9, italic=True, color=MUTED, align=PP_ALIGN.CENTER)

    add_line(s14, 5.72, 1.50, 0.012, 5.45, LINE)

    # 4 clean numbered policy rows with thin horizontal hairlines
    policies = [
        ("01", "Giám sát song hành tỷ trọng & quy mô tuyệt đối", "Đọc đồng thời tỷ trọng tái tạo (%), sản lượng từng nguồn (TWh) và cường độ điện (g CO₂e/kWh) theo cả mốc 2010 và 2019."),
        ("02", "Giải tỏa công suất bằng lưới 500 kV & pin BESS", "Khắc phục lệch pha giữa nguồn nắng đỉnh Nam Trung Bộ – Tây Nguyên với phụ tải nền miền Bắc vào cao điểm tối."),
        ("03", "Kiểm kê phát thải than tách theo phân ngành", "Tách riêng than cho phát điện, xi măng và luyện kim để nhắm đúng điểm nóng phát thải ròng."),
        ("04", "Chủ động trước ranh giới thương mại carbon (CBAM)", "Theo dõi song song CO₂ lãnh thổ và CO₂ tiêu dùng gắn với chuỗi cung ứng xuất khẩu."),
    ]
    y_row = 1.56
    for idx_p, (num_p, head_p, desc_p) in enumerate(policies):
        if idx_p > 0:
            add_line(s14, 6.00, y_row - 0.12, 6.78, 0.012, LINE)
        add_text(s14, 6.00, y_row, 0.65, 0.45, num_p, size=18, bold=True, color=CLEAN if idx_p < 2 else INK)
        add_text(s14, 6.72, y_row, 6.05, 0.32, head_p, size=13, bold=True, color=INK)
        add_text(s14, 6.72, y_row + 0.34, 6.05, 0.82, desc_p, size=11.5, color=BODY)
        y_row += 1.34
    set_notes(s14, "[TV3: Nguyễn Thái Tú | 8:40–9:20]\nGắn kết con số với bản đồ thực tế của World Bank: bức xạ tập trung ở Nam Trung Bộ & Tây Nguyên trong khi phụ tải công nghiệp lớn ở miền Bắc -> giải thích vì sao cần lưới 500 kV và pin lưu trữ BESS.")

    # ==================== SLIDE 15: 3 CLOSING NUMBERS + STREAMLIT DEMO ====================
    s15 = prs.slides.add_slide(blank)
    add_header(
        s15,
        15,
        "Kết luận & Demo Trực tiếp",
        "Việt Nam 2010–2024 qua ba con số cần nhớ — Chuyển sang Demo Streamlit",
        "Sản phẩm hoàn thiện: Jupyter Notebook (66 cells, 30 biểu đồ) · Báo cáo chuẩn NLU · Dashboard Streamlit",
        phase=5,
    )
    add_stat_block(s15, 0.55, 1.48, 3.80, "1. Tỷ trọng điện tái tạo", "+11,08 đ%", "31,20% → 42,28% (dẫn đầu ASEAN-6)", CLEAN)
    add_stat_block(s15, 4.76, 1.48, 3.80, "2. Sản lượng điện hóa thạch", "+112,12 TWh", "Vẫn tăng mạnh dù tỷ trọng giảm", INK)
    add_stat_block(s15, 8.97, 1.48, 3.80, "3. CO₂ từ than toàn nền KT", "75,3%", "Tương đương 3/4 mức tăng ròng CO₂", ALERT)

    add_line(s15, 0.55, 2.98, 12.23, 0.012, LINE)
    story_shot = DEMO_DIR / "story-01-navy.png"
    explore_shot = DEMO_DIR / "explore-global-navy.png"
    add_text(s15, 0.55, 3.08, 5.85, 0.26, "CHẾ ĐỘ CÂU CHUYỆN (5 CHƯƠNG + MÔ PHỎNG WHAT-IF)", size=10, bold=True, color=MUTED)
    if story_shot.exists():
        add_image_fit(s15, story_shot, 0.55, 3.38, 5.88, 3.60)
    add_line(s15, 6.66, 3.12, 0.012, 3.85, LINE)
    add_text(s15, 6.90, 3.08, 5.85, 0.26, "CHẾ ĐỘ KHÁM PHÁ (5 TRANG SUB-TAB TOÀN CHIỀU RỘNG)", size=10, bold=True, color=MUTED)
    if explore_shot.exists():
        add_image_fit(s15, explore_shot, 6.90, 3.38, 5.88, 3.60)
    set_notes(s15, "[TV3: Nguyễn Thái Tú | 9:20–10:30]\nChốt lại 3 con số cốt lõi, sau đó chuyển màn hình sang http://localhost:8501 demo live: (1) Chế độ Câu chuyện & thanh trượt What-If ở Chương 05; (2) Đổi năm 1995 vs 2024 và bật chế độ Mù màu/Trắng đen.")

    # ==================== SLIDE 16: MINIMALIST THANK YOU ====================
    s16 = prs.slides.add_slide(blank)
    set_bg(s16, WHITE)
    add_line(s16, 0, 0, 13.333, 0.07, INK)
    if (IMG_DIR / "sgu_logo.png").exists():
        add_image_fit(s16, IMG_DIR / "sgu_logo.png", 6.18, 1.10, 0.96, 0.96)
    add_text(s16, 1.0, 2.40, 11.33, 0.80, "Cảm ơn Thầy và các bạn đã lắng nghe", size=32, bold=True, color=INK, align=PP_ALIGN.CENTER)
    add_text(s16, 1.5, 3.28, 10.33, 0.55, "Nhóm sẵn sàng nhận góp ý và trao đổi câu hỏi phản biện (Q&A)", size=16, color=MUTED, align=PP_ALIGN.CENTER)
    add_line(s16, 4.90, 4.10, 3.53, 0.018, LINE)
    add_text(
        s16,
        1.5,
        4.42,
        10.33,
        1.50,
        "Phạm Hoàng Tiến (3123580051)  ·  Thạch Ngọc Thảo (3123580046)  ·  Nguyễn Thái Tú (3123580058)\n"
        "Học phần: Trực quan hóa Dữ liệu (SGU26)  ·  Khoa Toán – Ứng dụng, Trường Đại học Sài Gòn",
        size=12.5,
        color=BODY,
        align=PP_ALIGN.CENTER,
    )
    add_line(s16, 0.55, 7.05, 12.23, 0.01, LINE)
    add_text(s16, 0.55, 7.12, 12.23, 0.26, "Our World in Data (CO₂ & Energy) · World Bank API · Global Solar Atlas 2.0 (CC BY 4.0)", size=9.5, color=MUTED, align=PP_ALIGN.CENTER)
    set_notes(s16, "[Cả nhóm | 10:30]\nCảm ơn giảng viên và mở phần Q&A. Slide 17–19 phía sau là Phụ lục dự phòng cho các câu hỏi sâu.")

    # ==================== SLIDE 17 (Q&A 1): CARBON TRADE ====================
    s17 = prs.slides.add_slide(blank)
    add_header(
        s17,
        17,
        "Phụ lục Q&A · Thương mại Carbon",
        "Ranh giới Sản xuất vs. Tiêu dùng làm đảo ngược kết luận về Hoa Kỳ",
        "CO₂ Tiêu dùng = CO₂ Sản xuất lãnh thổ + Carbon ẩn nhập khẩu − Carbon ẩn xuất khẩu",
        phase=0,
    )
    add_image_fit(s17, IMG_DIR / "diagram_carbon_boundary.png", 0.55, 1.48, 12.23, 2.20)
    add_line(s17, 0.55, 3.78, 12.23, 0.012, LINE)
    add_image_fit(s17, FIG_DIR / "11.png", 0.55, 3.88, 12.23, 3.12)
    set_notes(s17, "[Phụ lục Q&A 1]\nBật khi giảng viên hỏi về rò rỉ carbon (carbon leakage) hoặc cơ chế CBAM.")

    # ==================== SLIDE 18 (Q&A 2): EXPANDING-WINDOW BACKTEST ====================
    s18 = prs.slides.add_slide(blank)
    add_header(
        s18,
        18,
        "Phụ lục Q&A · Phương pháp Dự báo",
        "Kiểm định cuốn chiếu mở rộng tránh rò rỉ tương lai và phân biệt CI với PI",
        "Đánh giá công bằng trên 3 kỳ hạn h ∈ {1, 3, 6} năm · Không chia train/test ngẫu nhiên trên chuỗi thời gian",
        phase=0,
    )
    add_image_fit(s18, IMG_DIR / "diagram_expanding_backtest.png", 0.55, 1.48, 12.23, 2.40)
    add_line(s18, 0.55, 3.98, 12.23, 0.012, LINE)
    add_image_fit(s18, FIG_DIR / "24.png", 0.55, 4.08, 12.23, 2.92)
    set_notes(s18, "[Phụ lục Q&A 2]\nBật khi giảng viên hỏi kỹ về cách chia tập backtesting và sự khác nhau giữa 95% CI với 95% PI.")

    # ==================== SLIDE 19 (Q&A 3): MULTIVARIATE ====================
    s19 = prs.slides.add_slide(blank)
    add_header(
        s19,
        19,
        "Phụ lục Q&A · Phân tích Đa biến",
        "GDP/người tương quan rất chặt với CO₂/người (ρ ≈ 0,897), điện tái tạo phụ thuộc địa lý",
        "Ma trận tương quan hạng Spearman phân cụm (trái) và Hồ sơ đa biến 6 trục năm 2022 (phải)",
        phase=0,
    )
    add_image_fit(s19, FIG_DIR / "19.png", 0.55, 1.50, 5.75, 5.42)
    add_line(s19, 6.48, 1.50, 0.012, 5.42, LINE)
    add_image_fit(s19, FIG_DIR / "29.png", 6.68, 1.50, 6.10, 5.42)
    set_notes(s19, "[Phụ lục Q&A 3]\nBật khi giảng viên hỏi về tương quan đa biến và cách đọc hồ sơ quốc gia 6 chiều.")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PATH)
    print(f"Built Minimalist IEA/McKinsey Deck: {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes) | Slides: {len(prs.slides)}")
    return OUT_PATH


if __name__ == "__main__":
    build_deck()
