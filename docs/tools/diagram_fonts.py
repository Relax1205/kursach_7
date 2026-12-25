"""Кегль текста схем в отчёте: размер, с которым каждая схема окажется на странице.

Запуск: python docs/tools/diagram_fonts.py [журнал finalize_word.ps1]
Без журнала размер считается по пределам листа; с журналом (строки «inserted имя: W x H cm») — по
фактической ширине, которую Word отвёл рисунку.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "diagrams" / "out"
PORTRAIT = (16.5, 23.0)                # все схемы на книжных листах A4
PLACE = {"12_database": (25.2, 33.0), "13_classes_models": (16.5, 24.0), "13_classes_services": (16.5, 24.0)}
TARGET = 10.5


def sizes(svg: str):
    w = float(re.search(r'<svg[^>]*\swidth="([\d.]+)px"', svg).group(1))
    h = float(re.search(r'<svg[^>]*\sheight="([\d.]+)px"', svg).group(1))
    fonts = Counter(float(x) for x in re.findall(r'font-size="([\d.]+)"', svg))
    return w, h, fonts


def main():
    actual = {}
    if len(sys.argv) > 1:
        for m in re.finditer(r"inserted (\S+): ([\d,]+) x ([\d,]+) cm", Path(sys.argv[1]).read_text("utf-8", "ignore")):
            actual[m.group(1)] = float(m.group(2).replace(",", "."))
    for svg in sorted(OUT.glob("*.svg")):
        w, h, fonts = sizes(svg.read_text(encoding="utf-8"))
        main_px = fonts.most_common(1)[0][0]
        small_px = min(fonts)
        if svg.stem in actual:
            k = actual[svg.stem] / 2.54 * 72 / w
        else:
            lw, lh = PLACE.get(svg.stem, PORTRAIT)
            k = min(TARGET / main_px, lw / 2.54 * 72 / w, lh / 2.54 * 72 / h)
        flag = "  <-- мелко" if main_px * k < 8 else ""
        print(f"{svg.stem:26} основной {main_px * k:4.1f} pt, мельчайший {small_px * k:4.1f} pt{flag}")


if __name__ == "__main__":
    main()
