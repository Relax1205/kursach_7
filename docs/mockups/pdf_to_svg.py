"""PDF макетов → SVG (вектор, текст кривыми): Word вставляет такой рисунок без замены шрифтов.

Запуск: python docs/mockups/pdf_to_svg.py pdf_dir svg_dir
В SVG добавляется пустой текст с кеглем исходного текста: по нему docs/tools/diagram_fonts.py
считает размер текста на странице.
"""
import re
import sys
from pathlib import Path

import pymupdf

FONT_PX = 13                                    # основной кегль в mockups.html

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
for pdf in sorted(src.glob("*.pdf")):
    page = pymupdf.open(pdf)[0]
    svg = page.get_svg_image(text_as_path=True)
    w, h = page.rect.width, page.rect.height            # pt; 1 px в Chrome = 0,75 pt
    svg = re.sub(r'<svg([^>]*?)width="[^"]*" height="[^"]*"',
                 lambda m: f'<svg{m.group(1)}width="{w:.0f}px" height="{h:.0f}px"', svg, count=1)
    svg = svg.replace("</svg>", f'<text font-size="{FONT_PX * 0.75:.2f}" fill="none"></text></svg>')
    (dst / f"{pdf.stem}.svg").write_text(svg, encoding="utf-8")
    print("готово:", pdf.stem)
