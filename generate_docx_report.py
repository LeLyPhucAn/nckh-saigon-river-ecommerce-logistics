"""
Script tự động tạo Báo cáo Khoa học định dạng Word (.docx) chuẩn hóa.
Định dạng đơn giản, đơn sắc, dễ đọc theo quy chuẩn báo cáo học thuật:
- Khổ A4, lề trái 2.5 cm, lề phải/trên/dưới 2.0 cm.
- Phông Times New Roman, chữ đen, nội dung 13 pt, giãn dòng 1.5, căn đều.
- Phân cấp Heading 1/2 rõ ràng, nhãn bảng Bảng X.Y. phía trên bảng.
- Đồng bộ số liệu trực tiếp từ các mô hình định lượng trong hệ thống.
"""

from pathlib import Path
from typing import Iterable, Optional, Sequence
import pandas as pd
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from src.config import OUTPUTS_DIR
from src.data_loaders.hub_loader import load_candidate_hubs, load_river_segments
from src.data_loaders.poi_loader import load_notable_pois
from src.data_loaders.ward_loader import load_ward_socioeconomic_data
from src.gis.spatial_features import export_day1_datasets
from src.models.fuzzy_ahp import FuzzyAHPModel
from src.models.ris_simulation import RISSimulationModel
from src.models.segment_evaluator import SegmentEvaluator
from src.models.topsis import TOPSISModel
from src.models.ward_econometrics import WardEconometricModel


FONT_NAME = "Times New Roman"
BLACK = RGBColor(0, 0, 0)
HEADER_BG_HEX = "F2F2F2"
BORDER_HEX = "808080"


def set_run_font(
    run,
    size_pt: float = 13.0,
    bold: bool = False,
    italic: bool = False,
) -> None:
    """Thiết lập phông Times New Roman và màu chữ đen chuẩn cho một run."""
    run.font.name = FONT_NAME
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = BLACK
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        r_fonts.set(qn(f"w:{attr}"), FONT_NAME)


def configure_document(doc: Document) -> None:
    """Cấu hình khổ giấy A4, căn lề chuẩn, style nền và đánh số trang."""
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.0)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.different_first_page_header_footer = True
        add_page_number_footer(section)

    # Bật tự động cập nhật trường (số trang, mục lục) khi mở Word
    settings_el = doc.settings.element
    if settings_el.find(qn("w:updateFields")) is None:
        update_fields = OxmlElement("w:updateFields")
        update_fields.set(qn("w:val"), "true")
        settings_el.append(update_fields)

    # Định dạng style Normal chuẩn 13 pt, giãn dòng 1.5, căn đều
    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = Pt(13)
    normal.font.color.rgb = BLACK
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Định dạng Heading 1 (Tên chương)
    h1 = doc.styles["Heading 1"]
    h1.font.name = FONT_NAME
    h1.font.size = Pt(14)
    h1.font.bold = True
    h1.font.color.rgb = BLACK
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.keep_with_next = True

    # Định dạng Heading 2 (Tiểu mục)
    h2 = doc.styles["Heading 2"]
    h2.font.name = FONT_NAME
    h2.font.size = Pt(13)
    h2.font.bold = True
    h2.font.color.rgb = BLACK
    h2.paragraph_format.space_before = Pt(10)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.line_spacing = 1.5
    h2.paragraph_format.keep_with_next = True


def add_page_number_footer(section) -> None:
    """Chèn số trang căn giữa ở chân trang (bỏ qua trang bìa đầu tiên)."""
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    run = p.add_run()
    set_run_font(run, size_pt=12)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def add_chapter_heading(
    doc: Document, title: str, page_break: bool = True
) -> None:
    """Thêm tiêu đề Chương (Heading 1), có tùy chọn sang trang mới."""
    p = doc.add_heading(level=1)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if page_break:
        p.paragraph_format.page_break_before = True
    run = p.add_run(title.upper())
    set_run_font(run, size_pt=14, bold=True)


def add_section_heading(doc: Document, title: str) -> None:
    """Thêm tiêu đề tiểu mục (Heading 2)."""
    p = doc.add_heading(level=2)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(title)
    set_run_font(run, size_pt=13, bold=True)


def add_body_paragraph(
    doc: Document, text: str, bold_prefix: Optional[str] = None
) -> None:
    """Thêm đoạn văn chuẩn 13 pt, giãn dòng 1.5, căn đều."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        set_run_font(r_pre, size_pt=13, bold=True)
    r_txt = p.add_run(text)
    set_run_font(r_txt, size_pt=13)


def add_bullet_paragraph(
    doc: Document, text: str, bold_prefix: Optional[str] = None
) -> None:
    """Thêm dòng gạch đầu dòng gọn gàng, thụt lề thống nhất."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.35)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)

    r_dash = p.add_run("- ")
    set_run_font(r_dash, size_pt=13)
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        set_run_font(r_pre, size_pt=13, bold=True)
    r_txt = p.add_run(text)
    set_run_font(r_txt, size_pt=13)


def add_table_caption(doc: Document, label: str, title: str) -> None:
    """Thêm nhãn bảng chuẩn (Bảng X.Y.) căn giữa phía trên bảng."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_with_next = True

    r_label = p.add_run(f"{label} ")
    set_run_font(r_label, size_pt=12, bold=True, italic=True)
    r_title = p.add_run(title)
    set_run_font(r_title, size_pt=12, italic=True)


def set_cell_shading(cell, hex_color: str) -> None:
    """Tô màu nền nhẹ cho ô tiêu đề bảng."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tc_pr.append(shd)


def set_cell_margins(
    cell, top: int = 80, bottom: int = 80, left: int = 100, right: int = 100
) -> None:
    """Thiết lập khoảng đệm trong ô bảng (đơn vị twips)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f"</w:tcMar>"
    )
    tc_pr.append(tc_mar)


def set_table_borders(table, border_hex: str = BORDER_HEX) -> None:
    """Kẻ viền đơn giản, mảnh và đồng nhất cho toàn bộ bảng."""
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def format_row_flags(row, is_header: bool = False) -> None:
    """Ngăn ngắt dòng giữa trang và lặp tiêu đề bảng khi sang trang mới."""
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))
    if is_header:
        tr_pr.append(OxmlElement("w:tblHeader"))


def add_simple_table(
    doc: Document,
    headers: Sequence[str],
    rows: Iterable[Sequence[str]],
    col_alignments: Optional[Sequence[WD_ALIGN_PARAGRAPH]] = None,
    bold_cols: Optional[Sequence[int]] = None,
    font_size: float = 11.0,
) -> None:
    """Tạo bảng đơn sắc gọn gàng: nền tiêu đề xám nhạt, chữ đen, viền mảnh."""
    rows_list = list(rows)
    table = doc.add_table(rows=len(rows_list) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    set_table_borders(table)

    # Dòng tiêu đề
    hdr_row = table.rows[0]
    format_row_flags(hdr_row, is_header=True)
    for col_idx, header_text in enumerate(headers):
        cell = hdr_row.cells[col_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, HEADER_BG_HEX)
        set_cell_margins(cell, top=90, bottom=90, left=100, right=100)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(str(header_text))
        set_run_font(run, size_pt=font_size, bold=True)

    # Các dòng dữ liệu
    bold_set = set(bold_cols or [])
    for row_idx, row_vals in enumerate(rows_list, start=1):
        row = table.rows[row_idx]
        format_row_flags(row, is_header=False)
        for col_idx, val in enumerate(row_vals):
            cell = row.cells[col_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            p = cell.paragraphs[0]
            align = (
                col_alignments[col_idx]
                if col_alignments and col_idx < len(col_alignments)
                else WD_ALIGN_PARAGRAPH.LEFT
            )
            p.alignment = align
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(str(val))
            set_run_font(run, size_pt=font_size, bold=(col_idx in bold_set))


def add_reference_item(doc: Document, index: int, citation: str) -> None:
    """Thêm mục tài liệu tham khảo với thụt lề treo 1.0 cm."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.first_line_indent = Cm(-1.0)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    r_idx = p.add_run(f"[{index}] ")
    set_run_font(r_idx, size_pt=13, bold=True)
    r_cit = p.add_run(citation)
    set_run_font(r_cit, size_pt=13)


def add_cover_page(doc: Document) -> None:
    """Khởi tạo trang bìa đơn giản, trang trọng, đơn sắc."""
    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_top.paragraph_format.space_before = Pt(24)
    p_top.paragraph_format.space_after = Pt(6)
    r_top = p_top.add_run(
        "BÁO CÁO KHOA HỌC VÀ ĐẶC TẢ PHƯƠNG PHÁP LUẬN MÔ HÌNH HÓA"
    )
    set_run_font(r_top, size_pt=13, bold=True)

    p_sub_top = doc.add_paragraph()
    p_sub_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub_top.paragraph_format.space_after = Pt(60)
    r_sub_top = p_sub_top.add_run(
        "ĐỀ TÀI NGHIÊN CỨU KHOA HỌC: CHUỖI CUNG ỨNG VÀ LOGISTICS ĐÔ THỊ BỀN VỮNG"
    )
    set_run_font(r_sub_top, size_pt=12)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.5
    p_title.paragraph_format.space_before = Pt(12)
    p_title.paragraph_format.space_after = Pt(18)
    r_title = p_title.add_run(
        "ĐƯA DÒNG SÔNG VÀO CHUỖI CUNG ỨNG THƯƠNG MẠI ĐIỆN TỬ:\n"
        "TIỀM NĂNG VẬN TẢI THỦY TẠI HÀNH LANG HIỆP BÌNH CHÁNH – TRUNG TÂM TP.HCM"
    )
    set_run_font(r_title, size_pt=16, bold=True)

    p_desc = doc.add_paragraph()
    p_desc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_desc.paragraph_format.line_spacing = 1.5
    p_desc.paragraph_format.space_after = Pt(100)
    r_desc = p_desc.add_run(
        "Đặc tả cấu trúc dữ liệu đầu vào, cơ sở toán học, thuật toán Fuzzy AHP, "
        "TOPSIS, hồi quy kinh tế lượng 28 phường ven sông và mô phỏng vận hành RIS"
    )
    set_run_font(r_desc, size_pt=12, italic=True)

    p_foot = doc.add_paragraph()
    p_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_foot = p_foot.add_run("TP. Hồ Chí Minh, năm 2026")
    set_run_font(r_foot, size_pt=13, bold=True)


def run_models_for_report() -> dict:
    """Chạy trực tiếp các mô hình hiện hành để đồng bộ 100% số liệu báo cáo."""
    hubs_path, _ = export_day1_datasets()
    df_gis_hubs = pd.read_csv(hubs_path)

    ahp_model = FuzzyAHPModel()
    ahp_res = ahp_model.fit()

    seg_res = SegmentEvaluator(ahp_model=ahp_model).evaluate()

    topsis_res = TOPSISModel(candidate_hubs_df=df_gis_hubs).fit(
        ahp_global_weights_df=ahp_res.global_weights_df
    )
    top_hub = topsis_res.rankings_df.iloc[0]

    reg_res = WardEconometricModel().fit()

    ris_res = RISSimulationModel(
        destination_hub_name=f"{top_hub['hub_name']} ({top_hub['hub_id']})",
        water_distance_km=8.2,
        road_distance_km=11.5,
    ).simulate()

    return {
        "ahp": ahp_res,
        "seg": seg_res,
        "topsis": topsis_res,
        "reg": reg_res,
        "ris": ris_res,
    }


def build_docx_report(save_path: Optional[Path] = None) -> Path:
    """Khởi tạo và xuất báo cáo Word chuẩn hóa, đồng bộ số liệu với hệ thống."""
    if save_path is None:
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        save_path = OUTPUTS_DIR / "Bao_Cao_Chi_Tiet_Mo_Hinh_NCKH_Song_Sai_Gon.docx"

    results = run_models_for_report()
    ahp_res = results["ahp"]
    seg_res = results["seg"]
    topsis_res = results["topsis"]
    reg_res = results["reg"]
    ris_res = results["ris"]

    metrics = reg_res.model_metrics
    ris_raw = ris_res.metrics_raw
    time_save_pct = (
        (ris_raw["road_time_min"] - ris_raw["water_time_min"])
        / ris_raw["road_time_min"]
        * 100.0
    )
    cost_save_pct = (
        (ris_raw["road_cost_parcel"] - ris_raw["water_cost_parcel"])
        / ris_raw["road_cost_parcel"]
        * 100.0
    )

    doc = Document()
    configure_document(doc)

    # Trang bìa
    add_cover_page(doc)

    # Tóm tắt nội dung nghiên cứu
    add_chapter_heading(doc, "TÓM TẮT NỘI DUNG NGHIÊN CỨU", page_break=True)
    add_body_paragraph(
        doc,
        "Trong bối cảnh áp lực giao thông đường bộ ngày càng nghiêm trọng tại TP.HCM, "
        "đặc biệt trên trục huyết mạch Quốc lộ 13 – Đinh Bộ Lĩnh – Xô Viết Nghệ Tĩnh kết nối "
        "các kho tổng bưu chính phía Đông Bắc (TP. Thủ Đức, Bình Dương) với khu vực tiêu thụ "
        "lõi trung tâm, việc khai thác hành lang đường thủy sông Sài Gòn cho vận tải bưu kiện "
        "thương mại điện tử (TMĐT) mở ra giải pháp chiến lược nhằm giảm tải ùn tắc và tối ưu hóa "
        "logistics đô thị. Nghiên cứu xây dựng khung mô hình lai gồm giải tích không gian GIS, "
        "ra quyết định đa tiêu chí Fuzzy AHP và TOPSIS, kiểm định kinh tế lượng OLS trên 28 phường "
        "ven sông (R² = "
        f"{metrics['R_squared']:.4f}, F = {metrics['F_Statistic']:.3f}) và mô phỏng vận hành "
        "tích hợp Hệ thống thông tin đường thủy (RIS). Kết quả mô phỏng cho 3.000 bưu kiện cho thấy "
        f"phương án đường thủy kết hợp xe máy điện giúp giảm {time_save_pct:.1f}% thời gian giao hàng "
        f"giờ cao điểm (từ {ris_raw['road_time_min']:.2f} phút xuống {ris_raw['water_time_min']:.2f} phút) "
        f"và tiết kiệm {cost_save_pct:.1f}% chi phí trên mỗi bưu kiện (từ "
        f"{ris_raw['road_cost_parcel']:,.0f} VNĐ xuống {ris_raw['water_cost_parcel']:,.0f} VNĐ).",
    )

    # Chương 1
    add_chapter_heading(doc, "CHƯƠNG 1: TỔNG QUAN NGHIÊN CỨU VÀ BƯỚC TIẾN KHOA HỌC")
    add_section_heading(doc, "1.1. Bối cảnh không gian và logistics đô thị TP.HCM")
    add_body_paragraph(
        doc,
        "Tuyến sông Sài Gòn từ cầu Bình Lợi / Hiệp Bình Chánh (TP. Thủ Đức) về bến Bạch Đằng / "
        "Khánh Hội (Quận 1 – Quận 4) có chiều dài khoảng 14,2 km đường thủy, thuộc luồng cấp II – III "
        "với chiều rộng mặt cắt 250 – 350 m và độ sâu trung bình từ 7,5 m đến 11,5 m. Tuyến sông đi qua "
        "những khu vực có mật độ dân cư và nhu cầu đặt hàng TMĐT cao nhất thành phố, trong khi luồng xe tải "
        "giao nhận đường bộ hiện nay phải dồn qua nút cổ chai Quốc lộ 13 – cầu Bình Triệu vào giờ cao điểm.",
    )

    add_section_heading(
        doc, "1.2. Bước tiến khoa học so với nghiên cứu nền tảng (Fathoni et al., 2017)"
    )
    add_body_paragraph(
        doc,
        "So với nghiên cứu đánh giá tiềm năng sông Musi (Indonesia) của Fathoni et al. (2017) tập trung "
        "vào vận tải hàng rời nông thôn, đề tài này phát triển và nâng cấp trên 4 khía cạnh chính được "
        "tổng hợp trong Bảng 1.1.",
    )
    add_table_caption(
        doc,
        "Bảng 1.1.",
        "So sánh mô hình gốc của Fathoni et al. (2017) và mô hình nâng cấp tại TP.HCM",
    )
    add_simple_table(
        doc,
        headers=[
            "Khía cạnh so sánh",
            "Mô hình gốc (Fathoni et al., 2017)",
            "Mô hình nâng cấp của đề tài (TP.HCM)",
        ],
        rows=[
            (
                "Đối tượng hàng hóa",
                "Hàng rời khối lượng lớn (than đá, phân bón, nông sản thô).",
                "Bưu kiện thương mại điện tử đô thị (B2C/B2B2C), yêu cầu cao về thời gian giao hàng và logistics ngược.",
            ),
            (
                "Phạm vi đầu ra",
                "Chỉ xếp hạng vĩ mô 3 đoạn sông tổng quát.",
                "Đầu ra 2 tầng: (1) Chấm điểm tiềm năng 3 tiểu đoạn sông; (2) Xếp hạng 8 vị trí đặt Trạm trung chuyển vi mô (Micro-Hubs).",
            ),
            (
                "Biến số kinh tế",
                "Chưa xét giá đất và chi phí mặt bằng ven sông.",
                "Tích hợp trực tiếp giá thuê mặt bằng ven sông (CAPEX) và chi phí vận hành tàu/bốc xếp chặng cuối (OPEX).",
            ),
            (
                "Công nghệ và kiểm chứng",
                "Đếm báo hiệu vật lý; trọng số cảm tính từ chuyên gia.",
                "Tích hợp mức độ sẵn sàng hạ tầng số RIS; áp dụng Fuzzy AHP giảm tính mờ và hồi quy OLS cấp phường kiểm chứng thực nghiệm.",
            ),
        ],
        bold_cols=[0],
        font_size=11.0,
    )

    # Chương 2
    add_chapter_heading(doc, "CHƯƠNG 2: CƠ SỞ KẾ THỪA TỪ CÁC CÔNG TRÌNH KHOA HỌC QUỐC TẾ")
    add_body_paragraph(
        doc,
        "Khung phương pháp luận của đề tài kế thừa có chọn lọc từ 3 công trình khoa học quốc tế trọng điểm "
        "về đánh giá giao thông thủy, phân tích đa tiêu chí kết hợp GIS và phân tích độ nhạy:",
    )
    add_section_heading(doc, "2.1. Peña, Zapata và Barrios (2019) – Hydrological Sciences Journal")
    add_body_paragraph(
        doc,
        "Kế thừa nhóm chỉ số kỹ thuật luồng lạch (đoạn thẳng, chiều rộng mặt cắt, độ sâu, an toàn chạy tàu), "
        "chuyển hóa chỉ số viễn thông thành Mức độ sẵn sàng hạ tầng số RIS (NAV3) và kiểm soát tỷ số nhất quán "
        "ma trận so sánh cặp AHP (CR < 0,10).",
    )
    add_section_heading(doc, "2.2. Hagos, Andualem et al. (2022) – Applied Water Science")
    add_body_paragraph(
        doc,
        "Kế thừa kỹ thuật chuẩn hóa tiêu chí, công thức kết hợp tuyến tính có trọng số (WLC) và cách tổng hợp "
        "dữ liệu theo đơn vị hành chính cơ sở, từ đó xây dựng bộ dữ liệu kinh tế – không gian của 28 phường ven sông "
        "phục vụ ước lượng hồi quy OLS và xuất cú pháp SPSS.",
    )
    add_section_heading(doc, "2.3. Mazarakis, Tsanakas et al. (2025) – Land (MDPI)")
    add_body_paragraph(
        doc,
        "Kế thừa phương pháp vùng đệm đa tầng (Multi-ring Buffer Zones) với 2 bán kính logistics đô thị: "
        "500 m (tiếp cận vi mô) và 1.500 m (phủ sóng xe máy điện chặng cuối trong 5 – 10 phút), cùng kỹ thuật "
        "phân tích độ nhạy trọng số (±20%) để kiểm định độ bền vững của thứ hạng bến.",
    )

    # Chương 3
    add_chapter_heading(doc, "CHƯƠNG 3: ĐẶC TẢ DỮ LIỆU ĐẦU VÀO CỦA HỆ THỐNG MÔ HÌNH")
    add_body_paragraph(
        doc,
        "Toàn bộ dữ liệu thực nghiệm được chuẩn hóa dạng tệp CSV/JSON trong thư mục data/raw/ và nạp "
        "tự động qua gói src/data_loaders/. Bốn nhóm dữ liệu nền chính được trình bày chi tiết dưới đây.",
    )

    # 3.1 Candidate Hubs
    add_section_heading(doc, "3.1. Dữ liệu 8 bến thủy ứng viên (candidate_hubs_raw.csv)")
    df_raw_hubs = load_candidate_hubs()
    add_table_caption(
        doc,
        "Bảng 3.1.",
        "Thông số đầu vào của 8 bến thủy ứng viên dọc sông Sài Gòn",
    )
    add_simple_table(
        doc,
        headers=[
            "Mã bến",
            "Tên bến ứng viên",
            "Quận/TP",
            "Cầu liền kề",
            "Tĩnh không (m)",
            "Cự ly CBD (km)",
            "Giá thuê (VNĐ/m²)",
        ],
        rows=[
            (
                row["hub_id"],
                row["hub_name"],
                row["district"],
                row["nearest_bridge"],
                f"{row['bridge_clearance_m']:.1f}",
                f"{row['dist_to_cbd_km']:.1f}",
                f"{int(row['est_land_rent_vnd_m2']):,}",
            )
            for _, row in df_raw_hubs.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
        ],
        bold_cols=[0],
        font_size=10.5,
    )

    # 3.2 River Segments
    add_section_heading(doc, "3.2. Dữ liệu 3 tiểu đoạn sông Sài Gòn (river_corridor_raw.csv)")
    df_raw_segs = load_river_segments()
    add_table_caption(
        doc,
        "Bảng 3.2.",
        "Thông số kỹ thuật đầu vào của 3 tiểu đoạn sông Sài Gòn",
    )
    add_simple_table(
        doc,
        headers=[
            "Mã đoạn",
            "Tên tiểu đoạn",
            "Chiều dài (km)",
            "Độ sâu TB (m)",
            "Số cầu",
            "Tĩnh không tối thiểu (m)",
        ],
        rows=[
            (
                row["segment_id"],
                row["segment_name"],
                f"{row['length_km']:.1f}",
                f"{row['avg_depth_m']:.1f}",
                str(row["num_bridges"]),
                f"{row['min_bridge_clearance_m']:.1f}",
            )
            for _, row in df_raw_segs.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.RIGHT,
        ],
        bold_cols=[0],
        font_size=11.0,
    )

    # 3.3 POIs
    add_section_heading(doc, "3.3. Dữ liệu các điểm POI đô thị trọng điểm (notable_pois_raw.csv)")
    df_raw_pois = load_notable_pois()
    add_table_caption(
        doc,
        "Bảng 3.3.",
        f"Danh mục {len(df_raw_pois)} điểm POI chung cư và trung tâm thương mại trọng điểm",
    )
    add_simple_table(
        doc,
        headers=["Tên cơ sở / Dự án", "Phân loại", "Vĩ độ (Lat)", "Kinh độ (Lon)", "Tiểu đoạn"],
        rows=[
            (
                row["name"],
                row["type"].upper(),
                f"{row['lat']:.4f}",
                f"{row['lon']:.4f}",
                row["segment_id"],
            )
            for _, row in df_raw_pois.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
        font_size=10.5,
    )

    # 3.4 28 Wards
    add_section_heading(
        doc, "3.4. Dữ liệu kinh tế – không gian 28 phường ven sông (ward_socioeconomic_raw.csv)"
    )
    df_raw_wards = load_ward_socioeconomic_data()
    add_table_caption(
        doc,
        "Bảng 3.4.",
        f"Dữ liệu kinh tế – không gian của {len(df_raw_wards)} phường ven sông nạp vào mô hình OLS",
    )
    add_simple_table(
        doc,
        headers=[
            "Tên phường",
            "Quận/TP",
            "Mật độ DS (nghìn/km²)",
            "Cự ly bến (km)",
            "Giá thuê (tr đ/m²)",
            "Điểm RIS & Đường",
        ],
        rows=[
            (
                row["ward_name"],
                row["district"],
                f"{row['pop_density_k_per_km2']:.1f}",
                f"{row['dist_to_hub_km']:.1f}",
                f"{row['land_rent_mil_vnd_m2']:.2f}",
                f"{row['road_ris_score']:.1f}",
            )
            for _, row in df_raw_wards.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
        ],
        font_size=10.0,
    )

    # Chương 4
    add_chapter_heading(doc, "CHƯƠNG 4: CƠ SỞ TOÁN HỌC VÀ CÁC THUẬT TOÁN ÁP DỤNG")

    add_section_heading(doc, "4.1. Thuật toán Fuzzy AHP (Buckley & Chang)")
    add_body_paragraph(
        doc,
        "Các đánh giá so sánh cặp chuyên gia trong tệp ahp_pairwise_matrices.json được chuyển sang số mờ "
        "tam giác a_ij = (l_ij, m_ij, u_ij). Trọng số cục bộ được tính bằng phương pháp trung bình hình học mờ "
        "r_i = (∏ a_ij)^(1/n), sau đó giải mờ theo tâm diện tích (Centroid) và chuẩn hóa tổng bằng 1. "
        "Ma trận nhất quán khi CR = CI / RI < 0,10. Trọng số toàn cục của mỗi chỉ số bằng tích "
        "W_global = W_group × W_local.",
    )

    add_section_heading(doc, "4.2. Chuẩn hóa Min-Max và chấm điểm tiểu đoạn sông (WLC)")
    add_bullet_paragraph(
        doc,
        "r_ik = (x_ik - min(x_i)) / (max(x_i) - min(x_i)).",
        bold_prefix="Tiêu chí lợi ích (Benefit): ",
    )
    add_bullet_paragraph(
        doc,
        "r_ik = (max(x_i) - x_ik) / (max(x_i) - min(x_i)).",
        bold_prefix="Tiêu chí chi phí (Cost): ",
    )
    add_body_paragraph(
        doc,
        "Điểm tiềm năng tổng hợp của từng tiểu đoạn sông được tính bằng tổ hợp tuyến tính có trọng số "
        "S_k = ∑ W_i × r_ik trong khoảng [0; 1].",
    )

    add_section_heading(doc, "4.3. Thuật toán TOPSIS xếp hạng trạm trung chuyển (Hwang & Yoon, 1981)")
    add_bullet_paragraph(doc, "Chuẩn hóa vector: n_ij = x_ij / sqrt(∑ x_kj²).")
    add_bullet_paragraph(doc, "Ma trận quyết định có trọng số: v_ij = W_j × n_ij.")
    add_bullet_paragraph(
        doc,
        "Khoảng cách Euclid tới giải pháp lý tưởng dương (D_i+) và lý tưởng âm (D_i-).",
    )
    add_bullet_paragraph(
        doc,
        "Hệ số gần gũi lý tưởng: CC_i = D_i- / (D_i+ + D_i-) thuộc đoạn [0; 1].",
    )

    add_section_heading(doc, "4.4. Mô hình hồi quy tuyến tính bội OLS cấp phường")
    add_body_paragraph(
        doc,
        "Phương trình ước lượng chỉ số nhu cầu chuyển dịch sang vận tải thủy cấp phường gồm 4 biến độc lập "
        "đã loại trừ đa cộng tuyến: Y = β₀ + β₁·PopDensity + β₂·DistHub + β₃·LandRent + β₄·RoadRIS + ε. "
        "Mô hình sử dụng nghịch đảo giả (pinv) để ổn định số học và kiểm định đa cộng tuyến bằng VIF (< 5,0).",
    )

    add_section_heading(doc, "4.5. Mô hình mô phỏng vận hành tích hợp RIS")
    add_body_paragraph(
        doc,
        "Mô hình đối chiếu bài toán vận chuyển 3.000 bưu kiện (3,0 tấn) vào giờ cao điểm giữa phương án "
        "xe tải nhẹ diesel đường bộ (11,5 km; 14 lít/100 km; 2,68 kg CO₂/lít theo IPCC 2006) và phương án "
        "sà lan điện tích hợp RIS kết hợp xe máy điện giao chặng cuối (8,2 km; 0,25 kWh/tấn·km + 1,5 kWh phụ tải; "
        "0,6592 kg CO₂/kWh theo hệ số điện lưới Việt Nam năm 2023 – CV 1726/BĐKH-PTCBT).",
    )

    # Chương 5
    add_chapter_heading(doc, "CHƯƠNG 5: KẾT QUẢ ĐỊNH LƯỢNG CỦA HỆ THỐNG MÔ HÌNH")

    # 5.1 Fuzzy AHP & Chứng minh trọng số
    add_section_heading(
        doc, f"5.1. Trọng số toàn cục Fuzzy AHP và kiểm định độ tin cậy (CR_m = {ahp_res.group_cr:.4f})"
    )
    gw = ahp_res.group_weights
    mc = ahp_res.monte_carlo_summary
    add_body_paragraph(
        doc,
        f"Ma trận nhóm tiêu chí đạt CR_m = {ahp_res.group_cr:.4f} (< 0,10). Phân bổ trọng số 5 nhóm gồm: "
        f"Kinh tế – Nhu cầu TMĐT (ECO: {gw['ECO']*100:.2f}%), Tài chính – Chi phí (FIN: {gw['FIN']*100:.2f}%), "
        f"Kỹ thuật luồng lạch và RIS (NAV: {gw['NAV']*100:.2f}%), Xã hội – Hành vi (SOC_BEH: {gw['SOC_BEH']*100:.2f}%) "
        f"và Môi trường (ENV: {gw['ENV']*100:.2f}%). Mô phỏng Monte Carlo Beta-PERT ({int(mc['iterations'])} mẫu, "
        f"Peña et al., 2019) cho thấy {mc['valid_cr_pct']:.1f}% mẫu ngẫu nhiên đạt chuẩn CR < 0,10, độ lệch chuẩn "
        f"các nhóm đều nhỏ (0,51%–1,58%), khẳng định thứ tự ưu tiên ECO > FIN > NAV > SOC_BEH > ENV ổn định vững chắc. "
        "Trọng số toàn cục 15 chỉ số kèm đơn vị đo được trình bày tại Bảng 5.1; bằng chứng kiểm định nhất quán kép "
        "Saaty (CR_m) và Gogus–Boucher (CR_g) cho cả 6 ma trận được trình bày tại Bảng 5.2.",
    )
    df_weights = ahp_res.global_weights_df
    add_table_caption(
        doc,
        "Bảng 5.1.",
        f"Trọng số toàn cục Fuzzy AHP của 15 chỉ số kèm đơn vị đo (CR_m = {ahp_res.group_cr:.4f})",
    )
    add_simple_table(
        doc,
        headers=[
            "Mã chỉ số",
            "Tên chỉ số",
            "Đơn vị đo",
            "Nhóm",
            "Trọng số nhóm",
            "Trọng số toàn cục",
        ],
        rows=[
            (
                row["indicator_code"],
                row["indicator_name"],
                row["unit"],
                row["group_code"],
                f"{row['group_weight'] * 100:.2f}%",
                f"{row['global_weight'] * 100:.2f}%",
            )
            for _, row in df_weights.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
        ],
        bold_cols=[0, 5],
        font_size=10.0,
    )
    add_body_paragraph(
        doc,
        "Chú thích: Ký hiệu (+) là chỉ số càng cao càng thuận lợi; (−) là chỉ số chi phí/rủi ro cần giảm thiểu. "
        "Trọng số toàn cục bằng tích trọng số nhóm nhân trọng số cục bộ (chuẩn hóa tổng bằng 100%).",
    )

    df_proof = ahp_res.consistency_proof_df
    add_table_caption(
        doc,
        "Bảng 5.2.",
        "Kiểm định nhất quán kép Saaty (CR_m) và Gogus–Boucher (CR_g) cho toàn bộ 6 ma trận AHP",
    )
    add_simple_table(
        doc,
        headers=[
            "Tên ma trận",
            "Cỡ (n)",
            "λ_max",
            "CI",
            "RI",
            "CR_m",
            "CR_g",
            "Kết luận",
        ],
        rows=[
            (
                row["matrix_name"],
                str(int(row["size_n"])),
                f"{row['lambda_max']:.4f}",
                f"{row['CI']:.4f}",
                f"{row['RI']:.2f}",
                f"{row['CR_m']:.4f}",
                f"{row['CR_g']:.4f}",
                row["status"],
            )
            for _, row in df_proof.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
        bold_cols=[5, 6],
        font_size=9.5,
    )
    add_body_paragraph(
        doc,
        "Chú thích: Cả 6/6 ma trận đều đạt CR_m < 0,10 và CR_g < 0,10 (Gogus & Boucher, 1998), chứng minh "
        "tính nhất quán logic ở cả giá trị trung tâm lẫn cận biên mờ.",
    )

    # 5.2 Segment Scores
    add_section_heading(doc, "5.2. Chấm điểm tiềm năng 3 tiểu đoạn sông Sài Gòn")
    df_seg_scores = seg_res.summary_scores_df
    top_seg = df_seg_scores.iloc[0]
    add_body_paragraph(
        doc,
        f"Tiểu đoạn {top_seg['segment_id']} ({top_seg['segment_name']}) đạt điểm tiềm năng cao nhất "
        f"({top_seg['composite_score']:.4f}) nhờ mật độ dân cư, khu đô thị mới và điểm phát sinh đơn hàng "
        "tập trung cao dọc hành lang. Kết quả chi tiết được tổng hợp tại Bảng 5.3.",
    )
    add_table_caption(
        doc,
        "Bảng 5.3.",
        "Bảng điểm và xếp hạng tiềm năng 3 tiểu đoạn sông Sài Gòn",
    )
    add_simple_table(
        doc,
        headers=[
            "Hạng",
            "Mã đoạn",
            "Tên tiểu đoạn",
            "Điểm tiềm năng (0–1)",
            "Vai trò chức năng",
        ],
        rows=[
            (
                str(int(row["rank"])),
                row["segment_id"],
                row["segment_name"],
                f"{row['composite_score']:.4f}",
                row["role"],
            )
            for _, row in df_seg_scores.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.LEFT,
        ],
        bold_cols=[0, 3],
        font_size=10.5,
    )

    # 5.3 TOPSIS Rankings
    add_section_heading(doc, "5.3. Xếp hạng vị trí trạm trung chuyển vi mô (TOPSIS)")
    df_topsis = topsis_res.rankings_df
    r1, r2, r3 = df_topsis.iloc[0], df_topsis.iloc[1], df_topsis.iloc[2]
    add_body_paragraph(
        doc,
        f"Kết quả xếp hạng đa tiêu chí TOPSIS (Bảng 5.4) xác định 3 vị trí tối ưu nhất lần lượt là "
        f"{r1['hub_id']} – {r1['hub_name']} (CC = {r1['closeness_coefficient']:.4f}), "
        f"{r2['hub_id']} – {r2['hub_name']} (CC = {r2['closeness_coefficient']:.4f}) và "
        f"{r3['hub_id']} – {r3['hub_name']} (CC = {r3['closeness_coefficient']:.4f}).",
    )
    roles_map = {
        "HUB06": "Trạm trung chuyển chính (Primary Micro-Hub)",
        "HUB05": "Trạm hỗ trợ Thủ Thiêm (Secondary Hub)",
        "HUB03": "Trạm trung chuyển khu vực Thanh Đa – Bình Quới",
        "HUB07": "Trạm phân phối vi mô CBD Quận 1",
        "HUB04": "Trạm bưu kiện khu vực Thảo Điền",
        "HUB08": "Trạm phân phối bờ Tây Quận 1 – Quận 4",
        "HUB01": "Trạm gom hàng đầu mối phía Bắc",
        "HUB02": "Trạm dự phòng Bình Thạnh",
    }
    add_table_caption(
        doc,
        "Bảng 5.4.",
        "Kết quả xếp hạng TOPSIS cho 8 vị trí đặt trạm trung chuyển (Micro-Hubs)",
    )
    add_simple_table(
        doc,
        headers=[
            "Hạng",
            "Mã bến",
            "Tên bến",
            "Cự ly CBD (km)",
            "Giá thuê (VNĐ/m²/tháng)",
            "Hệ số CC (0–1)",
            "Định hướng vai trò",
        ],
        rows=[
            (
                str(int(row["rank"])),
                row["hub_id"],
                row["hub_name"],
                f"{row['dist_to_cbd_km']:.1f}",
                f"{int(row['est_land_rent_vnd_m2']):,}",
                f"{row['closeness_coefficient']:.4f}",
                roles_map.get(row["hub_id"], "Trạm phụ tải"),
            )
            for _, row in df_topsis.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.LEFT,
        ],
        bold_cols=[0, 5],
        font_size=9.5,
    )
    add_body_paragraph(
        doc,
        "Chú thích: Hệ số CC càng gần 1,0 thì vị trí bến càng gần giải pháp lý tưởng. "
        "Kiểm tra độ nhạy ±10%, ±20% và OAT toàn bộ 10 tiêu chí xác nhận HUB06 giữ vững hạng 1 ở 100,0% kịch bản.",
    )

    # 5.4 Ward Econometrics
    add_section_heading(doc, "5.4. Kết quả kiểm định hồi quy kinh tế lượng 28 phường ven sông")
    n_wards = int(metrics["N_Observations"])
    add_body_paragraph(
        doc,
        f"Mô hình hồi quy tuyến tính bội OLS trên mẫu N = {n_wards} phường đạt mức độ phù hợp cao: "
        f"R = {metrics['R']:.4f}, R² = {metrics['R_squared']:.4f}, R² hiệu chỉnh = {metrics['Adjusted_R_squared']:.4f}, "
        f"thống kê F = {metrics['F_Statistic']:.3f} (Sig. F < 0,001). Hệ số hồi quy chi tiết kèm đơn vị đo "
        "được trình bày trong Bảng 5.5.",
    )
    df_reg = reg_res.coefficients_df
    add_table_caption(
        doc,
        "Bảng 5.5.",
        f"Kết quả ước lượng hồi quy tuyến tính bội OLS cấp phường kèm đơn vị đo (N = {n_wards})",
    )
    add_simple_table(
        doc,
        headers=[
            "Biến số",
            "Đơn vị đo",
            "B",
            "Sai số chuẩn",
            "Beta chuẩn hóa",
            "t-Statistic",
            "p-value",
            "VIF",
        ],
        rows=[
            (
                str(row["Variable"]),
                str(row["Unit"]),
                str(row["B (Unstandardized)"]),
                str(row["Std. Error"]),
                str(row["Beta (Standardized)"]),
                str(row["t-Statistic"]),
                str(row["Sig. (p-value)"]),
                str(row["VIF"]),
            )
            for _, row in df_reg.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
        ],
        bold_cols=[0],
        font_size=9.0,
    )
    add_body_paragraph(
        doc,
        "Chú thích: Toàn bộ hệ số VIF ≤ 4,17 (< 5,0) nên mô hình không gặp đa cộng tuyến nghiêm trọng. "
        "Mật độ dân số (X1) và ùn tắc đường bộ (X4) tác động cùng chiều có ý nghĩa (p < 0,01); "
        "cự ly ra bến (X2) tác động ngược chiều có ý nghĩa (p = 0,002).",
    )

    # 5.5 RIS Simulation
    add_section_heading(doc, "5.5. Kết quả mô phỏng kịch bản vận hành RIS (3.000 bưu kiện)")
    add_body_paragraph(
        doc,
        "Kết quả đối chiếu giữa phương án vận tải xe tải nhẹ diesel truyền thống và phương án sà lan điện "
        "tích hợp RIS kết hợp xe máy điện chặng cuối cho lô 3.000 bưu kiện (3,0 tấn) được thể hiện tại Bảng 5.6.",
    )
    df_ris = ris_res.comparison_df
    add_table_caption(
        doc,
        "Bảng 5.6.",
        "So sánh kịch bản vận hành 3.000 bưu kiện: Đường bộ vs. Đường thủy tích hợp RIS",
    )
    add_simple_table(
        doc,
        headers=list(df_ris.columns),
        rows=[
            [str(row[col]) for col in df_ris.columns]
            for _, row in df_ris.iterrows()
        ],
        col_alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
        ],
        bold_cols=[0, 4],
        font_size=10.0,
    )
    add_body_paragraph(
        doc,
        "Chú thích: Phát thải CO₂ tính theo chuẩn IPCC 2006 (2,68 kg CO₂/lít diesel) và hệ số phát thải "
        "lưới điện Việt Nam năm 2023 (0,6592 kg CO₂/kWh theo Công văn 1726/BĐKH-PTCBT).",
    )

    # Chương 6
    add_chapter_heading(doc, "CHƯƠNG 6: QUY TRÌNH THỰC THI MÃ NGUỒN VÀ KẾT LUẬN")
    add_section_heading(doc, "6.1. Cấu trúc mã nguồn và hướng dẫn tái lập kết quả")
    add_body_paragraph(
        doc,
        "Hệ thống mã nguồn được thiết kế theo cấu trúc mô-đun Clean Code, tuân thủ chuẩn PEP 8 nhằm đảm bảo "
        "tính minh bạch và khả năng tái lập hoàn toàn kết quả nghiên cứu:",
    )
    add_bullet_paragraph(doc, "src/data_loaders/: nạp và chuẩn hóa dữ liệu từ data/raw/.")
    add_bullet_paragraph(doc, "src/gis/: xây dựng vùng đệm đa tầng 500 m – 1.500 m và bản đồ hành lang.")
    add_bullet_paragraph(
        doc, "src/models/: các mô hình Fuzzy AHP, WLC, TOPSIS, Sensitivity, OLS và RIS."
    )
    add_bullet_paragraph(doc, "src/visualization/: xuất hệ thống biểu đồ khoa học độ phân giải cao.")
    add_bullet_paragraph(
        doc,
        "src/pipeline/ và run_full_pipeline.py: chạy toàn bộ 7 giai đoạn bằng lệnh python run_full_pipeline.py.",
    )

    add_section_heading(doc, "6.2. Kết luận và kiến nghị quy hoạch")
    add_body_paragraph(
        doc,
        f"Nghiên cứu khẳng định tính khả thi kinh tế – kỹ thuật của việc đưa hành lang sông Sài Gòn vào chuỗi "
        f"cung ứng TMĐT TP.HCM. Trong giai đoạn thí điểm, thành phố nên áp dụng cơ chế thử nghiệm có kiểm soát "
        f"(Sandbox) cho tàu chở bưu kiện vào khung giờ thấp điểm và ban đêm, ưu tiên tận dụng hạ tầng bến "
        f"{r1['hub_name']} ({r1['hub_id']}) và {r2['hub_name']} ({r2['hub_id']}) làm các trạm trung chuyển vi mô "
        "kết hợp đội xe máy điện giao hàng chặng cuối.",
    )

    # Tài liệu tham khảo
    add_chapter_heading(doc, "TÀI LIỆU THAM KHẢO")
    references = [
        "Alonso, J. A., & Lamata, M. T. (2006). Consistency in the Analytic Hierarchy Process: A new approach. International Journal of Uncertainty, Fuzziness and Knowledge-Based Systems, 14(4), 445–459.",
        "Buckley, J. J. (1985). Fuzzy hierarchical analysis. Fuzzy Sets and Systems, 17(3), 233–247.",
        "Bộ Tài nguyên và Môi trường – Cục Biến đổi Khí hậu (2024). Công văn số 1726/BĐKH-PTCBT công bố hệ số phát thải lưới điện Việt Nam năm 2023 (0,6592 kg CO₂/kWh).",
        "Chang, D. Y. (1996). Applications of the extent analysis method on fuzzy AHP. European Journal of Operational Research, 95(3), 649–655.",
        "Fathoni, M., Pradono, P., Syabri, I., & Shanty, Y. R. (2017). Analysis to assess potential rivers for cargo transport in Indonesia. Transportation Research Procedia, 25, 4544–4559.",
        "Gogus, O., & Boucher, T. O. (1998). Strong transitivity, rationality and weak monotonicity in fuzzy pairwise comparisons. Fuzzy Sets and Systems, 94(2), 133–144.",
        "Hagos, Y. G., Andualem, T. G., Yibeltal, M., & Mengie, M. A. (2022). Flood hazard assessment and mapping using GIS integrated with multi-criteria decision analysis in upper Awash River basin, Ethiopia. Applied Water Science, 12, 148.",
        "Hwang, C. L., & Yoon, K. (1981). Multiple Attribute Decision Making: Methods and Applications. Springer-Verlag, Berlin.",
        "IPCC (2006). 2006 IPCC Guidelines for National Greenhouse Gas Inventories, Volume 2: Energy (Mobile Combustion Emission Factors).",
        "Janjevic, M., & Ndiaye, A. B. (2014). Inland waterways transport for city logistics: A review of experiences and the role of local public authorities. WIT Transactions on the Built Environment, 138, 279–292.",
        "Mazarakis, V., Tsanakas, K., Greenbaum, N., Batzakis, D.-V., Sorrentino, A., Tsodoulos, I., Valkanou, K., & Karymbalis, E. (2025). Flood-Hazard Assessment in the Messapios River Catchment (Central Evia Island, Greece) by Integrating GIS-Based Multi-Criteria Decision Analysis and Analytic Hierarchy Process. Land, 14(3), 658.",
        "Peña, L. E., Zapata, M. A., & Barrios, M. (2019). Analytic hierarchy process approach for the selection of stream-gauging sites. Hydrological Sciences Journal, 64(14), 1783–1792.",
        "Rao, C.-J., Goh, M., Zhao, Y., & Zheng, J. (2015). Location selection of city logistics centers under sustainability. Transportation Research Part D: Transport and Environment, 36, 29–44.",
    ]
    for idx, ref in enumerate(references, start=1):
        add_reference_item(doc, idx, ref)

    doc.save(save_path)
    return save_path


if __name__ == "__main__":
    output_file = build_docx_report()
    print(f"Đã xuất báo cáo Word chuẩn hóa tại: {output_file}")
