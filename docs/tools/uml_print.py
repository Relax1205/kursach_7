"""Вёрстка рисунка 16 на альбомном A4. Содержимое классов и семантика связей берутся из PlantUML."""
from math import hypot
from lxml import etree as ET

# Центры классов на листе. Предметная область разложена по сетке 3 × 5 так, чтобы
# прямые связи не проходили через классы.
CENTRES = {
    "RecognitionView": (122, 95), "AgentReportView": (122, 250),
    "ProductView": (122, 420), "EventView": (122, 616),
    "Recognizer": (490, 95), "ReportService": (490, 250), "Scheduler": (756, 250),
    "ComplianceChecker": (490, 420), "SeatAllocator": (720, 475),
    "EventService": (490, 616), "Notifier": (756, 600),
    "EventRule": (449, 766),
    "UnlicensedRule": (103, 910), "ForbiddenRule": (277, 910),
    "OutdatedRule": (449, 910), "ExpiringRule": (614, 910), "SilentRule": (779, 910),
    "RecognitionRule": (1030, 95), "SeatAssignment": (1330, 95),
    "Contract": (1030, 285), "Vendor": (1330, 285), "ProductPolicy": (1615, 285),
    "License": (1030, 475), "Product": (1330, 475), "Installation": (1615, 475),
    "Event": (1030, 665), "Request": (1330, 640),
    "EventHistory": (1030, 870), "Account": (1315, 870), "Computer": (1625, 870),
}
FRAMES = {
    "Представления": (4, 4, 235, 674), "Службы": (268, 4, 604, 674),
    "Правила": (4, 704, 868, 265), "Предметная область": (901, 4, 845, 965),
}
# Ломаные для связей, которые обходят другие классы: начальная, промежуточные и конечная точки.
PATHS = {
    "ComplianceChecker-to-SeatAllocator": [(585, 475), (626, 475)],
    "ComplianceChecker-to-EventService": [(520, 490), (520, 578)],
    "EventService-to-Notifier": [(604, 600), (678, 600)],
    "Scheduler-to-Notifier": [(836, 250), (852, 250), (852, 600), (834, 600)],
    "EventService-to-Event": [(604, 645), (949, 665)],
    "Recognizer-to-RecognitionRule": [(585, 95), (907, 95)],
    "SeatAllocator-to-License": [(814, 475), (946, 475)],
    "Event-to-Account": [(1090, 726), (1090, 760), (1170, 760), (1170, 845), (1236, 845)],
    "Event-to-Computer": [(1111, 690), (1240, 690), (1240, 745), (1560, 745), (1560, 819)],
    "EventHistory-to-Account": [(1114, 895), (1236, 895)],
    "Request-backto-Event": [(1111, 640), (1277, 640)],
    "Event-to-Product": [(1111, 614), (1236, 515)],
    "Request-to-Product": [(1360, 579), (1360, 527)],
    "Request-to-Account": [(1346, 701), (1346, 819)],
    "Request-to-Account-1": [(1314, 701), (1314, 819)],
    "Computer-to-Account": [(1512, 870), (1394, 870)],
}
SHIFT = {}
# Подписи концов, которые не помещаются у линии по общему правилу: (x, y, выравнивание).
LABEL_AT = {
    ("Contract-backto-License", "Contract"): (1038, 366, "start"),
    ("Contract-backto-License", "License"): (1038, 391, "start"),
    ("Event-to-License", "Event"): (1022, 600, "end"),
    ("Event-to-License", "License"): (1022, 578, "end"),
    ("Event-to-Product", "Product"): (1242, 546, "start"),
    ("Request-to-License", "License"): (1128, 527, "start"),
    ("Request-backto-Event", "Request"): (1268, 632, "end"),
    ("Request-backto-Event", "Event"): (1120, 632, "start"),
    ("Request-to-Product", "Request"): (1368, 573, "start"),
    ("Request-to-Product", "Product"): (1368, 546, "start"),
    ("Request-to-Account", "Request"): (1354, 722, "start"),
    ("Request-to-Account", "Account"): (1354, 806, "start"),
    ("Request-to-Account-1", "Request"): (1306, 722, "end"),
    ("Request-to-Account-1", "Account"): (1306, 806, "end"),
    ("Event-to-Account", "Event"): (1082, 748, "end"),
    ("Event-to-Account", "Account"): (1228, 862, "end"),
    ("EventHistory-to-Account", "EventHistory"): (1124, 887, "start"),
    ("EventHistory-to-Account", "Account"): (1228, 887, "end"),
    ("Event-to-Computer", "Event"): (1124, 682, "start"),
    ("Event-to-Computer", "Computer"): (1552, 772, "end"),
    ("Computer-to-Account", "Computer"): (1495, 892, "middle"),
    ("Computer-to-Account", "Account"): (1453, 862, "middle"),
    ("SeatAssignment-to-Computer", "Computer"): (1582, 797, "end"),
}


def prepare_uml(file):
    root = ET.parse(str(file)).getroot()
    root.attrib.update({"width": "1750px", "height": "974px", "viewBox": "0 0 1750 974",
                        "style": "width:1750px;height:974px;background:#FFFFFF;"})
    for package in root.findall(".//{*}g[@class='cluster']"):
        rect, label = package.find("{*}rect"), package.find("{*}text")
        x, y, w, h = FRAMES[label.text]
        rect.attrib.update(dict(x=str(x), y=str(y), width=str(w), height=str(h)))
        label.attrib.update(dict(x=str(x+16), y=str(y+28), fill="#263E59"))

    sizes = {}
    for group in root.findall(".//{*}g[@class='entity']"):
        name = group.get("data-qualified-name").split(".")[-1]
        rect = group.find("{*}rect")
        x, y, w, h = (float(rect.get(key)) for key in ("x", "y", "width", "height"))
        cx, cy = CENTRES[name]
        sizes[name] = w/2, h/2
        group.set("transform", f"translate({cx-x-w/2:.3f},{cy-y-h/2:.3f})")
        for el in group:
            if "style" in el.attrib:
                el.set("style", el.get("style").replace("stroke-width:0.5;", "stroke-width:1;"))

    def edge(name, other):
        x, y = CENTRES[name]
        dx, dy = other[0]-x, other[1]-y
        a, b = sizes[name]
        k = max(abs(dx)/a, abs(dy)/b)
        return x+dx/k, y+dy/k

    def point(p):
        return "%.2f,%.2f" % p

    for group in root.findall(".//{*}g[@class='link']"):
        line, tip = group.find("{*}path"), group.find("{*}polygon")
        key = line.get("id")
        first, last = key.replace("-backto-", "-to-").split("-to-")
        last = last.removesuffix("-1")
        start, end = (last, first) if "-backto-" in key else (first, last)
        route = ""
        if key in PATHS:
            pts = PATHS[key]
        else:
            ca, cb = CENTRES[start], CENTRES[end]
            if key in SHIFT:                      # параллельный сдвиг поперёк линии
                ux, uy = cb[0]-ca[0], cb[1]-ca[1]
                n = hypot(ux, uy)
                s = SHIFT[key]
                ca, cb = (ca[0]-uy/n*s, ca[1]+ux/n*s), (cb[0]-uy/n*s, cb[1]+ux/n*s)
                CENTRES[f"_{key}_a"], CENTRES[f"_{key}_b"] = ca, cb
                sizes[f"_{key}_a"], sizes[f"_{key}_b"] = sizes[start], sizes[end]
                pts = [edge(f"_{key}_a", cb), edge(f"_{key}_b", ca)]
            else:
                pts = [edge(start, cb), edge(end, ca)]
        a, b = pts[0], pts[-1]
        prev = pts[-2]
        if len(pts) > 2:
            route = "".join(f" L{point(p)}" for p in pts[1:-1])
        if key == "ComplianceChecker-backto-EventRule":
            a, b = (405, 766-sizes[start][1]), (434, 420+sizes[end][1])
            route = (" V727 Q405,715 393,704 L337,655 Q325,645 325,626 Q309,616 325,606 V578"
                     " Q325,563 339,556 L421,516 Q434,509 434,500")
            prev = (434, 600)
        kind = group.get("data-link-type")
        if kind == "extension":
            # Каждая ветвь оканчивается отдельным пустым треугольником.
            offset = {"UnlicensedRule": -63, "ForbiddenRule": -33, "OutdatedRule": 0,
                      "ExpiringRule": 33, "SilentRule": 63}[start]
            a = (CENTRES[start][0], 910-sizes[start][1])
            b = (449+offset, 766+sizes[end][1])
            route = f" C{a[0]},837 {b[0]},852 {b[0]},817"
            prev = (b[0], b[1]+10)
        dx, dy = prev[0]-b[0], prev[1]-b[1]
        length = hypot(dx, dy)
        ux, uy = dx/length, dy/length

        def local(u, v=0):
            return b[0]+u*ux-v*uy, b[1]+u*uy+v*ux

        if kind in ("composition", "aggregation"):
            shape, stop = [(0, 0), (9, -5.5), (18, 0), (9, 5.5)], 18
        elif kind == "extension":
            shape, stop = [(0, 0), (16, -7), (16, 7)], 16
        else:
            shape, stop = [(0, 0), (12, -5), (9, 0), (12, 5)], 9
        tip.set("points", " ".join(point(local(*p)) for p in shape))
        tip.set("style", "stroke:#30465A;stroke-width:1.75;stroke-linejoin:round;")
        line.set("d", f"M{point(a)}{route} L{point(local(stop))}")
        line.set("style", line.get("style").split("stroke-width")[0]+"stroke-width:1.8;" +
                 ("stroke-dasharray:8,6;" if "dasharray" in line.get("style") else ""))
        labels = group.findall("{*}text")
        if labels:
            # Подписи стоят у концов связи: первая у класса, названного в ключе первым.
            ends = {start: (a, pts[1] if len(pts) > 1 else b), end: (b, prev)}
            for label, name in zip(labels, (first, last), strict=True):
                (px, py), (qx, qy) = ends[name]
                vx, vy = qx-px, qy-py
                n = hypot(vx, vy)
                vx, vy = vx/n, vy/n
                tx, ty = px+vx*26, py+vy*26
                if abs(vx) >= abs(vy):              # почти горизонтальная линия: подпись над ней
                    x, y, anchor = tx, ty-8, "middle"
                else:                               # почти вертикальная: справа от линии
                    x, y, anchor = tx+8, ty+6, "start"
                x, y, anchor = LABEL_AT.get((key, name), (x, y, anchor))
                label.attrib.update({"x": f"{x:.1f}", "y": f"{y:.1f}", "text-anchor": anchor,
                                     "font-size": "16", "font-weight": "bold", "fill": "#162D46"})
                for attr in ("textLength", "lengthAdjust"):
                    label.attrib.pop(attr, None)
    file.write_bytes(ET.tostring(root, encoding="utf-8"))
