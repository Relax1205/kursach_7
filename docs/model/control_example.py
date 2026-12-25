"""Контрольный пример на синтетических данных: 8 компьютеров, 2 дня работы сервиса.

Сценарий: отчёты агентов первого дня → решения администратора → закупка и продление лицензий →
отчёты второго дня. Результат записывается в docs/control_example.json и используется в отчёте.
Запуск: python docs/model/control_example.py
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from licensing import (ALLOWED, AWAITING, CORPORATE, DEVICE, EXCEPTION, FORBIDDEN, FREE, IN_WORK, EventService,
                       ComplianceChecker, Installation, License, Product, Recognizer, Rule, normalize)

OUT = Path(__file__).resolve().parents[1] / "control_example.json"
DAY1, DAY2 = date(2026, 12, 1), date(2026, 12, 2)
OLD = date(2025, 9, 1)                       # программы класса установлены при подготовке к учебному году

PRODUCTS = {
    1: Product(1, "7-Zip", "Igor Pavlov", FREE, ALLOWED, "24.08"),
    2: Product(2, "Mozilla Firefox", "Mozilla", FREE, ALLOWED, "128.0"),
    3: Product(3, "LibreOffice", "The Document Foundation", FREE, ALLOWED, "24.2"),
    4: Product(4, "КОМПАС-3D", "АСКОН", DEVICE, ALLOWED),
    5: Product(5, "Microsoft Office профессиональный плюс 2019", "Microsoft", DEVICE, ALLOWED),
    6: Product(6, "Kaspersky Endpoint Security для Windows", "Лаборатория Касперского", DEVICE, ALLOWED),
    7: Product(7, "uTorrent", "BitTorrent", FREE, FORBIDDEN),
    8: Product(8, "1С:Предприятие 8", "1С", DEVICE, ALLOWED),
}
# исходные названия, по которым администратор создал правила при подключении сервиса
RULE_SOURCES = {1: ("7-Zip 23.01 (x64)", "Igor Pavlov"), 2: ("Mozilla Firefox (x64 ru)", "Mozilla"),
                3: ("LibreOffice 24.2.7.2", "The Document Foundation"), 4: ("КОМПАС-3D v23", "АСКОН"),
                5: ("Microsoft Office профессиональный плюс 2019", "Microsoft Corporation"),
                6: ("Kaspersky Endpoint Security для Windows", "АО Лаборатория Касперского"),
                7: ("uTorrent", "BitTorrent Inc."), 8: ("1С:Предприятие 8 (8.3.25.1374)", "1С-Софт")}
LICENSES = [License(1, 4, DEVICE, 3, None), License(2, 5, DEVICE, 2, None), License(3, 8, DEVICE, 1, None),
            License(4, 6, CORPORATE, None, date(2026, 12, 20))]
CONTRACTS = {1: "№ 12/2024", 2: "№ 3/2019", 3: "№ 7/2023", 4: "№ 41/2025", 5: "№ 58/2026", 6: "№ 59/2026"}

S7, S7N = ("7-Zip 23.01 (x64)", "Igor Pavlov", "23.01"), ("7-Zip 24.08 (x64)", "Igor Pavlov", "24.08")
FF = lambda v: ("Mozilla Firefox (x64 ru)", "Mozilla", v)                  # noqa: E731
FF_ESR = ("Mozilla Firefox ESR (x64 ru)", "Mozilla", "115.18.0")
LO = lambda v: ("LibreOffice " + v, "The Document Foundation", v)          # noqa: E731
KOMPAS, KOMPAS_HOME = ("КОМПАС-3D v23", "АСКОН", "23.0.1"), ("КОМПАС-3D v24 Home", "АСКОН", "24.0.0")
KES = ("Kaspersky Endpoint Security для Windows", "АО Лаборатория Касперского", "12.6.0")
UT = ("uTorrent", "BitTorrent Inc.", "3.6.0")
NPP = lambda v: ("Notepad++ (64-bit x64)", "Notepad++ Team", v)            # noqa: E731
OFFICE = ("Microsoft Office профессиональный плюс 2019", "Microsoft Corporation", "16.0.10417")
ONEC = ("1С:Предприятие 8 (8.3.25.1374)", "1С-Софт", "8.3.25.1374")

REPORTS_DAY1 = {
    "К-101": [S7, FF("128.5.0"), LO("24.2.7"), KOMPAS, KES],
    "К-102": [S7N, FF_ESR, LO("24.8.3"), KOMPAS, KES],
    "К-103": [S7, FF("133.0"), LO("7.6.7"), KOMPAS, KES, UT],
    "К-104": [S7N, FF("133.0"), LO("24.8.3"), KOMPAS, KES, NPP("8.7.1")],
    "К-105": [S7N, FF("128.5.0"), LO("24.8.3"), KOMPAS_HOME, KES],
    "К-106": [S7, FF("133.0"), LO("24.8.3"), KES, NPP("8.6.9")],
    "БУХ-01": [S7N, FF("133.0"), OFFICE, ONEC, KES],
}
# АДМ-01 последний раз отправил отчёт 22.11.2026: ноутбук администратора унесён в ремонт
STALE = ("АДМ-01", date(2026, 11, 22), [S7N, FF("133.0"), OFFICE, KES, NPP("8.7.1")])
FIRST_SEEN = {("К-104", "КОМПАС-3D v23"): date(2026, 11, 25)}       # пользователь установил сам


class Service:
    """Минимальная обвязка модели: приём отчёта, решения администратора, проверка."""

    def __init__(self):
        self.products = dict(PRODUCTS)
        rules = [Rule(pid, normalize(n), normalize(p)) for pid, (n, p) in RULE_SOURCES.items()]
        self.recognizer = Recognizer(self.products, rules)
        self.licenses = list(LICENSES)
        self.installs: list[Installation] = []
        self.last_report: dict[str, date] = {}
        self.assignments: dict[int, dict[str, int]] = {}
        self.events = EventService()
        self.queue: dict[tuple[str, str], list] = {}

    def report(self, computer: str, items: list[tuple[str, str, str]], day: date) -> dict:
        """Приём отчёта агента: разница с прошлым отчётом, распознавание, проверка."""
        current = {(i.raw_name, i.publisher): i for i in self.installs if i.computer == computer}
        seen = {(n, p): v for n, p, v in items}
        added = changed = auto = pending = 0
        for key, version in seen.items():
            inst = current.get(key)
            if inst is None:
                first = FIRST_SEEN.get((computer, key[0]), OLD if day == DAY1 else day)
                inst = Installation(computer, key[0], key[1], version, first)
                self.installs.append(inst)
                added += 1
            elif inst.version != version:
                inst.version = version
                changed += 1
            if inst.recognition != "manual":
                candidates = self.recognizer.recognize(inst)
                if inst.product_id is None:
                    pending += 1
                    self.queue[key] = candidates
                else:
                    auto += 1
            else:
                auto += 1
        removed = [i for key, i in current.items() if key not in seen]
        for inst in removed:
            self.installs.remove(inst)
        self.last_report[computer] = day
        return {"computer": computer, "items": len(items), "added": added, "changed": changed,
                "removed": len(removed), "auto": auto, "pending": pending}

    def check(self, day: date, after_report: set[str]) -> None:
        checker = ComplianceChecker(self.products, self.licenses, self.installs, self.last_report, self.assignments)
        self.events.sync(checker.discrepancies(day), day, after_report)

    def confirm(self, raw_name: str, product_id: int) -> None:
        for inst in self.installs:
            if inst.raw_name == raw_name:
                rule_owner = inst
                break
        self.recognizer.confirm(rule_owner, product_id)
        for inst in self.installs:                   # то же название на других компьютерах — по новому правилу
            if inst.raw_name == raw_name and inst is not rule_owner:
                self.recognizer.recognize(inst)
        self.queue.pop((raw_name, rule_owner.publisher), None)

    def event(self, kind: str, computer: str | None, product_id: int | None):
        return next(a for a in self.events.open_events()
                    if a.kind == kind and a.computer == computer and a.product_id == product_id)


def snapshot(svc: Service) -> list[dict]:
    return [{"id": a.id, "kind": a.kind, "computer": a.computer,
             "product": svc.products[a.product_id].name if a.product_id else None,
             "detail": a.detail, "status": a.status, "history": [(d.isoformat(), s, w) for d, s, w in a.history]}
            for a in svc.events.events]


def main() -> None:
    svc = Service()
    out: dict = {"day1": str(DAY1), "day2": str(DAY2), "steps": []}

    # день 1: отчёт ноутбука АДМ-01 пришёл раньше, остальные — утром 1 декабря
    stale = svc.report(STALE[0], STALE[2], STALE[1])
    reports1 = [stale] + [svc.report(c, items, DAY1) for c, items in REPORTS_DAY1.items()]
    svc.check(DAY1, set(REPORTS_DAY1))
    out["reports_day1"] = reports1
    out["queue_day1"] = [{"raw_name": n, "publisher": p,
                          "computers": sorted(i.computer for i in svc.installs if i.raw_name == n),
                          "candidates": [(svc.products[pid].name, round(s, 2)) for pid, s in c]}
                         for (n, p), c in svc.queue.items()]
    out["events_day1"] = snapshot(svc)

    # решения администратора 1 декабря
    svc.confirm("Mozilla Firefox ESR (x64 ru)", 2)                     # то же продукт, другая ветка версий
    svc.products[9] = Product(9, "КОМПАС-3D Home", "АСКОН", FREE, FORBIDDEN)   # только некоммерческое использование
    svc.confirm("КОМПАС-3D v24 Home", 9)
    svc.products[10] = Product(10, "Notepad++", "Notepad++ Team", FREE, ALLOWED)
    svc.confirm("Notepad++ (64-bit x64)", 10)
    svc.check(DAY1, set())
    def done(event):                                                  # взял в работу и отметил выполнение
        svc.events.act(event, IN_WORK, DAY1, "администратор")
        svc.events.act(event, AWAITING, DAY1, "администратор")
    for computer in ("К-101", "К-103"):                               # обновил 7-Zip
        done(svc.event("outdated", computer, 1))
    done(svc.event("forbidden", "К-103", 7))                          # удалил uTorrent
    done(svc.event("outdated", "К-102", 2))                           # обновление не применилось
    lo = svc.event("outdated", "К-103", 3)                            # курс использует макросы старой версии
    svc.events.act(lo, IN_WORK, DAY1, "администратор")
    svc.events.act(lo, EXCEPTION, DAY1, "руководитель ИТ-службы")
    lo.until = date(2027, 1, 31)
    svc.events.act(svc.event("unlicensed", "К-104", 4), IN_WORK, DAY1, "администратор")       # заявка на закупку
    out["events_after_actions"] = snapshot(svc)

    # 2 декабря: специалист по закупкам вносит новую лицензию КОМПАС-3D и продление антивируса
    svc.licenses.append(License(5, 4, DEVICE, 1, None))
    svc.licenses.append(License(6, 6, CORPORATE, None, date(2027, 12, 20)))
    svc.check(DAY2, set())
    out["events_after_licenses"] = snapshot(svc)

    reports_day2 = {c: list(items) for c, items in REPORTS_DAY1.items()}
    reports_day2["К-101"][0] = S7N
    reports_day2["К-103"] = [S7N, FF("133.0"), LO("7.6.7"), KOMPAS, KES]
    reports2 = [svc.report(c, items, DAY2) for c, items in reports_day2.items()]
    svc.check(DAY2, set(reports_day2))
    out["reports_day2"] = reports2
    out["events_day2"] = snapshot(svc)
    out["assignments"] = {svc.products[p].name: dict(sorted(v.items())) for p, v in svc.assignments.items()}
    out["products"] = [{"id": p.id, "name": p.name, "vendor": p.vendor, "model": p.license_model,
                        "status": p.status, "min_version": p.min_version} for p in svc.products.values()]
    out["licenses"] = [{"id": lic.id, "product": svc.products[lic.product_id].name, "kind": lic.kind,
                        "seats": lic.seats, "until": lic.valid_until and lic.valid_until.isoformat(),
                        "contract": CONTRACTS[lic.id]} for lic in svc.licenses]
    out["inputs_day1"] = {c: [f"{n} | {v}" for n, _, v in items] for c, items in
                          [(STALE[0], STALE[2])] + list(REPORTS_DAY1.items())}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    def line(rep):
        return sum(r["auto"] for r in rep), sum(r["items"] for r in rep)
    for title, rep in (("день 1", reports1), ("день 2", reports2)):
        a, n = line(rep)
        print(f"{title}: распознано автоматически {a} из {n} ({a / n:.0%})")
    for a in svc.events.events:
        print(a.id, a.kind, a.computer, a.product_id, a.status, a.detail)


if __name__ == "__main__":
    main()
