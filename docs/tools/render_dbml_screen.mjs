// Векторная копия схемы, сохранённой из SQL to ER Diagram (светлая тема), для рисунка А.1.
// Состав таблиц, полей и связей берётся из DBML, положение таблиц снято с исходного снимка,
// линии прокладываются тем же алгоритмом edge-route.js, что и в редакторе.
// Запуск из docs: node tools/render_dbml_screen.mjs diagrams/12_database.dbml diagrams/12_database.svg
import fs from 'node:fs';
import { Parser } from '@dbml/core';
import { ICON_PK, ICON_FK } from './sqltoerdiagram/renderer.js';
import { routeEdge, roundedPath, pathToSVG, nearbyObstacles } from './sqltoerdiagram/edge-route.js';
import { relationCardinality } from './sqltoerdiagram/cardinality.js';

const [, , src, dest] = process.argv;
const schema = new Parser().parse(fs.readFileSync(src, 'utf8'), 'dbmlv2').schemas[0];

// Масштаб снимка: строка 24 единицы редактора занимала на нём 18,17 px.
const Z = 18.17 / 24;
const ROW_H = 24, HEADER_H = 32, PAD_X = 12, BADGE_W = 30, R = 10;
const SANS = 'Segoe UI', MONO = 'Consolas';
const T = {
  bg: '#f3f5f9', grid: '#d5dbe5', tableBg: '#ffffff', tableBorder: '#d3dae4', header: '#f1f4f8',
  headerText: '#1c2530', rowText: '#333c47', typeText: '#7b8696', rowAlt: '#f8fafc',
  pk: '#c8901a', fk: '#2f6fd0', edge: '#a9b4c2', divider: '#e3e8ef',
};
// Левый верхний угол области строк каждой таблицы и её ширина на снимке 1277 × 830 px.
const SHOT = {
  installation: [25, 140, 178], product_policy: [28, 391, 174], recognition_rule: [45, 628, 200],
  vendor: [66, 548, 129], computer: [263, 100, 190], product: [279, 423, 184], contract: [525, 678, 157],
  account: [562, 501, 156], seat_assignment: [568, 42, 162], request: [599, 219, 164],
  event_history: [989, 648, 162], event: [1027, 136, 151], license: [1073, 461, 143],
};
const W = 1277 / Z, H = 830 / Z;

const tables = schema.tables.map((t) => {
  const [bx, by, bw] = SHOT[t.name];
  const columns = t.fields.map((f) => ({
    name: f.name, type: f.type.type_name.replaceAll('"', ''), pk: !!f.pk, nn: !!f.not_null, unique: !!f.unique,
  }));
  return { key: t.name, name: t.name, x: (bx - 1) / Z, y: by / Z - HEADER_H - 1, w: (bw + 2) / Z,
    h: HEADER_H + columns.length * ROW_H, columns };
});
const byKey = new Map(tables.map((t) => [t.key, t]));
const rowY = (t, name) => t.y + HEADER_H + t.columns.findIndex((c) => c.name === name) * ROW_H + ROW_H / 2;

const relations = schema.refs.map((ref) => {
  const fk = ref.endpoints.find((e) => e.relation === '*'), pk = ref.endpoints.find((e) => e.relation === '1');
  const from = byKey.get(fk.tableName), to = byKey.get(pk.tableName);
  from.columns.find((c) => c.name === fk.fieldNames[0]).fk = true;
  return { from, to, fromCol: fk.fieldNames[0], toCol: pk.fieldNames[0] };
});

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const f1 = (n) => +n.toFixed(1);
const out = [];
out.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${Math.round(W)}" height="${Math.round(H)}" viewBox="0 0 ${f1(W)} ${f1(H)}">`);
out.push(`<rect x="0" y="0" width="${f1(W)}" height="${f1(H)}" fill="${T.bg}"/>`);

// точечная сетка редактора
const step = 16.91 / Z;
const dots = [];
for (let x = 3.8 / Z; x < W; x += step) for (let y = 9.5 / Z; y < H; y += step) dots.push(`M${f1(x)} ${f1(y)}h0`);
out.push(`<path d="${dots.join('')}" stroke="${T.grid}" stroke-width="2.2" stroke-linecap="round"/>`);

// мягкая тень под карточками
for (const t of tables) {
  for (const [grow, dy, op] of [[9, 4, 0.025], [6, 3, 0.035], [3, 2, 0.05]]) {
    out.push(`<rect x="${f1(t.x - grow)}" y="${f1(t.y + dy - grow)}" width="${f1(t.w + 2 * grow)}" height="${f1(t.h + 2 * grow)}" rx="${R + grow}" fill="#1e2d46" fill-opacity="${op}"/>`);
  }
}

function marker(x, y, dir, kind) {
  const foot = 7, spread = 3.6, r = 1.9;
  const a = `fill="none" stroke="${T.edge}" stroke-width="1.4" stroke-linecap="round"`;
  let s = '';
  if (kind === 'many' || kind === 'zero-or-many') {
    const ax = x + dir * foot;
    s += `<path d="M ${f1(ax)} ${f1(y)} L ${f1(x)} ${f1(y - spread)} M ${f1(ax)} ${f1(y)} L ${f1(x)} ${f1(y + spread)} M ${f1(ax)} ${f1(y)} L ${f1(x)} ${f1(y)}" ${a}/>`;
  } else {
    const bx = x + dir * foot;
    s += `<path d="M ${f1(bx)} ${f1(y - spread)} L ${f1(bx)} ${f1(y + spread)}" ${a}/>`;
  }
  if (kind === 'zero-or-one' || kind === 'zero-or-many') {
    s += `<circle cx="${f1(x + dir * (foot + r + 2))}" cy="${f1(y)}" r="${r}" fill="${T.bg}" ${a.replace('fill="none" ', '')}/>`;
  }
  return s;
}

for (const rel of relations) {
  const fy = rowY(rel.from, rel.fromCol), ty = rowY(rel.to, rel.toCol);
  const pts = routeEdge(rel.from, rel.to, fy, ty, nearbyObstacles(rel.from, rel.to, tables));
  const d = pathToSVG(roundedPath(pts, 8));
  const card = relationCardinality({ fromTable: rel.from.key, toTable: rel.to.key, fromCols: [rel.fromCol] }, byKey);
  const fdir = Math.sign(pts[1][0] - pts[0][0]) || 1;
  const tdir = Math.sign(pts.at(-2)[0] - pts.at(-1)[0]) || 1;
  out.push(`<g><title>${esc(rel.from.key + '.' + rel.fromCol + ' → ' + rel.to.key + '.' + rel.toCol)}</title>`
    + `<path d="${d}" fill="none" stroke="${T.edge}" stroke-width="1.4" stroke-linejoin="round"/>`
    + marker(pts[0][0], fy, fdir, card.from) + marker(pts.at(-1)[0], ty, tdir, card.to) + '</g>');
}

for (const t of tables) {
  const g = [`<g transform="translate(${f1(t.x)} ${f1(t.y)})">`];
  g.push(`<rect x="0.5" y="0.5" width="${f1(t.w - 1)}" height="${f1(t.h - 1)}" rx="${R}" fill="${T.tableBg}"/>`);
  t.columns.forEach((c, i) => {
    if (i % 2 === 1 && i < t.columns.length - 1) g.push(`<rect x="1" y="${HEADER_H + i * ROW_H}" width="${f1(t.w - 2)}" height="${ROW_H}" fill="${T.rowAlt}"/>`);
  });
  g.push(`<path d="M0.5 ${HEADER_H} V${R + 0.5} a${R} ${R} 0 0 1 ${R} -${R} H${f1(t.w - R - 0.5)} a${R} ${R} 0 0 1 ${R} ${R} V${HEADER_H} Z" fill="${T.header}"/>`);
  g.push(`<line x1="0.5" y1="${HEADER_H + 0.5}" x2="${f1(t.w - 0.5)}" y2="${HEADER_H + 0.5}" stroke="${T.divider}"/>`);
  g.push(`<text x="${PAD_X}" y="${HEADER_H / 2 + 6}" font-family="${SANS}" font-size="14" font-weight="600" fill="${T.headerText}">${esc(t.name)}</text>`);
  g.push(`<text x="${f1(t.w - PAD_X + 2)}" y="${HEADER_H / 2 + 5}" text-anchor="end" font-family="${MONO}" font-size="11" fill="${T.typeText}">${t.columns.length}</text>`);
  t.columns.forEach((c, i) => {
    const cy = HEADER_H + i * ROW_H + ROW_H / 2;
    const icon = c.pk ? [ICON_PK, T.pk] : c.fk ? [ICON_FK, T.fk] : null;
    if (icon) g.push(`<path d="${icon[0]}" transform="translate(${PAD_X - 1} ${cy - 6.5}) scale(${f1(13 / 24 * 1000) / 1000})" fill="none" stroke="${icon[1]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>`);
    g.push(`<text x="${PAD_X + BADGE_W - 6}" y="${cy + 4.5}" font-family="${MONO}" font-size="13"${c.pk ? ' font-weight="700"' : ''} fill="${c.pk ? T.headerText : T.rowText}">${esc(c.name)}</text>`);
    g.push(`<text x="${f1(t.w - PAD_X + 2.5)}" y="${cy + 4}" text-anchor="end" font-family="${MONO}" font-size="12" fill="${T.typeText}">${esc(c.type)}</text>`);
  });
  g.push(`<rect x="0.5" y="0.5" width="${f1(t.w - 1)}" height="${f1(t.h - 1)}" rx="${R}" fill="none" stroke="${T.tableBorder}"/>`);
  g.push('</g>');
  out.push(g.join(''));
}
out.push('</svg>');
fs.writeFileSync(dest, out.join('\n'));
console.log('DBML:', tables.length, 'tables,', relations.length, 'relations ->', dest);
