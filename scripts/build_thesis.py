from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = Path.home() / "Downloads"
REFERENCE = DOWNLOADS / "Hasan_MISIR_Bitirme_Projesi_sayfa_numarali.docx"
WORK_DIR = ROOT / "tmp" / "thesis"
ASSET_DIR = WORK_DIR / "assets"
DOCX_OUT = ROOT / "output" / "thesis" / "Mustafa_Uzay_Ozyildiz_Bitirme_Tezi.docx"
PDF_OUT = ROOT / "output" / "pdf" / "Mustafa_Uzay_Ozyildiz_Bitirme_Tezi.pdf"

TITLE = (
    "REDIS VE BLOKZİNCİR TABANLI HİBRİT DOLANDIRICILIK TESPİT SİSTEMİ "
    "VE AKILLI KONTRAT İLE TOKEN DAĞITIM MEKANİZMASI"
)
STUDENT = "Mustafa Uzay ÖZYILDIZ"
STUDENT_NO = "2211502027"
ADVISOR = "Arş. Gör. İsmail ZEYBEK"
LIVE_APP = "https://adorable-cucurucho-d2eb3c.netlify.app/"
TOKEN_URL = "https://sepolia.etherscan.io/address/0xba2B340C4E0489B656ae4cF81bd8758579f2B1d5"
VAULT_URL = "https://sepolia.etherscan.io/address/0xaAd1Cc4D45631cf47f8913211016D35e2de56656"


def extract_logo() -> Path:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    logo = ASSET_DIR / "banu-logo.png"
    if logo.exists():
        return logo
    with ZipFile(REFERENCE) as archive:
        candidates = [name for name in archive.namelist() if name.startswith("word/media/")]
        if not candidates:
            raise RuntimeError("Referans tez içinde üniversite logosu bulunamadı.")
        logo.write_bytes(archive.read(candidates[0]))
    return logo


def set_run_font(run, size=12, bold=None, italic=None, color=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def configure_section(section, roman=False, start=1, header_text=None):
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.45)
    section.bottom_margin = Cm(1.35)
    section.left_margin = Cm(4.0)
    section.right_margin = Cm(2.4)
    section.header_distance = Cm(0.65)
    section.footer_distance = Cm(0.7)
    section.footer.is_linked_to_previous = False
    section.header.is_linked_to_previous = False

    sect_pr = section._sectPr
    pg_num = sect_pr.find(qn("w:pgNumType"))
    if pg_num is None:
        pg_num = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num)
    pg_num.set(qn("w:fmt"), "upperRoman" if roman else "decimal")
    pg_num.set(qn("w:start"), str(start))

    footer_p = section.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_p.paragraph_format.space_before = Pt(0)
    footer_p.paragraph_format.space_after = Pt(0)
    add_page_field(footer_p, size=12)

    if header_text:
        header_p = section.header.paragraphs[0]
        header_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        header_p.paragraph_format.space_after = Pt(0)
        run = header_p.add_run(header_text)
        set_run_font(run, size=9, italic=True, color="555555")


def add_page_field(paragraph, size=12):
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run = paragraph.add_run()
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(text)
    run._r.append(end)
    set_run_font(run, size=size)


_bookmark_id = 1


def add_bookmark(paragraph, name):
    global _bookmark_id
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(_bookmark_id))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(_bookmark_id))
    paragraph._p.insert(0, start)
    paragraph._p.append(end)
    _bookmark_id += 1


def add_internal_link(paragraph, text, anchor, size=12, bold=False):
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("w:anchor"), anchor)
    hyperlink.set(qn("w:history"), "1")
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), "Times New Roman")
    rfonts.set(qn("w:hAnsi"), "Times New Roman")
    rpr.append(rfonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size * 2)))
    rpr.append(sz)
    if bold:
        rpr.append(OxmlElement("w:b"))
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "000000")
    rpr.append(color)
    run.append(rpr)
    node = OxmlElement("w:t")
    node.text = text
    run.append(node)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def set_cell_margins(cell, top=90, start=120, bottom=90, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_geometry(table, widths_dxa, borders=True):
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    layout = tbl_pr.first_child_found_in("w:tblLayout")
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")
    tbl_w = tbl_pr.first_child_found_in("w:tblW")
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths_dxa)))
    tbl_w.set(qn("w:type"), "dxa")
    grid = table._tbl.tblGrid
    for grid_col, width in zip(grid.gridCol_lst, widths_dxa):
        grid_col.set(qn("w:w"), str(width))
    for row in table.rows:
        for cell, width in zip(row.cells, widths_dxa):
            cell.width = Inches(width / 1440)
            tc_w = cell._tc.tcPr.tcW
            tc_w.set(qn("w:w"), str(width))
            tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    if not borders:
        borders_el = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            tag = OxmlElement(f"w:{edge}")
            tag.set(qn("w:val"), "nil")
            borders_el.append(tag)
        tbl_pr.append(borders_el)


def add_cover(doc, logo, inner=False):
    positions = [
        ("T.C.", 13),
        ("BANDIRMA ONYEDİ EYLÜL ÜNİVERSİTESİ", 13),
        ("MÜHENDİSLİK VE DOĞA BİLİMLERİ FAKÜLTESİ", 13),
    ]
    for text, size in positions:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(5 if text != "T.C." else 35)
        run = p.add_run(text)
        set_run_font(run, size=size, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(62)
    p.add_run().add_picture(str(logo), width=Cm(4.1))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(48)
    run = p.add_run("LİSANS BİTİRME PROJESİ")
    set_run_font(run, size=13, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.left_indent = Cm(0.7)
    p.paragraph_format.right_indent = Cm(0.7)
    p.paragraph_format.space_before = Pt(24)
    p.paragraph_format.line_spacing = 1.4
    run = p.add_run(TITLE)
    set_run_font(run, size=12, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(42)
    run = p.add_run(STUDENT)
    set_run_font(run, size=12, bold=True)
    if inner:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        run = p.add_run(STUDENT_NO)
        set_run_font(run, size=12, bold=True)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(34)
        run = p.add_run("DANIŞMAN")
        set_run_font(run, size=12, bold=True)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(ADVISOR)
        set_run_font(run, size=12, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(42 if inner else 58)
    run = p.add_run("Bilgisayar Mühendisliği Bölümü")
    set_run_font(run, size=12, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(62)
    run = p.add_run("HAZİRAN 2026")
    set_run_font(run, size=12, bold=True)


def add_heading(doc, text, level=1, bookmark=None):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(8 if level == 1 else 5)
    run = p.add_run(text)
    set_run_font(run, size={1: 12, 2: 12, 3: 12}[level], bold=True)
    if bookmark:
        add_bookmark(p, bookmark)
    return p


def add_body(doc, text, first_indent=True):
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.45
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(8)
    if first_indent:
        p.paragraph_format.first_line_indent = Cm(1.25)
    run = p.add_run(text)
    set_run_font(run, size=12)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="Normal")
        p.paragraph_format.left_indent = Cm(0.85)
        p.paragraph_format.first_line_indent = Cm(-0.42)
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run("• ")
        set_run_font(r, size=12, bold=True)
        r = p.add_run(item)
        set_run_font(r, size=12)


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    set_run_font(run, size=11, italic=True)


def add_simple_table(doc, headers, rows, widths=(2200, 5200)):
    table = doc.add_table(rows=1, cols=len(headers))
    set_table_geometry(table, list(widths), borders=True)
    for cell, header in zip(table.rows[0].cells, headers):
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(header)
        set_run_font(run, size=11, bold=True)
        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), "E6E6E6")
        cell._tc.get_or_add_tcPr().append(shading)
    for row_data in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row_data):
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(value)
            set_run_font(run, size=10.5)
    return table


def build_docx(logo):
    DOCX_OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    for section in doc.sections:
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(1.45)
        section.bottom_margin = Cm(1.35)
        section.left_margin = Cm(4.0)
        section.right_margin = Cm(2.4)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    normal.font.size = Pt(12)
    for level in (1, 2, 3):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        style.font.size = Pt(12)
        style.font.bold = True

    add_cover(doc, logo, inner=False)
    doc.add_page_break()
    add_cover(doc, logo, inner=True)

    front = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(front, roman=True, start=1)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(55)
    run = p.add_run("ONAY")
    set_run_font(run, size=12, bold=True)
    add_bookmark(p, "approval")
    approval_text = (
        f"{STUDENT_NO} numaralı {STUDENT} tarafından hazırlanan “{TITLE.title()}” adlı proje çalışması, "
        "23/06/2026 tarihinde yapılan sınavla aşağıdaki jüri tarafından oybirliği ile Bandırma Onyedi Eylül "
        "Üniversitesi, Mühendislik ve Doğa Bilimleri Fakültesi, Bilgisayar Mühendisliği Bölümünde LİSANS "
        "BİTİRME PROJESİ olarak kabul edilmiştir."
    )
    add_body(doc, approval_text)
    table = doc.add_table(rows=1, cols=2)
    set_table_geometry(table, [6200, 1600], borders=False)
    for cell, text in zip(table.rows[0].cells, ["Jüri Üyeleri", "İmza"]):
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if text == "Jüri Üyeleri" else WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        set_run_font(run, size=12, bold=True)
    for person, role in [
        (ADVISOR, "(Danışman)"),
        ("Dr. Öğr. Üyesi Arzum KARATAŞ", "(Üye)"),
        ("Dr. Öğr. Üyesi Alpay DORUK", "(Üye)"),
    ]:
        cells = table.add_row().cells
        p = cells[0].paragraphs[0]
        p.paragraph_format.space_before = Pt(18)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(person)
        set_run_font(run, size=12)
        p2 = cells[0].add_paragraph()
        run = p2.add_run(role)
        set_run_font(run, size=12)
        sign = cells[1].paragraphs[0]
        sign.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sign.paragraph_format.space_before = Pt(20)
        run = sign.add_run("____________")
        set_run_font(run, size=12)

    doc.add_page_break()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(35)
    run = p.add_run("ÖZET")
    set_run_font(run, size=12, bold=True)
    add_bookmark(p, "abstract")
    for text in [
        "Bu çalışma, finansal olayların kısa süre içinde yoğunlaşmasından doğan dolandırıcılık riskini izlemek ve belirli kurallara bağlı token dağıtımını doğrulanabilir hâle getirmek amacıyla geliştirilmiş hibrit bir Web2-Web3 sistemini sunmaktadır. Web2 katmanında müşteri bazlı hareketler 24 saatlik kayan zaman penceresinde tutulmakta; sayaç değeri LOW, MEDIUM, HIGH ve BLOCK risk seviyelerine dönüştürülmektedir.",
        "Web3 katmanında OpenZeppelin tabanlı ISD ERC-20 tokenı ve ISD Airdrop Vault akıllı kontratı geliştirilmiştir. ISD tokenın toplam arzı 1.000.000 adet ile sabitlenmiş, token bölünemez olacak şekilde decimals değeri sıfır yapılmış ve public mint fonksiyonu kapatılmıştır. Müşteriler arası transferlerde %10 protokol ücreti uygulanmakta; airdrop kasası bu ücretten muaf tutulmaktadır.",
        "Dağıtım kasası, whitelist içindeki adreslere yalnızca her ayın 15’inde, yalnızca yetkili hesap tarafından ve aynı ay ikinci kez çalıştırılamayacak biçimde 50.000 ISD dağıtır. Böylece 12 ay sonunda toplam arzın %60’ı olan 600.000 ISD’nin kontrollü biçimde dağıtılması hedeflenir.",
        "Sistemin kullanıcı yüzü mobil öncelikli bir PWA olarak hazırlanmıştır. Uygulama; ISD bakiye görüntüleme, airdrop uygunluk kontrolü, transfer ücretinin ön izlemesi, işlem geçmişi ve WalletConnect üzerinden MetaMask veya Trust Wallet bağlantısı sunar. Akıllı kontratlar Ethereum Sepolia test ağında doğrulanmış, mobil uygulama ise HTTPS üzerinden yayınlanmıştır.",
    ]:
        add_body(doc, text)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    r = p.add_run("Anahtar Kelimeler: ")
    set_run_font(r, size=12, bold=True)
    r = p.add_run("Redis, blokzincir, akıllı kontrat, ERC-20, airdrop, WalletConnect, PWA, dolandırıcılık tespiti.")
    set_run_font(r, size=12)

    doc.add_page_break()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(35)
    r = p.add_run("ÖNSÖZ")
    set_run_font(r, size=12, bold=True)
    add_bookmark(p, "preface")
    for text in [
        "Bu lisans bitirme projesinin hazırlanması sürecinde bilgi ve yönlendirmeleriyle destek olan danışmanım Arş. Gör. İsmail Zeybek’e teşekkür ederim. Çalışmanın kapsamının netleştirilmesinde ve sunum niteliğinin geliştirilmesinde katkı sağlayan tüm akademik personelimize şükranlarımı sunarım.",
        "Bu proje, yazılım mühendisliği açısından hızlı karar verme ihtiyacını; blokzincir açısından ise şeffaflık, değiştirilemez kayıt ve doğrulanabilir dağıtım ilkelerini aynı uygulamada bir araya getirme amacı taşımaktadır. Çalışmanın, güvenli Web3 arayüzleri ve hibrit risk analizi konusunda ileride yapılacak uygulamalara temel oluşturmasını dilerim.",
    ]:
        add_body(doc, text)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(58)
    r = p.add_run(STUDENT)
    set_run_font(r, size=12)

    doc.add_page_break()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(28)
    r = p.add_run("İÇİNDEKİLER")
    set_run_font(r, size=12, bold=True)
    add_bookmark(p, "toc")
    toc_entries = [
        ("ONAY", "approval", "I"),
        ("ÖZET", "abstract", "II"),
        ("ÖNSÖZ", "preface", "III"),
        ("İÇİNDEKİLER", "toc", "IV"),
        ("TABLO LİSTESİ", "tables", "V"),
        ("SİMGELER VE KISALTMALAR LİSTESİ", "abbreviations", "VI"),
        ("1. GİRİŞ", "intro", "1"),
        ("2. KURAMSAL ÇERÇEVE", "background", "2"),
        ("3. SİSTEM MİMARİSİ", "architecture", "3"),
        ("4. AKILLI KONTRAT VE TOKEN MODELİ", "contracts", "4"),
        ("5. MOBİL UYGULAMA VE CÜZDAN BAĞLANTISI", "mobile", "5"),
        ("6. TEST, DOĞRULAMA VE BULGULAR", "tests", "6"),
        ("7. SONUÇ VE GELECEK ÇALIŞMALAR", "conclusion", "7"),
        ("KAYNAKLAR", "references", "8"),
        ("ÖZGEÇMİŞ", "cv", "9"),
    ]
    for title, anchor, page in toc_entries:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(13.4))
        add_internal_link(p, title, anchor, size=11.5, bold=title[0].isdigit())
        r = p.add_run(" " + "." * max(4, 72 - len(title)))
        set_run_font(r, size=9)
        p.add_run("\t")
        add_internal_link(p, page, anchor, size=11.5)

    doc.add_page_break()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(28)
    r = p.add_run("TABLO LİSTESİ")
    set_run_font(r, size=12, bold=True)
    add_bookmark(p, "tables")
    for text, page in [
        ("Tablo 1. Hibrit sistem bileşenleri", "3"),
        ("Tablo 2. ISD token ve airdrop kuralları", "4"),
        ("Tablo 3. Doğrulama senaryoları", "6"),
    ]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(text + " " + "." * max(4, 73 - len(text)) + " " + page)
        set_run_font(r, size=11.5)

    doc.add_page_break()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(28)
    r = p.add_run("SİMGELER VE KISALTMALAR LİSTESİ")
    set_run_font(r, size=12, bold=True)
    add_bookmark(p, "abbreviations")
    abbreviations = [
        ("API", "Application Programming Interface"),
        ("DApp", "Decentralized Application"),
        ("ERC-20", "Ethereum üzerinde fungible token standardı"),
        ("EVM", "Ethereum Virtual Machine"),
        ("ISD", "Uzay token sembolü"),
        ("PWA", "Progressive Web Application"),
        ("RPC", "Remote Procedure Call"),
        ("TTL", "Time To Live"),
    ]
    add_simple_table(doc, ["Kısaltma", "Açıklama"], abbreviations, widths=(1700, 6300))

    body = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(body, roman=False, start=1, header_text="Redis ve Blokzincir Tabanlı Hibrit Dolandırıcılık Tespit Sistemi")

    add_heading(doc, "1. GİRİŞ", bookmark="intro")
    for text in [
        "Dijital ödeme, üyelik ve token ekonomisi işlemlerinde aynı müşteri veya cüzdan tarafından kısa zaman aralıklarında üretilen olaylar, otomatik risk değerlendirmesini zorunlu kılmaktadır. Geleneksel Web2 sistemleri bu değerlendirmeyi düşük gecikmeli bellek içi yapılarla gerçekleştirebilir; buna karşılık ödül veya token dağıtımı gibi kritik işlemlerde kuralların dışarıdan denetlenebilmesi önem kazanır.",
        "Bu projede, Web2 tarafındaki zaman pencereli risk sayaçları ile Web3 tarafındaki akıllı kontrat kuralları tek bir uygulama kapsamında ele alınmıştır. Amaç, yüksek frekanslı olayların izlenmesi ile şeffaf token dağıtımını birbirini tamamlayan katmanlar hâlinde göstermektir.",
    ]:
        add_body(doc, text)
    add_heading(doc, "1.1. Amaç ve Kapsam", level=2)
    add_bullets(doc, [
        "Müşteri bazlı olay yoğunluğunu son 24 saatlik kayan pencere içinde izlemek.",
        "Sabit arzlı, bölünemez ve yakılabilir ISD tokenını ERC-20 standardıyla modellemek.",
        "Aylık, whitelist tabanlı ve tekrar çalıştırmaya dayanıklı airdrop akışını akıllı kontratla güvence altına almak.",
        "Cüzdan bağlantısı, bakiye, transfer, airdrop uygunluğu ve işlem geçmişini tek mobil arayüzde sunmak.",
    ])
    add_heading(doc, "1.2. Çalışmanın Katkısı", level=2)
    add_body(doc, "Çalışmanın temel katkısı, yalnızca kontrat kodunun yazılması değil; kontratların Sepolia test ağında doğrulanması, hareketlerin explorer üzerinden izlenmesi ve son kullanıcının mobil cihazdan WalletConnect aracılığıyla cüzdanına bağlanabilmesidir. Böylece proje, teknik olarak test edilebilir ve sunum sırasında uygulamalı olarak gösterilebilir bir bütün oluşturmaktadır.")

    doc.add_page_break()
    add_heading(doc, "2. KURAMSAL ÇERÇEVE", bookmark="background")
    add_heading(doc, "2.1. Web2 Katmanında Kayan Zaman Penceresi", level=2)
    add_body(doc, "Dolandırıcılık tespitinde tek bir olaya bakmak çoğu zaman yeterli değildir. Aynı müşteri numarasına ait olayların belirli bir zaman aralığında yoğunlaşması, risk sinyali olarak kullanılabilir. Bu projede InMemoryFraudWindow sınıfı her müşteri için olay zaman damgalarını tutar; yeni olay geldiğinde 24 saatten eski kayıtları temizler ve kalan kayıt sayısını risk karşılığına dönüştürür.")
    add_simple_table(doc, ["Sayaç", "Risk seviyesi"], [("1", "LOW"), ("2", "MEDIUM"), ("3", "HIGH"), ("4 ve üzeri", "BLOCK")], widths=(2100, 5900))
    add_caption(doc, "Tablo 1. 24 saatlik pencere içindeki sayaç değerinin risk seviyesi karşılığı")
    add_heading(doc, "2.2. Blokzincir ve Akıllı Kontratlar", level=2)
    add_body(doc, "Blokzincir, dağıtık kayıt yapısı sayesinde işlem sonuçlarının sonradan izlenebilmesine olanak tanır. Akıllı kontratlar ise belirli koşulları programatik olarak uygular. Bu projede tokenın toplam arzı, transfer ücretinin uygulanacağı durumlar, airdrop gün kuralı ve aylık tekrar engeli doğrudan kontrat kodunda tanımlanmıştır.")
    add_heading(doc, "2.3. Mobil Web3 Deneyimi", level=2)
    add_body(doc, "Mobil cihazlarda cüzdan uygulamaları çoğu zaman tarayıcıya doğrudan sağlayıcı enjekte etmez. Bu nedenle WalletConnect kullanılarak kullanıcıya MetaMask veya Trust Wallet seçme imkânı sağlanmıştır. Böylece ana ekrana eklenebilen PWA, cüzdan uygulamasını güvenli imza için açar ve işlemden sonra uygulama akışına geri dönülür.")

    doc.add_page_break()
    add_heading(doc, "3. SİSTEM MİMARİSİ", bookmark="architecture")
    add_body(doc, "Sistem üç katman üzerinden kurgulanmıştır: Web2 risk katmanı, Web3 kontrat katmanı ve mobil kullanıcı katmanı. Web2 katmanı olay sıklığını hızlı biçimde değerlendirir. Web3 katmanı ISD token kurallarını ve dağıtım kasasını yürütür. Mobil katman ise cüzdan bağlantısı ile zincir üzerindeki durumu kullanıcıya anlaşılır biçimde sunar.")
    add_simple_table(doc, ["Katman", "Sorumluluk"], [
        ("Web2 / In-memory", "Müşteri olaylarını 24 saatlik zaman penceresinde tutma ve risk seviyesi üretme."),
        ("Web3 / Sepolia", "ISD token, transfer ücreti, airdrop takvimi, whitelist ve event kayıtları."),
        ("PWA / WalletConnect", "Cüzdan bağlama, bakiye görüntüleme, transfer ön izlemesi, airdrop durumu ve işlem geçmişi."),
    ], widths=(2200, 5800))
    add_caption(doc, "Tablo 2. Hibrit sistem bileşenleri ve sorumlulukları")
    add_heading(doc, "3.1. Veri ve İşlem Akışı", level=2)
    add_bullets(doc, [
        "Kullanıcı işlemi Web2 katmanında müşteri kimliği ile ilişkilendirilir ve aktif pencereye eklenir.",
        "Sayaç değeri risk eşiğini geçtiğinde sistem BLOCK dâhil olmak üzere ilgili risk seviyesini üretir.",
        "Token transferi veya airdrop gibi zincir üstü işlemler cüzdanın imzasıyla Sepolia ağına gönderilir.",
        "Transfer ve dağıtım event’leri mobil uygulamanın işlem geçmişinde Etherscan bağlantılarıyla gösterilir.",
    ])
    add_heading(doc, "3.2. Canlı Doğrulama Noktaları", level=2)
    add_body(doc, f"Token kontratı {TOKEN_URL} ve airdrop kasası {VAULT_URL} adreslerinde Ethereum Sepolia test ağında doğrulanmıştır. Mobil uygulama HTTPS üzerinden {LIVE_APP} adresinde yayınlanmıştır.")

    doc.add_page_break()
    add_heading(doc, "4. AKILLI KONTRAT VE TOKEN MODELİ", bookmark="contracts")
    add_heading(doc, "4.1. ISD Token Tasarımı", level=2)
    add_body(doc, "ISD Token, OpenZeppelin ERC-20, ERC20Burnable ve Ownable bileşenleriyle oluşturulmuştur. Toplam 1.000.000 ISD yalnızca kurulum anında owner hesabına üretilir. decimals değeri sıfır olduğundan token miktarları tam sayıdır. Public mint fonksiyonu bulunmadığı için ek arz üretilemez; arz yalnızca yakma işlemi ile azaltılabilir.")
    add_heading(doc, "4.2. Transfer Ücreti Kuralı", level=2)
    add_body(doc, "Müşteriler arasındaki transferlerde %10 ücret tanımlanmıştır. ISD bölünemez olduğu için ücretin küsuratsız hesaplanabilmesi amacıyla ücretli transferlerin 10’un katı olması gerekir. Admin hesabı ve airdrop kasası ücret muafiyetine sahiptir. Örneğin müşteri A’nın müşteri B’ye gönderdiği 100 ISD’nin 90 ISD’si alıcıya, 10 ISD’si ücret alıcısına gider.")
    add_heading(doc, "4.3. Airdrop Kasası", level=2)
    add_simple_table(doc, ["Kural", "Uygulama"], [
        ("Yetkilendirme", "executeMonthlyAirdrop fonksiyonu yalnızca owner tarafından çağrılabilir."),
        ("Takvim", "Dağıtım yalnızca her ayın 15’inde çalışır."),
        ("Tekrar koruması", "Aynı airdrop ayı için ikinci dağıtım reddedilir."),
        ("Bütçe", "12 ay boyunca ayda 50.000 ISD, toplamda 600.000 ISD dağıtılır."),
        ("Alıcılar", "Sadece kontratta tanımlanan benzersiz whitelist adresleri ödeme alır."),
    ], widths=(2200, 5800))
    add_caption(doc, "Tablo 3. ISD token ve airdrop kasasında uygulanan başlıca kurallar")

    doc.add_page_break()
    add_heading(doc, "5. MOBİL UYGULAMA VE CÜZDAN BAĞLANTISI", bookmark="mobile")
    add_heading(doc, "5.1. PWA Arayüzü", level=2)
    add_body(doc, "Mobil uygulama, tek sayfalı ve mobil öncelikli bir PWA olarak tasarlanmıştır. Açılış ekranında aktif ağın Sepolia olduğu görünür. Bağlantı sonrasında kullanıcı; ISD bakiyesini, Sepolia ETH bakiyesini, airdrop takvimini ve hızlı işlem seçeneklerini aynı panelde görür. PWA manifesti ve servis çalışanı sayesinde uygulama iPhone ve Android ana ekranına simge olarak eklenebilir.")
    add_heading(doc, "5.2. WalletConnect ile Cüzdan Bağlantısı", level=2)
    add_body(doc, "WalletConnect Ethereum Provider entegrasyonu, cüzdan sağlayıcısının tarayıcıda bulunmadığı mobil senaryoları destekler. Kullanıcı “Cüzdanı bağla” seçeneğine dokunduğunda MetaMask, Trust Wallet ve desteklenen diğer cüzdanlar arasından seçim yapar. İşlem imzası cüzdan uygulamasında alınır; özel anahtar veya kurtarma ifadesi uygulamaya hiç aktarılmaz.")
    add_heading(doc, "5.3. İşlem Ekranları", level=2)
    add_bullets(doc, [
        "Dashboard: ISD ve Sepolia ETH bakiyeleri, airdrop takvimi ve hızlı işlem kısayolları.",
        "Airdrop merkezi: Whitelist uygunluğu, aylık havuz ve kontratın otomatik dağıtım açıklaması.",
        "Transfer: Alıcı adresi, tam sayı ISD miktarı, %10 ücret ve alıcıya ulaşacak net miktar ön izlemesi.",
        "İşlem geçmişi: ERC-20 Transfer event’lerinden üretilen gönderim, alım ve airdrop kayıtları.",
    ])

    doc.add_page_break()
    add_heading(doc, "6. TEST, DOĞRULAMA VE BULGULAR", bookmark="tests")
    add_body(doc, "Kontrat davranışları Hardhat test ortamında senaryo bazlı olarak doğrulanmıştır. Test paketi; tokenın sabit arzını, bölünemezliğini, yakma davranışını, ücretli transferlerde net dağılımı, airdrop yetkilendirmesini, takvim kuralını ve 12 aylık toplam bütçeyi kapsar. Mevcut proje testleri 13 başarılı sonuç vermektedir.")
    add_simple_table(doc, ["Doğrulama alanı", "Beklenen sonuç"], [
        ("Token arzı", "Başlangıçta 1.000.000 ISD, public mint fonksiyonu yok."),
        ("Ücretli transfer", "100 ISD transferinde alıcı 90 ISD, ücret alıcısı 10 ISD alır."),
        ("Airdrop yetkisi", "Owner dışındaki cüzdanlar dağıtımı başlatamaz."),
        ("Airdrop günü", "Ayın 15’i dışındaki çağrılar reddedilir."),
        ("Airdrop toplamı", "12 aylık süreçte 600.000 ISD ile sınırlıdır."),
        ("Fraud penceresi", "24 saat dışına çıkan olaylar sayaçtan otomatik çıkar."),
    ], widths=(2450, 5550))
    add_caption(doc, "Tablo 4. İşlevsel doğrulama senaryoları")
    add_heading(doc, "6.1. Değerlendirme", level=2)
    add_body(doc, "Elde edilen sonuçlar, Web2 tarafının hızlı sayım ve eşik denetimi için; Web3 tarafının ise dağıtım kurallarının şeffaf ve doğrulanabilir biçimde uygulanması için uygun olduğunu göstermektedir. Mobil PWA katmanı bu iki yapıyı kullanıcı açısından erişilebilir hâle getirmiştir.")

    doc.add_page_break()
    add_heading(doc, "7. SONUÇ VE GELECEK ÇALIŞMALAR", bookmark="conclusion")
    add_body(doc, "Bu çalışmada Redis mantığını temsil eden in-memory fraud penceresi, ISD ERC-20 tokenı, aylık airdrop kasası, Sepolia doğrulaması ve WalletConnect destekli mobil PWA aynı proje çatısında birleştirilmiştir. Sistem, akademik sunumda kontrat kurallarının canlı olarak gösterilebilmesine; portföy kullanımında ise kullanıcı deneyimi, test kapsamı ve dağıtım sürecinin birlikte anlatılabilmesine imkân verir.")
    add_heading(doc, "7.1. Sınırlılıklar", level=2)
    add_bullets(doc, [
        "Web2 katmanı eğitim amaçlı in-memory simülasyondur; üretimde Redis Cluster, kalıcı loglama ve izleme gerektirir.",
        "Risk değerlendirmesi kural tabanlıdır; üretim senaryosunda işlem tutarı, cihaz, IP ve davranış sinyalleriyle genişletilmelidir.",
        "Airdrop alıcı listesi kontrat owner’ı tarafından yönetilir; merkeziyetsiz yönetişim veya Merkle-tree tabanlı claim modeli sonraki sürümde değerlendirilebilir.",
    ])
    add_heading(doc, "7.2. Gelecek Çalışmalar", level=2)
    add_body(doc, "Gelecek çalışmalarda gerçek Redis altyapısı, mesaj kuyruğu, merkeziyetsiz kimlik doğrulama, olay tabanlı bildirimler ve istatistiksel/öğrenen risk modelleri eklenebilir. Mobil uygulamada push bildirimleri, token import kolaylığı ve çoklu ağ desteği de proje kapsamını genişletecek başlıklardır.")

    doc.add_page_break()
    add_heading(doc, "KAYNAKLAR", bookmark="references")
    sources = [
        "[1] Ethereum Foundation, Ethereum Sepolia Testnet Documentation, 2026.",
        "[2] OpenZeppelin, Contracts v5: ERC-20, ERC20Burnable ve Ownable Bileşenleri, 2026.",
        "[3] Redis Ltd., Redis Documentation: In-Memory Data Structures, Expiration and Sorted Sets, 2026.",
        "[4] Nomic Foundation, Hardhat Documentation: Test ve Deployment İş Akışı, 2026.",
        "[5] WalletConnect, Ethereum Provider Documentation, 2026.",
        f"[6] ISD Token doğrulanmış Sepolia kontratı: {TOKEN_URL}.",
        f"[7] ISD Airdrop Vault doğrulanmış Sepolia kontratı: {VAULT_URL}.",
        f"[8] ISD Wallet canlı PWA: {LIVE_APP}.",
    ]
    for source in sources:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.9)
        p.paragraph_format.first_line_indent = Cm(-0.9)
        p.paragraph_format.space_after = Pt(7)
        r = p.add_run(source)
        set_run_font(r, size=11)

    doc.add_page_break()
    add_heading(doc, "ÖZGEÇMİŞ", bookmark="cv")
    for text in [
        f"{STUDENT}, {STUDENT_NO} numaralı Bandırma Onyedi Eylül Üniversitesi Bilgisayar Mühendisliği lisans öğrencisidir.",
        "Çalışma alanları; web uygulamaları, blokzincir teknolojileri, akıllı kontratlar, Web3 cüzdan entegrasyonları ve veri odaklı yazılım sistemleridir. Bu bitirme projesinde hibrit risk analizi, token ekonomisi, test otomasyonu ve mobil PWA geliştirme süreçleri üzerinde çalışmıştır.",
    ]:
        add_body(doc, text)

    doc.save(DOCX_OUT)


def register_pdf_fonts():
    regular = Path(r"C:\Windows\Fonts\times.ttf")
    bold = Path(r"C:\Windows\Fonts\timesbd.ttf")
    italic = Path(r"C:\Windows\Fonts\timesi.ttf")
    if not regular.exists():
        regular = Path(r"C:\Windows\Fonts\georgia.ttf")
        bold = Path(r"C:\Windows\Fonts\georgiab.ttf")
        italic = Path(r"C:\Windows\Fonts\georgiai.ttf")
    pdfmetrics.registerFont(TTFont("ThesisRegular", str(regular)))
    pdfmetrics.registerFont(TTFont("ThesisBold", str(bold)))
    pdfmetrics.registerFont(TTFont("ThesisItalic", str(italic)))


def roman(number):
    values = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
    result = ""
    for value, glyph in values:
        while number >= value:
            result += glyph
            number -= value
    return result


def pdf_styles():
    return {
        "cover": ParagraphStyle("cover", fontName="ThesisBold", fontSize=13, leading=18, alignment=TA_CENTER),
        "cover_title": ParagraphStyle("cover_title", fontName="ThesisBold", fontSize=12, leading=19, alignment=TA_CENTER),
        "title": ParagraphStyle("title", fontName="ThesisBold", fontSize=12, leading=16, spaceAfter=10),
        "heading": ParagraphStyle("heading", fontName="ThesisBold", fontSize=12, leading=16, spaceBefore=7, spaceAfter=7),
        "subheading": ParagraphStyle("subheading", fontName="ThesisBold", fontSize=12, leading=15, spaceBefore=6, spaceAfter=5),
        "body": ParagraphStyle("body", fontName="ThesisRegular", fontSize=11.5, leading=17, alignment=TA_JUSTIFY, firstLineIndent=1.25 * cm, spaceAfter=7),
        "body_noindent": ParagraphStyle("body_noindent", fontName="ThesisRegular", fontSize=11.5, leading=17, alignment=TA_JUSTIFY, spaceAfter=7),
        "small": ParagraphStyle("small", fontName="ThesisRegular", fontSize=10.5, leading=14, alignment=TA_LEFT, spaceAfter=5),
        "toc": ParagraphStyle("toc", fontName="ThesisRegular", fontSize=10.7, leading=16, spaceAfter=0),
        "caption": ParagraphStyle("caption", fontName="ThesisItalic", fontSize=10, leading=13, alignment=TA_CENTER, spaceBefore=3, spaceAfter=6),
    }


def footer_roman(canvas, document):
    canvas.saveState()
    canvas.setFont("ThesisRegular", 12)
    canvas.drawCentredString(A4[0] / 2, 1.0 * cm, roman(canvas.getPageNumber()))
    canvas.restoreState()


def footer_arabic(canvas, document):
    canvas.saveState()
    canvas.setFont("ThesisRegular", 12)
    canvas.drawCentredString(A4[0] / 2, 1.0 * cm, str(canvas.getPageNumber()))
    canvas.restoreState()


def build_pdf(logo):
    register_pdf_fonts()
    PDF_OUT.parent.mkdir(parents=True, exist_ok=True)
    styles = pdf_styles()
    cover_pdf = WORK_DIR / "cover.pdf"
    front_pdf = WORK_DIR / "front.pdf"
    body_pdf = WORK_DIR / "body.pdf"
    page_size = A4
    margins = dict(leftMargin=4.0 * cm, rightMargin=2.4 * cm, topMargin=1.45 * cm, bottomMargin=1.55 * cm)

    cover_story = []
    for text in ["T.C.", "BANDIRMA ONYEDİ EYLÜL ÜNİVERSİTESİ", "MÜHENDİSLİK VE DOĞA BİLİMLERİ FAKÜLTESİ"]:
        cover_story.append(Paragraph(text, styles["cover"]))
        cover_story.append(Spacer(1, 0.09 * cm))
    cover_story.extend([Spacer(1, 2.0 * cm), RLImage(str(logo), width=4.1 * cm, height=4.1 * cm), Spacer(1, 1.55 * cm), Paragraph("LİSANS BİTİRME PROJESİ", styles["cover"]), Spacer(1, 0.8 * cm), Paragraph(TITLE, styles["cover_title"]), Spacer(1, 1.45 * cm), Paragraph(STUDENT, styles["cover"]), Spacer(1, 1.75 * cm), Paragraph("Bilgisayar Mühendisliği Bölümü", styles["cover"]), Spacer(1, 2.3 * cm), Paragraph("HAZİRAN 2026", styles["cover"])])
    # Referans tezdeki gibi ikinci iç kapak, jüri/onay sayfasından önce yer alır.
    cover_story.append(PageBreak())
    for text in ["T.C.", "BANDIRMA ONYEDİ EYLÜL ÜNİVERSİTESİ", "MÜHENDİSLİK VE DOĞA BİLİMLERİ FAKÜLTESİ"]:
        cover_story.append(Paragraph(text, styles["cover"]))
        cover_story.append(Spacer(1, 0.09 * cm))
    cover_story.extend([
        Spacer(1, 1.45 * cm), RLImage(str(logo), width=3.5 * cm, height=3.5 * cm), Spacer(1, 1.2 * cm),
        Paragraph("LİSANS BİTİRME PROJESİ", styles["cover"]), Spacer(1, 0.7 * cm),
        Paragraph(TITLE, styles["cover_title"]), Spacer(1, 1.1 * cm),
        Paragraph("Hazırlayan", styles["cover"]), Spacer(1, 0.22 * cm), Paragraph(STUDENT, styles["cover"]),
        Paragraph(STUDENT_NO, styles["cover"]), Spacer(1, 0.75 * cm),
        Paragraph("Danışman", styles["cover"]), Spacer(1, 0.22 * cm), Paragraph(ADVISOR, styles["cover"]),
        Spacer(1, 0.95 * cm), Paragraph("Bilgisayar Mühendisliği Bölümü", styles["cover"]),
        Spacer(1, 1.45 * cm), Paragraph("HAZİRAN 2026", styles["cover"]),
    ])
    cover_doc = SimpleDocTemplate(str(cover_pdf), pagesize=page_size, **margins)
    cover_doc.build(cover_story)

    front_story = []
    front_story.append(Spacer(1, 1.5 * cm))
    front_story.append(Paragraph("ONAY", ParagraphStyle("approval", parent=styles["title"], alignment=TA_CENTER)))
    front_story.append(Spacer(1, 1.0 * cm))
    approval = f"{STUDENT_NO} numaralı {STUDENT} tarafından hazırlanan “{TITLE.title()}” adlı proje çalışması, 23/06/2026 tarihinde yapılan sınavla aşağıdaki jüri tarafından oybirliği ile Bandırma Onyedi Eylül Üniversitesi, Mühendislik ve Doğa Bilimleri Fakültesi, Bilgisayar Mühendisliği Bölümünde LİSANS BİTİRME PROJESİ olarak kabul edilmiştir."
    front_story.append(Paragraph(escape(approval), styles["body"]))
    approval_data = [[Paragraph("<b>Jüri Üyeleri</b>", styles["body_noindent"]), Paragraph("<b>İmza</b>", styles["body_noindent"])]]
    for person, role in [(ADVISOR, "Danışman"), ("Dr. Öğr. Üyesi Arzum KARATAŞ", "Üye"), ("Dr. Öğr. Üyesi Alpay DORUK", "Üye")]:
        approval_data.append([Paragraph(f"{escape(person)}<br/>({role})", styles["body_noindent"]), Paragraph("____________", ParagraphStyle("sign", parent=styles["body_noindent"], alignment=TA_CENTER))])
    approval_table = Table(approval_data, colWidths=[11.2 * cm, 3.4 * cm], hAlign="LEFT")
    approval_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 13), ("BOTTOMPADDING", (0, 0), (-1, -1), 13), ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.white)]))
    front_story.append(Spacer(1, 0.4 * cm))
    front_story.append(approval_table)
    front_story.append(PageBreak())
    front_story.append(Paragraph("ÖZET", styles["title"]))
    for text in [
        "Bu çalışma, finansal olayların kısa süre içinde yoğunlaşmasından doğan dolandırıcılık riskini izlemek ve belirli kurallara bağlı token dağıtımını doğrulanabilir hâle getirmek amacıyla geliştirilmiş hibrit bir Web2-Web3 sistemini sunmaktadır. Web2 katmanında müşteri bazlı hareketler 24 saatlik kayan zaman penceresinde tutulmakta; sayaç değeri LOW, MEDIUM, HIGH ve BLOCK risk seviyelerine dönüştürülmektedir.",
        "Web3 katmanında OpenZeppelin tabanlı ISD ERC-20 tokenı ve ISD Airdrop Vault akıllı kontratı geliştirilmiştir. ISD tokenın toplam arzı 1.000.000 adet ile sabitlenmiş, token bölünemez olacak şekilde decimals değeri sıfır yapılmış ve public mint fonksiyonu kapatılmıştır. Müşteriler arası transferlerde %10 protokol ücreti uygulanmakta; airdrop kasası bu ücretten muaf tutulmaktadır.",
        "Dağıtım kasası, whitelist içindeki adreslere yalnızca her ayın 15’inde, yalnızca yetkili hesap tarafından ve aynı ay ikinci kez çalıştırılamayacak biçimde 50.000 ISD dağıtır. Mobil PWA; WalletConnect üzerinden MetaMask veya Trust Wallet bağlantısı, bakiye, transfer, airdrop uygunluğu ve işlem geçmişi sunar.",
    ]:
        front_story.append(Paragraph(escape(text), styles["body"]))
    front_story.append(Paragraph("<b>Anahtar Kelimeler:</b> Redis, blokzincir, akıllı kontrat, ERC-20, airdrop, WalletConnect, PWA, dolandırıcılık tespiti.", styles["body_noindent"]))
    front_story.append(PageBreak())
    front_story.append(Paragraph("ÖNSÖZ", styles["title"]))
    for text in [
        "Bu lisans bitirme projesinin hazırlanması sürecinde bilgi ve yönlendirmeleriyle destek olan danışmanım Arş. Gör. İsmail Zeybek’e teşekkür ederim. Çalışmanın kapsamının netleştirilmesinde ve sunum niteliğinin geliştirilmesinde katkı sağlayan tüm akademik personelimize şükranlarımı sunarım.",
        "Bu proje, hızlı karar verme ihtiyacını; blokzincirin şeffaflık, değiştirilemez kayıt ve doğrulanabilir dağıtım ilkeleriyle aynı uygulamada bir araya getirme amacı taşımaktadır. Çalışmanın, güvenli Web3 arayüzleri ve hibrit risk analizi konusunda ileride yapılacak uygulamalara temel oluşturmasını dilerim.",
    ]:
        front_story.append(Paragraph(escape(text), styles["body"]))
    front_story.append(Spacer(1, 1.8 * cm))
    front_story.append(Paragraph(STUDENT, ParagraphStyle("signature", parent=styles["body_noindent"], alignment=TA_RIGHT)))
    front_story.append(PageBreak())
    front_story.append(Paragraph("İÇİNDEKİLER", styles["title"]))
    for row in [
        ("ONAY", "I"), ("ÖZET", "II"), ("ÖNSÖZ", "III"), ("İÇİNDEKİLER", "IV"), ("TABLO LİSTESİ", "V"), ("SİMGELER VE KISALTMALAR LİSTESİ", "VI"),
        ("1. GİRİŞ", "1"), ("2. KURAMSAL ÇERÇEVE", "2"), ("3. SİSTEM MİMARİSİ", "3"), ("4. AKILLI KONTRAT VE TOKEN MODELİ", "4"), ("5. MOBİL UYGULAMA VE CÜZDAN BAĞLANTISI", "5"), ("6. TEST, DOĞRULAMA VE BULGULAR", "6"), ("7. SONUÇ VE GELECEK ÇALIŞMALAR", "7"), ("KAYNAKLAR", "8"), ("ÖZGEÇMİŞ", "9"),
    ]:
        dots = "." * max(8, 82 - len(row[0]))
        front_story.append(Paragraph(f"{escape(row[0])} {dots} {row[1]}", styles["toc"]))
    front_story.append(PageBreak())
    front_story.append(Paragraph("TABLO LİSTESİ", styles["title"]))
    for line in ["Tablo 1. 24 saatlik pencere içindeki sayaç değerinin risk seviyesi karşılığı .......... 2", "Tablo 2. Hibrit sistem bileşenleri ve sorumlulukları ........................................... 3", "Tablo 3. ISD token ve airdrop kuralları .............................................................. 4", "Tablo 4. İşlevsel doğrulama senaryoları ............................................................... 6"]:
        front_story.append(Paragraph(escape(line), styles["toc"]))
    front_story.append(Spacer(1, 1.0 * cm))
    front_story.append(Paragraph("SİMGELER VE KISALTMALAR LİSTESİ", styles["title"]))
    acronym_data = [[Paragraph("<b>API</b>", styles["small"]), Paragraph("Application Programming Interface", styles["small"])], [Paragraph("<b>DApp</b>", styles["small"]), Paragraph("Decentralized Application", styles["small"])], [Paragraph("<b>ERC-20</b>", styles["small"]), Paragraph("Ethereum üzerinde fungible token standardı", styles["small"])], [Paragraph("<b>PWA</b>", styles["small"]), Paragraph("Progressive Web Application", styles["small"])], [Paragraph("<b>TTL</b>", styles["small"]), Paragraph("Time To Live", styles["small"])]]
    acronym_table = Table(acronym_data, colWidths=[3.0 * cm, 11.6 * cm], hAlign="LEFT")
    acronym_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    front_story.append(acronym_table)
    front_doc = SimpleDocTemplate(str(front_pdf), pagesize=page_size, **margins)
    front_doc.build(front_story, onFirstPage=footer_roman, onLaterPages=footer_roman)

    body_story = []
    chapters = [
        ("1. GİRİŞ", [
            ("", "Dijital ödeme, üyelik ve token ekonomisi işlemlerinde aynı müşteri veya cüzdan tarafından kısa zaman aralıklarında üretilen olaylar, otomatik risk değerlendirmesini zorunlu kılmaktadır. Geleneksel Web2 sistemleri bu değerlendirmeyi düşük gecikmeli bellek içi yapılarla gerçekleştirebilir; buna karşılık ödül veya token dağıtımı gibi kritik işlemlerde kuralların dışarıdan denetlenebilmesi önem kazanır."),
            ("", "Bu projede, Web2 tarafındaki zaman pencereli risk sayaçları ile Web3 tarafındaki akıllı kontrat kuralları tek bir uygulama kapsamında ele alınmıştır. Amaç, yüksek frekanslı olayların izlenmesi ile şeffaf token dağıtımını birbirini tamamlayan katmanlar hâlinde göstermektir."),
            ("1.1. Amaç ve Kapsam", "Müşteri olaylarını 24 saatlik zaman penceresinde izlemek; sabit arzlı ISD tokenı oluşturmak; aylık, whitelist tabanlı airdrop akışını güvence altına almak ve bütün bu işlevleri mobil cüzdan deneyimiyle görünür hâle getirmek çalışmanın temel kapsamıdır."),
            ("1.2. Çalışmanın Katkısı", "Çalışma; sözleşmelerin Sepolia test ağında doğrulanması, transfer ve dağıtım kurallarının canlı olarak gösterilebilmesi ve WalletConnect destekli PWA ile son kullanıcıya ulaşması bakımından bütünleşik bir örnek sunmaktadır."),
        ]),
        ("2. KURAMSAL ÇERÇEVE", [
            ("2.1. Web2 Katmanında Kayan Zaman Penceresi", "Dolandırıcılık tespitinde aynı müşteri numarasına ait olayların belirli bir zaman aralığında yoğunlaşması kritik bir sinyaldir. InMemoryFraudWindow sınıfı her müşteri için olay zaman damgalarını tutar; yeni olay geldiğinde 24 saatten eski kayıtları temizler ve kalan kayıt sayısını risk karşılığına dönüştürür."),
            ("2.2. Blokzincir ve Akıllı Kontratlar", "Blokzincir, işlem sonuçlarının sonradan izlenebilmesine olanak tanır. Akıllı kontratlar toplam arz, transfer ücreti, airdrop günü ve aylık tekrar engeli gibi kuralları programatik olarak uygular."),
            ("2.3. Mobil Web3 Deneyimi", "WalletConnect, cüzdan sağlayıcısının tarayıcıda doğrudan bulunmadığı mobil senaryolarda MetaMask ve Trust Wallet ile güvenli imza akışı kurar. Özel anahtar veya kurtarma ifadesi uygulamaya aktarılmaz."),
        ]),
        ("3. SİSTEM MİMARİSİ", [
            ("", "Sistem üç katman üzerinden kurgulanmıştır: Web2 risk katmanı, Web3 kontrat katmanı ve mobil kullanıcı katmanı. Web2 katmanı olay sıklığını hızlı biçimde değerlendirir. Web3 katmanı ISD token kurallarını ve dağıtım kasasını yürütür. Mobil katman ise cüzdan bağlantısı ile zincir üzerindeki durumu kullanıcıya anlaşılır biçimde sunar."),
            ("3.1. Veri ve İşlem Akışı", "Kullanıcı işlemi Web2 katmanında müşteri kimliği ile ilişkilendirilir ve aktif pencereye eklenir. Sayaç değeri risk eşiğini geçtiğinde ilgili seviye üretilir. Token transferi veya airdrop gibi zincir üstü işlemler cüzdanın imzasıyla Sepolia ağına gönderilir ve event’ler işlem geçmişine yansır."),
            ("3.2. Canlı Doğrulama Noktaları", f"Token kontratı {TOKEN_URL} ve airdrop kasası {VAULT_URL} adreslerinde Sepolia test ağında doğrulanmıştır. Mobil PWA {LIVE_APP} adresinde yayınlanmıştır."),
        ]),
        ("4. AKILLI KONTRAT VE TOKEN MODELİ", [
            ("4.1. ISD Token Tasarımı", "ISD Token, OpenZeppelin ERC-20, ERC20Burnable ve Ownable bileşenleriyle oluşturulmuştur. Toplam 1.000.000 ISD yalnızca kurulum anında owner hesabına üretilir. decimals değeri sıfır olduğundan token miktarları tam sayıdır. Public mint fonksiyonu bulunmadığı için ek arz üretilemez."),
            ("4.2. Transfer Ücreti Kuralı", "Müşteriler arasındaki transferlerde %10 ücret tanımlanmıştır. ISD bölünemez olduğu için ücretin küsuratsız hesaplanabilmesi amacıyla ücretli transferlerin 10’un katı olması gerekir. Admin hesabı ve airdrop kasası ücret muafiyetine sahiptir."),
            ("4.3. Airdrop Kasası", "Airdrop kasası yalnızca owner tarafından, her ayın 15’inde çalıştırılabilir. Aynı ay ikinci kez çağrı yapılması reddedilir. Whitelist içindeki benzersiz alıcı adresleri için 12 ay boyunca aylık 50.000 ISD dağıtılır; toplam bütçe 600.000 ISD’dir."),
        ]),
        ("5. MOBİL UYGULAMA VE CÜZDAN BAĞLANTISI", [
            ("5.1. PWA Arayüzü", "Uygulama mobil öncelikli PWA olarak tasarlanmıştır. Açılış ekranında aktif ağın Sepolia olduğu görünür. Bağlantı sonrasında kullanıcı; ISD bakiyesini, Sepolia ETH bakiyesini, airdrop takvimini ve hızlı işlem seçeneklerini aynı panelde görür."),
            ("5.2. WalletConnect ile Cüzdan Bağlantısı", "Kullanıcı “Cüzdanı bağla” seçeneğine dokunduğunda MetaMask, Trust Wallet ve desteklenen diğer cüzdanlar arasından seçim yapar. İşlem imzası cüzdan uygulamasında alınır; anahtar materyali uygulamanın erişimi dışındadır."),
            ("5.3. İşlem Ekranları", "Dashboard, airdrop merkezi, transfer ekranı ve işlem geçmişi; projenin teknik kurallarını kullanıcı tarafından izlenebilir ekranlara dönüştürmektedir. Transfer ekranında alıcıya ulaşacak net miktar ile protokol ücreti işlemi imzalamadan önce gösterilir."),
        ]),
        ("6. TEST, DOĞRULAMA VE BULGULAR", [
            ("", "Kontrat davranışları Hardhat test ortamında senaryo bazlı olarak doğrulanmıştır. Test paketi; tokenın sabit arzını, bölünemezliğini, yakma davranışını, ücretli transferlerde net dağılımı, airdrop yetkilendirmesini, takvim kuralını ve 12 aylık toplam bütçeyi kapsar. Mevcut proje testleri 13 başarılı sonuç vermektedir."),
            ("6.1. Değerlendirme", "Sonuçlar, Web2 tarafının hızlı sayım ve eşik denetimi için; Web3 tarafının ise dağıtım kurallarının şeffaf ve doğrulanabilir biçimde uygulanması için uygun olduğunu göstermektedir. Mobil PWA katmanı bu iki yapıyı kullanıcı açısından erişilebilir hâle getirmiştir."),
        ]),
        ("7. SONUÇ VE GELECEK ÇALIŞMALAR", [
            ("", "Bu çalışmada in-memory fraud penceresi, ISD ERC-20 tokenı, aylık airdrop kasası, Sepolia doğrulaması ve WalletConnect destekli mobil PWA aynı proje çatısında birleştirilmiştir. Sistem, akademik sunumda kontrat kurallarının canlı olarak gösterilebilmesine ve portföy kullanımında geliştirme sürecinin kanıtlanabilmesine imkân verir."),
            ("7.1. Gelecek Çalışmalar", "Gerçek Redis altyapısı, kalıcı loglama, olay tabanlı bildirimler, istatistiksel risk modelleri, merkeziyetsiz yönetişim ve Merkle-tree tabanlı claim yaklaşımı projenin sonraki sürümlerinde değerlendirilebilir."),
        ]),
    ]
    for chapter_index, (chapter, items) in enumerate(chapters):
        if chapter_index:
            body_story.append(PageBreak())
        body_story.append(Paragraph(chapter, styles["title"]))
        for subheading, text in items:
            if subheading:
                body_story.append(Paragraph(subheading, styles["subheading"]))
            body_story.append(Paragraph(escape(text), styles["body"]))
        if chapter.startswith("2."):
            risk_data = [[Paragraph("<b>Sayaç</b>", styles["small"]), Paragraph("<b>Risk seviyesi</b>", styles["small"])], *[[Paragraph(counter, styles["small"]), Paragraph(level, styles["small"])] for counter, level in [("1", "LOW"), ("2", "MEDIUM"), ("3", "HIGH"), ("4 ve üzeri", "BLOCK")]]]
            risk_table = Table(risk_data, colWidths=[4.0 * cm, 10.6 * cm], hAlign="LEFT")
            risk_table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6E6E6")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
            body_story.extend([risk_table, Paragraph("Tablo 1. 24 saatlik pencere içindeki sayaç değerinin risk seviyesi karşılığı", styles["caption"])])
        if chapter.startswith("6."):
            test_data = [[Paragraph("<b>Doğrulama alanı</b>", styles["small"]), Paragraph("<b>Beklenen sonuç</b>", styles["small"])], *[[Paragraph(a, styles["small"]), Paragraph(b, styles["small"])] for a, b in [("Token arzı", "Başlangıçta 1.000.000 ISD, public mint yok."), ("Ücretli transfer", "100 ISD gönderiminde alıcı 90 ISD alır."), ("Airdrop", "Owner, tarih ve tekrar kontrolleri uygulanır."), ("Fraud penceresi", "24 saat dışındaki olaylar sayaçtan çıkar.")]]]
            test_table = Table(test_data, colWidths=[4.7 * cm, 9.9 * cm], hAlign="LEFT")
            test_table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6E6E6")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
            body_story.extend([test_table, Paragraph("Tablo 4. İşlevsel doğrulama senaryoları", styles["caption"])])

    body_story.append(PageBreak())
    body_story.append(Paragraph("KAYNAKLAR", styles["title"]))
    for source in [
        "[1] Ethereum Foundation, Ethereum Sepolia Testnet Documentation, 2026.",
        "[2] OpenZeppelin, Contracts v5: ERC-20, ERC20Burnable ve Ownable Bileşenleri, 2026.",
        "[3] Redis Ltd., Redis Documentation: In-Memory Data Structures, Expiration and Sorted Sets, 2026.",
        "[4] Nomic Foundation, Hardhat Documentation: Test ve Deployment İş Akışı, 2026.",
        "[5] WalletConnect, Ethereum Provider Documentation, 2026.",
        f"[6] ISD Token doğrulanmış Sepolia kontratı: {TOKEN_URL}.",
        f"[7] ISD Airdrop Vault doğrulanmış Sepolia kontratı: {VAULT_URL}.",
        f"[8] ISD Wallet canlı PWA: {LIVE_APP}.",
    ]:
        body_story.append(Paragraph(escape(source), styles["small"]))
    body_story.append(PageBreak())
    body_story.append(Paragraph("ÖZGEÇMİŞ", styles["title"]))
    body_story.append(Paragraph(f"{STUDENT}, {STUDENT_NO} numaralı Bandırma Onyedi Eylül Üniversitesi Bilgisayar Mühendisliği lisans öğrencisidir.", styles["body"]))
    body_story.append(Paragraph("Çalışma alanları; web uygulamaları, blokzincir teknolojileri, akıllı kontratlar, Web3 cüzdan entegrasyonları ve veri odaklı yazılım sistemleridir. Bu bitirme projesinde hibrit risk analizi, token ekonomisi, test otomasyonu ve mobil PWA geliştirme süreçleri üzerinde çalışmıştır.", styles["body"]))
    body_doc = SimpleDocTemplate(str(body_pdf), pagesize=page_size, **margins)
    body_doc.build(body_story, onFirstPage=footer_arabic, onLaterPages=footer_arabic)

    writer = PdfWriter()
    for piece in (cover_pdf, front_pdf, body_pdf):
        reader = PdfReader(piece)
        for page in reader.pages:
            writer.add_page(page)
    for title, page_no in [("ONAY", 2), ("ÖZET", 3), ("ÖNSÖZ", 4), ("İÇİNDEKİLER", 5), ("1. GİRİŞ", 7), ("2. KURAMSAL ÇERÇEVE", 8), ("3. SİSTEM MİMARİSİ", 9), ("4. AKILLI KONTRAT VE TOKEN MODELİ", 10), ("5. MOBİL UYGULAMA", 11), ("6. TEST VE DOĞRULAMA", 12), ("7. SONUÇ", 13)]:
        if page_no < len(writer.pages):
            writer.add_outline_item(title, page_no)
    with PDF_OUT.open("wb") as out_file:
        writer.write(out_file)


if __name__ == "__main__":
    logo_path = extract_logo()
    build_docx(logo_path)
    build_pdf(logo_path)
    print(DOCX_OUT)
    print(PDF_OUT)
