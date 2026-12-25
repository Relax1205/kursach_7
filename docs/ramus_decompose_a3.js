// Добавляет в модель Ramus декомпозицию функции A3 «Проверить правила» (лист A3).
// Запуск в Rhino из поставки Ramus: <модель.rsf> <результат.rsf>
// Граничные стрелки листа A3 продолжают стрелки листа A0 через те же точки (туннели), как в Ramus.
var ramus = Packages.com.ramussoft;
var FRectangle = Packages.com.dsoft.pb.types.FRectangle;
var SPP = ramus.idef0.attribute.SectorPointPersistent;
var SProps = ramus.idef0.attribute.SectorPropertiesPersistent;
var source = new java.io.File(arguments[0]);
var target = new java.io.File(arguments[1]);

// Стороны функции и рамки листа: 0 выход (справа), 1 механизм (снизу), 2 вход (слева), 3 управление (сверху).
var OUT = 0, MECH = 1, IN = 2, CTRL = 3;

function findEngine(root) {
    // Файловое ядро Ramus лежит внутри обёрток базы; ищем его по полям объектов.
    var seen = new java.util.IdentityHashMap();
    var queue = [root];
    while (queue.length) {
        var o = queue.shift();
        if (o == null || seen.containsKey(o)) continue;
        seen.put(o, true);
        if (o instanceof ramus.core.impl.FileIEngineImpl) return o;
        var c = o.getClass();
        if (c.isPrimitive() || c.getName().indexOf('java.') === 0 && !(o instanceof java.lang.reflect.Proxy)) continue;
        if (java.lang.reflect.Proxy.isProxyClass(c)) { queue.push(java.lang.reflect.Proxy.getInvocationHandler(o)); continue; }
        for (; c != null; c = c.getSuperclass()) {
            var fs = c.getDeclaredFields();
            for (var i = 0; i < fs.length; i++) {
                if (java.lang.reflect.Modifier.isStatic(fs[i].getModifiers()) || fs[i].getType().isPrimitive()) continue;
                try { fs[i].setAccessible(true); queue.push(fs[i].get(o)); } catch (e) {}
            }
        }
    }
    throw Error('Не найдено файловое ядро Ramus');
}

var db = new ramus.local.Runner().createDatabase(source);
try {
    var engine = db.getEngine(null);
    var models = ramus.idef0.IDEF0Plugin.getBaseQualifiers(engine);
    var plugin = ramus.idef0.NDataPluginFactory.getDataPlugin(models.get(0), engine, db.getAccessRules(null));
    var a0 = plugin.getBaseFunction().getChildAt(0);
    var a3 = null;
    for (var i = 0; i < a0.getChildCount(); i++) if (String(a0.getChildAt(i).getName()) === 'Проверить правила') a3 = a0.getChildAt(i);
    if (a3 == null) throw Error('Нет функции «Проверить правила»');
    if (a3.getChildCount() > 0) throw Error('Функция A3 уже декомпозирована');
    var sample = a0.getChildAt(0);

    // Стрелки листа A0 у функции A3: туннель продолжает их точкой (crosspoint) на границе A3.
    var tunnels = {};
    var a0s = a0.getSectors();
    for (var k = 0; k < a0s.size(); k++) {
        var s = a0s.get(k), name = String(s.getStream().getName());
        if (s.getEnd().getFunction() == a3) tunnels[name] = s.getEnd().getCrosspoint();
        if (s.getStart().getFunction() == a3) tunnels[name] = s.getStart().getCrosspoint();
    }
    var streams = {};
    for (k = 0; k < a0s.size(); k++) streams[String(a0s.get(k).getStream().getName())] = a0s.get(k).getStream();

    function box(name, x, y, w, h) {
        var f = plugin.createFunction(a3, sample.getType());
        f.setName(name);
        f.setBounds(new FRectangle(x, y, w, h));
        f.setFont(sample.getFont());
        f.setBackground(sample.getBackground());
        f.setForeground(sample.getForeground());
        return f;
    }
    var f1 = box('Определить требования\nреестра', 165, 58, 140, 72);
    var f2 = box('Распределить места\nлицензий', 360, 168, 140, 72);
    var f3 = box('Выявить\nнесоответствия', 570, 278, 140, 72);

    function stream(name) {
        if (streams[name]) return streams[name];
        var st = plugin.createRow(plugin.getBaseStream(), true);
        st.setName(name);
        streams[name] = st;
        return st;
    }

    var ordinate = engine.nextValue('ordinates__sequence') + 1000;
    var ords = {};
    function ord(group, axis, value) {
        var key = group + axis + value;
        if (!ords[key]) ords[key] = ordinate++;
        return ords[key];
    }
    // start/end: {fn, side} на функции, {border, cp} на рамке листа или {cp} в развилке.
    function arrow(name, start, end, pts, label, show) {
        var s = plugin.createSector();
        s.setFunction(a3);
        function border(b, e) {
            b.setFunction(e.fn ? e.fn : null);
            b.setFunctionType(e.fn ? e.side : -1);
            b.setBorderType(e.border !== undefined ? e.border : -1);
            b.setCrosspoint(e.cp ? e.cp : null);
            b.commit();
        }
        border(s.getStart(), start);
        border(s.getEnd(), end);
        var list = new java.util.ArrayList();
        for (var i = 0; i < pts.length; i++) {
            var p = new SPP(), q = pts[i];
            p.setXPosition(q[0]);
            p.setYPosition(q[1]);
            p.setPosition(i);
            var e = i === 0 ? start : i === pts.length - 1 ? end : null;
            var t = -1;
            if (e && !e.fn) {
                var o = pts[i === 0 ? 1 : i - 1];
                t = o[1] === q[1] ? 0 : 1;
            }
            p.setPointType(t);
            p.setXOrdinateId(ord(name, 'x', q[0]));
            p.setYOrdinateId(ord(name, 'y', q[1]));
            list.add(p);
        }
        s.setSectorPointPersistents(list);
        s.setStream(stream(name), ramus.pb.idef.elements.ReplaceStreamType.SIMPLE);
        var pr = new SProps();
        pr.setShowText(show === false ? 0 : 1);
        pr.setTransparent(1);
        pr.setShowTilda(0);
        if (label) {
            pr.setTextX(label[0]);
            pr.setTextY(label[1]);
            pr.setTextWidth(label[2]);
            pr.setTextHieght(label[3]);
        }
        s.setSectorProperties(pr);
        s.setVisualAttributes(a0s.get(0).getVisualAttributes());   // шрифт и линия как на листе A0
        s.setShowText(show !== false);
        return s;
    }
    function cp(name) {
        if (!tunnels[name]) throw Error('Нет стрелки A0 «' + name + '» у функции A3');
        return tunnels[name];
    }

    // Входы
    arrow('Сведения БДУ ФСТЭК', {border: IN, cp: cp('Сведения БДУ ФСТЭК')}, {fn: f1, side: IN},
          [[7, 110], [165, 110]], [14, 86, 150, 22]);
    arrow('Установки', {border: IN, cp: cp('Установки')}, {fn: f1, side: IN},
          [[7, 78], [165, 78]], [14, 54, 80, 22]);
    arrow('Договоры отдела закупок', {border: IN, cp: cp('Договоры отдела закупок')}, {fn: f2, side: IN},
          [[7, 222], [360, 222]], [14, 198, 190, 22]);
    // Управление
    arrow('Решения\nпо реестру', {border: CTRL, cp: cp('Решения\nпо реестру')}, {fn: f1, side: CTRL},
          [[235, 7], [235, 58]], [241, 10, 90, 44]);
    var gk = plugin.createCrosspoint();
    arrow('ГК РФ', {border: CTRL, cp: cp('ГК РФ')}, {cp: gk}, [[445, 7], [445, 30]], [451, 8, 50, 22]);
    arrow('ГК РФ', {cp: gk}, {fn: f2, side: CTRL}, [[445, 30], [445, 168]], null, false);
    arrow('ГК РФ', {cp: gk}, {fn: f3, side: CTRL}, [[445, 30], [640, 30], [640, 278]], null, false);
    // Связи между функциями
    arrow('Установки\nс требованиями', {fn: f1, side: OUT}, {fn: f2, side: IN},
          [[305, 94], [330, 94], [330, 194], [360, 194]], [336, 112, 100, 44]);
    arrow('Покрытие\nлицензиями', {fn: f2, side: OUT}, {fn: f3, side: IN},
          [[500, 216], [530, 216], [530, 314], [570, 314]], [440, 248, 86, 44]);
    // Выходы
    arrow('Отчёт о позиции', {fn: f2, side: OUT}, {border: OUT, cp: cp('Отчёт о позиции')},
          [[500, 186], [793, 186]], [660, 162, 130, 22]);
    arrow('События', {fn: f3, side: OUT}, {border: OUT, cp: cp('События')},
          [[710, 314], [793, 314]], [716, 290, 70, 22]);
    // Механизм: веб-сервис выполняет все три функции
    var m1 = plugin.createCrosspoint(), m2 = plugin.createCrosspoint();
    arrow('Веб-сервис', {border: MECH, cp: cp('Веб-сервис')}, {cp: m1}, [[235, 437], [235, 400]], [241, 404, 90, 22]);
    arrow('Веб-сервис', {cp: m1}, {fn: f1, side: MECH}, [[235, 400], [235, 130]], null, false);
    arrow('Веб-сервис', {cp: m1}, {cp: m2}, [[235, 400], [430, 400]], null, false);
    arrow('Веб-сервис', {cp: m2}, {fn: f2, side: MECH}, [[430, 400], [430, 240]], null, false);
    arrow('Веб-сервис', {cp: m2}, {fn: f3, side: MECH}, [[430, 400], [640, 400], [640, 350]], null, false);

    // У стрелок между функциями Ramus сбрасывает оформление при подключении второго конца.
    var a3s = a3.getSectors();
    for (k = 0; k < a3s.size(); k++) {
        var v = a3s.get(k).getVisualAttributes();
        if (v == null || v.length === 0) a3s.get(k).setVisualAttributes(a0s.get(0).getVisualAttributes());
    }
    plugin.commit();
    findEngine(db).saveToFile(target);
    print('A3: ' + a3.getChildCount() + ' функции, ' + a3.getSectors().size() + ' стрелок -> ' + target);
} finally {
    db.close();
}
