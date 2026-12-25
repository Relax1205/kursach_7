"""Редактируемые бланки курсовой по образцу V3_1. Координаты в пунктах A4."""
from copy import deepcopy
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH as A, WD_TAB_ALIGNMENT as Tab
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

LOGO = Path(__file__).parent / "assets" / "mirea.jpg"
LEFT = Cm(2).pt
STUDENT = "Дицель Никита Сергеевич"
GROUP = "ИКБО-11-23"
SUPERVISOR = "Иванов Владимир Владимирович, доцент"


def add(p, text, size=12, bold=False, under=False, italic=False):
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.bold, r.underline, r.italic = bold, under, italic
    return r


def insert_forms(doc, root, title):
    first = doc._element.body[0]
    for num in (1, 2):
        _sheet(doc, first, num, title)


def _sheet(doc, first, num, title):
    # Фиксируем базовые линии и табуляцию подписей, чтобы всё оставалось текстом Word.
    bottom = 45.2

    def line(y, text="", size=12, align=A.CENTER, bold=False, italic=False,
             x=None, height=None, tabs=(), count=1, hanging=0):
        nonlocal bottom
        h = height or (size + 1.6)
        end = y + size * .23
        p = doc.add_paragraph()
        f = p.paragraph_format
        f.space_before = Pt(max(0, end - h - bottom))
        f.space_after = Pt(0)
        f.line_spacing = Pt(h)
        f.left_indent = Pt((x - LEFT if x is not None else 0) + hanging)
        f.first_line_indent = Pt(-hanging)
        f.widow_control = False
        p.alignment = A.LEFT if x is not None else align
        for pos, tab in tabs:
            f.tab_stops.add_tab_stop(Pt(pos-LEFT), tab)
        if text:
            add(p, text, size, bold=bold, italic=italic)
        # Размер знака абзаца влияет на последнюю строку при смешанном кегле.
        props = OxmlElement("w:rPr")
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size*2)))
        props.append(sz)
        p._p.get_or_add_pPr().append(props)
        first.addprevious(p._p)
        bottom = max(bottom, end - h) + count*h
        return p

    def pair(y, label, value, col=150.1, count=1, bold=False):
        p = line(y, align=A.LEFT, tabs=[(col-5.5, Tab.RIGHT), (col, Tab.LEFT)],
                 count=count, hanging=col-LEFT if count>1 else 0)
        add(p, "\t"+label, bold=bold)
        add(p, "\t")
        add(p, value, under=True)

    def degrees(y, step):
        pair(y, "по дисциплине:", "Проектирование клиент-серверных приложений")
        pair(y+step, "по профилю:", "Разработка программных продуктов и проектирование информационных систем")
        pair(y+step*2, "направления профессиональной подготовки:", "Программная инженерия (09.03.04)", 312.1)

    h = line(131.5, size=1, height=86.5)
    h.paragraph_format.line_spacing = 1.0
    logo = h.add_run()
    logo.font.size = Pt(1)
    logo.add_picture(str(LOGO), width=Pt(78.7), height=Pt(86.35))
    bottom = 132.1
    line(149.6, "МИНОБРНАУКИ РОССИИ")
    line(171.1, "Федеральное государственное бюджетное образовательное учреждение высшего образования")
    line(190.7, "«МИРЭА – Российский технологический университет»", bold=True)
    uni = line(210.4, "РТУ МИРЭА", 16, bold=True)
    border = OxmlElement("w:pBdr")
    rule = OxmlElement("w:bottom")
    for k,v in [("val","double"), ("sz","11"), ("space","2"), ("color","000000")]:
        rule.set(qn("w:"+k),v)
    border.append(rule)
    uni._p.get_or_add_pPr().insert(0,border)
    bottom += 6.2  # двойная линия и отступ от шапки в Word
    line(233.4 if num==1 else 233, "Институт информационных технологий (ИТ)", bold=True)
    line(251.7 if num==1 else 250.7,
         "Базовая кафедра № 231 – информационных процессов и систем (№231 ИПиС)", bold=True)

    if num == 1:
        line(324.7, "КУРСОВАЯ РАБОТА", 14, bold=True)
        degrees(342.9, 18.25)
        pair(415.9, "Тема:", title, count=2)
        pair(493.9, "Студент:", STUDENT)
        pair(512.1, "Группа:", GROUP)
        for y, status, name, role in [(548.6,"представлена","Н.С. Дицель","студента"),
                                      (580.9,"допущена","В.В. Иванов","руководителя")]:
            p = line(y, align=A.LEFT, tabs=[(221,Tab.RIGHT),(266,Tab.LEFT),(331,Tab.LEFT),
                                          (437,Tab.LEFT),(446.5,Tab.LEFT)])
            add(p, f"\tРабота {status} к защите:\t")
            add(p, "__.__.2026", under=True)
            add(p, "/\t")
            add(p, "\t", under=True)
            add(p, "/\t")
            add(p, name, under=True)
            add(p, "/")
            line(y+14.9, f"\t(дата)\t(подпись и фамилия и. о. {role})", 8,
                 A.LEFT, italic=True, tabs=[(275,Tab.CENTER),(446,Tab.CENTER)])
        pair(631.4, "Руководитель:", SUPERVISOR, 226.6)
        for y in (667.9,704.4):
            p = line(y,x=88.5,tabs=[(266,Tab.LEFT),(277.5,Tab.LEFT),(560.5,Tab.LEFT)])
            add(p, "\t", under=True)
            add(p, "/\t")
            add(p, "\t", under=True)
            add(p, "/")
            line(y+18.2, "(подпись, дата, ф.и.о., должность, звание, уч. степень преподавателя, принявшего защиту)",
                 8, italic=True)
        line(777.4, "Москва 2026 г.")
    else:
        line(275.3, "УТВЕРЖДАЮ", 14, x=414.1)
        line(293.0, "Заведующий кафедрой БК №231", 14, x=361.8)
        line(310.7, "П.П. Стариков", 14, x=477.8)
        line(328.4, "«___» __________ ____ г.", 14, x=354.2)
        line(353, "ЗАДАНИЕ", 14, bold=True)
        line(370.7, "на выполнение курсовой работы", 14, bold=True)
        degrees(388.4, 17.7)
        pair(441.5, "Студент:", STUDENT)
        pair(459.7, "Группа:", GROUP)
        pair(478, "Срок представления к защите:", "__.__.____", 232.7)
        pair(495.7, "Руководитель:", SUPERVISOR)
        topic = title.replace("программного обеспечения", "программного\u00a0обеспечения")
        pair(513.4, "Тема:", f"«{topic}»", 99.2, count=2, bold=True)
        line(550.2, "Исходные данные:", x=64, bold=True)

        def assignment_block(y, rows, text):
            # В форме кафедры каждый блок является единым подчёркнутым абзацем.
            p = line(y, size=11, x=59.5, height=12.2, count=rows)
            p.alignment = A.JUSTIFY
            p.paragraph_format.right_indent = Pt(2.8)
            add(p, text, size=11, under=True)

        assignment_block(567.9, 6, (
            "используемый стек технологий и языков программирования: неограниченный с упором на клиент-серверное "
            "исполнение, текстовый редактор на выбор (выходной формат .pdf), инструмент создания диаграмм и схем "
            "в различных нотациях в концепции diagram-as-code: PlantUML, Mermaid, D2, dbdiagram и др; используемые "
            "нотации, их версии и стандарты: UML 2.5, ER, IDEFX, BPMN 2.0, DFD; нормативная документация: "
            "инструкция по организации и проведению курсового проектирования СМКО МИРЭА 7.5.1/04.И.05-18, "
            "ГОСТ Р 51189, ГОСТ 19й серии, ГОСТ Р 57100-2016/ISO/IEC/IEEE 42010:2011."
        ))
        line(646.6, "Перечень вопросов, подлежащих разработке, и обязательного графического материала:",
             x=64.9, bold=True)
        assignment_block(664.3, 5, (
            "1.\u00a0Провести анализ предметной области учёта лицензий программного обеспечения. "
            "2.\u00a0Обосновать требуемую глубину проектирования, достаточную для корректной реализации MVP. "
            "3.\u00a0Описать контекст будущей архитектуры программы с указанием функционального назначения и целей разработки. "
            "4.\u00a0Разработать верхнеуровневый дизайн (HLD) и проект описания архитектуры. "
            "5.\u00a0Подготовить отчёт по выполненной курсовой работе."
        ))
        for y, action, name in [(730.8, "выдал", "В.В. Иванов"), (748.5,"получил", "Н.С. Дицель")]:
            p = line(y, align=A.LEFT, tabs=[(182,Tab.RIGHT),(195,Tab.LEFT),(266,Tab.LEFT),
                                          (409,Tab.RIGHT),(434,Tab.LEFT)])
            add(p, f"\tЗадание на КР {action}:\t")
            add(p, "\t", under=True)
            add(p, f"/\t{name}/\t")
            add(p, "«___» ___________", under=True)
            add(p, " г.")
        line(766.2, "Москва 2026 г.")

    p = line(bottom+1, size=1, height=1)
    sec = deepcopy(doc.sections[-1]._sectPr)
    for elem in sec.xpath("./w:headerReference|./w:footerReference|./w:pgNumType|./w:titlePg"):
        sec.remove(elem)
    # Обе формы учитываются в общем числе страниц, первый видимый номер — 3.
    margins = sec.find(qn("w:pgMar"))
    for side, cm in (("top",1.595),("bottom",1.5),("left",2),("right",1)):
        margins.set(qn("w:"+side), str(Cm(cm).twips))
    p._p.get_or_add_pPr().append(sec)
