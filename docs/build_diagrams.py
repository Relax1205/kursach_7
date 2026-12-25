"""Собирает диаграммы из исходного кода в каталог docs/diagrams/out.

PlantUML → SVG и PNG; DBML → SVG и SQL; IDEF0 → SVG через экспорт Ramus;
BPMN 2.0 → SVG через bpmn-js;
Диаграммы классов экспортируются из автономных файлов PlantUML.

Запуск из корня репозитория:  .venv\\Scripts\\python docs\\build_diagrams.py [имя ...]
Нужны Java 17+, Graphviz и plantuml.jar (каталог tools) и Node.js с @dbml/core (docs/node_modules).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
SRC = DOCS / "diagrams"
OUT = SRC / "out"
TOOLS = ROOT / "tools"


def find(pattern: str) -> Path:
    found = sorted(TOOLS.glob(pattern))
    if not found:
        sys.exit(f"Не найдено: tools/{pattern}")
    return found[0]


def wanted(stem: str, names: list[str]) -> bool:
    return not names or any(n in stem for n in names)


def main(names: list[str]) -> None:
    OUT.mkdir(exist_ok=True)
    java = find("jdk-*/bin/java.exe")
    env = {**os.environ, "GRAPHVIZ_DOT": str(find("Graphviz-*/bin/dot.exe"))}
    plantuml = TOOLS / "plantuml.jar"

    # Для приложения А используется готовая схема автора без повторной отрисовки.
    for p in sorted(SRC.glob("[0-9]*.dbml")):
        if wanted(p.stem, names):
            supplied = p.with_suffix(".svg")
            if supplied.is_file():
                (OUT / supplied.name).write_bytes(supplied.read_bytes())
                print("готово:", supplied.name)
                continue
            (OUT / "original").mkdir(exist_ok=True)
            subprocess.run(["node", str(DOCS / "tools" / "render_dbml.mjs"), str(p), str(OUT / f"{p.stem}.svg"),
                            str(OUT / f"{p.stem}.sql"), str(OUT / "original" / f"{p.stem}_export.svg")], check=True)

    sources = sorted(p for p in SRC.glob("[0-9]*.puml") if wanted(p.stem, names) and p.name != "12_database.puml")
    if sources:
        for fmt in ("svg", "png"):
            subprocess.run([str(java), "-Djava.awt.headless=true", "-jar", str(plantuml), "-charset", "UTF-8",
                            f"-t{fmt}", "-o", str(OUT), *map(str, sources)], check=True, env=env)
    for p in sources:
        if p.stem == "13_classes":
            from tools.uml_print import prepare_uml
            prepare_uml(OUT / "13_classes.svg")
        print("готово:", p.stem)

    if any(wanted(stem, names) for stem in ("04_idef0_context", "05_idef0_a0")):
        ramus = Path(os.environ.get("RAMUS_HOME", r"C:\Program Files (x86)\Ramus"))
        if not (ramus / "lib" / "ramus").is_dir():
            sys.exit("Для экспорта IDEF0 укажите папку установки Ramus в RAMUS_HOME.")
        libs = os.pathsep.join(str(ramus / "lib" / sub / "*") for sub in ("ramus", "thirdparty"))
        # Отдельный сеанс Ramus, чтобы не менять настройки открытого редактора.
        with TemporaryDirectory() as session:
            subprocess.run([str(java), f"-Duser.home={session}", "-Duser.language=ru", "-cp", libs,
                            "org.mozilla.javascript.tools.shell.Main", "-encoding", "UTF-8",
                            str(DOCS / "ramus_export.js"), str(SRC / "04_05_idef0.rsf"), str(OUT)], check=True)
        from tools.idef_numbering import number_sheets
        number_sheets(OUT)
        print("готово: Ramus IDEF0 A-0, A0")

    for p in sorted(SRC.glob("[0-9]*.bpmn")):
        stem = p.name.removesuffix(".bpmn")
        if wanted(stem, names):
            subprocess.run(["node", str(DOCS / "tools" / "render_bpmn.mjs"), str(p), str(OUT / f"{stem}.svg")],
                           check=True)

    # макеты экранов: HTML → PDF (Chrome) → SVG; вектор, без растровых снимков
    if wanted("ui", names) or not names:
        pdf = OUT / "mockups_pdf"
        subprocess.run(["node", str(DOCS / "mockups" / "render.mjs"), str(pdf)], check=True)
        subprocess.run([sys.executable, str(DOCS / "mockups" / "pdf_to_svg.py"), str(pdf), str(OUT)], check=True)


if __name__ == "__main__":
    main(sys.argv[1:])
