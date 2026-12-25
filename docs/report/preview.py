"""Листы предпросмотра PDF: по 6 страниц на изображение, для проверки вёрстки.

Запуск: .venv\\Scripts\\python docs\\report\\preview.py [первая_страница последняя_страница]
"""
from __future__ import annotations

import sys
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent
PDF = HERE / "build" / "report_final.pdf"
OUT = HERE / "build" / "preview"


def main(first: int, last: int, per_sheet: int = 6, zoom: float = 0.9) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    last = min(last, doc.page_count)
    pages = list(range(first - 1, last))
    for s in range(0, len(pages), per_sheet):
        chunk = pages[s:s + per_sheet]
        pix = [doc[i].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)) for i in chunk]
        w = max(p.width for p in pix)
        h = max(p.height for p in pix)
        cols = 3
        rows = (len(pix) + cols - 1) // cols
        sheet = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, cols * w + (cols + 1) * 10, rows * h + (rows + 1) * 10), 0)
        sheet.clear_with(200)
        for k, p in enumerate(pix):
            x = 10 + (k % cols) * (w + 10)
            y = 10 + (k // cols) * (h + 10)
            p.set_origin(x, y)
            sheet.copy(p, p.irect)
        name = OUT / f"pages_{chunk[0] + 1:02d}-{chunk[-1] + 1:02d}.png"
        sheet.save(name)
        print(name.name)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(int(a[0]) if a else 1, int(a[1]) if len(a) > 1 else 999)
