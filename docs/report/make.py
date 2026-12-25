"""Полная сборка отчёта: схемы → контрольный пример → DOCX → вставка SVG и экспорт в PDF через Word → копирование результата.

Запуск из корня репозитория: .venv\\Scripts\\python docs\\report\\make.py [--skip-diagrams] [--refresh-example] [--with-materials]
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BUILD = HERE / "build"
RESULT = ROOT / "Отчёт_А4"
NAME = "Курсовая_работа_Дицель_НС"


def run(*args, **kw):
    print(">", " ".join(str(a) for a in args))
    subprocess.run([str(a) for a in args], check=True, **kw)


def main(argv: list[str]) -> None:
    py = sys.executable
    if "--skip-diagrams" not in argv:
        run(py, ROOT / "docs" / "build_diagrams.py")
    if "--refresh-example" in argv:
        run(py, ROOT / "docs" / "model" / "control_example.py")   # контрольный пример
    BUILD.mkdir(exist_ok=True)
    run(py, HERE / "build_report.py")
    run("powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", HERE / "finalize_word.ps1",
        "-InputDocx", BUILD / "report.docx", "-OutputDocx", BUILD / "report_final.docx",
        "-OutputPdf", BUILD / "report_final.pdf", "-SvgDir", ROOT / "docs" / "diagrams" / "out")
    RESULT.mkdir(exist_ok=True)
    shutil.copy2(BUILD / "report_final.docx", RESULT / f"{NAME}.docx")
    shutil.copy2(BUILD / "report_final.pdf", RESULT / "ПКСП_КР_090304_ИКБО-11-23_ДицельНС.pdf")
    shutil.copy2(ROOT / "docs" / "diagrams" / "out" / "06_bpmn_alert.svg", RESULT / "Рисунок_11_BPMN.svg")
    shutil.copy2(ROOT / "docs" / "diagrams" / "out" / "12_database.svg", RESULT / "Рисунок_А1_БД.svg")
    shutil.copy2(ROOT / "docs" / "diagrams" / "out" / "13_classes.svg", RESULT / "Рисунок_16_Классы.svg")
    if "--with-materials" in argv:
        export_schemes()
    print("готово:", RESULT)


def export_schemes() -> None:
    schemes = RESULT / "Схемы"
    schemes.mkdir(exist_ok=True)
    current = {svg.name: svg for svg in (ROOT / "docs" / "diagrams" / "out").glob("*.svg")}
    for old in schemes.glob("*.svg"):              # схемы прежней нумерации не должны оставаться рядом с отчётом
        if old.name not in current:
            old.unlink()
    for name, svg in current.items():
        shutil.copy2(svg, schemes / name)
    sources = schemes / "Исходники"                 # редактируемые исходники схем передаются вместе с отчётом
    sources.mkdir(exist_ok=True)
    diagrams = ROOT / "docs" / "diagrams"
    for src in [*diagrams.glob("[0-9]*.*"), diagrams / "_style.puml", *(diagrams / "out").glob("*.sql")]:
        if src.name not in {"12_database.puml","06_bpmn_alert.bpmn.json"}:
            shutil.copy2(src, sources / src.name)
    shutil.copy2(ROOT / "docs" / "mockups" / "mockups.html", sources / "mockups.html")
    for module in ("render_dbml.mjs", "dbml_report_layout.mjs", "dbml_split.mjs", "idef_numbering.py"):
        shutil.copy2(ROOT / "docs" / "tools" / module, sources / module)
    shutil.copytree(ROOT / "docs" / "tools" / "sqltoerdiagram", sources / "sqltoerdiagram", dirs_exist_ok=True)
    shutil.copy2(diagrams / "out" / "original" / "12_database_export.svg", sources / "12_database_export.svg")
    dependencies = {}
    for package in ("@dbml/core", "@softwaretechnik/dbml-renderer"):
        manifest = ROOT / "docs" / "node_modules" / package / "package.json"
        dependencies[package] = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    (sources / "package.json").write_text(
        json.dumps({"private": True, "dependencies": dependencies}, indent=2) + "\n",
        encoding="utf-8",
    )
    # В архиве каждый рисунок открывается отдельно, в том числе в веб-редакторе PlantUML.
    style = (diagrams / "_style.puml").read_text(encoding="utf-8")
    files = sorted(p for p in diagrams.glob("[0-9]*.puml") if p.name != "12_database.puml")
    with ZipFile(schemes / f"PlantUML_{len(files)}_схем.zip", "w", ZIP_DEFLATED) as archive:
        for src in files:
            code = src.read_text(encoding="utf-8").replace("!include _style.puml", style)
            archive.writestr(src.name, code)


if __name__ == "__main__":
    main(sys.argv[1:])
