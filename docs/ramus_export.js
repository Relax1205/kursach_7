// Запускается в Rhino из поставки Ramus. Оба листа экспортирует сам Ramus.
var ramus = Packages.com.ramussoft;
var Painter = ramus.pb.print.PIDEF0painter;
var model = new java.io.File(arguments[0]);
var output = new java.io.File(arguments[1]);

function exportPage(page, name, plugin) {
    var painter = new Painter(page, new java.awt.Dimension(1204, 836), plugin);
    var stream = new java.io.FileOutputStream(new java.io.File(output, name + ".svg"));
    try {
        painter.writeToStream(stream, Painter.SVG_FORMAT);
    } finally {
        stream.close();
    }
}

var db = new ramus.local.Runner().createDatabase(model);
try {
    var engine = db.getEngine(null);
    var models = ramus.idef0.IDEF0Plugin.getBaseQualifiers(engine);
    if (models.size() !== 1) throw Error("Expected one IDEF0 model in " + model);
    var plugin = ramus.idef0.NDataPluginFactory.getDataPlugin(models.get(0), engine, db.getAccessRules(null));
    var context = plugin.getBaseFunction();
    if (context.getChildCount() !== 1 || context.getChildAt(0).getChildCount() === 0)
        throw Error("Expected A-0 and A0 in " + model);
    exportPage(context, "04_idef0_context", plugin);
    var a0 = context.getChildAt(0);
    exportPage(a0, "05_idef0_a0", plugin);
    // Декомпозиция A3 «Проверить правила», если она есть в модели.
    for (var i = 0; i < a0.getChildCount(); i++) {
        var f = a0.getChildAt(i);
        if (f.getChildCount() > 0) exportPage(f, "06_idef0_a" + (i + 1), plugin);
    }
} finally {
    db.close();
}
