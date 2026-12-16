"""Build the SGU26 Final Academic Report (reports/final/final.docx) strictly following NLU Word formatting."""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
from PIL import Image
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from src.analysis_context import resolve_analysis_period, vi
from src.data_pipeline import ASEAN_COUNTRIES, DATA_DICTIONARY, build_owid_bundle
from src.eda_utils import build_data_quality_audit, build_descriptive_stats_table, detect_iqr_outliers
from src.forecasting import compare_forecast_models
from src.insights import changes, kaya_check
from src.narrative import story_metrics
from src.stats_utils import bootstrap_group_ci, run_income_group_hypothesis_tests
from src.theme import INCOME_GROUP_ORDER, get_hsl_palette_table

FIG_DIR = ROOT / "docs" / "figures"
IMG_DIR = ROOT / "assets" / "images"
DEMO_DIR = ROOT / "demo"
OUT_PATH = ROOT / "reports" / "final" / "final.docx"

FONT_NAME = "Times New Roman"
BLACK = RGBColor(0, 0, 0)


def set_run_font(run, size: float = 13, bold: bool = False, italic: bool = False) -> None:
    run.font.name = FONT_NAME
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = BLACK
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT_NAME)


def configure_page(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3.5)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)


def add_cover_border(section) -> None:
    """Formal double-line cover border (standard Vietnamese university thesis cover)."""
    sectPr = section._sectPr
    for existing in sectPr.findall(qn("w:pgBorders")):
        sectPr.remove(existing)
    pgBorders = OxmlElement("w:pgBorders")
    pgBorders.set(qn("w:offsetFrom"), "text")
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "double")
        el.set(qn("w:sz"), "12")
        el.set(qn("w:space"), "18")
        el.set(qn("w:color"), "000000")
        pgBorders.append(el)
    sectPr.append(pgBorders)


def clear_page_border(section) -> None:
    """Remove any inherited page borders from a non-cover section."""
    sectPr = section._sectPr
    for existing in sectPr.findall(qn("w:pgBorders")):
        sectPr.remove(existing)


def set_page_number_format(section, fmt: str = "decimal", start: int | None = None) -> None:
    sectPr = section._sectPr
    for existing in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(existing)
    pgNum = OxmlElement("w:pgNumType")
    pgNum.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNum.set(qn("w:start"), str(start))
    sectPr.append(pgNum)


def add_page_number_footer(section) -> None:
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), FONT_NAME)
    rpr.append(rfonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "24")  # 12 pt
    rpr.append(sz)
    r.append(rpr)
    fld.append(r)
    p._p.append(fld)


def add_toc_field(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.3
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), 'TOC \\o "1-3" \\h \\z \\u')
    p._p.append(fld)
    # Prompt Word to update fields on open
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)


def add_blank_line(doc: Document, size: float = 13) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("")
    set_run_font(r, size=size)


def add_major_title(doc: Document, title: str, page_break: bool = True, as_heading: bool = True) -> None:
    if as_heading:
        p = doc.add_paragraph(style="Heading 1")
    else:
        p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.page_break_before = page_break
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title.upper())
    set_run_font(r, size=16, bold=True)
    add_blank_line(doc, 13)


def add_h2(doc: Document, title: str) -> None:
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    set_run_font(r, size=14, bold=True)


def add_h3(doc: Document, title: str) -> None:
    p = doc.add_paragraph(style="Heading 3")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    set_run_font(r, size=13, bold=True, italic=True)


def add_body(
    doc: Document,
    text: str,
    *,
    indent: bool = True,
    bold_prefix: str | None = None,
    italic: bool = False,
    space_after: float = 6,
) -> None:
    """NLU body paragraph: Times New Roman 13pt, strictly LEFT aligned (never Justify)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(1.27) if indent else Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.3
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        set_run_font(r0, size=13, bold=True, italic=italic)
    r = p.add_run(text)
    set_run_font(r, size=13, bold=False, italic=italic)


def add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Cm(1.27)
    p.paragraph_format.first_line_indent = Cm(-0.45)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.3
    r_dot = p.add_run("– ")
    set_run_font(r_dot, size=13)
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        set_run_font(r0, size=13, bold=True)
    r1 = p.add_run(text)
    set_run_font(r1, size=13)


def add_formula(doc: Document, eq_text: str, tag: str | None = None) -> None:
    """Centered academic formula line in Times New Roman 13pt italic."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.25
    r = p.add_run(eq_text)
    set_run_font(r, size=13, italic=True)
    if tag:
        rt = p.add_run(f"    ({tag})")
        set_run_font(rt, size=12, italic=False)


def set_cell_borders(cell) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), "000000")
        tcBorders.append(b)
    tcPr.append(tcBorders)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        m = OxmlElement(f"w:{side}")
        m.set(qn("w:w"), str(val))
        m.set(qn("w:type"), "dxa")
        tcMar.append(m)
    tcPr.append(tcMar)


class ReportBuilder:
    def __init__(self) -> None:
        self.doc = Document()
        self.figures_list: list[tuple[str, str]] = []
        self.tables_list: list[tuple[str, str]] = []
        self._init_styles()

    def _init_styles(self) -> None:
        normal = self.doc.styles["Normal"]
        normal.font.name = FONT_NAME
        normal.font.size = Pt(13)
        normal.font.color.rgb = BLACK
        for hname, sz in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 13)):
            st = self.doc.styles[hname]
            st.font.name = FONT_NAME
            st.font.size = Pt(sz)
            st.font.bold = True
            st.font.color.rgb = BLACK

    def add_table(
        self,
        code: str,
        caption: str,
        headers: list[str],
        rows: list[list[str]],
        col_widths_cm: list[float] | None = None,
        font_size: float = 11.5,
        record: bool = True,
    ) -> None:
        """NLU Table: caption ABOVE table, ZERO background shading, clean black borders."""
        if record and code:
            self.tables_list.append((code, caption))
        if code:
            p_cap = self.doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p_cap.paragraph_format.first_line_indent = Cm(0)
            p_cap.paragraph_format.space_before = Pt(8)
            p_cap.paragraph_format.space_after = Pt(4)
            p_cap.paragraph_format.keep_with_next = True
            r1 = p_cap.add_run(f"{code}. ")
            set_run_font(r1, size=12, bold=True)
            r2 = p_cap.add_run(caption)
            set_run_font(r2, size=12, bold=False)

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False

        # Fixed table width = 15.5 cm (A4 21.0 - 3.5 left - 2.0 right)
        total_cm = sum(col_widths_cm) if col_widths_cm else 15.5
        widths = col_widths_cm if col_widths_cm else [total_cm / len(headers)] * len(headers)
        tblPr = tbl._tbl.tblPr
        tblW = OxmlElement("w:tblW")
        tblW.set(qn("w:w"), str(int(round(total_cm * 567))))
        tblW.set(qn("w:type"), "dxa")
        tblPr.append(tblW)
        tblLayout = OxmlElement("w:tblLayout")
        tblLayout.set(qn("w:type"), "fixed")
        tblPr.append(tblLayout)

        # Repeat header row across pages & prevent mid-row page splits
        trPr = tbl.rows[0]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:tblHeader"))
        trPr.append(OxmlElement("w:cantSplit"))

        for j, h in enumerate(headers):
            cell = tbl.cell(0, j)
            w_dxa = int(round(widths[j] * 567))
            cell.width = Cm(widths[j])
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(w_dxa))
            tcW.set(qn("w:type"), "dxa")
            cell._tc.get_or_add_tcPr().append(tcW)
            set_cell_borders(cell)
            set_cell_margins(cell, top=55, bottom=55, left=75, right=75)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(str(h))
            set_run_font(r, size=font_size, bold=True)

        for i, row_vals in enumerate(rows, 1):
            tbl.rows[i]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for j, val in enumerate(row_vals):
                cell = tbl.cell(i, j)
                w_dxa = int(round(widths[j] * 567))
                cell.width = Cm(widths[j])
                tcW = OxmlElement("w:tcW")
                tcW.set(qn("w:w"), str(w_dxa))
                tcW.set(qn("w:type"), "dxa")
                cell._tc.get_or_add_tcPr().append(tcW)
                set_cell_borders(cell)
                set_cell_margins(cell, top=50, bottom=50, left=75, right=75)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.15
                r = p.add_run(str(val))
                set_run_font(r, size=font_size, bold=False)

        add_blank_line(self.doc, 6)

    def add_figure(self, code: str, caption: str, img_path: Path, max_width_cm: float = 15.2, max_height_cm: float = 10.2) -> None:
        """NLU Figure: centered image, caption BELOW image."""
        self.figures_list.append((code, caption))
        with Image.open(img_path) as im:
            w, h = im.size
        width_cm = min(max_width_cm, max_height_cm * (w / h))
        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.first_line_indent = Cm(0)
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(3)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.first_line_indent = Cm(0)
        p_cap.paragraph_format.space_before = Pt(0)
        p_cap.paragraph_format.space_after = Pt(8)
        r1 = p_cap.add_run(f"{code}. ")
        set_run_font(r1, size=12, bold=True)
        r2 = p_cap.add_run(caption)
        set_run_font(r2, size=12, italic=True)

    def add_cover(self, inner: bool = False) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.page_break_before = inner
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run("TRƯỜNG ĐẠI HỌC SÀI GÒN")
        set_run_font(r, size=14, bold=True)

        p2 = self.doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.first_line_indent = Cm(0)
        p2.paragraph_format.space_after = Pt(14)
        r2 = p2.add_run("KHOA TOÁN – ỨNG DỤNG")
        set_run_font(r2, size=14, bold=True)

        logo = IMG_DIR / "sgu_logo.png"
        if logo.exists():
            pl = self.doc.add_paragraph()
            pl.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pl.paragraph_format.space_after = Pt(14)
            pl.add_run().add_picture(str(logo), width=Cm(3.2))

        p3 = self.doc.add_paragraph()
        p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p3.paragraph_format.space_before = Pt(4)
        p3.paragraph_format.space_after = Pt(4)
        set_run_font(p3.add_run("BÁO CÁO ĐỒ ÁN CUỐI KỲ"), size=15, bold=True)

        p4 = self.doc.add_paragraph()
        p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p4.paragraph_format.space_after = Pt(16)
        set_run_font(p4.add_run("Học phần: Trực quan hóa Dữ liệu"), size=14, italic=True)

        # Inverted trapezoid 16pt bold uppercase title (strict NLU rule)
        title_lines = [
            "PHÂN TÍCH CHUYỂN DỊCH NĂNG LƯỢNG VÀ PHÁT THẢI CO₂ TOÀN CẦU (1990–2025):",
            "NGHIÊN CỨU TRƯỜNG HỢP NGHỊCH LÝ ĐIỆN SẠCH",
            "TẠI VIỆT NAM",
        ]
        for idx, line in enumerate(title_lines):
            pt = self.doc.add_paragraph()
            pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pt.paragraph_format.first_line_indent = Cm(0)
            pt.paragraph_format.space_before = Pt(0)
            pt.paragraph_format.space_after = Pt(4 if idx < 2 else 18)
            pt.paragraph_format.line_spacing = 1.25
            set_run_font(pt.add_run(line), size=16, bold=True)

        # Borderless team members block (clean formal cover layout)
        pm_head = self.doc.add_paragraph()
        pm_head.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pm_head.paragraph_format.first_line_indent = Cm(0)
        pm_head.paragraph_format.space_before = Pt(4)
        pm_head.paragraph_format.space_after = Pt(6)
        set_run_font(pm_head.add_run("Nhóm sinh viên thực hiện:"), size=13, bold=True)

        for name, mssv in [
            ("Phạm Hoàng Tiến", "3123580051"),
            ("Thạch Ngọc Thảo", "3123580046"),
            ("Nguyễn Thái Tú", "3123580058"),
        ]:
            pm = self.doc.add_paragraph()
            pm.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pm.paragraph_format.left_indent = Cm(3.2)
            pm.paragraph_format.first_line_indent = Cm(0)
            pm.paragraph_format.tab_stops.add_tab_stop(Cm(9.2))
            pm.paragraph_format.space_before = Pt(0)
            pm.paragraph_format.space_after = Pt(4)
            set_run_font(pm.add_run(f"{name}\tMSSV: {mssv}"), size=13)

        pg = self.doc.add_paragraph()
        pg.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pg.paragraph_format.space_before = Pt(14)
        pg.paragraph_format.space_after = Pt(28)
        set_run_font(pg.add_run("Giảng viên hướng dẫn: "), size=13, bold=True)
        set_run_font(pg.add_run("TS. Vũ Ngọc Thanh Sang"), size=13)

        pd_loc = self.doc.add_paragraph()
        pd_loc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pd_loc.paragraph_format.space_before = Pt(18)
        set_run_font(pd_loc.add_run("TP. Hồ Chí Minh, tháng 12 năm 2026"), size=13, bold=True)

    def add_reference(self, idx: int, text: str) -> None:
        """Numbered Appendix 11 reference: 1., 2., ... with 1.0cm hanging indent and tab stop."""
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(1.0))
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.3
        set_run_font(p.add_run(f"{idx}.\t{text}"), size=13)


def build_final_report() -> Path:
    bundle = build_owid_bundle()
    clean = bundle.clean_countries
    raw = bundle.raw_countries
    world = bundle.world_series

    latest_co2 = resolve_analysis_period(clean, "co2_per_capita").year
    latest_elec = resolve_analysis_period(clean, "renewables_share_elec").year
    latest_gdp = resolve_analysis_period(clean, "gdp_per_capita").year
    m = story_metrics(bundle)

    # Precompute quantitative tables from real data
    audit_df = build_data_quality_audit(raw, clean)
    desc_df = build_descriptive_stats_table(clean, year=latest_gdp)
    out_summary, out_df = detect_iqr_outliers(clean, year=latest_co2, metric="co2_per_capita", top_n=8)
    imp_df = bundle.imputation_report

    kaya_err = kaya_check(clean).groupby("country").error_pct.agg(["count", "min", "max"]).round(4)
    delta_df = changes(clean, start=1990, end=latest_gdp)

    latest_slice = clean[(clean["year"] == latest_co2) & clean["income_group"].isin(INCOME_GROUP_ORDER)]
    kw_res, posthoc_df = run_income_group_hypothesis_tests(
        latest_slice, group_col="income_group", value_col="co2_per_capita", group_order=INCOME_GROUP_ORDER
    )
    boot_df = bootstrap_group_ci(latest_slice, group_col="income_group", value_col="co2_per_capita", n_boot=2000)

    fc_2000 = compare_forecast_models(world, fit_start_year=2000, horizon_years=10)
    fc_comp_df = fc_2000["comparison_table"]
    sens_rows = []
    for start_yr in (1995, 2000, 2005):
        tr = compare_forecast_models(world, fit_start_year=start_yr, horizon_years=10)
        ch = tr[tr["selected"]]
        t2035 = ch["forecast_df"].set_index("year").loc[2035]
        sens_rows.append([
            str(start_yr),
            str(ch["label"]),
            vi(t2035["forecast"] / 1000.0, 2),
            vi(t2035["pi_low"] / 1000.0, 2),
            vi(t2035["pi_high"] / 1000.0, 2),
        ])

    rb = ReportBuilder()
    doc = rb.doc

    # ===================== SECTION 0: COVERS ONLY (DOUBLE BORDER, NO PAGE NUM) =====================
    sec0 = doc.sections[0]
    configure_page(sec0)
    add_cover_border(sec0)

    # 1. Cover outer + 2. Cover inner
    rb.add_cover(inner=False)
    rb.add_cover(inner=True)

    # ===================== SECTION 1: FRONT MATTER (ROMAN, NO BORDER) =====================
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_page(sec1)
    clear_page_border(sec1)
    sec1.different_first_page_header_footer = False
    set_page_number_format(sec1, fmt="lowerRoman", start=1)
    add_page_number_footer(sec1)

    # 3. Nhận xét giảng viên (tờ riêng)
    add_major_title(doc, "NHẬN XÉT VÀ CHẤM ĐIỂM CỦA GIẢNG VIÊN", page_break=False, as_heading=False)
    add_body(doc, "TS. Vũ Ngọc Thanh Sang", indent=False, bold_prefix="Họ và tên giảng viên hướng dẫn: ")
    add_body(doc, "Nội dung nhận xét:", indent=False, bold_prefix="")
    for _ in range(10):
        add_body(doc, "." * 95, indent=False, space_after=10)
    add_body(doc, "Bằng số: ....................     Bằng chữ: ..................................................", indent=False, bold_prefix="Điểm đánh giá: ", space_after=18)
    p_gv = doc.add_paragraph()
    p_gv.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_gv.paragraph_format.space_before = Pt(14)
    set_run_font(p_gv.add_run("TP. Hồ Chí Minh, ngày ...... tháng ...... năm 2026\nGiảng viên hướng dẫn\n(Ký và ghi rõ họ tên)"), size=13, italic=True)

    # 3b. Danh sách thành viên nhóm & Phân công nhiệm vụ (tờ riêng)
    add_major_title(doc, "DANH SÁCH THÀNH VIÊN NHÓM VÀ PHÂN CÔNG NHIỆM VỤ", page_break=True, as_heading=False)
    add_body(doc, "Bảng dưới đây tổng hợp danh sách thành viên nhóm thực hiện đồ án học phần Trực quan hóa Dữ liệu cùng nhiệm vụ phụ trách chính và mức độ đóng góp đã được thống nhất giữa các thành viên.", indent=False, space_after=10)
    rb.add_table(
        code="",
        caption="",
        headers=["STT", "Họ và tên sinh viên", "MSSV", "Nhiệm vụ chính", "Tỷ lệ (%)"],
        rows=[
            ["1", "Phạm Hoàng Tiến", "3123580051", "Pipeline dữ liệu, EDA, kiểm định thống kê & dự báo", "34%"],
            ["2", "Thạch Ngọc Thảo", "3123580046", "Thiết kế trực quan hóa, HSL/WCAG & Dashboard Streamlit", "33%"],
            ["3", "Nguyễn Thái Tú", "3123580058", "Phân tích Việt Nam – ASEAN, Kaya & biên soạn báo cáo", "33%"],
        ],
        col_widths_cm=[1.2, 4.3, 2.7, 5.4, 1.9],
        font_size=11.5,
        record=False,
    )

    # 4. Lời cam đoan
    add_major_title(doc, "LỜI CAM ĐOAN", page_break=True, as_heading=False)
    add_body(doc, "Nhóm chúng em xin cam đoan báo cáo đồ án cuối kỳ với đề tài \"Phân tích chuyển dịch năng lượng và phát thải CO₂ toàn cầu (1990–2025): Nghiên cứu trường hợp nghịch lý điện sạch tại Việt Nam\" là công trình nghiên cứu và thực hành trung thực của nhóm trong học phần Trực quan hóa Dữ liệu tại Khoa Toán – Ứng dụng, Trường Đại học Sài Gòn.")
    add_body(doc, "Toàn bộ số liệu định lượng, bảng kiểm định thống kê, mô hình dự báo và hệ thống biểu đồ trong báo cáo đều được tính toán tái lập trực tiếp từ bản lưu dữ liệu nguồn mở Our World in Data và World Bank API (xác thực toàn vẹn bằng hàm băm SHA-256). Mọi nguồn tham khảo và hình ảnh tư liệu mở đều được trích dẫn đầy đủ, minh bạch theo quy chuẩn học thuật.")
    p_sig = doc.add_paragraph()
    p_sig.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_sig.paragraph_format.space_before = Pt(18)
    set_run_font(p_sig.add_run("TP. Hồ Chí Minh, tháng 12 năm 2026\nĐại diện nhóm thực hiện"), size=13, italic=True)

    # 5. Lời cảm tạ
    add_major_title(doc, "LỜI CẢM TẠ", page_break=True, as_heading=False)
    add_body(doc, "Trong suốt quá trình thực hiện đồ án học phần Trực quan hóa Dữ liệu, nhóm chúng em đã nhận được sự hướng dẫn tận tình, những nhận xét chuyên môn sâu sắc và định hướng phương pháp luận quý báu từ giảng viên hướng dẫn TS. Vũ Ngọc Thanh Sang. Nhờ sự góp ý của Thầy, nhóm đã từng bước hoàn thiện quy trình kiểm toán dữ liệu, thiết kế hệ thống biểu đồ có tính tiếp cận cao và nâng cao chiều sâu phân tích định lượng cho bài toán chuyển dịch năng lượng tại Việt Nam.")
    add_body(doc, "Nhóm cũng xin gửi lời cảm ơn chân thành đến Ban Chủ nhiệm Khoa Toán – Ứng dụng và quý Thầy Cô Trường Đại học Sài Gòn đã tạo điều kiện học tập, trang bị nền tảng toán học, thống kê và tư duy khoa học dữ liệu để nhóm hoàn thành đồ án này.")
    add_body(doc, "Mặc dù đã nỗ lực kiểm chứng chặt chẽ ở từng bước xử lý dữ liệu và trình bày, báo cáo chắc chắn khó tránh khỏi những hạn chế nhất định. Nhóm rất mong tiếp tục nhận được các ý kiến đóng góp của Thầy để hoàn thiện tốt hơn trong các nghiên cứu tiếp theo.")

    # 6. Tóm tắt (STRICTLY <= 1 PAGE, 13pt, Left aligned)
    add_major_title(doc, "TÓM TẮT", page_break=True, as_heading=False)
    add_body(doc, "Đồ án được thực hiện trong học kỳ 1 năm học 2026–2027 tại Khoa Toán – Ứng dụng, Trường Đại học Sài Gòn, tập trung khảo sát mối quan hệ giữa chuyển dịch điện sạch và biến động phát thải CO₂ toàn cầu giai đoạn 1990–2025, với trọng tâm thực nghiệm tại Việt Nam và năm nước ASEAN so sánh (Thái Lan, Indonesia, Malaysia, Philippines, Singapore) giai đoạn 2010–2024.")
    add_body(doc, "Xuất phát từ một nghịch lý dễ gây ngộ nhận trong thực tế — tỷ trọng điện tái tạo của Việt Nam tăng rất nhanh nhưng tổng phát thải CO₂ vẫn đi lên mạnh — nhóm đặt mục tiêu xây dựng quy trình phân tích dữ liệu minh bạch và hệ thống trực quan hóa phục vụ đồng thời hai nhóm người dùng: nhà hoạch định chính sách và chuyên viên phân tích dữ liệu.")
    add_body(doc, "Về phương pháp, nhóm tích hợp 56.269 quan sát CO₂ và 23.377 quan sát năng lượng từ Our World in Data cùng bảng phân nhóm thu nhập cố định từ World Bank API (kiểm chứng toàn vẹn bằng SHA-256). Dữ liệu được kiểm toán khuyết thiếu, nội suy nội bộ có giới hạn (<= 2 năm) và nhận diện ngoại lai bằng quy tắc Tukey 1,5×IQR. Các biểu đồ tuân thủ nguyên lý Gestalt, tỷ lệ dữ liệu–mực in, hệ màu HSL và có đối chiếu độ tương phản của bảng màu với WCAG 2.2. Phần phân tích định lượng kết hợp đồng nhất thức Kaya, kiểm định phi tham số (Kruskal–Wallis, Mann–Whitney U hiệu chỉnh Bonferroni, Bootstrap 2.000 lần) và kiểm định cuốn chiếu cho mô hình dự báo đến năm 2035.")
    add_body(doc, "Từ 2010 đến 2024, tỷ trọng điện tái tạo của Việt Nam tăng 11,08 điểm phần trăm (31,20% lên 42,28%). Trong cùng kỳ, sản lượng điện hóa thạch vẫn tăng 112,12 TWh và tổng phát thải CO₂ sản xuất trong nước tăng 153,55% (140,98 lên 357,45 triệu tấn). Mức tăng CO₂ từ than đá trên toàn nền kinh tế tương đương 75,3% mức tăng ròng. Để đánh giá chuyển dịch năng lượng chính xác, cần theo dõi đồng thời tỷ trọng điện sạch, sản lượng điện hóa thạch và tổng phát thải thực tế.")

    # 7. Mục lục (automatic Word TOC field)
    add_major_title(doc, "MỤC LỤC", page_break=True, as_heading=False)
    add_toc_field(doc)
    add_body(doc, "(Ghi chú: Nhấn chuột phải vào mục lục và chọn Update Field hoặc nhấn F9 trong Microsoft Word để cập nhật số trang tự động.)", indent=False, italic=True)

    # 8. Danh sách các chữ viết tắt
    add_major_title(doc, "DANH SÁCH CÁC CHỮ VIẾT TẮT", page_break=True, as_heading=False)
    rb.add_table(
        code="",
        caption="",
        headers=["Chữ viết tắt", "Diễn giải đầy đủ"],
        rows=[
            ["ACF(1)", "Autocorrelation Function at lag 1 (Hệ số tự tương quan bậc 1 của phần dư)"],
            ["ASEAN-6", "Nhóm 6 nền kinh tế Đông Nam Á: Việt Nam, Thái Lan, Indonesia, Malaysia, Philippines, Singapore"],
            ["BESS", "Battery Energy Storage System (Hệ thống lưu trữ năng lượng bằng pin)"],
            ["CI / PI", "Confidence Interval (Khoảng tin cậy) / Prediction Interval (Khoảng dự báo)"],
            ["CO₂", "Carbon Dioxide (Khí nhà kính CO₂)"],
            ["EDA", "Exploratory Data Analysis (Phân tích khám phá dữ liệu)"],
            ["GDP", "Gross Domestic Product (Tổng sản phẩm quốc nội thực)"],
            ["Gt / Mt", "Gigatonne (Tỷ tấn) / Megatonne (Triệu tấn)"],
            ["HSL", "Hue – Saturation – Lightness (Hệ màu Sắc độ – Độ bão hòa – Độ sáng)"],
            ["IQR", "Interquartile Range (Khoảng tứ phân vị, Q3 − Q1)"],
            ["ISO-3", "Mã quốc gia chuẩn quốc tế gồm 3 ký tự theo ISO 3166-1 alpha-3"],
            ["KS", "Kolmogorov–Smirnov (Thống kê khoảng cách phân phối thực nghiệm)"],
            ["LOESS", "Locally Estimated Scatterplot Smoothing (Làm mượt cục bộ phi tham số)"],
            ["MAE / RMSE / MAPE", "Sai số tuyệt đối trung bình / Căn sai số bình phương trung bình / Sai số phần trăm tuyệt đối trung bình"],
            ["OLS", "Ordinary Least Squares (Phương pháp bình phương tối thiểu thông thường)"],
            ["OWID", "Our World in Data (Kho dữ liệu nghiên cứu mở Đại học Oxford)"],
            ["PVOUT", "Photovoltaic Power Output (Tiềm năng sản lượng quang điện, kWh/kWp)"],
            ["SHA-256", "Secure Hash Algorithm 256-bit (Hàm băm kiểm chứng toàn vẹn dữ liệu)"],
            ["TWh / kWh", "Terawatt-giờ (Tỷ kWh) / Kilowatt-giờ"],
            ["WCAG 2.2", "Web Content Accessibility Guidelines 2.2 (Chuẩn tiếp cận thị giác W3C)"],
        ],
        col_widths_cm=[3.8, 11.7],
        font_size=10.5,
        record=False,
    )

    # Placeholders for Lists of Figures & Tables (filled after body builds)
    add_major_title(doc, "DANH SÁCH CÁC HÌNH", page_break=True, as_heading=False)
    lof_anchor = doc.add_paragraph()
    lof_anchor.alignment = WD_ALIGN_PARAGRAPH.LEFT

    add_major_title(doc, "DANH SÁCH CÁC BẢNG", page_break=True, as_heading=False)
    lot_anchor = doc.add_paragraph()
    lot_anchor.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # ===================== SECTION 2: MAIN BODY (ARABIC 1, 2, 3...) =====================
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_page(sec2)
    clear_page_border(sec2)
    sec2.different_first_page_header_footer = False
    set_page_number_format(sec2, fmt="decimal", start=1)
    add_page_number_footer(sec2)

    # -------------------- CHƯƠNG 1 --------------------
    add_major_title(doc, "CHƯƠNG 1. ĐẶT VẤN ĐỀ", page_break=False, as_heading=True)
    add_h2(doc, "1.1. Bối cảnh thực tiễn và nghịch lý chuyển dịch điện sạch")
    add_body(doc, "Khi đọc các báo cáo về năng lượng tái tạo ở Việt Nam vài năm gần đây, phản xạ khá tự nhiên của nhiều người là tin rằng hệ thống năng lượng của chúng ta đang ngày càng sạch hơn và lượng khí thải CO₂ hẳn phải chững lại. Cảm giác này hoàn toàn có cơ sở bề nổi: cánh đồng điện mặt trời phủ kín Nam Trung Bộ, những hàng tuabin gió vươn ra biển ở Bạc Liêu, và tỷ trọng điện tái tạo trên lưới điện quốc gia đã vượt mốc 42% vào năm 2024.")
    add_body(doc, "Thế nhưng, khi ta đặt con số tỷ trọng điện sạch đó ngay cạnh tổng lượng phát thải CO₂ của cả nước trong cùng giai đoạn 2010–2024, bức tranh lại rẽ sang hướng hoàn toàn khác. Tỷ trọng điện tái tạo tăng thêm 11,08 điểm phần trăm (từ 31,20% lên 42,28%), nhưng tổng phát thải CO₂ sản xuất trong nước không những không giảm mà còn tăng 153,55%, từ 140,98 triệu tấn lên 357,45 triệu tấn. Tại sao lại có nghịch lý này? Câu trả lời ngắn gọn nằm ở một cái bẫy rất quen thuộc khi đọc số liệu: tỷ trọng (%) chỉ phản ánh phần trăm trong một chiếc bánh, còn khi cả chiếc bánh nhu cầu năng lượng phình to quá nhanh theo đà công nghiệp hóa, phần năng lượng hóa thạch tính theo giá trị tuyệt đối vẫn có thể tăng mạnh dù tỷ trọng của nó giảm xuống.")
    add_body(doc, "Hai hình ảnh tư liệu thực tế dưới đây (Hình 1.1 và Hình 1.2) cho thấy rõ hai nửa đang cùng tồn tại song song trong hệ thống điện Việt Nam hôm nay: một bên là tốc độ đầu tư mạnh mẽ vào năng lượng gió – mặt trời, bên kia là các tổ máy nhiệt điện than công suất lớn vẫn phải vận hành liên tục để gánh phụ tải nền.")

    rb.add_figure("Hình 1.1", "Điện gió ngoài khơi Bạc Liêu — đại diện cho tốc độ mở rộng năng lượng tái tạo tại Việt Nam (Nguồn: Wikimedia Commons, CC BY-SA 3.0)", IMG_DIR / "vietnam_wind_baclieu.jpg", max_width_cm=13.5, max_height_cm=7.8)
    rb.add_figure("Hình 1.2", "Nhà máy nhiệt điện than Mông Dương (Quảng Ninh) — đại diện cho quy mô phụ tải nền hóa thạch vẫn duy trì lớn (Nguồn: Wikimedia Commons, CC BY-SA 4.0)", IMG_DIR / "vietnam_coal_mongduong.png", max_width_cm=13.5, max_height_cm=7.8)

    add_h2(doc, "1.2. Mục tiêu và hệ thống câu hỏi nghiên cứu")
    add_body(doc, "Nếu chỉ nhìn riêng Việt Nam thì ta khó biết mức tăng hay tốc độ chuyển dịch này là nhanh hay chậm so với khu vực và thế giới. Vì vậy, nhóm đặt câu chuyện Việt Nam (2010–2024) vào trong hai vòng tròn tham chiếu lớn hơn: nhóm ASEAN-6 ở cấp khu vực và toàn cầu (1990–2025) ở cấp vĩ mô. Toàn bộ mạch phân tích từ đầu đến cuối báo cáo xoay quanh năm câu hỏi cụ thể được hệ thống hóa trong Bảng 1.1.")
    rb.add_table(
        code="Bảng 1.1",
        caption="Hệ thống năm câu hỏi nghiên cứu trọng tâm (Q1–Q5)",
        headers=["Ký hiệu", "Câu hỏi nghiên cứu", "Biến số, đơn vị và phạm vi đối chiếu"],
        rows=[
            ["Q1", "Quốc gia thải nhiều CO₂ nhất năm 2025 có đồng thời là nước gây phát thải nhiều nhất lịch sử không?", "Tổng CO₂ sản xuất trong nước năm 2025 (triệu tấn) và tổng cộng dồn lịch sử đến 2025 (tỷ tấn); thứ hạng Top 10 (1990–2025)."],
            ["Q2", "Việt Nam đang ở đâu về điện sạch trong ASEAN-6, và vì sao điện sạch tăng mạnh nhưng tổng CO₂ vẫn tăng hơn gấp đôi?", "Sáu nền kinh tế ASEAN, sản lượng điện (TWh), phân rã nguồn CO₂ (triệu tấn) và lượng CO₂ trên mỗi kWh điện giai đoạn 2010–2024."],
            ["Q3", "Một quốc gia có thể vừa tăng trưởng kinh tế (GDP) vừa giảm thực sự lượng CO₂ (kể cả hàng hóa nhập khẩu) hay không?", "Đồng nhất thức Kaya, biến động tổng GDP thực, CO₂ sản xuất trong nước và CO₂ theo hàng hóa sử dụng giai đoạn 1990–2022 trên 6 nền kinh tế chuẩn."],
            ["Q4", "Mức phát thải CO₂ bình quân đầu người năm 2025 chênh lệch ra sao giữa các nhóm nước giàu và nghèo?", "Phân phối mật độ, trung vị, khoảng tin cậy 95% (t-CI và Bootstrap) và kiểm định Kruskal–Wallis kèm hậu kiểm Bonferroni năm 2025."],
            ["Q5", "Dự báo phát thải CO₂ toàn cầu đến năm 2035 có chắc chắn giảm không và thay đổi ra sao khi đổi mốc dữ liệu?", "So sánh 3 mô hình bằng kiểm định cuốn chiếu kỳ hạn 1, 3, 6 năm (MAE, RMSE, MAPE), khoảng dự báo 95% PI và độ nhạy mốc năm 1995/2000/2005."],
        ],
        col_widths_cm=[1.7, 6.8, 7.0],
        font_size=11.0,
    )
    add_body(doc, "Đơn vị quan sát cơ sở của nghiên cứu là cặp (mã quốc gia ISO-3, năm). Các phân tích mang bản chất mô tả định lượng, phân rã kế toán và suy luận thống kê trên dữ liệu quan sát; do đó kết quả không hàm ý chứng minh quan hệ nhân quả đơn lẻ của từng chính sách riêng biệt.")

    # -------------------- CHƯƠNG 2 --------------------
    add_major_title(doc, "CHƯƠNG 2. DỮ LIỆU VÀ PHƯƠNG PHÁP NGHIÊN CỨU", page_break=True, as_heading=True)
    add_h2(doc, "2.1. Nguồn dữ liệu và quy trình tích hợp kiểm chứng")
    add_body(doc, "Trước khi vẽ bất kỳ biểu đồ nào, câu hỏi đầu tiên mà người làm dữ liệu phải trả lời là: số liệu lấy từ đâu, có bị trộn lẫn giữa quốc gia và khu vực tổng hợp không, và liệu sau này chạy lại có ra đúng con số hôm nay không? Để tránh tình trạng dữ liệu nguồn thay đổi âm thầm theo thời gian, nhóm cố định toàn bộ tệp dữ liệu tại mốc ngày 14/12/2026 và khóa dấu vân tay điện tử bằng hàm băm SHA-256 trong tệp data/manifest.json. Bảng 2.1 tóm tắt ba nguồn dữ liệu gốc và Hình 2.1 mô tả luồng đi của dữ liệu từ lúc nạp thô cho đến khi hình thành ba tầng phân tích.")

    rb.add_table(
        code="Bảng 2.1",
        caption="Tổng hợp các nguồn dữ liệu thực nghiệm đầu vào (bản lưu 14/12/2026)",
        headers=["Nguồn dữ liệu", "Chuỗi gốc", "Quy mô thô", "Vai trò trong nghiên cứu"],
        rows=[
            ["Our World in Data — CO₂ Dataset", "1750–2025", "56.269 dòng", "CO₂ sản xuất trong nước, CO₂ theo hàng hóa sử dụng, phân rã theo nhiên liệu, GDP, dân số và tổng cộng dồn lịch sử."],
            ["Our World in Data — Energy Dataset", "1900–2025", "23.377 dòng", "Sản lượng điện theo nguồn (TWh), tỷ trọng điện tái tạo/hóa thạch (%) và cường độ carbon điện."],
            ["World Bank Country API", "14/12/2026", "296 thực thể", "Ánh xạ mã ISO-3 sang 4 nhóm thu nhập cố định (High, Upper-middle, Lower-middle, Low)."],
        ],
        col_widths_cm=[4.5, 2.2, 2.5, 6.3],
        font_size=11.0,
    )
    rb.add_figure("Hình 2.1", "Kiến trúc quy trình tích hợp dữ liệu, xác thực SHA-256, kiểm toán chất lượng và ba tầng phân tích (Nguồn: Tác giả tổng hợp từ src/data_pipeline.py)", IMG_DIR / "diagram_data_pipeline.png", max_width_cm=15.4, max_height_cm=6.0)

    add_body(doc, "Quy trình tiền xử lý tự động trong src/data_pipeline.py gồm bốn bước cốt lõi:")
    add_bullet(doc, "Xác thực toàn vẹn và hợp nhất dữ liệu: ", "Kiểm tra SHA-256 của từng tệp nguồn, thực hiện phép ghép trái (left join) từ bảng CO₂ sang bảng năng lượng theo khóa kép (country, year) sau khi xác minh tính duy nhất của khóa.")
    add_bullet(doc, "Tách biệt thực thể tổng hợp: ", "Tách riêng chuỗi toàn cầu (World) và loại bỏ các thực thể tổng hợp của OWID khỏi bảng quốc gia; chỉ giữ các mã ISO-3 hợp lệ gồm 3 ký tự (223 mã trong giai đoạn 1990–2025, 218 mã có CO₂/người năm 2025) để tránh cộng trùng.")
    add_bullet(doc, "Kiểm soát dữ liệu khuyết và nội suy có giới hạn: ", "Khảo sát độ phủ trên cửa sổ dài 1950–2025; trong cửa sổ phân tích 1990–2025, chỉ nội suy tuyến tính nội bộ cho khoảng trống tối đa 2 năm liên tiếp có đủ hai đầu mút quan sát trong cùng quốc gia, gắn cờ theo dõi riêng và tuyệt đối không gán 0.")
    add_bullet(doc, "Cố định phân nhóm thu nhập và quy tắc năm đại diện: ", "Giữ cố định phân nhóm thu nhập theo World Bank tại thời điểm lưu trữ để tránh bước nhảy giả; tự động xác định năm đại diện mới nhất thỏa mãn ngưỡng độ phủ tối thiểu (>= 150 quốc gia cho CO₂/người và tỷ trọng điện tái tạo; >= 120 quốc gia cho GDP/người), dẫn tới mốc CO₂ là 2025, mốc điện là 2024 và mốc GDP/Kaya là 2022.")

    add_h2(doc, "2.2. Từ điển biến số và phân loại năm nhóm thang đo")
    add_body(doc, "Trong trực quan hóa dữ liệu, một sai lầm khá phổ biến là chọn loại biểu đồ theo cảm tính rồi ép dữ liệu vào. Thực tế, chính bản chất thang đo của từng biến (định danh, thứ tự, tỉ lệ, thời gian hay không gian) mới là thứ quyết định ta nên dùng kênh mã hóa nào và phép kiểm định thống kê nào cho hợp lệ. Chẳng hạn, biến định danh quốc gia không thể mã hóa bằng thang màu đậm–nhạt, còn biến tỷ lệ lệch phải mạnh thì không nên chỉ báo cáo trung bình. Bảng 2.2 phân loại rõ toàn bộ các trường dữ liệu chính được sử dụng trong bài.")
    dict_df = pd.DataFrame(DATA_DICTIONARY)
    rb.add_table(
        code="Bảng 2.2",
        caption="Phân loại biến số theo năm nhóm thang đo và ý nghĩa phân tích",
        headers=list(dict_df.columns),
        rows=[[str(v) for v in r] for r in dict_df.values.tolist()],
        col_widths_cm=[3.8, 2.5, 3.0, 6.2],
        font_size=10.0,
    )

    # -------------------- CHƯƠNG 3 --------------------
    add_major_title(doc, "CHƯƠNG 3. PHÂN TÍCH KHÁM PHÁ DỮ LIỆU (EDA) VÀ ĐỘ TIN CẬY", page_break=True, as_heading=True)
    add_h2(doc, "3.1. Kiểm toán chất lượng dữ liệu và thống kê mô tả")
    add_body(doc, "Nhiều bài phân tích thường nhảy thẳng vào phần vẽ biểu đồ đẹp mắt mà bỏ qua bước kiểm tra xem dữ liệu bên trong đang 'sạch' hay 'bẩn' đến đâu. Nếu dữ liệu còn trùng khóa, lẫn khu vực tổng hợp (như World hay Asia) vào danh sách quốc gia, hoặc thiếu rải rác ở nhiều năm, mọi kết luận phía sau đều có nguy cơ sai lệch. Vì thế, nhóm dành trọn Chương 3 để kiểm toán chất lượng tập dữ liệu (Bảng 3.1) và đọc nhanh hình dáng thống kê của sáu biến cốt lõi tại năm chung đầy đủ nhất 2022 (Bảng 3.2).")
    rb.add_table(
        code="Bảng 3.1",
        caption="Kết quả kiểm toán chất lượng dữ liệu thô và dữ liệu sau làm sạch",
        headers=["Hạng mục kiểm toán chất lượng", "Kết quả", "Đánh giá"],
        rows=[[str(v) for v in r] for r in audit_df.values.tolist()],
        col_widths_cm=[5.2, 4.3, 6.0],
        font_size=10.5,
    )
    desc_cols = ["Biến số", "n", "Mean", "Median (50%)", "IQR", "Max", "Skewness"]
    desc_compact = desc_df[desc_cols]
    rb.add_table(
        code="Bảng 3.2",
        caption=f"Thống kê mô tả sáu biến định lượng cốt lõi (năm {latest_gdp})",
        headers=["Biến số", "n", "Trung bình", "Trung vị", "IQR", "Lớn nhất", "Độ lệch"],
        rows=[[str(v) for v in r] for r in desc_compact.values.tolist()],
        col_widths_cm=[4.5, 1.2, 2.0, 2.0, 1.9, 2.1, 1.8],
        font_size=10.0,
    )

    add_h2(doc, "3.2. Độ lệch phân phối, quan hệ hai biến và ngoại lai Tukey")
    add_body(doc, "Nếu chỉ nhìn vào con số trung bình (Mean) trong Bảng 3.2, ta rất dễ bị đánh lừa. Với dữ liệu phát thải CO₂ giữa các quốc gia, chỉ cần một vài nước dầu khí dân số nhỏ có mức phát thải cực lớn cũng đủ kéo trung bình của cả thế giới lên cao hơn hẳn mức điển hình của đa số các nước. Để không rơi vào cái bẫy này, ta cần đo độ lệch (Skewness, g₁), độ nhọn (Kurtosis, g₂) và dùng quy tắc hàng rào ngoại lai phi tham số của Tukey dựa trên khoảng tứ phân vị:")
    add_formula(doc, "IQR = Q₃ − Q₁;    Ngưỡng dưới = Q₁ − 1,5 × IQR;    Ngưỡng trên = Q₃ + 1,5 × IQR", "3.1")
    add_body(doc, "Trong công thức (3.1), Q₁ và Q₃ lần lượt là phân vị thứ 25% và 75%, còn IQR đo độ trải rộng của 50% quốc gia nằm ở vùng giữa. Nói một cách trực quan, quy tắc này không bị kéo lệch bởi vài giá trị cực đại ở đuôi phải. Khi hệ số độ lệch g₁ > 1, trung vị và IQR sẽ cho ta cái nhìn trung thực hơn nhiều so với trung bình và độ lệch chuẩn.")
    add_body(doc, "Quan sát Hình 3.1, ta thấy ngay cả sáu biến kinh tế và năng lượng năm 2022 đều có đuôi phải kéo rất dài; còn Hình 3.2 (SPLOM) mở rộng góc nhìn sang quan hệ từng cặp biến để nhận diện sớm các cụm xu hướng và điểm tách biệt.")
    rb.add_figure("Hình 3.1", f"Phân phối đơn biến của sáu chỉ tiêu cốt lõi năm {latest_gdp} (Nguồn: Dữ liệu OWID CO₂ & Energy)", FIG_DIR / "00.png")
    rb.add_figure("Hình 3.2", f"Ma trận tán xạ đa biến (SPLOM) giữa các chỉ tiêu kinh tế, năng lượng và phát thải năm {latest_gdp}", FIG_DIR / "01.png", max_height_cm=11.0)

    add_body(doc, f"Khi áp dụng quy tắc Tukey (3.1) lên chỉ tiêu CO₂ bình quân đầu người năm {latest_co2}, ngưỡng trên rơi vào mức {vi(out_summary['upper_fence'], 2)} tấn/người và có đúng {out_summary['outlier_count']} quốc gia vượt ngưỡng này (Bảng 3.3). Một câu hỏi đặt ra ở đây là: ta có nên xóa các điểm ngoại lai này đi cho biểu đồ 'đẹp' hơn không? Câu trả lời là không. Nhìn vào danh sách (Qatar, Kuwait, Brunei...), dễ thấy đây không phải lỗi nhập liệu mà là thực tế kinh tế của các nước xuất khẩu dầu khí có dân số nhỏ. Xóa bỏ chúng sẽ làm méo mó bức tranh toàn cầu; thay vào đó, nhóm giữ nguyên dữ liệu gốc và chọn trung vị cùng kiểm định phi tham số ở các chương sau.")
    rb.add_table(
        code="Bảng 3.3",
        caption=f"Danh sách các quốc gia vượt ngưỡng ngoại lai Tukey 1,5×IQR về CO₂/người (năm {latest_co2})",
        headers=["Quốc gia", "Mã ISO", "Nhóm thu nhập", "CO₂/người (tấn)", "Vượt IQR (lần)"],
        rows=[[str(v) for v in r] for r in out_df.values.tolist()],
        col_widths_cm=[3.8, 1.8, 3.9, 3.1, 2.9],
        font_size=10.5,
    )

    add_h2(doc, "3.3. Cấu trúc dữ liệu khuyết và kiểm chứng nội suy nội bộ")
    add_body(doc, "Dữ liệu khuyết không phân bố ngẫu nhiên mà tập trung dày ở các thập kỷ trước 1990 (Hình 3.3) và ở nhóm quốc gia thu nhập thấp (Hình 3.4). Đặc biệt, chỉ tiêu CO₂ theo hàng hóa sử dụng (consumption-based) và năng lượng tái tạo trong năng lượng sơ cấp có tỷ lệ thiếu cao hơn nhiều so với tổng CO₂ sản xuất trong nước.")
    rb.add_figure("Hình 3.3", "Bản đồ nhiệt tỷ lệ dữ liệu khuyết theo thập kỷ (1950–2025) trên các biến phân tích chính", FIG_DIR / "02.png")
    rb.add_figure("Hình 3.4", "So sánh tỷ lệ dữ liệu khuyết theo bốn nhóm thu nhập của Ngân hàng Thế giới (1990–2025)", FIG_DIR / "03.png")

    add_body(doc, "Với nguyên tắc bảo toàn tính trung thực của dữ liệu, quy trình chỉ nội suy tuyến tính các khoảng trống nội bộ tối đa 2 năm liên tiếp có đủ hai đầu mút quan sát. Để theo dõi mức độ biến động phân phối thực nghiệm trước và sau nội suy, nghiên cứu tính thống kê khoảng cách cực đại Kolmogorov–Smirnov:")
    add_formula(doc, "D = supₓ | F_trước(x) − F_sau(x) |", "3.2")
    add_body(doc, "Trong đó F_trước(x) và F_sau(x) là hai hàm phân phối tích lũy thực nghiệm trước và sau khi điền khuyết. Cần lưu ý rằng do hai mẫu chia sẻ gần như toàn bộ quan sát (chỉ chênh lệch vài ô nội suy), thống kê D chỉ mang ý nghĩa mô tả mức thay đổi rất nhỏ chứ không được diễn giải giá trị p-value lớn như bằng chứng chứng minh hai phân phối độc lập tương đương nhau (Bảng 3.4).")
    imp_cols = ["Chỉ số", "Thiếu trước (%)", "Thiếu sau (%)", "Số ô khôi phục", "KS D", "KS-test p-value"]
    imp_compact = imp_df[imp_cols]
    rb.add_table(
        code="Bảng 3.4",
        caption="Báo cáo xử lý dữ liệu khuyết bằng nội suy tuyến tính nội bộ và đối chứng KS mô tả",
        headers=["Chỉ tiêu", "Thiếu trước (%)", "Thiếu sau (%)", "Ô nội suy", "KS D", "p-value (KS)"],
        rows=[[str(v) for v in r] for r in imp_compact.values.tolist()],
        col_widths_cm=[4.9, 2.2, 2.2, 1.9, 1.9, 2.4],
        font_size=10.0,
    )

    # -------------------- CHƯƠNG 4 --------------------
    add_major_title(doc, "CHƯƠNG 4. CƠ SỞ THIẾT KẾ TRỰC QUAN HÓA, HỆ MÀU HSL VÀ KHẢ NĂNG TIẾP CẬN", page_break=True, as_heading=True)
    add_h2(doc, "4.1. Đặc tả 02 User Stories và ma trận ánh xạ biểu đồ")
    add_body(doc, "Bám sát yêu cầu thiết kế hướng người dùng của đồ án, hệ thống trực quan hóa được xây dựng xoay quanh hai User Stories đại diện cho hai cấp độ ra quyết định khác nhau:")
    add_bullet(doc, "User Story 1 (Cấp Quản lý / Hoạch định chính sách năng lượng): ", "\"Là người hoạch định chính sách năng lượng, tôi muốn so sánh trách nhiệm phát thải hiện tại với tích lũy lịch sử, theo dõi vị thế chuyển dịch điện sạch của Việt Nam trong nhóm ASEAN-6 và nhìn triển vọng phát thải toàn cầu đến năm 2035 để xác định ưu tiên giám sát chính sách.\"")
    add_bullet(doc, "User Story 2 (Cấp Chuyên viên Phân tích Dữ liệu / Nghiên cứu): ", "\"Là chuyên viên phân tích dữ liệu, tôi muốn kiểm chứng bốn nhân tố đồng nhất thức Kaya, đánh giá độ phủ dữ liệu khuyết, kiểm định sự khác biệt giữa các nhóm thu nhập và đo sai số dự báo ngoài mẫu để xác định rõ giới hạn suy luận của các khuyến nghị.\"")

    rb.add_table(
        code="Bảng 4.1",
        caption="Ma trận ánh xạ từ mục tiêu User Stories sang loại biểu đồ và chế độ Dashboard Streamlit",
        headers=["User Story", "Nhiệm vụ phân tích", "Biểu đồ lựa chọn", "Màn hình Streamlit"],
        rows=[
            ["US1 (Quản lý)", "So sánh phát thải năm vs. tích lũy & xếp hạng", "Thanh ngang song song, Bump chart, Bản đồ Choropleth", "Khám phá: Tổng quan toàn cầu"],
            ["US1 (Quản lý)", "Giải thích nghịch lý điện sạch Việt Nam & ASEAN-6", "Small multiples cùng thang đo, Thác nước CO₂, Bản đồ Solargis", "Câu chuyện (01–05) & Việt Nam – ASEAN"],
            ["US2 (Chuyên viên)", "Kiểm chứng chất lượng & độ nhạy phân phối", "Bản đồ khuyết, Phân phối 2×3, SPLOM, Histogram 3 độ rộng", "Khám phá: EDA & Chất lượng dữ liệu"],
            ["US2 (Chuyên viên)", "Phân rã Kaya, kiểm định nhóm & dự báo ngoài mẫu", "Kaya Small multiples, Violin+CI, Dự báo 95% PI & Phần dư", "Khám phá: Động lực & Thống kê – Dự báo"],
        ],
        col_widths_cm=[2.6, 4.2, 4.7, 4.0],
        font_size=10.5,
    )

    add_h2(doc, "4.2. Kiến trúc Dashboard Streamlit, ảnh chụp thực tế và ứng dụng nguyên lý Gestalt")
    add_body(doc, "Ứng dụng tương tác Streamlit được thiết kế theo phong cách Warm Editorial Research tối giản (nền giấy ấm #FAF9F6, màu nhấn xanh cổ vịt #0F4C5C, đường viền mảnh không dùng hiệu ứng đổ bóng lòe loẹt), tách thành hai luồng sử dụng: Chế độ Câu chuyện (5 chương dẫn dắt liên hoàn) và Chế độ Khám phá (5 trang phân tích kèm bộ lọc năm, quốc gia, giai đoạn và Top N ở thanh bên).")
    add_body(doc, "Đối với vai trò US1 (Người hoạch định chính sách), luồng thao tác bắt đầu tại Chế độ Câu chuyện (Hình 4.1) để nắm nhanh nghịch lý điện sạch Việt Nam qua 4 thẻ KPI đầu trang, cặp ảnh tư liệu hiện trường và 5 bước lập luận có nút chuyển tiếp liền mạch. Khi cần đối chiếu bối cảnh thế giới và thay đổi năm phân tích, US1 chuyển sang Chế độ Khám phá — Tổng quan toàn cầu (Hình 4.2) để đọc bản đồ Choropleth và bảng xếp hạng Top N cập nhật động. Đối với vai trò US2 (Chuyên viên phân tích), luồng thao tác đi sâu vào tab Việt Nam và ASEAN (Hình 4.3), Động lực phát thải, Thống kê – Dự báo và EDA để kiểm tra bảng số liệu gốc, tải tệp CSV đã lọc và đối chứng kiểm định.")
    if (DEMO_DIR / "story-01-editorial.png").exists():
        rb.add_figure("Hình 4.1", "Giao diện thực tế Streamlit — Chế độ Câu chuyện (Chương 01/05) mở đầu nghịch lý điện sạch Việt Nam theo phong cách Warm Editorial", DEMO_DIR / "story-01-editorial.png", max_width_cm=15.2, max_height_cm=9.5)
    if (DEMO_DIR / "explore-global-editorial.png").exists():
        rb.add_figure("Hình 4.2", "Giao diện thực tế Streamlit — Chế độ Khám phá (Tổng quan toàn cầu) với thanh bộ lọc bên trái, 4 thẻ KPI, bản đồ Choropleth và thanh ngang Top 10", DEMO_DIR / "explore-global-editorial.png", max_width_cm=15.2, max_height_cm=9.5)
    if (DEMO_DIR / "explore-vn-editorial.png").exists():
        rb.add_figure("Hình 4.3", "Giao diện thực tế Streamlit — Chế độ Khám phá (Việt Nam và ASEAN) đối chiếu 6 nền kinh tế trên cùng thang đo", DEMO_DIR / "explore-vn-editorial.png", max_width_cm=15.2, max_height_cm=9.5)
    add_body(doc, "Bảng 4.2 tóm tắt cách áp dụng các nguyên lý Gestalt và thuộc tính tiền chú ý xuyên suốt cả hai chế độ giao diện.")
    rb.add_table(
        code="Bảng 4.2",
        caption="Ứng dụng nguyên lý Gestalt, thuộc tính tiền chú ý và tỷ lệ dữ liệu–mực in",
        headers=["Nguyên lý / Kỹ thuật", "Cách triển khai cụ thể trong sản phẩm"],
        rows=[
            ["Proximity (Gần gũi)", "Nhóm 4 thẻ KPI tổng quan ở đầu trang kèm mốc năm và mức thay đổi ngay bên dưới từng con số."],
            ["Enclosure (Bao bọc)", "Đóng khung mảnh từng cụm biểu đồ liên quan và tách biệt vùng điều khiển (sidebar) với vùng phân tích."],
            ["Continuity & Similarity", "Dùng nét liền cho chuỗi quan sát lịch sử, nét đứt/chấm cho chuỗi ngoại suy; giữ nhất quán màu Việt Nam xuyên suốt mọi biểu đồ."],
            ["Pre-attentive Attributes", "Chỉ tô màu nhấn duy nhất cho quốc gia trọng tâm (Việt Nam / Trung Quốc / Hoa Kỳ), đưa toàn bộ ngữ cảnh còn lại về xám trung tính."],
            ["Data–Ink Ratio", "Loại bỏ nền lưới đậm, bỏ khung viền thừa, chuyển sang thanh ngang có gốc 0 và ghi trực tiếp nhãn giá trị cuối thanh."],
        ],
        col_widths_cm=[4.3, 11.2],
        font_size=11.0,
    )

    add_h2(doc, "4.3. Thực nghiệm đối chứng thiết kế (Trước và Sau tối ưu hóa)")
    add_body(doc, "Hình 4.4 minh họa thiết kế biểu đồ ban đầu mắc các lỗi phổ biến: dùng bảng màu cầu vồng cạnh tranh thị giác, nhãn trục X xoay nghiêng 45 độ khó đọc, nền xám đậm và lưới dày làm giảm tỷ lệ dữ liệu–mực in. Hình 4.5 thể hiện phiên bản sau tối ưu hóa: chuyển sang thanh ngang sắp xếp giảm dần, giữ gốc 0, dùng màu nhấn chọn lọc và gắn trực tiếp nhãn số liệu tiếng Việt.")
    rb.add_figure("Hình 4.4", "Thiết kế ban đầu (Trước tối ưu): bảng màu cầu vồng, nền xám đậm và nhãn xoay nghiêng gây nhiễu thị giác", FIG_DIR / "04.png")
    rb.add_figure("Hình 4.5", "Thiết kế hoàn thiện (Sau tối ưu): thanh ngang sắp xếp giảm dần, màu nhấn chọn lọc và nhãn trực tiếp", FIG_DIR / "05.png")

    add_h2(doc, "4.4. Hệ màu HSL và kiểm chứng khả năng tiếp cận thị giác (WCAG 2.2)")
    add_body(doc, "Toàn bộ hệ màu của dự án được chuẩn hóa trên không gian HSL (Hue H ∈ [0°, 360°), Saturation S ∈ [0%, 100%], Lightness L ∈ [0%, 100%]) nhằm tách biệt rõ vai trò ngữ nghĩa (sắc độ H) với độ nổi bật thị giác (độ sáng L). Khả năng đọc trên nền giấy ấm và khi in trắng đen được kiểm chứng định lượng bằng tỷ lệ tương phản độ chói tương đối theo chuẩn W3C WCAG 2.2:")
    add_formula(doc, "CR = (L₁ + 0,05) / (L₂ + 0,05)", "4.1")
    add_body(doc, "Trong đó L₁ là độ chói tương đối của màu sáng hơn và L₂ là độ chói tương đối của màu tối hơn (tính từ không gian tuyến tính sRGB). Chuẩn WCAG 2.2 mức AA yêu cầu CR >= 4,5:1 cho văn bản thường và CR >= 3,0:1 cho thành phần đồ họa. Bảng 4.3 liệt kê các mã màu lõi và Hình 4.6 kiểm chứng khả năng phân biệt trên ba chế độ thị giác: Hệ màu chuẩn, Mô phỏng mù màu xanh–đỏ (Deuteranopia) và In trắng đen (Grayscale).")
    hsl_df = pd.DataFrame(get_hsl_palette_table())
    rb.add_table(
        code="Bảng 4.3",
        caption="Hệ thống bảng màu chuẩn hóa theo không gian HSL của dự án",
        headers=["Vai trò", "Hệ màu HSL", "Hex chuẩn", "Deuteranopia", "Grayscale", "Độ sáng"],
        rows=[[str(v) for v in r] for r in hsl_df.values.tolist()],
        col_widths_cm=[3.4, 3.1, 2.3, 2.4, 2.3, 2.0],
        font_size=10.0,
    )
    rb.add_figure("Hình 4.6", "Kiểm chứng khả năng đọc biểu đồ trên ba chế độ thị giác: Chuẩn HSL, Mô phỏng Deuteranopia và In trắng đen", FIG_DIR / "06.png")

    # -------------------- CHƯƠNG 5 --------------------
    add_major_title(doc, "CHƯƠNG 5. PHÁT THẢI TOÀN CẦU VÀ NGHIÊN CỨU TRƯỜNG HỢP VIỆT NAM – ASEAN", page_break=True, as_heading=True)
    add_h2(doc, "5.1. Trả lời Q1: Phát thải thường niên và trách nhiệm tích lũy lịch sử")
    add_body(doc, "Trong các cuộc tranh luận về biến đổi khí hậu, người ta thường đưa ra hai con số tưởng chừng mâu thuẫn: một bên khẳng định Trung Quốc là nước phát thải lớn nhất thế giới, bên kia lại nhấn mạnh Hoa Kỳ mới là quốc gia chịu trách nhiệm lớn nhất. Quan sát Hình 5.1, ta thấy cả hai nhận định đều đúng — vấn đề chỉ nằm ở chỗ họ đang dùng hai khung thời gian khác nhau. Xét riêng năm 2025, Trung Quốc đứng đầu với khoảng 12,42 tỷ tấn CO₂ (12.417,5 triệu tấn), gấp gần 2,5 lần Hoa Kỳ (5,04 tỷ tấn) và vượt xa Ấn Độ (3,20 tỷ tấn), do trở thành công xưởng sản xuất của thế giới sau năm 2000 với quy mô công nghiệp và tiêu thụ than vượt trội. Thế nhưng khi cộng dồn toàn bộ lượng CO₂ tích tụ trong khí quyển suốt lịch sử đến năm 2025, Hoa Kỳ vẫn đứng số một với 439,34 tỷ tấn, bỏ xa Trung Quốc (298,48 tỷ tấn), bởi Hoa Kỳ công nghiệp hóa sớm hơn cả thế kỷ bằng than đá và dầu mỏ. Biểu đồ dịch chuyển thứ hạng ở Hình 5.2 giúp ta nhìn rõ hơn bước ngoặt xảy ra vào giữa thập niên 2000 khi Trung Quốc vượt lên dẫn đầu phát thải hằng năm.")
    rb.add_figure("Hình 5.1", f"Đối chiếu Top 10 phát thải CO₂ thường niên năm {latest_co2} (trái) và tổng phát thải tích lũy lịch sử (phải)", FIG_DIR / "07.png")
    rb.add_figure("Hình 5.2", f"Dịch chuyển thứ hạng Top 10 quốc gia phát thải CO₂ lớn nhất thế giới giai đoạn 1990–{latest_co2}", FIG_DIR / "08.png")

    add_h2(doc, "5.2. Phân bố không gian toàn cầu và ranh giới hạch toán thương mại")
    add_body(doc, "Khi chuẩn hóa theo dân số trên bản đồ Choropleth (Hình 5.3, chặn bão hòa tại phân vị P95 để bảo toàn độ phân giải thị giác), bức tranh toàn cầu phân hóa mạnh giữa nhóm phát thải bình quân rất cao ở Bắc Mỹ, Trung Đông, Úc với nhóm phát thải thấp ở Nam Á và châu Phi cận Sahara. Trong khi đó, bản đồ tỷ trọng điện tái tạo năm 2024 (Hình 5.4) cho thấy nhiều quốc gia đạt tỷ trọng rất cao nhờ lợi thế thủy điện tự nhiên, nhấn mạnh rằng tỷ trọng tái tạo cao không tự động tương đương với sản lượng điện sạch tuyệt đối lớn.")
    rb.add_figure("Hình 5.3", f"Bản đồ phân bố phát thải CO₂ bình quân đầu người toàn cầu năm {latest_co2} (chặn bão hòa P95)", FIG_DIR / "09.png")
    rb.add_figure("Hình 5.4", f"Bản đồ phân bố tỷ trọng điện tái tạo trong tổng sản lượng điện toàn cầu năm {latest_elec}", FIG_DIR / "10.png")

    add_body(doc, "Tuy nhiên, nếu chỉ đo lượng CO₂ thải ra từ các nhà máy nằm trong nước (phát thải sản xuất trong nước) thì ta vẫn bỏ sót một mảnh ghép lớn của kinh tế toàn cầu: thương mại hàng hóa. Chẳng hạn, khi một lô hàng công nghiệp được sản xuất tại Trung Quốc hay Việt Nam rồi xuất sang Hoa Kỳ, nhà máy tại châu Á sẽ gánh phần CO₂ sản xuất, còn nước mua và sử dụng hàng hóa lại là Hoa Kỳ. Để đo công bằng hơn, cách tính CO₂ theo hàng hóa sử dụng (consumption-based CO₂) sẽ cộng thêm lượng CO₂ tạo ra hàng nhập khẩu và trừ đi lượng CO₂ tạo ra hàng xuất khẩu. Hình 5.5 minh họa cơ chế này, còn Hình 5.6 cho thấy tác động thực tế trên 4 nền kinh tế giai đoạn 1990–2022: Vương quốc Anh giảm thực trên cả hai cách tính nhờ đóng cửa gần hết nhiệt điện than, chuyển mạnh sang điện gió và kinh tế dịch vụ; ngược lại, Hoa Kỳ giảm 1,25% theo sản xuất trong nước nhưng lại tăng tới 10,31% khi tính theo hàng hóa sử dụng vì dịch chuyển nhiều nhà máy ra nước ngoài rồi nhập hàng về dùng; trong khi Trung Quốc và Việt Nam có đường sản xuất nằm cao hơn do gánh phần khí thải sản xuất hàng hóa xuất khẩu.")
    rb.add_figure("Hình 5.5", "Sơ đồ phân biệt cách tính CO₂ sản xuất trong nước và CO₂ gắn với hàng hóa sử dụng qua thương mại quốc tế", IMG_DIR / "diagram_carbon_boundary.png", max_width_cm=15.0, max_height_cm=6.0)
    rb.add_figure("Hình 5.6", "So sánh quỹ đạo CO₂ sản xuất trong nước (nét liền) và CO₂ theo hàng hóa sử dụng (nét đứt) giai đoạn 1990–2022", FIG_DIR / "11.png")

    add_h2(doc, "5.3. Trả lời Q2: Nghịch lý điện sạch tại Việt Nam và đối chiếu ASEAN-6 (2010–2024)")
    add_body(doc, "Từ bức tranh toàn cầu, bây giờ chúng ta quay về câu chuyện trọng tâm của đồ án: điều gì thực sự đã diễn ra tại Việt Nam trong 14 năm qua? Quan sát Hình 5.7, hai đường biểu diễn đi song song lên dốc tạo nên một sự tương phản rất mạnh: tỷ trọng điện tái tạo của Việt Nam tăng từ 31,20% lên 42,28% (+11,08 điểm phần trăm, cao nhất nhóm ASEAN-6 ở thời điểm cuối kỳ), nhưng tổng phát thải CO₂ sản xuất trong nước cũng leo thẳng từ 140,98 lên 357,45 triệu tấn (+153,55%) và CO₂ bình quân đầu người tăng hơn gấp đôi từ 1,612 lên 3,540 tấn/người (Hình 5.8). Đặt cạnh năm nước láng giềng ASEAN trên cùng một thang đo (Hình 5.9), ta còn thấy thêm một điểm đáng chú ý: Việt Nam dẫn đầu về mức tỷ trọng cuối kỳ nhờ có sẵn nền thủy điện lớn cộng làn sóng điện mặt trời sau 2019, nhưng tốc độ tăng CO₂/người lại dốc nhất nhóm do công nghiệp hóa và nhu cầu điện tăng nhanh hơn hẳn các nước láng giềng.")
    rb.add_figure("Hình 5.7", "Nghịch lý Việt Nam 2010–2024: tỷ trọng điện tái tạo và tổng phát thải CO₂ cùng tăng mạnh", FIG_DIR / "12.png")
    rb.add_figure("Hình 5.8", "So sánh quỹ đạo phát thải CO₂ bình quân đầu người của Việt Nam và năm nước ASEAN (2010–2024)", FIG_DIR / "14.png")
    rb.add_figure("Hình 5.9", "So sánh tỷ trọng điện tái tạo (%) của Việt Nam và năm nước ASEAN trên cùng thang đo (2010–2024)", FIG_DIR / "15.png")

    # Detailed ASEAN-6 comparison table + country-by-country discussion + Slopegraph
    asean_sub = clean[(clean["country"].isin(ASEAN_COUNTRIES)) & (clean["year"].isin([2010, 2024]))]
    piv_ren = asean_sub.pivot(index="country", columns="year", values="renewables_share_elec")
    piv_pc = asean_sub.pivot(index="country", columns="year", values="co2_per_capita")
    asean_vi_names = {
        "Vietnam": "Việt Nam", "Malaysia": "Malaysia", "Thailand": "Thái Lan",
        "Indonesia": "Indonesia", "Philippines": "Philippines", "Singapore": "Singapore",
    }
    asean_rows = []
    for c_key in ASEAN_COUNTRIES:
        r10, r24 = piv_ren.loc[c_key, 2010], piv_ren.loc[c_key, 2024]
        p10, p24 = piv_pc.loc[c_key, 2010], piv_pc.loc[c_key, 2024]
        asean_rows.append([
            asean_vi_names.get(c_key, c_key),
            f"{vi(r10, 2)}%",
            f"{vi(r24, 2)}%",
            f"{'+' if (r24 - r10) >= 0 else ''}{vi(r24 - r10, 2)} đ%",
            vi(p10, 2),
            vi(p24, 2),
        ])
    rb.add_table(
        code="Bảng 5.1",
        caption="Đối chiếu chi tiết tỷ trọng điện tái tạo và CO₂ bình quân đầu người của 6 nền kinh tế ASEAN (2010–2024)",
        headers=["Quốc gia", "Tái tạo 2010", "Tái tạo 2024", "Thay đổi (đ%)", "CO₂/người 2010", "CO₂/người 2024"],
        rows=asean_rows,
        col_widths_cm=[2.8, 2.5, 2.5, 2.7, 2.5, 2.5],
        font_size=10.5,
    )
    add_body(doc, "Đối chiếu chi tiết từng nền kinh tế trong Bảng 5.1 cho thấy sự phân hóa chiến lược năng lượng rất rõ trong khu vực Đông Nam Á: Việt Nam dẫn đầu tuyệt đối về tỷ trọng điện tái tạo cuối kỳ (42,28%) nhờ kết hợp nền thủy điện lớn sẵn có và làn sóng điện mặt trời – gió giai đoạn 2019–2022, nhưng có mức tăng CO₂ bình quân đầu người nhanh nhất nhóm (+1,93 tấn/người). Malaysia ghi nhận tốc độ cải thiện tỷ trọng tái tạo mạnh nhất (+14,27 điểm phần trăm, chủ yếu từ thủy điện tại Sarawak) song mức CO₂/người vẫn cao nhất nhóm nền kinh tế công nghiệp hóa mới (~8,1 tấn/người). Thái Lan tăng đều tỷ trọng tái tạo (+9,27 điểm phần trăm) với mức phát thải bình quân gần như đi ngang. Ngược lại, Indonesia và Philippines đều giảm nhẹ tỷ trọng điện tái tạo do tốc độ mở rộng nhiệt điện than vượt nhanh hơn nguồn sạch, trong khi Singapore bị giới hạn quỹ đất nên tỷ trọng tái tạo nội địa duy trì ở mức thấp (4,93%) và phụ thuộc chủ yếu vào khí tự nhiên.")
    if (FIG_DIR / "28.png").exists():
        rb.add_figure("Hình 5.10", "Biểu đồ độ dốc (Slopegraph) so sánh bước nhảy tỷ trọng điện tái tạo giai đoạn 2010–2024 giữa các quốc gia tiêu biểu", FIG_DIR / "28.png")

    add_body(doc, "Từ 2010 đến 2024, tổng sản lượng điện Việt Nam tăng gấp 3,3 lần (+211,86 TWh, từ 91,72 lên 303,58 TWh) do làn sóng nhà máy FDI, công nghiệp hóa và nhu cầu sinh hoạt đô thị bùng nổ. Dù sản lượng điện tái tạo tăng gấp 4,48 lần (từ 28,62 lên 128,36 TWh, thêm +99,74 TWh), tốc độ này vẫn không đủ phủ hết phần cầu điện mới. Hơn nữa, điện mặt trời chỉ phát vào ban ngày nên nhiệt điện than và khí vẫn phải chạy nền suốt 24/7 để giữ ổn định lưới điện. Hệ quả tất yếu là sản lượng điện hóa thạch vẫn phải tăng thêm 112,12 TWh (từ 63,10 lên 175,22 TWh, chiếm 52,92% phần điện tăng mới) dù tỷ trọng của nó giảm từ 68,8% xuống 57,7% (Hình 5.11–5.13).")
    add_body(doc, "Trên toàn nền kinh tế, than đá là nguồn có chi phí rẻ và dễ mở rộng công suất nhanh nên được sử dụng làm nguồn năng lượng chính cho cả nhà máy điện lẫn các lò luyện thép, sản xuất xi măng. Riêng CO₂ từ than đá tăng thêm 162,92 triệu tấn, tương đương 75,3% tổng mức tăng ròng 216,47 triệu tấn CO₂ của cả nước. Nhờ làn sóng điện mặt trời, lượng CO₂ trên mỗi kWh điện năm 2024 đã giảm về mức 484,32 g CO₂e/kWh so với đỉnh năm 2019 (553,89 g), nhưng vẫn cao hơn năm 2010 (450,72 g) do quy mô nhiệt điện than xây mới trong thập kỷ qua quá lớn.")
    rb.add_figure("Hình 5.11", "Cơ cấu nguồn phát điện và cơ cấu phát thải theo nhiên liệu của Việt Nam (2010–2024)", FIG_DIR / "13.png")
    rb.add_figure("Hình 5.12", "Phân rã đóng góp của các nguồn nhiên liệu vào mức tăng ròng phát thải CO₂ Việt Nam (2010–2024)", FIG_DIR / "26.png")
    rb.add_figure("Hình 5.13", "Biến động cường độ phát thải carbon ngành điện Việt Nam (g CO₂e/kWh) theo hai mốc đối chiếu 2010 và 2019", FIG_DIR / "27.png")

    # -------------------- CHƯƠNG 6 --------------------
    add_major_title(doc, "CHƯƠNG 6. ĐỘNG LỰC PHÁT THẢI KAYA VÀ PHÂN TÍCH ĐA BIẾN", page_break=True, as_heading=True)
    add_h2(doc, "6.1. Phân rã và kiểm chứng đồng nhất thức Kaya")
    add_body(doc, "Ở Chương 5, chúng ta đã thấy rõ dấu vết của nghịch lý điện sạch ngay trong ngành điện Việt Nam. Nhưng bước tiếp theo tự nhiên sẽ là: ngoài ngành điện, những động lực vĩ mô nào của cả nền kinh tế đang kéo tổng CO₂ đi lên? Để không phải phỏng đoán cảm tính, các nhà kinh tế năng lượng dùng một công cụ kế toán rất gọn gọi là đồng nhất thức Kaya, tách tổng CO₂ thành tích của đúng bốn nhân tố — và khi lấy logarit tự nhiên, phép nhân đó trở thành phép cộng trực quan của bốn tốc độ tăng trưởng:")
    add_formula(doc, "CO₂ = P × (GDP / P) × (E / GDP) × (CO₂ / E)", "6.1")
    add_formula(doc, "Δln(CO₂) = Δln(P) + Δln(GDP / P) + Δln(E / GDP) + Δln(CO₂ / E)", "6.2")
    add_body(doc, "Trong đồng nhất thức Kaya, P là dân số, GDP/P là thu nhập thực bình quân đầu người, E/GDP là mức tiêu thụ năng lượng trên mỗi USD GDP (cường độ năng lượng) và CO₂/E là lượng phát thải trên mỗi đơn vị năng lượng (cường độ carbon). Tại Việt Nam giai đoạn 2010–2022, có tới ba lực đẩy cùng kéo CO₂ đi lên mạnh mẽ — dân số (+14,0%), thu nhập/người (+76,8%) và mức dùng năng lượng trên mỗi USD GDP (+18,8%) — trong khi cải thiện công nghệ năng lượng sạch mới chỉ kéo CO₂/E giảm 4,2%, khiến tổng phát thải vẫn tăng 129,4% (Hình 6.1). Nguyên nhân thực tế đằng sau sự lấn át này gồm ba điểm: thứ nhất, cơ cấu kinh tế Việt Nam mở rộng mạnh các ngành công nghiệp nặng và gia công xuất khẩu (thép, xi măng, vật liệu xây dựng, lắp ráp FDI) vốn tiêu tốn nhiều năng lượng trên mỗi USD tạo ra — trái ngược với Đức và Mỹ thiên về dịch vụ và công nghệ cao (Hình 6.2); thứ hai, đô thị hóa và mức sống nâng cao kéo nhu cầu điện sinh hoạt, xây dựng và giao thông bùng nổ; thứ ba, điện tái tạo mới giảm được một phần phát thải ngành điện chứ chưa thể thay thế ngay than đá và dầu mỏ ở phụ tải nền, công nghiệp nặng và vận tải.")
    rb.add_figure("Hình 6.1", "Phân rã định lượng bốn nhân tố đồng nhất thức Kaya đối với Việt Nam giai đoạn 2010–2022", IMG_DIR / "diagram_kaya_vietnam.png", max_width_cm=15.4, max_height_cm=6.2)
    rb.add_figure("Hình 6.2", f"Biến động tương đối bốn nhân tố Kaya (chỉ số 1995 = 100) tại bốn nền kinh tế đại diện (1995–{latest_gdp})", FIG_DIR / "16.png")

    add_h2(doc, "6.2. Trả lời Q3: Khả năng vừa tăng trưởng kinh tế vừa giảm CO₂ và phân tích đa biến")
    add_body(doc, "Bảng 6.1 kiểm chứng tính chính xác kế toán của đồng nhất thức Kaya (sai số tái tạo lớn nhất dưới 0,1%) đồng thời tổng hợp mức biến động tổng GDP thực, CO₂ sản xuất trong nước và CO₂ theo hàng hóa sử dụng giai đoạn 1990–2022 trên sáu nền kinh tế chuẩn. Đức và Vương quốc Anh là hai nước giảm thực sự lượng CO₂ trên cả hai cách tính trong khi GDP vẫn tăng trưởng; Hoa Kỳ chỉ giảm theo sản xuất trong nước (−1,25%) nhưng lại tăng khi tính theo hàng hóa sử dụng (+10,31%); trong khi Việt Nam, Trung Quốc và Ấn Độ vẫn ở giai đoạn công nghiệp hóa nên tăng trưởng kinh tế đi kèm mở rộng phát thải (Hình 6.3).")

    kaya_rows = []
    for country in delta_df.index:
        r_d = delta_df.loc[country]
        err_max = kaya_err.loc[country, "max"] if country in kaya_err.index else float("nan")
        kaya_rows.append([
            str(country),
            f"{vi(r_d['gdp'], 2)}%",
            f"{vi(r_d['co2'], 2)}%",
            f"{vi(r_d['consumption_co2'], 2)}%" if pd.notna(r_d["consumption_co2"]) else "—",
            f"{vi(err_max, 4)}%" if pd.notna(err_max) else "—",
        ])
    rb.add_table(
        code="Bảng 6.1",
        caption=f"Biến động tổng GDP, CO₂ sản xuất trong nước, CO₂ theo hàng hóa sử dụng (1990–{latest_gdp}) và sai số tái tạo Kaya",
        headers=["Quốc gia", "Thay đổi GDP (%)", "CO₂ sản xuất (%)", "CO₂ hàng hóa SD (%)", "Sai số Kaya max"],
        rows=kaya_rows,
        col_widths_cm=[3.5, 3.0, 3.0, 3.2, 2.8],
        font_size=10.5,
    )
    rb.add_figure("Hình 6.3", f"Quỹ đạo tăng trưởng kinh tế và phát thải CO₂ bình quân đầu người (1990–{latest_gdp})", FIG_DIR / "17.png")

    add_body(doc, "Trên mặt cắt ngang năm 2022, Hình 6.4 (thang log kèm đường làm mượt LOESS) cho thấy mối liên hệ đồng biến rất chặt giữa GDP bình quân đầu người và CO₂ bình quân đầu người (hệ số tương quan hạng Spearman xấp xỉ 0,897). Ma trận tương quan sắp xếp theo cụm (Hình 6.5) cho thấy nhóm biến kinh tế – năng lượng – phát thải liên kết chặt chẽ với nhau, trong khi tỷ trọng điện tái tạo có tương quan yếu với thu nhập do chịu chi phối lớn bởi điều kiện địa lý thủy điện.")
    rb.add_figure("Hình 6.4", f"Quan hệ cắt ngang giữa GDP/người và CO₂/người (thang log, đường làm mượt LOESS, năm {latest_gdp})", FIG_DIR / "18.png")
    rb.add_figure("Hình 6.5", f"Ma trận tương quan hạng Spearman được sắp xếp phân cụm giữa các chỉ tiêu chính năm {latest_gdp}", FIG_DIR / "19.png", max_height_cm=9.8)
    if (FIG_DIR / "29.png").exists():
        add_body(doc, "Để bổ sung góc nhìn đa chiều trên từng hồ sơ quốc gia thay vì chỉ xem từng cặp biến rời rạc, Hình 6.6 trình bày biểu đồ tọa độ song song (Parallel Coordinates) kết nối đồng thời sáu trục kinh tế – năng lượng – phát thải năm 2022. Biểu đồ cho phép nhận diện trực quan các nhóm quốc gia có cùng mức GDP/người nhưng khác biệt rõ rệt về cường độ phát thải nhờ cơ cấu điện sạch.")
        rb.add_figure("Hình 6.6", f"Biểu đồ tọa độ song song đa biến kết nối sáu chỉ tiêu kinh tế, năng lượng và phát thải năm {latest_gdp}", FIG_DIR / "29.png")

    # -------------------- CHƯƠNG 7 --------------------
    add_major_title(doc, "CHƯƠNG 7. SUY LUẬN THỐNG KÊ VÀ DỰ BÁO CHUỖI THỜI GIAN ĐẾN NĂM 2035", page_break=True, as_heading=True)
    add_h2(doc, "7.1. Độ nhạy phân phối và trả lời Q4: Kiểm định sự khác biệt nhóm thu nhập")
    add_body(doc, "Trước khi kiểm định giả thuyết, Hình 7.1 khảo sát độ nhạy của biểu đồ tần suất theo ba độ rộng khoảng chia (binwidth) khác nhau, cho thấy cấu trúc lệch phải kéo dài là đặc trưng bền vững của phân phối CO₂/người toàn cầu. Vì giả định phân phối chuẩn bị vi phạm rõ rệt, nghiên cứu kết hợp biểu diễn phân phối đầy đủ bằng Violin–Box (Hình 7.2), khoảng tin cậy 95% của trung bình (Hình 7.3) và ước lượng Bootstrap phi tham số 2.000 lần lặp (Bảng 7.1).")
    rb.add_figure("Hình 7.1", f"Phân tích độ nhạy hình dạng phân phối CO₂/người năm {latest_co2} theo ba độ rộng khoảng chia", FIG_DIR / "21.png")
    rb.add_figure("Hình 7.2", f"Phân phối CO₂ bình quân đầu người theo bốn nhóm thu nhập World Bank năm {latest_co2} (Violin & Box)", FIG_DIR / "22.png")
    rb.add_figure("Hình 7.3", f"Ước lượng trung bình và khoảng tin cậy 95% (t-CI) theo bốn nhóm thu nhập năm {latest_co2}", FIG_DIR / "23.png")

    add_body(doc, f"Do giả định phân phối chuẩn bị vi phạm rõ rệt, nghiên cứu sử dụng kiểm định phi tham số Kruskal–Wallis một nhân tố dựa trên thứ hạng tổng thể (với tổng số mẫu N = 204 quốc gia và k = 4 nhóm thu nhập), kèm quy mô ảnh hưởng epsilon bình phương và so sánh hậu kiểm từng cặp Mann–Whitney U hiệu chỉnh mức ý nghĩa Bonferroni (α' = α / m, với m = 6 cặp so sánh):")
    add_formula(doc, "H = [12 / (N(N + 1))] × Σ (Rᵢ² / nᵢ) − 3(N + 1);    ε² = H / (N − 1)", "7.1")
    add_body(doc, f"Trong đó nᵢ và Rᵢ lần lượt là cỡ mẫu và tổng thứ hạng của nhóm thu nhập thứ i. Song song đó, để đánh giá độ ổn định của ước lượng trung bình và trung vị mà không phụ thuộc giả định chuẩn, nghiên cứu thực hiện lấy mẫu lại có hoàn lại Bootstrap B = 2.000 lần trong từng nhóm để trích xuất phân vị 2,5% và 97,5% (Bảng 7.1). Kết quả kiểm định Kruskal–Wallis năm {latest_co2} đạt H = {vi(kw_res['kruskal_h'], 2)}, p = {kw_res['kruskal_p']:.2e} và ε² = {vi(kw_res['epsilon_squared'], 3)}, bác bỏ mạnh mẽ giả thuyết đồng nhất giữa bốn nhóm thu nhập. Kết quả hậu kiểm từng cặp (Bảng 7.2) xác nhận khoảng cách giàu – nghèo rất lớn: trung vị nhóm nước thu nhập cao đạt 5,94 tấn/người, gấp hơn 32 lần nhóm thu nhập thấp (0,18 tấn/người). Nguyên nhân thực tế nằm ở sự chênh lệch lớn về mức tiêu dùng hàng hóa, phương tiện đi lại (ô tô cá nhân, hàng không), nhu cầu sưởi ấm và sử dụng điện bình quân đầu người giữa hai nhóm quốc gia. Riêng Việt Nam (3,54 tấn/người) đang tăng nhanh nhưng vẫn thấp hơn mức trung bình của thế giới (4,74 tấn/người).")
    boot_rows = []
    for _, r in boot_df.iterrows():
        boot_rows.append([
            str(r["income_group"]),
            str(int(r["n"])),
            vi(float(r["mean"]), 2),
            f"[{vi(float(r['mean_ci_low']), 2)}; {vi(float(r['mean_ci_high']), 2)}]",
            f"{vi(float(r['median']), 2)} [{vi(float(r['median_ci_low']), 2)}; {vi(float(r['median_ci_high']), 2)}]",
        ])
    rb.add_table(
        code="Bảng 7.1",
        caption=f"Ước lượng Bootstrap 95% CI (2.000 lần lặp) cho CO₂ bình quân đầu người theo nhóm thu nhập năm {latest_co2}",
        headers=["Nhóm thu nhập", "n", "Trung bình (tấn)", "95% CI Trung bình", "Trung vị & 95% CI"],
        rows=boot_rows,
        col_widths_cm=[3.6, 1.3, 2.6, 3.7, 4.3],
        font_size=10.0,
    )
    ph_rows = []
    for _, r in posthoc_df.iterrows():
        ph_rows.append([
            f"{r['Nhóm A']} vs. {r['Nhóm B']}",
            f"{r['Trung vị A']} / {r['Trung vị B']}",
            str(r["Tỷ lệ A / B"]),
            str(r["Rank-biserial A−B"]),
            str(r["p-value (Bonferroni)"]),
            str(r["Ý nghĩa (α=0.05)"]),
        ])
    rb.add_table(
        code="Bảng 7.2",
        caption=f"Kết quả so sánh hậu kiểm từng cặp Mann–Whitney U hiệu chỉnh Bonferroni (năm {latest_co2})",
        headers=["Cặp nhóm so sánh", "Trung vị A / B", "Tỷ lệ A/B", "Rank-biserial", "p (Bonferroni)", "Ý nghĩa"],
        rows=ph_rows,
        col_widths_cm=[4.2, 2.6, 1.9, 2.2, 2.6, 2.0],
        font_size=9.5,
    )

    add_h2(doc, "7.2. Trả lời Q5: Kiểm định cuốn chiếu và dự báo phát thải toàn cầu đến năm 2035")
    add_body(doc, "Với bài toán dự báo chuỗi thời gian, có hai lỗi rất hay gặp: một là chia tập train/test ngẫu nhiên làm rò rỉ dữ liệu tương lai về quá khứ, hai là chỉ chọn mô hình có đường khớp đẹp nhất trên dữ liệu cũ mà không kiểm tra xem nó dự báo ngoài mẫu ra sao. Để tránh cả hai bẫy này, nhóm áp dụng kiểm định cuốn chiếu mở rộng (Expanding-Window Backtesting) từ năm 2000 với tập huấn luyện tối thiểu 10 năm và đánh giá công bằng trên ba kỳ hạn h ∈ {1, 3, 6} năm. Ba mô hình ứng viên (Giữ nguyên, OLS Tuyến tính, OLS Bậc hai) được chấm điểm bằng các thước đo sai số ngoài mẫu quen thuộc:")
    add_formula(doc, "MAE = (1/m) Σ |yₜ − ŷₜ|;    RMSE = √[(1/m) Σ (yₜ − ŷₜ)²];    MAPE = (100/m) Σ |(yₜ − ŷₜ) / yₜ|", "7.2")
    add_body(doc, "Một điểm dễ gây nhầm lẫn khác khi đọc biểu đồ dự báo là dải mờ xung quanh đường ngoại suy. Ở đây cần phân biệt rạch ròi giữa Khoảng tin cậy (95% CI — chỉ đo độ bất định của đường trung bình) và Khoảng dự báo (95% PI — cộng thêm phương sai nhiễu mới σ² của tương lai, nên luôn rộng hơn CI và loe rộng dần khi đi xa về phía năm 2035), như minh họa trực quan tại Hình 7.4.")
    rb.add_figure("Hình 7.4", "Thiết kế kiểm định cuốn chiếu mở rộng (Expanding-Window Backtesting) và phân biệt Khoảng tin cậy (CI) với Khoảng dự báo (PI)", IMG_DIR / "diagram_expanding_backtest.png", max_width_cm=15.4, max_height_cm=6.2)

    add_body(doc, "Hình 7.5 trình bày quỹ đạo dự báo CO₂ toàn cầu đến năm 2035 kèm đường khớp giai đoạn 2000–2025 nối liền mạch qua ranh giới dự báo 2025, dải bất định 95% PI và chẩn đoán phần dư. Khi so sánh ba mô hình (đường thẳng tuyến tính, đường cong bậc 2 và giữ nguyên mức hiện tại) bằng kiểm định cuốn chiếu kỳ hạn 1, 3 và 6 năm trên dữ liệu từ năm 2000, mô hình đường cong bậc 2 đạt sai số MAE trung bình thấp nhất (Bảng 7.3), cho mức dự báo chính năm 2035 khoảng 36,83 tỷ tấn (khoảng dao động 95%: 33,79–39,88 tỷ tấn, xu hướng giảm nhẹ). Tuy nhiên, khi kiểm tra độ nhạy bằng cách đổi mốc dữ liệu lịch sử sang năm 1995 hoặc 2005 (Bảng 7.4), mô hình giữ nguyên mức 2025 lại có sai số thấp hơn với kết quả đi ngang ở 39,00 tỷ tấn (chênh lệch ~2,16 tỷ tấn), kèm tự tương quan phần dư bậc một ACF(1) dương (~0,378). Điều này khẳng định phát thải CO₂ toàn cầu không thể tự giảm theo quán tính mà phụ thuộc trực tiếp vào chính sách cắt giảm than thực tế; mọi dự báo đến năm 2035 cần luôn trình bày kèm khoảng dao động 95% và lưu ý độ nhạy theo mốc thời gian.")
    rb.add_figure("Hình 7.5", "So sánh quỹ đạo dự báo CO₂ toàn cầu 2026–2035 (nối liền đường khớp 2000–2025, 95% PI) và chẩn đoán phần dư", FIG_DIR / "25.png", max_height_cm=10.5)

    rb.add_table(
        code="Bảng 7.3",
        caption="So sánh sai số kiểm định cuốn chiếu (kỳ hạn 1, 3, 6 năm) của ba mô hình dự báo (huấn luyện từ 2000)",
        headers=list(fc_comp_df.columns),
        rows=[[str(v) for v in r] for r in fc_comp_df.values.tolist()],
        col_widths_cm=[2.7, 2.2, 2.2, 2.0, 2.0, 2.5, 1.9],
        font_size=10.0,
    )
    rb.add_table(
        code="Bảng 7.4",
        caption="Phân tích độ nhạy kết quả lựa chọn mô hình và dự báo năm 2035 theo mốc năm bắt đầu huấn luyện",
        headers=["Năm bắt đầu", "Mô hình được chọn", "Dự báo 2035 (Gt)", "PI 95% dưới (Gt)", "PI 95% trên (Gt)"],
        rows=sens_rows,
        col_widths_cm=[2.8, 3.8, 3.0, 3.0, 2.9],
        font_size=10.5,
    )
    rb.add_figure("Hình 7.6", "Quỹ đạo phát thải CO₂ theo nhóm thu nhập và đường ngoại suy toàn cầu đến năm 2035", FIG_DIR / "24.png")

    # -------------------- CHƯƠNG 8 --------------------
    add_major_title(doc, "CHƯƠNG 8. ĐÁNH GIÁ ĐÁP ỨNG, KẾT LUẬN VÀ KIẾN NGHỊ", page_break=True, as_heading=True)
    add_h2(doc, "8.1. Đánh giá mức độ đáp ứng 02 User Stories")
    add_body(doc, "Bảng 8.1 tổng hợp kết quả nghiệm thu sản phẩm (Notebook học thuật và Dashboard Streamlit tương tác) đối chiếu trực tiếp với hai User Stories đã xác lập từ giai đoạn giữa kỳ.")
    rb.add_table(
        code="Bảng 8.1",
        caption="Đánh giá mức độ đáp ứng của sản phẩm hoàn thiện đối với 02 User Stories",
        headers=["Vai trò", "Yêu cầu cốt lõi", "Kết quả đáp ứng của sản phẩm", "Mức độ"],
        rows=[
            ["US1 (Quản lý)", "So sánh phát thải năm vs. tích lũy, theo dõi Việt Nam – ASEAN & triển vọng 2035", "Cung cấp Chế độ Câu chuyện 5 chương liền mạch, bản đồ Choropleth, xếp hạng động theo năm và dải dự báo 95% PI.", "Đáp ứng đầy đủ"],
            ["US2 (Chuyên viên)", "Kiểm chứng Kaya, độ phủ dữ liệu khuyết, kiểm định nhóm thu nhập & sai số dự báo", "Cung cấp bảng kiểm toán chất lượng, cờ nội suy, sai số Kaya (<0,1%), Kruskal–Wallis/Bootstrap và bảng Backtesting.", "Đáp ứng đầy đủ"],
            ["Kiểm chứng UX", "Đảm bảo khả năng tiếp cận màu sắc và đọc hiểu trên người dùng thực", "Đã kiểm chứng tương phản WCAG 2.2 và 3 chế độ thị giác; cần bổ sung thực nghiệm đo thời gian đọc trên người dùng thực.", "Cần mở rộng"],
        ],
        col_widths_cm=[2.7, 4.3, 6.0, 2.5],
        font_size=10.5,
    )

    add_h2(doc, "8.2. Kết luận tổng hợp theo năm câu hỏi nghiên cứu")
    add_bullet(doc, "Về Q1 (Hiện tại và lịch sử): ", "Trung Quốc phát thải nhiều nhất năm 2025 (~12,42 tỷ tấn) do quy mô sản xuất công nghiệp sau năm 2000, nhưng Hoa Kỳ vẫn đứng đầu tổng cộng dồn lịch sử (~439,34 tỷ tấn) vì công nghiệp hóa sớm hơn cả thế kỷ; mọi so sánh trách nhiệm khí hậu đều cần chỉ rõ khung thời gian.")
    add_bullet(doc, "Về Q2 (Nghịch lý điện sạch tại Việt Nam): ", "Tỷ trọng điện tái tạo Việt Nam tăng lên 42,28% (cao nhất ASEAN-6), nhưng tổng cầu điện tăng gấp 3,3 lần (+211,86 TWh) khiến sản lượng điện hóa thạch vẫn phải tăng thêm 112,12 TWh để chạy nền 24/7. Than đá trên toàn nền kinh tế (điện than, thép, xi măng) đóng góp 75,3% mức tăng ròng CO₂.")
    add_bullet(doc, "Về Q3 (Tăng trưởng kinh tế và giảm CO₂): ", "Đức và Vương quốc Anh chứng minh có thể vừa tăng trưởng GDP vừa giảm thực CO₂ trên cả hai cách tính sản xuất trong nước và hàng hóa sử dụng (1990–2022); ngược lại, kết luận về Hoa Kỳ đảo chiều (+10,31%) khi tính thêm khí thải từ hàng hóa nhập khẩu, còn Việt Nam vẫn bị chi phối bởi tăng trưởng thu nhập (+76,8%) và công nghiệp nặng dùng nhiều năng lượng (+18,8%).")
    add_bullet(doc, "Về Q4 (Khoảng cách giàu – nghèo): ", "Bốn nhóm thu nhập khác biệt rất rõ về phân phối CO₂/người (H = 143,62; ε² = 0,708), với trung vị nhóm thu nhập cao (5,94 tấn) gấp hơn 32 lần nhóm thu nhập thấp (0,18 tấn) do chênh lệch lớn về mức tiêu dùng, đi lại và sử dụng điện bình quân.")
    add_bullet(doc, "Về Q5 (Triển vọng toàn cầu 2035): ", "So sánh 3 mô hình bằng kiểm định cuốn chiếu cho dự báo chính năm 2035 đạt 36,83 tỷ tấn (khoảng dao động 95%: 33,8–39,9 tỷ tấn), nhưng chỉ cần đổi mốc dữ liệu sang 1995/2005 là kết quả chuyển sang đi ngang ở 39,00 tỷ tấn — khẳng định phát thải không thể tự giảm nếu thiếu chính sách cắt giảm than quyết liệt.")

    add_h2(doc, "8.3. Kiến nghị chính sách và giới hạn nghiên cứu")
    add_body(doc, "Hình 8.1 cho thấy sự lệch pha địa lý rất rõ của năng lượng tái tạo tại Việt Nam: bức xạ mặt trời tốt nhất tập trung tại Nam Trung Bộ và Tây Nguyên, trong khi nhu cầu tiêu thụ điện công nghiệp lại tập trung lớn ở khu vực miền Bắc. Để đưa sản lượng điện sạch vào thay thế thực sự cho nhiệt điện than vào giờ tối, giải pháp trọng tâm là đầu tư đồng bộ lưới truyền tải 500 kV và hệ thống pin lưu trữ năng lượng (BESS), đồng thời giám sát phụ tải theo giờ và tỷ lệ cắt giảm công suất thực tế.")
    rb.add_figure("Hình 8.1", "Bản đồ tiềm năng quang điện Việt Nam (PVOUT, 2007–2018) (Nguồn: Global Solar Atlas 2.0 / World Bank Group – ESMAP – Solargis, CC BY 4.0)", IMG_DIR / "vietnam_solar_potential_solargis.png", max_width_cm=10.5, max_height_cm=9.3)

    rb.add_table(
        code="Bảng 8.2",
        caption="Khuyến nghị bộ chỉ tiêu giám sát chuyển dịch năng lượng song hành cho Việt Nam",
        headers=["Trọng tâm giám sát", "Bộ chỉ tiêu cần theo dõi đồng thời", "Dấu hiệu cảnh báo cần can thiệp"],
        rows=[
            ["Cơ cấu & quy mô điện", "Tỷ trọng tái tạo (%), sản lượng từng nguồn (TWh) và lượng CO₂ trên mỗi kWh điện theo cả mốc 2010 và 2019.", "Tỷ trọng tái tạo tăng nhưng sản lượng điện than không giảm."],
            ["Phát thải than phân ngành", "Tách riêng tiêu thụ than giữa nhà máy điện, luyện thép, xi măng và công nghiệp nặng.", "Than đá tiếp tục chiếm tỷ trọng áp đảo trong mức tăng ròng CO₂."],
            ["Hạ tầng truyền tải & BESS", "Tỷ lệ cắt giảm công suất tái tạo khu vực Nam Trung Bộ – Tây Nguyên và năng lực trục 500 kV.", "Công suất tái tạo bị cắt giảm vào giờ nắng đỉnh trong khi miền Bắc thiếu nguồn chạy nền."],
            ["Ranh giới thương mại carbon", "Theo dõi song song CO₂ sản xuất trong nước và CO₂ theo hàng hóa sử dụng cùng mức năng lượng/GDP.", "Hai chuỗi phân kỳ mạnh, gia tăng rủi ro trước thuế biên giới carbon (CBAM) khi xuất khẩu."],
        ],
        col_widths_cm=[3.6, 6.2, 5.7],
        font_size=10.5,
    )
    add_body(doc, "GDP dừng ở năm 2022 và nhóm thu nhập được cố định theo bản lưu. Cần bổ sung dữ liệu than theo ngành và kiểm thử với người dùng để đánh giá mức độ hiểu đúng các chỉ tiêu.")

    # -------------------- TÀI LIỆU THAM KHẢO (NLU APPENDIX 11: A-Z, UNNUMBERED) --------------------
    add_major_title(doc, "TÀI LIỆU THAM KHẢO", page_break=True, as_heading=True)
    refs_nlu = [
        "Chen C., Härdle W. and Unwin A., 2008. Handbook of data visualization. Springer, Berlin, Germany, 936 pages.",
        "Efron B. and Tibshirani R.J., 1993. An introduction to the bootstrap. Chapman & Hall/CRC, New York, USA, 436 pages.",
        "Hyndman R.J. and Athanasopoulos G., 2021. Forecasting: Principles and practice. 3rd Edition, OTexts, Melbourne, Australia. <URL:https://otexts.com/fpp3/tscv.html>",
        "Knaflic C.N., 2015. Storytelling with data: A data visualization guide for business professionals. John Wiley & Sons, Hoboken, NJ, USA, 288 pages.",
        "Kruskal W.H. and Wallis W.A., 1952. Use of ranks in one-criterion variance analysis. Journal of the American Statistical Association 47 (260): 583-621.",
        "Our World in Data, 2026a. CO₂ and greenhouse gas emissions dataset (snapshot 14 Dec. 2026). Global Change Data Lab, Oxford, UK. <URL:https://github.com/owid/co2-data>",
        "Our World in Data, 2026b. Energy dataset (snapshot 14 Dec. 2026). Global Change Data Lab, Oxford, UK. <URL:https://github.com/owid/energy-data>",
        "Virtanen P., Gommers R., Oliphant T.E., Haberland M., Reddy T., Cournapeau D. and SciPy 1.0 Contributors, 2020. SciPy 1.0: Fundamental algorithms for scientific computing in Python. Nature Methods 17 (3): 261-272.",
        "World Bank, 2026. Countries API — Income level classification (snapshot 14 Dec. 2026). The World Bank Group, Washington, DC, USA. <URL:https://api.worldbank.org/v2/country?format=json&per_page=400>",
        "World Bank Group, ESMAP and Solargis, 2019. Global Solar Atlas 2.0 — Vietnam Photovoltaic Power Potential (PVOUT) Map. The World Bank Group, Washington, DC, USA. <URL:https://globalsolaratlas.info>",
        "World Wide Web Consortium (W3C), 2023. Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, Oct. 2023. <URL:https://www.w3.org/TR/WCAG22/>",
    ]
    for idx, ref in enumerate(refs_nlu, start=1):
        rb.add_reference(idx, ref)

    # Populate Danh sách các hình & Danh sách các bảng at their Front Matter anchors
    lof_anchor.text = ""
    for code, cap in rb.figures_list:
        p = lof_anchor.insert_paragraph_before()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.25
        set_run_font(p.add_run(f"{code}. "), size=12, bold=True)
        set_run_font(p.add_run(cap), size=12)

    lot_anchor.text = ""
    for code, cap in rb.tables_list:
        p = lot_anchor.insert_paragraph_before()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.25
        set_run_font(p.add_run(f"{code}. "), size=12, bold=True)
        set_run_font(p.add_run(cap), size=12)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_PATH)
    print(f"Built NLU-formatted report: {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")
    print(f"Total Figures: {len(rb.figures_list)} | Total Tables: {len(rb.tables_list)}")
    return OUT_PATH


if __name__ == "__main__":
    build_final_report()
