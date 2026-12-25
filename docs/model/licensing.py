"""Модель ключевой логики проектируемого сервиса: распознавание установок, закрепление мест лицензий,
правила событий и их жизненный цикл.

Это не реализация сервиса, а исполняемое проектное описание. По нему считается контрольный пример
(docs/model/control_example.py), фрагмент приводится в отчёте листингом. Хранение данных в памяти.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

T_WARN = 30            # дней до окончания лицензии, за которые создаётся событие
T_SILENT = 7           # дней без отчёта агента, после которых компьютер считается не на связи
SIMILARITY_MIN = 0.5   # нижняя граница сходства названий для предложения продукта администратору

# модели лицензирования продукта и виды лицензий
FREE, DEVICE = "free", "device"                 # свободное ПО; лицензия на каждый компьютер
CORPORATE = "corporate"                         # лицензия на организацию без ограничения числа мест
ALLOWED, FORBIDDEN, REVIEW = "allowed", "forbidden", "review"

# виды событий
OUTDATED, UNLICENSED, BANNED, EXPIRING, SILENT = "outdated", "unlicensed", "forbidden", "expiring", "silent"
# состояния события
NEW, IN_WORK, AWAITING, CLOSED, EXCEPTION = "new", "in_work", "awaiting_check", "closed", "exception"

_VERSION = re.compile(r"\bv?\d+(?:\.\d+)+\b|\bv\d+\b")          # 23.01, 8.3.25.1374, v23
_NOISE = {"x64", "x86", "64", "32", "bit", "amd64", "ru", "en", "rus"}


def normalize(text: str) -> str:
    """Название для сравнения: без регистра, скобок, номеров версий, разрядности и языка."""
    s = re.sub(r"\(.*?\)", " ", text.lower())
    s = _VERSION.sub(" ", s)
    words = re.sub(r"[^0-9a-zа-яё+]+", " ", s).split()
    return " ".join(w for w in words if w not in _NOISE)


def version_key(version: str) -> tuple[int, ...]:
    """Версия как кортеж чисел: «8.10» больше «8.9», «24.08» равно «24.8»."""
    return tuple(int(x) for x in re.findall(r"\d+", version)) or (0,)


def is_older(version: str, minimum: str) -> bool:
    a, b = version_key(version), version_key(minimum)
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) < b + (0,) * (n - len(b))


def similarity(a: str, b: str) -> float:
    """Коэффициент Жаккара по словам нормализованных названий."""
    x, y = set(a.split()), set(b.split())
    return len(x & y) / len(x | y) if x | y else 0.0


@dataclass
class Product:
    id: int
    name: str
    vendor: str
    license_model: str = FREE
    status: str = ALLOWED
    min_version: str | None = None


@dataclass
class Rule:
    product_id: int
    name: str            # нормализованное название
    publisher: str       # нормализованный издатель


@dataclass
class License:
    id: int
    product_id: int
    kind: str
    seats: int | None
    valid_until: date | None


@dataclass
class Installation:
    computer: str
    raw_name: str
    publisher: str
    version: str
    first_seen: date
    product_id: int | None = None
    recognition: str = "pending"        # auto, manual, pending


@dataclass
class Event:
    id: int
    kind: str
    computer: str | None
    product_id: int | None
    license_id: int | None
    detail: str
    opened: date
    status: str = NEW
    closed: date | None = None
    until: date | None = None            # срок исключения, согласованного руководителем ИТ-службы
    history: list[tuple[date, str, str]] = field(default_factory=list)   # дата, новое состояние, кто

    @property
    def key(self):
        return self.kind, self.computer, self.product_id, self.license_id


class Recognizer:
    """Относит установку к продукту реестра по правилам; без правила предлагает похожие продукты."""

    def __init__(self, products: dict[int, Product], rules: list[Rule]):
        self.products, self.rules = products, rules

    def recognize(self, inst: Installation) -> list[tuple[int, float]]:
        name, publisher = normalize(inst.raw_name), normalize(inst.publisher)
        for rule in self.rules:
            if rule.name == name and rule.publisher in ("", publisher):
                inst.product_id, inst.recognition = rule.product_id, "auto"
                return []
        inst.product_id, inst.recognition = None, "pending"
        known = {r.product_id: r.name for r in self.rules}
        candidates = [(pid, similarity(name, known[pid])) for pid in known]
        return sorted([c for c in candidates if c[1] >= SIMILARITY_MIN], key=lambda c: -c[1])

    def confirm(self, inst: Installation, product_id: int) -> Rule:
        """Решение администратора становится правилом: следующие такие же записи распознаются сами."""
        rule = Rule(product_id, normalize(inst.raw_name), normalize(inst.publisher))
        self.rules.append(rule)
        inst.product_id, inst.recognition = product_id, "manual"
        return rule


# listing-start
def allocate_seats(product, licenses, installs, assigned, today):
    """Закрепляет места лицензий продукта; возвращает компьютеры без места.

    assigned: компьютер -> id лицензии, хранится между проверками.
    """
    valid = [x for x in licenses if x.product_id == product.id
             and (x.valid_until is None or x.valid_until >= today)]
    if any(x.kind == CORPORATE for x in valid):
        assigned.clear()               # лицензия на организацию покрывает всё
        return []
    on = {i.computer: i for i in installs if i.product_id == product.id}
    ids = {x.id for x in valid}
    for computer in list(assigned):    # программа удалена или лицензия истекла
        if computer not in on or assigned[computer] not in ids:
            del assigned[computer]
    used = list(assigned.values())
    free = {x.id: x.seats - used.count(x.id) for x in valid}
    unlicensed = []
    # место получают сначала программы, установленные раньше
    for inst in sorted(on.values(), key=lambda i: (i.first_seen, i.computer)):
        if inst.computer in assigned:
            continue
        lic_id = next((k for k, n in free.items() if n > 0), None)
        if lic_id is None:
            unlicensed.append(inst.computer)
        else:
            assigned[inst.computer] = lic_id
            free[lic_id] -= 1
    return unlicensed
# listing-end


class ComplianceChecker:
    """Вычисляет несоответствия правил по текущему состоянию данных."""

    def __init__(self, products, licenses, installs, last_report, assignments):
        self.products, self.licenses, self.installs = products, licenses, installs
        self.last_report, self.assignments = last_report, assignments

    def discrepancies(self, today: date) -> dict[tuple, str]:
        found: dict[tuple, str] = {}
        for inst in self.installs:
            p = self.products.get(inst.product_id)
            if p is None:
                continue                                         # ждёт решения администратора
            if p.status == FORBIDDEN:
                found[(BANNED, inst.computer, p.id, None)] = "запрещённый продукт"
            if p.min_version and is_older(inst.version, p.min_version):
                found[(OUTDATED, inst.computer, p.id, None)] = f"{inst.version} < {p.min_version}"
        for p in self.products.values():
            if p.license_model != DEVICE:
                continue
            seats = self.assignments.setdefault(p.id, {})
            for computer in allocate_seats(p, self.licenses, self.installs, seats, today):
                found[(UNLICENSED, computer, p.id, None)] = "нет свободного места лицензии"
        for lic in self.licenses:
            if lic.valid_until is None or lic.valid_until < today:
                continue
            later = any(o.product_id == lic.product_id and o.id != lic.id
                        and (o.valid_until is None or o.valid_until > lic.valid_until) for o in self.licenses)
            days = (lic.valid_until - today).days
            if days <= T_WARN and not later:
                found[(EXPIRING, None, lic.product_id, lic.id)] = f"осталось {days} дн."
        for computer, seen in self.last_report.items():
            if (today - seen).days > T_SILENT:
                found[(SILENT, computer, None, None)] = f"последний отчёт {seen:%d.%m.%Y}"
        return found


class EventService:
    """Сверяет открытые события с несоответствиями: создаёт новые, закрывает устранённые, возвращает в работу."""

    def __init__(self):
        self.events: list[Event] = []

    def open_events(self) -> list[Event]:
        return [a for a in self.events if a.status != CLOSED]

    def sync(self, found: dict[tuple, str], today: date, after_report: set[str] | None = None) -> None:
        """after_report — компьютеры, от которых только что пришёл отчёт: для них проверяется «выполнено»."""
        by_key = {a.key: a for a in self.open_events()}
        for key, event in by_key.items():
            if key not in found:
                self._move(event, CLOSED, today, "сервис")
                event.closed = today
            elif event.status == EXCEPTION:
                if event.until is not None and event.until < today:
                    self._move(event, IN_WORK, today, "сервис")  # срок исключения истёк
            elif event.status == AWAITING and (after_report is None or event.computer in after_report):
                self._move(event, IN_WORK, today, "сервис")      # отмечено выполненным, но несоответствие осталось
            else:
                event.detail = found[key]
        for key, detail in found.items():
            if key not in by_key:
                kind, computer, product_id, license_id = key
                self.events.append(Event(len(self.events) + 1, kind, computer, product_id, license_id, detail, today,
                                         history=[(today, NEW, "сервис")]))

    def act(self, event: Event, status: str, today: date, who: str) -> None:
        self._move(event, status, today, who)

    @staticmethod
    def _move(event: Event, status: str, today: date, who: str) -> None:
        event.status = status
        event.history.append((today, status, who))
