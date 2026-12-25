"""Оформление документа по ГОСТ 7.32-2017: стили, заголовки, рисунки, таблицы, формулы, перечисления."""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from latex2mathml.converter import convert as latex_to_mathml
from lxml import etree

FONT = "Times New Roman"
MONO = "Consolas"
MML2OMML = Path(r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL")
TEXT_WIDTH_CM = 16.5          # 21 − 3 − 1,5
A3_WIDTH_CM = 37.5            # 42 − 3 − 1,5
A3_PORTRAIT_WIDTH_CM = 25.2   # 29,7 − 3 − 1,5
LANDSCAPE_WIDTH_CM = 25.2     # 29,7 − 3 − 1,5
DIAGRAM_FONT_PT = 10.5        # основной текст схем в документе: все схемы одного «кегля», мельче — только если не помещается


def diagram_scale(svg_path: Path) -> tuple[float, float]:
    """Ширина схемы (пт) и коэффициент, при котором самый частый размер шрифта в SVG станет DIAGRAM_FONT_PT."""
    text = svg_path.read_text(encoding="utf-8")
    width = float(re.search(r'<svg[^>]*\swidth="([\d.]+)(?:px)?"', text).group(1))
    sizes = re.findall(r'font-size="([\d.]+)"', text)
    if not sizes:  # Ramus экспортирует текст контурами. Размер задают поля листа.
        return width, 1.0
    main = max(set(sizes), key=sizes.count)
    return width, DIAGRAM_FONT_PT / float(main)

_INLINE = re.compile(r"(\$[^$]+\$|`[^`]+`|\*\*[^*]+\*\*|\*[^*\s][^*]*\*)")
_UNIT = re.compile(r"(\d) (?=%|с[ ;,.)]|с$|МБ|ГБ|м²|км|тыс\.|млн|строк|столб|признак|рис\.|табл\.|источн)")


def _set_font(run, name=FONT, size=None, bold=None, italic=None):
    run.font.name = name
    rpr = run._r.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(attr), name)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


class Report:
    def __init__(self, svg_dir: Path | None = None):
        self.svg_dir = svg_dir                  # каталог собранных схем: по ним вычисляется размер рисунка
        self.doc = Document()
        self._xslt = etree.XSLT(etree.parse(str(MML2OMML)))
        self._setup_styles()
        self._setup_section(self.doc.sections[0])

    # ------------------------------------------------------------------ стили
    def _setup_styles(self):
        styles = self.doc.styles
        normal = styles["Normal"]
        normal.font.name, normal.font.size = FONT, Pt(14)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        pf = normal.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        pf.first_line_indent = Cm(1.25)
        pf.space_before = pf.space_after = Pt(0)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.widow_control = True
        for level in (1, 2, 3, 4):
            st = styles[f"Heading {level}"]
            st.font.name, st.font.size, st.font.bold, st.font.italic = FONT, Pt(14), True, False
            st.font.color.rgb = RGBColor(0, 0, 0)
            fonts = st.element.rPr.rFonts
            for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                fonts.set(qn(attr), FONT)
            for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                fonts.attrib.pop(qn(attr), None)
            hp = st.paragraph_format
            hp.first_line_indent = Cm(1.25)
            hp.left_indent = Cm(0)
            hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            hp.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            hp.space_before = Pt(0 if level == 1 else 12)
            hp.space_after = Pt(12 if level == 1 else 6)
            hp.keep_with_next = True
            hp.page_break_before = level == 1
        for name in ("toc 1", "toc 2", "toc 3", "toc 4"):
            st = styles[name] if name in styles else styles.add_style(name, 1)
            st.font.name, st.font.size = FONT, Pt(14)
            st.paragraph_format.first_line_indent = Cm(0)
            st.paragraph_format.left_indent = Cm({"toc 1": 0, "toc 2": 0.75, "toc 3": 1.5, "toc 4": 2.25}[name])
            st.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            st.paragraph_format.space_after = Pt(0)
            st.paragraph_format.space_before = Pt(0)
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def _setup_section(self, sec, landscape=False, a3=False):
        if landscape:
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width, sec.page_height = (Cm(42), Cm(29.7)) if a3 else (Cm(29.7), Cm(21))
        else:
            sec.orientation = WD_ORIENT.PORTRAIT
            sec.page_width, sec.page_height = (Cm(29.7), Cm(42)) if a3 else (Cm(21), Cm(29.7))
        sec.left_margin, sec.right_margin = Cm(3), Cm(1.5)
        sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
        sec.footer_distance = Cm(1.25)

    def page_numbers(self):
        """Номер страницы внизу по центру на всех листах, включая приложения на A3."""
        sec = self.doc.sections[0]
        sec.different_first_page_header_footer = False
        p = sec.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        run = p.add_run()
        _set_font(run, size=14)
        for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
            if kind:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), kind)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            run._r.append(el)

    def first_page_number(self, number):
        """Номер первой страницы документа. Вызывается после создания всех разделов: python-docx
        копирует свойства раздела в каждый новый, и нумерация начиналась бы заново в приложениях."""
        sect_pr = self.doc.sections[0]._sectPr
        pg = sect_pr.find(qn("w:pgNumType"))
        if pg is None:
            pg = OxmlElement("w:pgNumType")
            # порядок дочерних элементов w:sectPr задан схемой: pgNumType стоит перед cols, titlePg, docGrid
            later = ("cols", "formProt", "vAlign", "noEndnote", "titlePg", "textDirection", "bidi", "rtlGutter",
                     "docGrid", "printerSettings", "sectPrChange")
            nxt = next((el for el in sect_pr if el.tag in {qn(f"w:{t}") for t in later}), None)
            if nxt is None:
                sect_pr.append(pg)
            else:
                nxt.addprevious(pg)
        pg.set(qn("w:start"), str(number))

    # ------------------------------------------------------------------ текст
    @staticmethod
    def _typography(text):
        """Неразрывные пробелы: перед тире, между числом и единицей, после «№»."""
        text = re.sub(r" ([–—]) ", "\u00a0" + r"\1 ", text).replace("№ ", "№\u00a0")
        return _UNIT.sub("\\1\u00a0", text)

    def _runs(self, paragraph, text, size=None):
        text = self._typography(text)
        for part in _INLINE.split(text):
            if not part:
                continue
            if part.startswith("$") and part.endswith("$") and len(part) > 2:
                paragraph._p.append(self._omml(part[1:-1]))      # формула в строке текста
            elif part.startswith("`"):
                run = paragraph.add_run(part[1:-1])
                _set_font(run, MONO, size=size or 14)
            elif part.startswith("**"):
                run = paragraph.add_run(part[2:-2])
                _set_font(run, size=size, bold=True)
            elif part.startswith("*") and part.endswith("*") and len(part) > 2:
                run = paragraph.add_run(part[1:-1])
                _set_font(run, size=size, italic=True)
            else:
                run = paragraph.add_run(part)
                _set_font(run, size=size)

    def p(self, text, indent=True, align=None, size=None, keep_next=False, space_after=0):
        para = self.doc.add_paragraph()
        if not indent:
            para.paragraph_format.first_line_indent = Cm(0)
        if align is not None:                        # WD_ALIGN_PARAGRAPH.LEFT равно 0
            para.alignment = align
        if keep_next:
            para.paragraph_format.keep_with_next = True
        if space_after:
            para.paragraph_format.space_after = Pt(space_after)
        self._runs(para, text, size)
        return para

    def where(self, items):
        """Расшифровка обозначений после формулы: «где x — ...;»."""
        for i, (symbol, meaning) in enumerate(items):
            end = ";" if i < len(items) - 1 else "."
            prefix = "где " if i == 0 else ""
            para = self.doc.add_paragraph()
            para.paragraph_format.first_line_indent = Cm(0)
            para.paragraph_format.left_indent = Cm(0 if i == 0 else 1.0)
            self._runs(para, f"{prefix}")
            self._math_inline(para, symbol)
            self._runs(para, f" — {meaning}{end}")

    def bullets(self, items, marker="–"):
        for i, item in enumerate(items):
            end = ";" if i < len(items) - 1 else "."
            para = self.doc.add_paragraph()
            self._runs(para, f"{marker} {item.rstrip('.;')}{end}")

    def numbered(self, items):
        for i, item in enumerate(items, 1):
            end = ";" if i < len(items) else "."
            para = self.doc.add_paragraph()
            self._runs(para, f"{i}) {item.rstrip('.;')}{end}")

    def h1(self, text, numbered=True, in_toc=True):
        if in_toc:
            para = self.doc.add_heading(level=1)
        else:                                  # реферат стоит до содержания и в него не включается
            para = self.doc.add_paragraph()
            para.paragraph_format.page_break_before = True
            para.paragraph_format.space_after = Pt(12)
            para.paragraph_format.keep_with_next = True
        if not numbered:                       # структурный элемент: по центру, прописными
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.first_line_indent = Cm(0)
            text = text.upper()
        run = para.add_run(text)
        _set_font(run, size=14, bold=True)
        return para

    def appendix(self, letter, kind, title, new_page=False):
        """Заголовок приложения по ГОСТ 7.32: «ПРИЛОЖЕНИЕ А», ниже вид и наименование, по центру."""
        para = self.doc.add_heading(level=1)
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.page_break_before = new_page  # без нового раздела приложение начинается с новой страницы
        for i, text in enumerate((f"ПРИЛОЖЕНИЕ {letter}", f"({kind})", title)):
            if i:
                para.runs[-1].add_break()
            _set_font(para.add_run(text), size=14, bold=i != 1)
        return para

    def h2(self, text):
        para = self.doc.add_heading(level=2)
        run = para.add_run(text)
        _set_font(run, size=14, bold=True)
        return para

    def h3(self, text):
        para = self.doc.add_heading(level=3)
        _set_font(para.add_run(text), size=14, bold=True)
        return para

    def h4(self, text):
        para = self.doc.add_heading(level=4)
        _set_font(para.add_run(text), size=14, bold=True)
        return para

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ------------------------------------------------------------------ перечень сокращений
    def abbreviations(self, items, first_cm=3.6):
        """Словарные статьи в двух колонках с висячим отступом, ГОСТ 7.32, 6.14–6.15."""
        import os
        import pymupdf
        face = pymupdf.Font(fontfile=str(Path(os.environ["WINDIR"]) / "Fonts" / "times.ttf"))

        def wrap(text, width):
            lines = [""]
            for word in text.split():
                buf = (lines[-1] + " " + word).strip()
                if lines[-1] and face.text_length(buf, fontsize=14) > Cm(width).pt:
                    lines.append(word)
                else:
                    lines[-1] = buf
            return lines

        items = sorted(items, key=lambda pair: (pair[0][0].isascii(), pair[0].casefold()))
        for term, definition in items:
            left = wrap(term, first_cm - 0.18)
            right = wrap(definition, TEXT_WIDTH_CM - first_cm - 0.93)
            for i, label in enumerate(left):
                last = i == len(left)-1
                body = " ".join(right[i:]) if last else (right[i] if i < len(right) else "")
                para = self.doc.add_paragraph()
                f = para.paragraph_format
                f.alignment = WD_ALIGN_PARAGRAPH.LEFT
                f.left_indent = Cm(first_cm + 0.75)
                f.first_line_indent = Cm(-first_cm - 0.75)
                f.tab_stops.add_tab_stop(Cm(first_cm))
                f.tab_stops.add_tab_stop(Cm(first_cm + 0.75))
                f.keep_together, f.keep_with_next = True, not last
                f.line_spacing = 1.5
                separator = "–" if i == 0 else ""
                self._runs(para, label + "\t" + separator + "\t" + body, size=14)

    # ------------------------------------------------------------------ листинг
    def listing(self, caption, code):
        """Листинг: подпись над кодом, код моноширинным шрифтом в рамке, без переноса между страницами."""
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.space_before = Pt(6)
        self._runs(cap, caption)
        t = self.doc.add_table(rows=1, cols=1)
        t.autofit = False
        self._borders(t)
        cell = t.cell(0, 0)
        cell.width = Cm(TEXT_WIDTH_CM)
        cell.paragraphs[0]._p.getparent().remove(cell.paragraphs[0]._p)
        lines = code.rstrip("\n").split("\n")
        for i, line in enumerate(lines):
            para = cell.add_paragraph()
            pf = para.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            pf.space_before = pf.space_after = Pt(0)
            pf.keep_with_next = i < len(lines) - 1
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            _set_font(para.add_run(line.replace(" ", "\u00a0") or "\u00a0"), name=MONO, size=10)
        row_pr = t.rows[0]._tr.get_or_add_trPr()
        row_pr.append(OxmlElement("w:cantSplit"))
        after = self.doc.add_paragraph()
        after.paragraph_format.space_after = Pt(0)
        after.paragraph_format.line_spacing = Pt(4)
        return t

    # ------------------------------------------------------------------ формулы
    def _omml(self, latex):
        mathml = etree.fromstring(latex_to_mathml(latex))
        return self._xslt(mathml).getroot()

    def _math_inline(self, para, latex):
        para._p.append(self._omml(latex))

    def formula(self, latex, number):
        """Формула в отдельной строке по центру, номер в круглых скобках у правого поля.

        Формула и номер размещены в таблице без границ: так формула набирается в режиме отображения
        (дроби и знаки суммы полного размера), а номер остаётся на одной строке с ней.
        """
        t = self.doc.add_table(rows=1, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for cell, width in zip(t.rows[0].cells, (TEXT_WIDTH_CM - 1.5, 1.5)):
            cell.width = Cm(width)
            cell.vertical_alignment = 1                       # по центру
        math_p = t.cell(0, 0).paragraphs[0]
        math_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        math_p.paragraph_format.first_line_indent = Cm(0)
        math_p.paragraph_format.space_before = math_p.paragraph_format.space_after = Pt(4)
        omath_para = OxmlElement("m:oMathPara")
        omath_para.append(self._omml(latex))
        math_p._p.append(omath_para)
        num_p = t.cell(0, 1).paragraphs[0]
        num_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        num_p.paragraph_format.first_line_indent = Cm(0)
        _set_font(num_p.add_run(f"({number})"))
        row_pr = t.rows[0]._tr.get_or_add_trPr()
        row_pr.append(OxmlElement("w:cantSplit"))
        return t

    # ------------------------------------------------------------------ рисунки
    def svg(self, name, caption, width_cm=TEXT_WIDTH_CM, max_height_cm=23.0, *, fit_page=False):
        """Метка, которую finalize_word.ps1 заменяет векторным рисунком SVG.

        На отдельных листах fit_page позволяет использовать всю область до width_cm и max_height_cm.
        """
        if not fit_page:
            width_pt, k = diagram_scale(self.svg_dir / f"{name}.svg")
            width_cm = min(width_cm, width_pt * k / 72 * 2.54)
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.keep_with_next = True
        para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE  # только встроенное изображение
        para.paragraph_format.space_before = Pt(6)
        para.add_run(f"[[SVG:{name}|{width_cm:.2f}|{max_height_cm:.2f}]]")
        self.caption(caption)

    def image(self, path, caption, width_cm=TEXT_WIDTH_CM):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.keep_with_next = True
        para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        para.paragraph_format.space_before = Pt(6)
        para.add_run().add_picture(str(path), width=Cm(width_cm))
        self.caption(caption)

    def caption(self, text):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.space_before = Pt(6)
        para.paragraph_format.space_after = Pt(12)
        para.paragraph_format.line_spacing = 1.0
        self._runs(para, text, size=14)

    def landscape(self, on=True, a3=False):
        """Новый раздел: книжный или альбомный лист A4 или A3 (ГОСТ 7.32 допускает A3 для крупных иллюстраций)."""
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._setup_section(sec, landscape=on, a3=a3)
        return sec

    # ------------------------------------------------------------------ таблицы
    def table(self, caption, header, rows, widths_cm, size=12, align=None, *, spacing=1.5, inset=0):
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.space_before = Pt(6)
        if caption.startswith("Продолжение таблицы"):
            cap.paragraph_format.page_break_before = True
        cap.paragraph_format.line_spacing = 1.0
        self._runs(cap, caption, size=14)
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        self._borders(t)
        for col, w in zip(t.columns, widths_cm):
            col.width = Cm(w)
        align = align or ["left"] * len(header)
        for r_i, values in enumerate([header] + rows):
            row = t.rows[r_i]
            if r_i == 0:
                trpr = row._tr.get_or_add_trPr()
                hdr = OxmlElement("w:tblHeader")
                hdr.set(qn("w:val"), "true")
                trpr.append(hdr)
            cant = OxmlElement("w:cantSplit")
            row._tr.get_or_add_trPr().append(cant)
            for c_i, value in enumerate(values):
                cell = t.cell(r_i, c_i)
                cell.width = Cm(widths_cm[c_i])
                para = cell.paragraphs[0]
                pf = para.paragraph_format
                pf.first_line_indent = Cm(0)
                pf.line_spacing = spacing
                pf.space_before = pf.space_after = Pt(inset)
                if inset:
                    cell.vertical_alignment = 1
                pf.keep_with_next = (r_i == 0 or len(rows) <= 12 and r_i < len(rows))      # таблица не отрывается от заголовка и не делится без нужды
                if r_i == 0:
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    para.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
                                      "right": WD_ALIGN_PARAGRAPH.RIGHT}[align[c_i]]
                text = str(value)
                # Повторы слов в графе (6.6.7). Числа, обозначения и коды остаются целиком.
                if (r_i > 1 and c_i and header[c_i] != "Приоритет" and text == rows[r_i-2][c_i] and
                        re.fullmatch(r"[А-Яа-яЁё ]+", text)):
                    if " " not in text or (r_i > 2 and text == rows[r_i-3][c_i]):
                        text = '"'
                    else:
                        text = "То же"
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                self._runs(para, text.replace("**", ""), size=12)
        after = self.doc.add_paragraph()
        after.paragraph_format.space_after = Pt(0)
        after.paragraph_format.line_spacing = Pt(4)
        return t

    @staticmethod
    def _borders(table):
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:color"), "000000")
            borders.append(el)
        table._tbl.tblPr.append(borders)
        margins = OxmlElement("w:tblCellMar")
        for side in ("left", "right"):
            el = OxmlElement(f"w:{side}")
            el.set(qn("w:w"), "80")
            el.set(qn("w:type"), "dxa")
            margins.append(el)
        table._tbl.tblPr.append(margins)

    # ------------------------------------------------------------------ содержание
    def toc(self):
        head = self.doc.add_paragraph()                 # не стиль заголовка: в оглавление не попадает
        head.alignment = WD_ALIGN_PARAGRAPH.CENTER
        head.paragraph_format.first_line_indent = Cm(0)
        head.paragraph_format.page_break_before = True
        head.paragraph_format.space_after = Pt(12)
        _set_font(head.add_run("СОДЕРЖАНИЕ"), size=14, bold=True)
        para = self.doc.add_paragraph()
        para.paragraph_format.first_line_indent = Cm(0)
        run = para.add_run()
        for kind, text in (("begin", None), (None, 'TOC \\o "1-4" \\h \\z \\u'), ("separate", None)):
            if kind:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), kind)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            run._r.append(el)
        para.add_run("Содержание обновляется при сборке документа")
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        para.add_run()._r.append(end)

    def save(self, path):
        props = self.doc.core_properties
        props.author = props.last_modified_by = ""
        self.doc.save(path)
