"""Собирает отчёт в DOCX; рисунки-схемы SVG вставляет finalize_word.ps1 (через Word). Запуск — docs/report/make.py."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content  # noqa: E402
from docx_kit import Report  # noqa: E402
from sources import Citations  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "build" / "report.docx"

TITLE = "Проектирование веб-сервиса полуавтоматизированного учёта лицензий программного обеспечения"
TITLE_PAGES = 2               # два листа форм кафедры перед содержанием


class Numbering:
    """Сквозная нумерация: номер рисунка, таблицы или формулы известен до места вставки."""

    def __init__(self, keys: list[str]):
        self.keys = keys

    def __call__(self, key: str) -> int:
        return self.keys.index(key) + 1


FIGURES = Numbering(["asis", "use_cases", "c4_context", "c4", "deployment", "idef0_ctx", "idef0_a0", "idef0_a3",
                     "report", "seq_report", "seq_recognition", "compliance", "bpmn", "states", "ui_alerts",
                     "ui_recognition", "ui_position", "classes"])
APPENDIX_FIGURES = 1          # модель данных целиком на альбомном листе A4 (приложение А)
TABLES = Numbering(["entities", "stakeholders", "metrics", "views", "compare", "req", "nfr", "dbms", "api", "decisions",
                    "stack"])
APPENDIX_TABLES = 3           # таблицы Б.1–Б.3 контрольного примера
FORMULAS = Numbering([])          # формул в работе нет


def main():
    example = json.loads((ROOT / "docs" / "control_example.json").read_text(encoding="utf-8"))
    r = Report(svg_dir=ROOT / "docs" / "diagrams" / "out")
    r.page_numbers()
    cite = Citations()
    ctx = content.Context(r=r, cite=cite, fig=FIGURES, tab=TABLES, eq=FORMULAS, ex=example, root=ROOT,
                          title_pages=0, appendix_figures=APPENDIX_FIGURES,
                          appendix_tables=APPENDIX_TABLES)

    r.doc.core_properties.title = TITLE
    content.front(ctx)
    content.introduction(ctx)
    content.chapter1(ctx)
    content.chapter2(ctx)
    content.chapter3(ctx)
    content.chapter4(ctx)
    content.conclusion(ctx)

    r.h1("Список использованных источников", numbered=False)
    for i, text in enumerate(cite.listing(), 1):
        text = text.replace(" : ", "\u00a0: ").replace("обращения\u00a0", "обращения ")
        url = re.search(r"https?://\S+", text)
        para = r.p(f"{i}.\u00a0{text[:url.start()] if url else text}", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        if url:
            # В адресе назначения нет символов переноса. На странице Word
            # может переносить длинную ссылку между сегментами пути.
            target = url.group()
            link = OxmlElement("w:hyperlink")
            link.set(qn("r:id"), para.part.relate_to(target, RT.HYPERLINK, is_external=True))
            protocol, address = target.split("://", 1)
            display = re.sub(r"(?<=[/_.])(?=\w)", "\u200b", address)
            r._runs(para, protocol + "://" + display)
            link.append(para.runs[-1]._r)
            para._p.append(link)
            r._runs(para, text[url.end():])
        para.paragraph_format.keep_together = True
        para.paragraph_format.first_line_indent = Cm(1.25)

    content.appendices(ctx)

    for para in r.doc.paragraphs:                 # число источников известно только в конце
        for run in para.runs:
            if "##SOURCES##" in run.text:
                run.text = run.text.replace("##SOURCES##", str(len(cite.order)))
    # титульный лист и задание: страницы 1 и 2, содержание начинается со страницы 3
    r.first_page_number(TITLE_PAGES + 1)
    from forms import insert_forms
    insert_forms(r.doc, ROOT, TITLE)
    r.save(OUT)
    print(f"сохранено: {OUT.name}; рисунков {len(FIGURES.keys)}, таблиц {len(TABLES.keys)}, "
          f"формул {len(FORMULAS.keys)}, источников {len(cite.order)}")


if __name__ == "__main__":
    main()
