"""Список использованных источников. ГОСТ 7.32-2017, раздел 6.16 и приложения Д, Е. Номер присваивается при первой ссылке в тексте."""
from __future__ import annotations

ACCESS = "(дата обращения 10.12.2026)"

SOURCES = {
    "gk4": "Гражданский кодекс Российской Федерации (часть четвертая) : Федер. закон от 18.12.2006 "
           "№ 230-ФЗ. — URL: https://www.consultant.ru/document/cons_doc_LAW_64629/ " + ACCESS + ".",
    "gost": "ГОСТ Р 59709—2022 Защита информации. Управление компьютерными инцидентами. Термины и определения. — Москва : Российский институт стандартизации, 2022.",
    "pgpolicy": "Versioning Policy / PostgreSQL Global Development Group. — URL: https://www.postgresql.org/support/versioning/ " + ACCESS + ".",
    "iso19770": "ISO/IEC 19770-1:2017 Information technology — IT asset management — Part 1: IT asset "
                "management systems — Requirements. — Geneva : ISO, 2017. — URL: "
                "https://www.iso.org/standard/68531.html " + ACCESS + ".",
    "bdu": "Банк данных угроз безопасности информации / ФСТЭК России. — URL: https://bdu.fstec.ru "
           + ACCESS + ".",
    "glpi_lic": "Licenses // GLPI User Documentation. — URL: https://glpi-user-documentation.readthedocs.io/"
                "fr/latest/modules/management/licenses.html " + ACCESS + ".",
    "ocs": "OCS Inventory Documentation. — URL: https://wiki.ocsinventory-ng.org/ "
           + ACCESS + ".",
    "snipe": "What is Snipe-IT? // Snipe-IT Documentation. — URL: https://snipe-it.readme.io/docs/introduction "
             + ACCESS + ".",
    "strike": "Software License Auditing // 10-Strike Network Inventory Explorer. — URL: "
              "https://www.10-strike.com/networkinventoryexplorer/help/license-audit.shtml " + ACCESS + ".",
    "uninstall": "Windows Installer Properties for the Uninstall Registry Key // Microsoft Learn. — URL: https://learn.microsoft.com/"
                 "windows/win32/msi/uninstall-registry-key " + ACCESS + ".",
    "manning": "Маннинг К. Д., Рагхаван П., Шютце Х. Введение в информационный поиск / "
               "пер. с англ. Д. А. Клюшина. — Москва : Вильямс, 2011. — 520 с.",
    "idef0": "Р 50.1.028—2001 Информационные технологии поддержки жизненного цикла продукции. "
             "Методология функционального моделирования. — Москва : ИПК Издательство стандартов, 2001.",
    "bpmn": "Business Process Model and Notation (BPMN). Version 2.0.2 / Object Management Group. — 2014. — "
            "URL: https://www.omg.org/spec/BPMN/2.0.2/ " + ACCESS + ".",
    "c4": f"Brown S. The C4 model for visualising software architecture. — URL: https://c4model.com/ {ACCESS}.",
    "sqlite": "Appropriate Uses For SQLite // SQLite Documentation. — URL: https://www.sqlite.org/whentouse.html "
              + ACCESS + ".",
    "mysql": "Data Types // MySQL 8.4 Reference Manual. — URL: https://dev.mysql.com/doc/refman/8.4/en/data-types.html "
             + ACCESS + ".",
    "pg_arrays": "Array Functions and Operators // PostgreSQL 16 Documentation. — URL: "
                 "https://www.postgresql.org/docs/16/functions-array.html " + ACCESS + ".",
    "pg_lock": "Explicit Locking // PostgreSQL 16 Documentation. — URL: "
               "https://www.postgresql.org/docs/16/explicit-locking.html " + ACCESS + ".",
    "postgrespro": "Postgres Pro Standard // Postgres Professional. — URL: "
                   "https://postgrespro.ru/products/postgrespro/standard " + ACCESS + ".",
    "django": "FAQ: General // Django documentation. Version 5.2 / Django Software Foundation. — URL: "
              "https://docs.djangoproject.com/en/5.2/faq/general/ " + ACCESS + ".",
}


class Citations:
    def __init__(self):
        self.order: list[str] = []

    def __call__(self, *keys: str) -> str:
        numbers = []
        for key in keys:
            if key not in SOURCES:
                raise KeyError(key)
            if key not in self.order:
                self.order.append(key)
            numbers.append(self.order.index(key) + 1)
        # три и более подряд идущих номера записываются диапазоном: [2–5]
        parts, run = [], []
        for n in sorted(set(numbers)) + [None]:
            if run and (n is None or n != run[-1] + 1):
                parts.append(f"{run[0]}–{run[-1]}" if len(run) > 2 else ", ".join(map(str, run)))
                run = []
            if n is not None:
                run.append(n)
        return "[" + ", ".join(parts) + "]"

    def listing(self) -> list[str]:
        unused = [k for k in SOURCES if k not in self.order]
        if unused:
            raise ValueError(f"Источники без ссылок в тексте: {unused}")
        return [SOURCES[k] for k in self.order]
