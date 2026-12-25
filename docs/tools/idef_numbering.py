"""Оформление листов IDEF0 при экспорте из Ramus."""
from copy import deepcopy
from pathlib import Path
from lxml import etree as ET


def number_child_sheet(file: Path, sheet: str, boxes: int) -> None:
    """Лист декомпозиции A1–A4: номера блоков A31 ... выводятся одной цифрой, как на листе A0."""
    root = ET.parse(str(file)).getroot()
    if root.get("data-node"):
        return
    paths = root.findall(".//{*}path")
    # Подпись «A3n»: контур буквы A из двух частей, затем цифра узла и цифра блока.
    numbers = [x for x in paths if x.get("d", "").startswith("M111.9844 12.6738 L115.8281")]
    footers = [x for x in paths if x.get("d", "").startswith("M53.9844 26 L58.1094")]
    if len(footers) != 1 or len(numbers) != boxes:
        raise ValueError(f"{file.name}: изменился формат экспорта Ramus. Проверьте нумерацию листов.")
    root.set("data-node", sheet)
    footers[0].set("aria-label", "Ветка: " + sheet)
    for n, x in enumerate(numbers, 1):
        x.set("d", "M" + x.get("d").split("M")[-1])
        x.set("transform", x.get("transform") + " translate(0,-2)")
        x.set("aria-label", str(n))
    file.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))


def number_sheets(directory: Path) -> None:
    for child in sorted(directory.glob("06_idef0_a[1-4].svg")):
        number_child_sheet(child, "A" + child.stem[-1], 3)
    for name, context in (("04_idef0_context", True), ("05_idef0_a0", False)):
        file = directory / (name + ".svg")
        root = ET.parse(str(file)).getroot()
        if root.get("data-node"):
            continue
        paths = root.findall(".//{*}path")
        # Ramus выводит все подписи контурами. Узнаём надписи A0 ... A4
        # по очертаниям первой буквы, сохраняем исходное начертание цифр.
        prefix = ("M312.9688 17.2002 L318.2031",) if context else (
            "M99.9844 12.6738 L103.8281", "M104.9844 12.6738 L108.8281")
        numbers = [x for x in paths if x.get("d", "").startswith(prefix)]
        footers = [x for x in paths if x.get("d", "").startswith("M53.9844 26 L58.1094")]
        if len(footers) != 1 or len(numbers) != (1 if context else 4):
            raise ValueError(f"{name}: изменился формат экспорта Ramus. Проверьте нумерацию листов.")
        sheet = "A-0" if context else "A0"
        root.set("data-node", sheet)
        footer = footers[0]
        footer.set("aria-label", "Ветка: " + sheet)
        if context:
            # В нижней рамке добавить дефис между A и 0.
            parts = footer.get("d").split("M", 3)
            zero = deepcopy(footer)
            zero.attrib.pop("aria-label")
            zero.set("d", "M" + parts[3])
            zero.set("transform", footer.get("transform") + " translate(5,0)")
            footer.set("d", "M".join(parts[:3]) + " M64.7 21.45 h4.05 v1.3 h-4.05 Z")
            footer.addnext(zero)

            # Оставить штатную метку Ramus A0 внутри рамки с небольшим отступом.
            block = numbers[0]
            block.set("aria-label", "A0")
            block.set("transform", block.get("transform") + " translate(0,-2)")
        else:
            for n, x in enumerate(numbers, 1):
                x.set("d", "M" + x.get("d").split("M", 3)[3])
                x.set("transform", x.get("transform") + " translate(0,-2)")
                x.set("aria-label", str(n))
        file.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
