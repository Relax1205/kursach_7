// DBML → SQL to ER Diagram (локальный SVG для А4). Входы — DBML и координаты печатного макета.
import fs from 'node:fs';
import { Parser, ModelExporter } from '@dbml/core';
import renderer from '@softwaretechnik/dbml-renderer';
import { exportSVG } from './sqltoerdiagram/svg-export.js';
import { ROW_H, HEADER_H, columnY, THEMES } from './sqltoerdiagram/renderer.js';

const [, , src, dest, sql, original] = process.argv;
const source = fs.readFileSync(src,'utf8');
const model = new Parser().parse(source,'dbmlv2');
const schema = model.schemas[0];
fs.writeFileSync(sql,ModelExporter.export(model,'postgres'));
if (original) {
  // У дополнительного экспортёра нет поддержки checks. В основной модели и SQL они остаются.
  const view = source.replace(/  checks \{[^}]*\}/g,'').replaceAll('"integer[]"','integer[]');
  fs.writeFileSync(original,renderer.run(view,'svg'));
}
const report = await import('./dbml_report_layout.mjs');
function place({layout, routes}, forReport) {
  const tables=schema.tables.map(t=>{
    const [x,y,w]=layout[t.name];
    const columns=t.fields.map(f=>({name:f.name,type:f.type.type_name.replaceAll('"',''),
      pk:!!f.pk,nn:!!f.not_null,unique:!!f.unique}));
    return {x,y,w,h:HEADER_H+columns.length*ROW_H,name:t.name,key:t.name,columns};
  });
  const byName=new Map(tables.map(t=>[t.key,t]));
  const relations=schema.refs.map(ref=>{
    const fk=ref.endpoints.find(e=>e.relation==='*'), pk=ref.endpoints.find(e=>e.relation==='1');
    const a=byName.get(fk.tableName), b=byName.get(pk.tableName);
    const key=a.name+'.'+fk.fieldNames[0];
    const col=a.columns.find(c=>c.name===fk.fieldNames[0]);
    if (col.fk || !b.columns.find(c=>c.name===pk.fieldNames[0])?.pk) throw Error(key);
    col.fk=true;
    const [sides,via,offset]=routes[key];
    const y=a.y+columnY(a,col.name), Y=b.y+columnY(b,pk.fieldNames[0])+offset;
    const points=[[a.x+(sides[0]==='R'?a.w:0),y],[via[0],y]];
    if (via.length===3) points.push([via[0],via[1]],[via[2],via[1]]);
    points.push([via.at(-1),Y],[b.x+(sides[1]==='R'?b.w:0),Y]);
    for(let i=1;i<points.length;i++){
      const [x0,y0]=points[i-1],[x1,y1]=points[i];
      for(const t of tables){
        if(Math.min(x0,x1)<t.x+t.w && Math.max(x0,x1)>t.x &&
           Math.min(y0,y1)<t.y+t.h && Math.max(y0,y1)>t.y) throw Error(key+' пересекает '+t.name);
      }
    }
    return {fromTable:a.name,toTable:b.name,fromCols:fk.fieldNames,toCols:pk.fieldNames,points,offset};
  });
  if (relations.length!==Object.keys(routes).length) throw Error('Состав связей изменился');
  if (forReport) {
    for (const t of tables) for (const column of t.columns) {
      // Альтернативное написание того же типа PostgreSQL для печати.
      if (column.type === 'integer[]') column.type = 'integer ARRAY';
    }
  }
  return {tables, relations};
}
const {tables, relations} = place(report, true);
THEMES.paper = {...THEMES.light, bg:'#f3f6fa',header:'#ebf0f6',tableBg:'#ffffff',
  rowAlt:'#f8fafd',tableBorder:'#c6d1de', divider:'#d9e1eb',headerText:'#172534',
  edge:'#8599b0',rowText:'#24374b',typeText:'#485e76',pk:'#d18b16',fk:'#2767d6'};
const result=exportSVG({tables,relations},'paper',[],null,{pad:14,rightMargin:38,cardShadow:true});
fs.writeFileSync(dest,result);
console.log('DBML:',tables.length, 'tables,', relations.length, 'relations.');

if (process.argv[6]) {
  const split = await import('./dbml_split.mjs');
  const view = place(split, false);
  THEMES.print={...THEMES.light,bg:'#f6f8fb',header:'#e4ecf7',tableBorder:'#b4c6de',
    edge:'#597698',rowText:'#132e4a',typeText:'#365676',pk:'#ae6800',fk:'#165fbd'};
  fs.writeFileSync(process.argv[6],split.renderSplit(view.tables,view.relations));
}
