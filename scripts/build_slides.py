"""Build the SGU26 14-Slide Minimalist Research Storytelling Presentation (Midterm + Final aligned)."""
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
OUT_PATH = ROOT / "slides" / "final.pptx"

FONT = "Segoe UI"

WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SUBTLE = RGBColor(0xF8, 0xFA, 0xFC)
LINE = RGBColor(0xE2, 0xE8, 0xF0)
INK = RGBColor(0x11, 0x18, 0x27)
SLATE = RGBColor(0x33, 0x41, 0x55)
BODY = RGBColor(0x47, 0x55, 0x69)
MUTED = RGBColor(0x64, 0x74, 0x8B)
CLEAN = RGBColor(0x0F, 0x76, 0x6E)
ALERT = RGBColor(0xB4, 0x53, 0x09)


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


def add_rect(slide, x, y, w, h, fill_color: RGBColor):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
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
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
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


def add_points(slide, x, y, w, h, items: list[tuple[str, str]], size: float = 12, space_after: float = 10):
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


def add_stat(slide, x, y, w, label: str, value: str, note: str, accent: RGBColor = INK) -> None:
    add_line(slide, x, y, w, 0.025, accent)
    add_text(slide, x, y + 0.08, w, 0.24, label.upper(), size=9.5, bold=True, color=MUTED)
    add_text(slide, x, y + 0.30, w, 0.56, value, size=31, bold=True, color=accent)
    add_text(slide, x, y + 0.88, w, 0.44, note, size=11, color=BODY)


def add_takeaway(slide, y, text: str, accent: RGBColor = INK) -> None:
    add_rect(slide, 0.55, y, 12.23, 0.76, SUBTLE)
    add_line(slide, 0.55, y, 0.045, 0.76, accent)
    add_text(slide, 0.74, y + 0.06, 11.90, 0.64, text, size=11.5, color=INK, valign=MSO_ANCHOR.MIDDLE)


def add_header(slide, num: int, chapter: str, action_title: str, context: str, total: int = 15) -> None:
    set_bg(slide, WHITE)
    add_text(slide, 0.55, 0.16, 9.5, 0.24, chapter.upper(), size=9.5, bold=True, color=MUTED)
    add_text(slide, 11.55, 0.16, 1.23, 0.24, f"{num:02d} / {total:02d}", size=9.5, bold=True, color=INK, align=PP_ALIGN.RIGHT)
    add_line(slide, 0.55, 0.44, 12.23, 0.012, LINE)

    add_text(slide, 0.55, 0.54, 12.23, 0.52, action_title, size=20.5, bold=True, color=INK)
    add_text(slide, 0.55, 1.04, 12.23, 0.28, context, size=11.5, color=MUTED)


def add_qa_header(
    slide,
    num: int,
    q_code: str,
    chapter: str,
    question: str,
    answer: str,
    accent: RGBColor = INK,
    total: int = 15,
) -> None:
    """Minimalist Q&A Header: crisp Q-badge + clear Question + prominent Answer callout strip."""
    set_bg(slide, WHITE)
    add_text(slide, 0.55, 0.14, 9.5, 0.22, chapter.upper(), size=9, bold=True, color=MUTED)
    add_text(slide, 11.55, 0.14, 1.23, 0.22, f"{num:02d} / {total:02d}", size=9.5, bold=True, color=INK, align=PP_ALIGN.RIGHT)
    add_line(slide, 0.55, 0.40, 12.23, 0.01, LINE)

    # Row 1: Prominent Question with dark minimal badge
    add_rect(slide, 0.55, 0.48, 0.56, 0.34, INK)
    add_text(slide, 0.55, 0.48, 0.56, 0.34, q_code, size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_text(slide, 1.22, 0.48, 11.56, 0.36, question, size=13, bold=True, color=SLATE, valign=MSO_ANCHOR.MIDDLE)

    # Row 2: Prominent Answer Box (subtle neutral fill + bold left accent bar)
    add_rect(slide, 0.55, 0.90, 12.23, 0.68, SUBTLE)
    add_line(slide, 0.55, 0.90, 0.06, 0.68, accent)
    tb = slide.shapes.add_textbox(Inches(0.74), Inches(0.93), Inches(11.92), Inches(0.62))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    r0 = p.add_run()
    r0.text = f"KẾT QUẢ {q_code}:  "
    r0.font.name = FONT
    r0.font.size = Pt(15)
    r0.font.bold = True
    r0.font.color.rgb = accent
    r1 = p.add_run()
    r1.text = answer
    r1.font.name = FONT
    r1.font.size = Pt(15.5)
    r1.font.bold = True
    r1.font.color.rgb = INK


def set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text.strip()


def build_deck(out_path: Path = OUT_PATH) -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ==================== SLIDE 1: COVER ====================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, WHITE)
    add_line(s1, 0, 0, 0.09, 7.5, INK)
    if (IMG_DIR / "sgu_logo.png").exists():
        add_image_fit(s1, IMG_DIR / "sgu_logo.png", 0.55, 0.46, 0.80, 0.80)
    add_text(s1, 1.48, 0.50, 5.9, 0.30, "TRƯỜNG ĐẠI HỌC SÀI GÒN  ·  KHOA TOÁN – ỨNG DỤNG", size=12, bold=True, color=INK)
    add_text(s1, 1.48, 0.82, 5.9, 0.28, "BÁO CÁO ĐỒ ÁN HỌC PHẦN TRỰC QUAN HÓA DỮ LIỆU", size=10, bold=True, color=MUTED)
    add_line(s1, 0.55, 1.42, 6.75, 0.012, LINE)

    add_text(s1, 0.55, 1.60, 6.75, 0.28, "ĐỀ TÀI NGHIÊN CỨU", size=10.5, bold=True, color=CLEAN)
    add_text(
        s1,
        0.55,
        1.92,
        6.80,
        2.35,
        "Phân tích Chuyển dịch Năng lượng\nvà Phát thải CO₂ Toàn cầu\n(1990–2025)",
        size=28,
        bold=True,
        color=INK,
    )
    add_text(
        s1,
        0.55,
        4.15,
        6.75,
        0.85,
        "Nghiên cứu trường hợp Nghịch lý Điện sạch tại Việt Nam (2010–2024):\nĐiện sạch tăng nhanh, vì sao phát thải CO₂ vẫn đi lên?",
        size=15.5,
        italic=True,
        color=SLATE,
    )
    add_line(s1, 0.55, 5.18, 6.75, 0.012, LINE)
    add_text(
        s1,
        0.55,
        5.36,
        6.75,
        1.45,
        "Nhóm thực hiện:  Phạm Hoàng Tiến (3123580051)  ·  Thạch Ngọc Thảo (3123580046)\n"
        "                         Nguyễn Thái Tú (3123580058)\n\n"
        "Giảng viên hướng dẫn: TS. Vũ Ngọc Thanh Sang   ·   TP. Hồ Chí Minh, 12/2026",
        size=11.5,
        color=BODY,
    )
    add_image_fit(s1, IMG_DIR / "vietnam_wind_baclieu.jpg", 7.62, 1.75, 5.20, 3.60)
    add_text(s1, 7.62, 5.18, 5.20, 0.32, "Điện gió ngoài khơi Bạc Liêu  ·  Wikimedia Commons (CC BY-SA 3.0)", size=9.5, italic=True, color=MUTED, align=PP_ALIGN.RIGHT)
    set_notes(s1, "[TV1: Phạm Hoàng Tiến | 0:00–0:30]\nChào Thầy và các bạn. Hôm nay nhóm bắt đầu thẳng bằng một câu hỏi thực tế ngay tại Việt Nam: Điện sạch tăng rất nhanh, nhưng vì sao tổng phát thải CO₂ vẫn tăng mạnh?")

    # ==================== SLIDE 2: THE CENTRAL PARADOX ====================
    s2 = prs.slides.add_slide(blank)
    add_header(
        s2,
        2,
        "01 · Nghịch lý trung tâm",
        "Việt Nam đưa điện tái tạo lên 42,28%, nhưng tổng CO₂ vẫn tăng +153,55%",
        "So sánh tỷ trọng điện tái tạo (%) và tổng phát thải CO₂ lãnh thổ (Mt) tại Việt Nam, 2010–2024",
    )
    add_stat(s2, 0.55, 1.50, 3.60, "Tỷ trọng điện tái tạo (2024)", "42,28%", "+11,08 điểm % so với 2010 (sản lượng gấp 4,5 lần)", CLEAN)
    add_stat(s2, 0.55, 3.06, 3.60, "Tổng CO₂ phát thải trong nước", "357,5 triệu tấn", "Tăng +153,55% so với 141 triệu tấn năm 2010", ALERT)
    add_line(s2, 0.55, 4.55, 3.60, 0.012, LINE)
    add_text(s2, 0.55, 4.68, 3.60, 0.26, "HIỂU NHANH NGHỊCH LÝ", size=10, bold=True, color=INK)
    add_points(
        s2,
        0.55,
        4.96,
        3.60,
        2.05,
        [
            ("• Tỷ trọng (%) dễ gây nhầm: ", "Chiếm % cao hơn không đồng nghĩa lượng khí thải ít đi."),
            ("• Lý do cần giải mã: ", "Khi tổng nhu cầu điện phình to quá nhanh, cả điện sạch lẫn điện than đều có thể cùng tăng."),
        ],
        size=12,
        space_after=8,
    )
    add_line(s2, 4.35, 1.50, 0.012, 5.45, LINE)
    add_image_fit(s2, FIG_DIR / "12.png", 4.55, 1.48, 8.23, 5.45)
    set_notes(s2, "[TV1: Phạm Hoàng Tiến | 0:30–1:10]\nTrong 14 năm, điện tái tạo Việt Nam tăng 4,48 lần sản lượng nhưng tổng CO₂ vẫn tăng hơn gấp đôi. Từ nghịch lý này, nhóm xây dựng hệ thống 5 câu hỏi nghiên cứu Q1–Q5.")

    # ==================== SLIDE 3: RESEARCH QUESTIONS (Q1–Q5) ====================
    s3 = prs.slides.add_slide(blank)
    add_header(
        s3,
        3,
        "02 · Câu hỏi nghiên cứu",
        "Năm câu hỏi nghiên cứu (Q1–Q5) dẫn dắt toàn bộ mạch phân tích",
        "Phạm vi: Toàn cầu (1990–2025, 218 quốc gia) · Việt Nam & ASEAN-6 (2010–2024)",
    )
    rqs = [
        ("Q1", "Hiện tại vs. Lịch sử", "Quốc gia thải nhiều CO₂ nhất năm 2025 có đồng thời là nước gây phát thải nhiều nhất lịch sử không?"),
        ("Q2", "Nghịch lý điện sạch Việt Nam", "Việt Nam đang ở đâu về điện sạch trong ASEAN-6, và vì sao điện sạch tăng mạnh nhưng tổng CO₂ vẫn tăng hơn gấp đôi?"),
        ("Q3", "Tăng trưởng kinh tế & CO₂", "Một quốc gia có thể vừa tăng trưởng kinh tế (GDP) vừa giảm thực sự lượng CO₂ (kể cả hàng nhập khẩu) hay không?"),
        ("Q4", "Khoảng cách giàu – nghèo", "Mức phát thải CO₂ bình quân đầu người năm 2025 chênh lệch ra sao giữa các nhóm nước giàu và nghèo?"),
        ("Q5", "Triển vọng toàn cầu 2035", "Dự báo phát thải CO₂ toàn cầu đến năm 2035 có chắc chắn giảm không và thay đổi ra sao khi đổi mốc dữ liệu?"),
    ]
    y_rq = 1.54
    for idx_q, (qcode, qtopic, qtext) in enumerate(rqs):
        if idx_q > 0:
            add_line(s3, 0.55, y_rq - 0.10, 12.23, 0.012, LINE)
        add_text(s3, 0.55, y_rq + 0.02, 0.72, 0.45, qcode, size=18, bold=True, color=ALERT if qcode == "Q2" else (CLEAN if qcode == "Q3" else INK))
        add_text(s3, 1.38, y_rq + 0.04, 3.25, 0.65, qtopic, size=12.5, bold=True, color=INK)
        add_text(s3, 4.82, y_rq + 0.04, 7.95, 0.85, qtext, size=12.5, color=BODY)
        y_rq += 1.08
    set_notes(s3, "[TV1: Phạm Hoàng Tiến | 1:10–1:45]\nNhóm đặt 5 câu hỏi Q1–Q5 nối tiếp nhau từ vĩ mô toàn cầu về trọng tâm Việt Nam, rồi mở rộng ra động lực kinh tế, phân tầng thu nhập và triển vọng 2035.")

    # ==================== SLIDE 4: 02 USER STORIES ====================
    s4 = prs.slides.add_slide(blank)
    add_header(
        s4,
        4,
        "03 · Đối tượng thụ hưởng (02 User Stories)",
        "Hai nhóm người dùng mục tiêu sử dụng kết quả Q1–Q5 để ra quyết định",
        "Định hướng trực quan hóa: từ nhu cầu ra quyết định chính sách (US1) đến kiểm chứng độ tin cậy (US2)",
    )
    # Row 1: US1
    add_line(s4, 0.55, 1.58, 12.23, 0.025, INK)
    add_text(s4, 0.55, 1.76, 2.75, 0.80, "US1\nHOẠCH ĐỊNH CHÍNH SÁCH", size=14.5, bold=True, color=INK)
    add_text(
        s4,
        3.48,
        1.76,
        5.55,
        1.95,
        "\"Là người hoạch định chính sách năng lượng, tôi muốn so sánh trách nhiệm phát thải hiện tại với tích lũy lịch sử, theo dõi vị thế chuyển dịch điện sạch của Việt Nam trong ASEAN-6 và nhìn triển vọng 2035 để xác định ưu tiên giám sát.\"",
        size=13,
        italic=True,
        color=INK,
    )
    add_points(
        s4,
        9.25,
        1.76,
        3.53,
        1.95,
        [
            ("Câu hỏi trọng tâm:\n", "Q1, Q2 và Q5.\n"),
            ("Quyết định hỗ trợ:\n", "Ưu tiên hạ tầng lưới, lưu trữ BESS và giám sát song hành quy mô điện."),
        ],
        size=11.5,
        space_after=8,
    )

    # Row 2: US2
    add_line(s4, 0.55, 4.28, 12.23, 0.025, CLEAN)
    add_text(s4, 0.55, 4.46, 2.75, 0.80, "US2\nCHUYÊN VIÊN PHÂN TÍCH", size=14.5, bold=True, color=CLEAN)
    add_text(
        s4,
        3.48,
        4.46,
        5.55,
        1.95,
        "\"Là chuyên viên phân tích dữ liệu, tôi muốn kiểm chứng bốn nhân tố đồng nhất thức Kaya, đánh giá độ phủ dữ liệu khuyết, kiểm định sự khác biệt giữa các nhóm thu nhập và đo sai số dự báo ngoài mẫu để xác định giới hạn suy luận của khuyến nghị.\"",
        size=13,
        italic=True,
        color=INK,
    )
    add_points(
        s4,
        9.25,
        4.46,
        3.53,
        1.95,
        [
            ("Câu hỏi trọng tâm:\n", "Q3, Q4 và độ nhạy Q5.\n"),
            ("Quyết định hỗ trợ:\n", "Đánh giá ranh giới dữ liệu, bất định 95% CI/PI và tránh ngộ nhận nhân quả."),
        ],
        size=11.5,
        space_after=8,
    )
    set_notes(s4, "[TV1: Phạm Hoàng Tiến | 1:45–2:25]\nĐáp ứng chuẩn yêu cầu Giữa kỳ về 02 User Stories: US1 cần bức tranh chiến lược (Q1, Q2, Q5), còn US2 kiểm chứng bằng chứng thống kê và giới hạn khuyến nghị (Q3, Q4, độ nhạy Q5). Ngay sau đây ta đi vào trả lời lần lượt từng câu hỏi từ Q1 đến Q5.")

    # ==================== SLIDE 5: ANSWER Q1 — GLOBAL TODAY vs HISTORY ====================
    s5 = prs.slides.add_slide(blank)
    add_qa_header(
        s5,
        5,
        "Q1",
        "Trả lời Q1 · Hiện tại vs. Lịch sử",
        "Quốc gia thải nhiều CO₂ nhất năm 2025 có đồng thời là nước gây phát thải nhiều nhất lịch sử?",
        "KHÔNG — Trung Quốc thải nhiều nhất năm 2025 (12,4 tỷ tấn); Hoa Kỳ nhiều nhất lịch sử (439,3 tỷ tấn).",
        accent=ALERT,
    )
    add_image_fit(s5, FIG_DIR / "07.png", 0.55, 1.70, 8.20, 5.25)
    add_line(s5, 8.92, 1.72, 0.012, 5.22, LINE)
    add_stat(s5, 9.15, 1.74, 3.62, "Phát thải năm 2025 · Trung Quốc", "12,42 tỷ tấn", "Gấp 2,5 lần Hoa Kỳ (5,04 tỷ tấn)", ALERT)
    add_stat(s5, 9.15, 3.18, 3.62, "Cộng dồn lịch sử · Hoa Kỳ", "439,34 tỷ tấn", "Vượt xa Trung Quốc (298,48 tỷ tấn)", INK)
    add_line(s5, 9.15, 4.64, 3.62, 0.012, LINE)
    add_text(s5, 9.15, 4.74, 3.62, 0.26, "NGUYÊN NHÂN DO ĐÂU?", size=10, bold=True, color=INK)
    add_points(
        s5,
        9.15,
        5.00,
        3.62,
        2.12,
        [
            ("• Vì sao Mỹ dẫn đầu lịch sử: ", "Công nghiệp hóa sớm hơn cả thế kỷ bằng than và dầu nên lượng CO₂ tích tụ vẫn lớn nhất."),
            ("• Vì sao Trung Quốc dẫn đầu 2025: ", "Trở thành công xưởng thế giới sau năm 2000 với quy mô sản xuất và dùng than vượt trội."),
        ],
        size=11.5,
        space_after=7,
    )
    set_notes(s5, "[TV1: Phạm Hoàng Tiến → Chuyển mic sang TV2: Thạch Ngọc Thảo | 2:25–3:10]\nTrả lời dứt khoát Q1: KHÔNG. Trung Quốc đứng đầu năm 2025 (12,42 Gt) nhưng Hoa Kỳ đứng đầu tích lũy lịch sử (439,34 Gt). Tiếp theo bạn Thạch Ngọc Thảo sẽ trả lời Q2 về Việt Nam & ASEAN-6.")

    # ==================== SLIDE 6: ANSWER Q2 (PART 1) — ASEAN-6 ====================
    s6 = prs.slides.add_slide(blank)
    add_qa_header(
        s6,
        6,
        "Q2",
        "Trả lời Q2 (Phần 1/3) · Vị thế Việt Nam trong ASEAN-6",
        "Vị thế chuyển dịch điện tái tạo của Việt Nam trong nhóm ASEAN-6 (2010–2024) ra sao?",
        "Việt Nam dẫn đầu tỷ trọng điện tái tạo cuối kỳ (42,28%), nhưng CO₂/người tăng nhanh nhất nhóm.",
        accent=CLEAN,
    )
    add_image_fit(s6, FIG_DIR / "15.png", 0.55, 1.70, 5.90, 4.38)
    add_line(s6, 6.66, 1.72, 0.012, 4.35, LINE)
    add_image_fit(s6, FIG_DIR / "14.png", 6.88, 1.70, 5.90, 4.38)
    add_takeaway(
        s6,
        6.26,
        "Nguyên nhân:  Việt Nam dẫn đầu tỷ trọng điện sạch nhờ có sẵn nền thủy điện lớn cộng làn sóng điện mặt trời sau 2019; nhưng CO₂/người lại tăng dốc nhất nhóm (1,61 → 3,54 tấn) vì tốc độ công nghiệp hóa và dùng điện tăng nhanh hơn hẳn các nước láng giềng.",
        CLEAN,
    )
    set_notes(s6, "[TV2: Thạch Ngọc Thảo | 3:10–3:55]\nTrả lời vế đầu của Q2: Việt Nam dẫn đầu ASEAN-6 về tỷ trọng tái tạo cuối kỳ, nhưng đồng thời tốc độ tăng CO₂ bình quân đầu người cũng dốc nhất nhóm.")

    # ==================== SLIDE 7: ANSWER Q2 (PART 2) — ELECTRICITY SCALE ====================
    s7 = prs.slides.add_slide(blank)
    add_qa_header(
        s7,
        7,
        "Q2",
        "Trả lời Q2 (Phần 2/3) · Lý do từ quy mô ngành điện",
        "Vì sao tỷ trọng điện sạch tăng mạnh nhưng tổng phát thải CO₂ Việt Nam vẫn tăng hơn gấp đôi?",
        "Tổng cầu điện tăng gấp 3,3 lần (+211,86 TWh) buộc điện hóa thạch vẫn phải tăng thêm +112,12 TWh.",
        accent=ALERT,
    )
    add_stat(s7, 0.55, 1.72, 3.60, "Tổng điện tăng thêm", "+211,86 TWh", "Gấp 3,3 lần (91,7 → 303,6 TWh)", INK)
    add_stat(s7, 0.55, 3.08, 3.60, "Điện hóa thạch tăng thêm", "+112,12 TWh", "Chiếm 52,92% phần điện tăng mới", ALERT)
    add_line(s7, 0.55, 4.50, 3.60, 0.012, LINE)
    add_text(s7, 0.55, 4.58, 3.60, 0.26, "NGUYÊN NHÂN DO ĐÂU?", size=10, bold=True, color=INK)
    add_points(
        s7,
        0.55,
        4.84,
        3.60,
        2.22,
        [
            ("• Cầu điện tăng gấp 3,3 lần: ", "Làn sóng nhà máy FDI và đô thị hóa bùng nổ khiến điện sạch (+99,7 TWh) không theo kịp."),
            ("• Phải chạy nền bằng than, khí: ", "Điện mặt trời chỉ có vào ban ngày, nên nhiệt điện vẫn phải tăng sản lượng để giữ ổn định lưới điện 24/7."),
        ],
        size=11.5,
        space_after=7,
    )
    add_line(s7, 4.35, 1.72, 0.012, 5.22, LINE)
    add_image_fit(s7, FIG_DIR / "13.png", 4.55, 1.70, 8.23, 5.25)
    set_notes(s7, "[TV2: Thạch Ngọc Thảo | 3:55–4:40]\nLý do thứ nhất giải thích Q2: Tỷ trọng điện hóa thạch giảm từ 68,8% xuống 57,7%, nhưng vì tổng cầu điện mở rộng quá nhanh (+211,86 TWh) nên sản lượng điện hóa thạch tuyệt đối vẫn phải tăng thêm +112,12 TWh.")

    # ==================== SLIDE 8: ANSWER Q2 (PART 3) — COAL & INTENSITY ====================
    s8 = prs.slides.add_slide(blank)
    add_qa_header(
        s8,
        8,
        "Q2",
        "Trả lời Q2 (Phần 3/3) · Lý do từ than đá",
        "Nguồn nhiên liệu nào tạo ra phần lớn lượng CO₂ tăng thêm (+216,5 triệu tấn) của Việt Nam?",
        "Than đá tạo ra 75,3% lượng CO₂ tăng thêm; mỗi kWh điện năm 2024 vẫn thải nhiều CO₂ hơn năm 2010.",
        accent=ALERT,
    )
    add_image_fit(s8, FIG_DIR / "26.png", 0.55, 1.70, 6.20, 4.38)
    add_line(s8, 6.92, 1.72, 0.012, 4.35, LINE)
    add_image_fit(s8, FIG_DIR / "27.png", 7.12, 1.70, 5.66, 4.38)
    add_takeaway(
        s8,
        6.26,
        "Nguyên nhân chính:  Than đá rẻ và dễ mở rộng nhanh nên trở thành nguồn chạy nền cho cả nhà máy điện lẫn lò luyện thép, xi măng (+162,9 triệu tấn = 3/4 mức tăng). Điện mặt trời giúp giảm lượng CO₂ trên mỗi kWh điện sau 2019 nhưng vẫn chưa bù hết nhiệt điện than xây thêm từ 2010.",
        ALERT,
    )
    set_notes(s8, "[TV2: Thạch Ngọc Thảo | 4:40–5:25]\nChốt hoàn chỉnh Q2: Cả quy mô điện hóa thạch (+112,12 TWh) lẫn than đá toàn nền kinh tế (75,3%) cùng đẩy tổng CO₂ tăng +153,55%.")

    # ==================== SLIDE 9: ANSWER Q3 (PART 1) — TRADE CARBON ====================
    s9 = prs.slides.add_slide(blank)
    add_qa_header(
        s9,
        9,
        "Q3",
        "Trả lời Q3 (Phần 1/2) · Tăng trưởng & Thương mại",
        "Một quốc gia có thể vừa tăng trưởng kinh tế vừa giảm thực sự lượng CO₂ (kể cả hàng nhập khẩu)?",
        "CÓ — Vương quốc Anh giảm thực trên cả hai cách tính; Hoa Kỳ lại tăng +10,31% khi tính hàng nhập khẩu.",
        accent=CLEAN,
    )
    add_image_fit(s9, IMG_DIR / "diagram_carbon_boundary.png", 0.55, 1.68, 12.23, 1.92)
    add_line(s9, 0.55, 3.68, 12.23, 0.012, LINE)
    add_image_fit(s9, FIG_DIR / "11.png", 0.55, 3.76, 8.20, 3.24)
    add_line(s9, 8.92, 3.80, 0.012, 3.16, LINE)
    add_points(
        s9,
        9.15,
        3.78,
        3.62,
        3.24,
        [
            ("• Vương quốc Anh (giảm thực):\n", "Đóng cửa gần hết điện than, chuyển sang điện gió và kinh tế dịch vụ nên cả hai đường cùng đi xuống.\n"),
            ("• Hoa Kỳ (đảo chiều +10,31%):\n", "Dịch chuyển nhà máy ra nước ngoài rồi nhập hàng về dùng — khí thải chuyển sang nước sản xuất.\n"),
            ("• Trung Quốc & Việt Nam:\n", "Là trung tâm gia công xuất khẩu nên phải gánh khí thải sản xuất hàng cho các nước nhập khẩu."),
        ],
        size=11,
        space_after=6,
    )
    set_notes(s9, "[TV2: Thạch Ngọc Thảo → Chuyển mic sang TV3: Nguyễn Thái Tú | 5:25–6:15]\nTrả lời vế đầu Q3 khớp đúng 4 nước trên hình: Vương quốc Anh giảm trên cả hai chuẩn (bảng kiểm chứng đầy đủ trong báo cáo cũng cho thấy Đức tương tự), còn Hoa Kỳ đảo chiều khi tính thêm hàng nhập khẩu. Tiếp theo bạn Nguyễn Thái Tú sẽ phân tích động lực Kaya, Q4, Q5 và kiến nghị.")

    # ==================== SLIDE 10: ANSWER Q3 (PART 2) — KAYA IDENTITY ====================
    s10 = prs.slides.add_slide(blank)
    add_qa_header(
        s10,
        10,
        "Q3",
        "Trả lời Q3 (Phần 2/2) · 4 yếu tố kéo CO₂ đi lên (Kaya)",
        "Vì sao kinh tế Việt Nam tăng trưởng mạnh lại kéo CO₂ tăng nhanh hơn tốc độ làm sạch năng lượng?",
        "Thu nhập/người (+76,8%) và mức dùng năng lượng (+18,8%) tăng quá nhanh, lấn át mức làm sạch (−4,2%).",
        accent=ALERT,
    )
    add_image_fit(s10, IMG_DIR / "diagram_kaya_vietnam.png", 0.55, 1.68, 12.23, 2.28)
    add_line(s10, 0.55, 4.04, 12.23, 0.012, LINE)
    add_image_fit(s10, FIG_DIR / "16.png", 0.55, 4.12, 8.10, 2.86)
    add_line(s10, 8.82, 4.16, 0.012, 2.80, LINE)
    add_points(
        s10,
        9.02,
        4.14,
        3.78,
        2.90,
        [
            ("• Công nghiệp nặng & gia công (+18,8%):\n", "VN mở rộng thép, xi măng, lắp ráp FDI nên tốn nhiều năng lượng/USD (ngược với Đức, Mỹ thiên về dịch vụ).\n"),
            ("• Đô thị hóa & mức sống (+76,8%):\n", "Thu nhập và dân số tăng kéo điện sinh hoạt, xây dựng và giao thông bùng nổ.\n"),
            ("• Giới hạn của điện sạch (−4,2%):\n", "Điện tái tạo chưa thay được than, dầu trong điện nền, công nghiệp và vận tải."),
        ],
        size=10.8,
        space_after=5,
    )
    set_notes(s10, "[TV3: Nguyễn Thái Tú | 6:15–7:00]\nChốt Q3: Sơ đồ Kaya chứng minh tại sao Việt Nam chưa thể tách rời tăng trưởng — ba lực đẩy quy mô (+14%, +76,8%, +18,8%) áp đảo hoàn toàn mức giảm −4,2% cường độ carbon.")

    # ==================== SLIDE 11: ANSWER Q4 — INCOME INEQUALITY ====================
    s11 = prs.slides.add_slide(blank)
    add_qa_header(
        s11,
        11,
        "Q4",
        "Trả lời Q4 · Phân tầng theo nhóm thu nhập",
        "Mức phát thải CO₂ bình quân đầu người năm 2025 chênh lệch ra sao giữa các nhóm nước giàu và nghèo?",
        "CHÊNH LỆCH RẤT LỚN — Nhóm nước thu nhập cao phát thải gấp 32 lần nhóm thu nhập thấp.",
        accent=INK,
    )
    add_image_fit(s11, FIG_DIR / "09.png", 0.55, 1.70, 6.20, 4.38)
    add_line(s11, 6.92, 1.72, 0.012, 4.35, LINE)
    add_image_fit(s11, FIG_DIR / "22.png", 7.12, 1.70, 5.66, 4.38)
    add_takeaway(
        s11,
        6.26,
        "Nguyên nhân khoảng cách 32 lần:  Người dân các nước giàu có mức tiêu dùng, đi lại (ô tô, hàng không), sưởi ấm và dùng điện bình quân gấp nhiều lần nước nghèo (5,94 vs. 0,18 tấn/người). Việt Nam (3,54 tấn) tăng nhanh nhưng vẫn thấp hơn trung bình thế giới (4,74 tấn).",
        INK,
    )
    set_notes(s11, "[TV3: Nguyễn Thái Tú | 7:00–7:45]\nTrả lời Q4 bằng cả bản đồ địa lý lẫn kiểm định phi tham số Kruskal–Wallis (giữ nguyên ngoại lai dầu khí, không dùng kiểm định giả định chuẩn): nhóm Cao phát thải bình quân gấp hơn 32 lần nhóm Thấp.")

    # ==================== SLIDE 12: ANSWER Q5 — 2035 FORECAST ====================
    s12 = prs.slides.add_slide(blank)
    add_qa_header(
        s12,
        12,
        "Q5",
        "Trả lời Q5 · Triển vọng toàn cầu đến 2035",
        "Dự báo phát thải CO₂ toàn cầu đến năm 2035 có chắc chắn giảm không và thay đổi ra sao khi đổi mốc dữ liệu?",
        "CHƯA CHẮC CHẮN — Mô hình đường cong bậc 2 dự báo 36,83 tỷ tấn (giảm nhẹ), nhưng sẽ đi ngang nếu đổi mốc năm.",
        accent=ALERT,
    )
    add_image_fit(s12, FIG_DIR / "25.png", 0.55, 1.70, 8.20, 5.25)
    add_line(s12, 8.92, 1.72, 0.012, 5.22, LINE)
    add_stat(s12, 9.15, 1.74, 3.62, "Dự báo năm 2035 (mốc 2000–2025)", "36,83 tỷ tấn", "Khoảng dao động 95%: 33,8 – 39,9 tỷ tấn", INK)
    add_line(s12, 9.15, 3.16, 3.62, 0.012, LINE)
    add_text(s12, 9.15, 3.26, 3.62, 0.24, "PHƯƠNG PHÁP DỰ ĐOÁN", size=10, bold=True, color=CLEAN)
    add_points(
        s12,
        9.15,
        3.52,
        3.62,
        1.52,
        [
            ("• So sánh 3 mô hình: ", "Đường thẳng (tuyến tính), đường cong bậc 2 và giữ nguyên mức hiện tại."),
            ("• Kiểm chứng sai số: ", "Chạy thử cuốn chiếu theo kỳ 1, 3 và 6 năm — mô hình bậc 2 có sai số thấp nhất."),
        ],
        size=11.2,
        space_after=5,
    )
    add_line(s12, 9.15, 5.06, 3.62, 0.012, LINE)
    add_text(s12, 9.15, 5.16, 3.62, 0.24, "LƯU Ý ĐỘ NHẠY & Ý NGHĨA", size=10, bold=True, color=ALERT)
    add_points(
        s12,
        9.15,
        5.42,
        3.62,
        1.68,
        [
            ("• Khi đổi mốc 1995 / 2005: ", "Dự báo chuyển sang đi ngang ở 39,0 tỷ tấn — cho thấy kết quả chưa chắc chắn."),
            ("• Hàm ý chính sách: ", "Không thể chờ CO₂ tự giảm theo quán tính; tương lai 2035 phụ thuộc hành động cắt giảm than."),
        ],
        size=11.2,
        space_after=5,
    )
    set_notes(s12, "[TV3: Nguyễn Thái Tú | 7:45–8:30]\nTrả lời thẳng Q5: Ngoại suy 2035 nhạy với cửa sổ huấn luyện (chênh 2,16 Gt) và dải 95% PI rộng — khẳng định cần can thiệp chính sách thay vì kỳ vọng CO₂ tự giảm.")

    # ==================== SLIDE 13: GEOGRAPHIC BOTTLENECK & POLICY ====================
    s13 = prs.slides.add_slide(blank)
    add_header(
        s13,
        13,
        "Hàm ý chính sách · Giải pháp cho Việt Nam",
        "Nắng tập trung ở miền Trung nhưng điện dùng nhiều ở miền Bắc — cần đồng bộ lưới 500 kV và pin lưu trữ",
        "Bản đồ tiềm năng điện mặt trời Việt Nam (World Bank / Solargis, CC BY 4.0)",
    )
    add_image_fit(s13, IMG_DIR / "vietnam_solar_potential_solargis.png", 0.55, 1.48, 4.95, 5.20)
    add_text(s13, 0.55, 6.72, 4.95, 0.26, "Global Solar Atlas 2.0 · World Bank / Solargis (CC BY 4.0)", size=9, italic=True, color=MUTED, align=PP_ALIGN.CENTER)
    add_line(s13, 5.72, 1.50, 0.012, 5.45, LINE)

    policies = [
        ("01", "Nâng cấp lưới truyền tải 500 kV & pin lưu trữ điện (BESS)", "Nắng tốt nhất nằm ở Nam Trung Bộ – Tây Nguyên, trong khi nhu cầu công nghiệp tập trung ở miền Bắc — cần truyền tải và pin lưu trữ để dùng điện sạch thay điện than vào giờ tối."),
        ("02", "Không chỉ nhìn tỷ trọng (%) — phải theo dõi cả sản lượng điện than", "Đọc song song tỷ trọng điện tái tạo, tổng sản lượng điện hóa thạch (TWh) và lượng CO₂ trên mỗi kWh điện."),
        ("03", "Tách riêng lượng than dùng cho phát điện và công nghiệp nặng", "Phân rõ phần than dùng cho nhà máy điện, xi măng và luyện thép để nhắm đúng điểm nóng cắt giảm."),
        ("04", "Chủ động chuẩn bị cho thuế carbon xuất khẩu (CBAM)", "Theo dõi song song CO₂ phát sinh trong nước và CO₂ gắn với hàng xuất khẩu sang thị trường châu Âu, Hoa Kỳ."),
    ]
    y_row = 1.56
    for idx_p, (num_p, head_p, desc_p) in enumerate(policies):
        if idx_p > 0:
            add_line(s13, 6.00, y_row - 0.12, 6.78, 0.012, LINE)
        add_text(s13, 6.00, y_row, 0.65, 0.45, num_p, size=18, bold=True, color=CLEAN if idx_p == 0 else INK)
        add_text(s13, 6.72, y_row, 6.05, 0.32, head_p, size=13, bold=True, color=INK)
        add_text(s13, 6.72, y_row + 0.34, 6.05, 0.84, desc_p, size=11.5, color=BODY)
        y_row += 1.34
    set_notes(s13, "[TV3: Nguyễn Thái Tú | 8:30–9:15]\nTừ 5 câu trả lời Q1–Q5, rút ra 4 khuyến nghị cụ thể gắn liền với bản đồ bức xạ mặt trời thực tế của Việt Nam.")

    # ==================== SLIDE 14: CORE TAKEAWAY & 3 NUMBERS ====================
    s14 = prs.slides.add_slide(blank)
    add_header(
        s14,
        14,
        "Kết luận nghiên cứu",
        "Thông điệp cốt lõi và ba con số cần nhớ về Việt Nam (2010–2024)",
        "Tổng hợp từ 5 câu hỏi nghiên cứu Q1–Q5",
    )
    add_rect(s14, 0.55, 1.62, 12.23, 1.95, SUBTLE)
    add_line(s14, 0.55, 1.62, 0.06, 1.95, INK)
    add_text(
        s14,
        0.95,
        1.78,
        11.45,
        1.65,
        "\"Tăng tỷ trọng điện sạch là điều kiện cần,\n"
        "nhưng chỉ khi tốc độ mở rộng năng lượng sạch vượt tốc độ tăng nhu cầu điện mới\n"
        "thì tổng phát thải CO₂ mới thực sự đi xuống.\"",
        size=21,
        bold=True,
        color=INK,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    add_stat(s14, 0.55, 4.18, 3.80, "1. Tỷ trọng điện tái tạo VN", "+11,08 điểm %", "31,20% → 42,28% (dẫn đầu ASEAN-6)", CLEAN)
    add_stat(s14, 4.76, 4.18, 3.80, "2. Sản lượng điện hóa thạch", "+112,12 TWh", "Vẫn tăng mạnh cùng tốc độ mở rộng nhu cầu", INK)
    add_stat(s14, 8.97, 4.18, 3.80, "3. Đóng góp từ than đá", "75,3%", "Tương đương 3/4 lượng CO₂ tăng thêm", ALERT)
    set_notes(s14, "[TV3: Nguyễn Thái Tú | 9:15–9:40]\nChốt lại một câu thông điệp đắt giá cùng 3 con số đọng lại trong đầu người nghe, rồi chuyển sang slide Cảm ơn & Q&A.")

    # ==================== SLIDE 15: THANK YOU & Q&A ====================
    s15 = prs.slides.add_slide(blank)
    set_bg(s15, WHITE)
    add_line(s15, 0, 0, 13.333, 0.07, INK)
    if (IMG_DIR / "sgu_logo.png").exists():
        add_image_fit(s15, IMG_DIR / "sgu_logo.png", 6.18, 1.25, 0.96, 0.96)
    add_text(s15, 1.0, 2.55, 11.33, 0.80, "Cảm ơn Thầy và các bạn đã lắng nghe", size=34, bold=True, color=INK, align=PP_ALIGN.CENTER)
    add_text(s15, 1.5, 3.45, 10.33, 0.55, "Trân trọng mời câu hỏi phản biện và trao đổi (Q&A)", size=17, color=MUTED, align=PP_ALIGN.CENTER)
    add_line(s15, 4.90, 4.28, 3.53, 0.018, LINE)
    add_text(
        s15,
        1.5,
        4.60,
        10.33,
        1.45,
        "Phạm Hoàng Tiến (3123580051)  ·  Thạch Ngọc Thảo (3123580046)  ·  Nguyễn Thái Tú (3123580058)\n"
        "Học phần: Trực quan hóa Dữ liệu  ·  Khoa Toán – Ứng dụng, Trường Đại học Sài Gòn  ·  12/2026",
        size=12.5,
        color=BODY,
        align=PP_ALIGN.CENTER,
    )
    set_notes(s15, "[Cả nhóm | 9:40]\nCảm ơn giảng viên và mở phần hỏi đáp. Sẵn sàng mở trực tiếp Dashboard Streamlit hoặc Jupyter Notebook nếu thầy muốn kiểm tra chi tiết.")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_path)
    print(f"Built 14-Slide Research & User-Story Deck: {out_path} ({out_path.stat().st_size:,} bytes) | Slides: {len(prs.slides)}")
    return out_path


if __name__ == "__main__":
    build_deck()
