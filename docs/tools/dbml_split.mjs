// Дополнительное представление той же физической модели. Поля и связи берутся из DBML.
import { exportSVG } from './sqltoerdiagram/svg-export.js';
import { ROW_H, HEADER_H, columnY, THEMES } from './sqltoerdiagram/renderer.js';

export function renderSplit(tables, relations) {
  const ordinary = relations.filter(r => r.toTable !== 'account');
  const references = relations.filter(r => r.toTable === 'account');
  const upper = exportSVG({tables: tables.filter(t => t.key !== 'account'), relations:ordinary},
      'print', [], null, {pad:20,rightMargin:25});
  // В нижнем фрагменте показываем только поля, участвующие в связях с account.
  const layout = {
    computer:[20,0], recognition_rule:[20,54], contract:[20,108], seat_assignment:[20,162],
    account:[483,80], request:[942,0], event:[942,82], event_history:[942,162]
  };
  const lowerTables = tables.filter(t => layout[t.key]).map(t => {
    const [x,y] = layout[t.key];
    const columns = t.key === 'account' ? t.columns :
        t.columns.filter(f => references.some(r => r.fromTable===t.key && r.fromCols[0]===f.name));
    return {...t, columns, x, y, w:274, h:HEADER_H+columns.length*ROW_H};
  });
  const idx = new Map(lowerTables.map(t=>[t.key,t]));
  const account = idx.get('account');
  const lanes = {
    'computer.responsible_id':[420,-6],
    'recognition_rule.created_by_id':[354,-2],
    'contract.created_by_id':[354,2],
    'seat_assignment.assigned_by_id':[420,6],
    'request.requested_by_id':[822,-6],
    'request.decided_by_id':[884,-2],
    'event.assignee_id':[884,2],
    'event_history.account_id':[822,6]
  };
  const lowerRefs = references.map(r=>{
    const col = r.fromCols[0], t = idx.get(r.fromTable);
    const [via,offset] = lanes[t.key+'.'+col];
    const right = t.x > account.x;
    const start = t.x + (right ? 0:t.w), end = account.x + (right ? account.w:0);
    const y = t.y+columnY(t,col), Y=account.y+columnY(account,r.toCols[0])+offset;
    return {...r, points:[[start,y],[via,y],[via,Y],[end,Y]],offset};
  });
  const lower = exportSVG({tables:lowerTables,relations:lowerRefs},'print',[],null,{pad:20});
  const body = svg => svg.slice(svg.indexOf('>')+1,svg.lastIndexOf('</svg>'));
  const bg = THEMES.print.bg;
  const counts = tables.length + ' таблиц   ·   ' + relations.length + ' связи';
  const inner = body(lower).replace(/<text [^>]+font-size="11"[^>]*>\d+<\/text>/g,'');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1236" height="1016" viewBox="0 0 1236 1016" font-family="Arial">
    <title>Физическая модель данных. ${counts}</title>
    <rect width="1236" height="1016" fill="${bg}"/>
    <text x="20" y="29" font-size="21" font-weight="700" fill="#132e4a">Учёт ПО и лицензий</text>
    <text x="1215" y="29" font-size="16" text-anchor="end" fill="#365676">${counts}</text>
    <g transform="translate(0 41)">${body(upper)}</g>
    <g transform="translate(663 503)" font-size="15" fill="#365676">
      <text y="20" font-size="16" fill="#132e4a" font-weight="700">Основная схема</text>
      <text y="46">${ordinary.length} связей между таблицами</text>
      <text y="87">Связи с account.id</text>
      <text y="108">показаны внизу.</text>
    </g>
    <path d="M20 727H1216" stroke="#b4c6de"/>
    <text x="20" y="760" font-size="21" font-weight="700" fill="#132e4a">Ссылки на учётные записи</text>
    <text x="1215" y="760" font-size="16" text-anchor="end" fill="#365676">${references.length} связей из ${lowerTables.length-1} таблиц   ·   В повторённых таблицах показаны только ссылки на account.id</text>
    <g transform="translate(0 785)">${inner}</g>
  </svg>`;
}

export const layout = {
  installation:[20,24,237], product_policy:[20,268,237], vendor:[20,425,237], recognition_rule:[20,518,237],
  computer:[329,24,231], product:[329,305,231], contract:[329,482,231],
  seat_assignment:[663,24,220], license:[663,248,220], account:[663,454,220],
  request:[970,24,221], event:[970,266,221], event_history:[970,508,221]
};
// Стороны полей, направляющие для линии, смещение внутри строки ID.
// Маршруты не определяют ключи или таблицы назначения. Их задаёт только DBML.
export const routes = {
  'installation.computer_id':['RL',[302],0],
  'installation.product_id':['RL',[277],-6],
  'product_policy.product_id':['RL',[310],0],
  'recognition_rule.product_id':['RL',[285],6],
  'product.vendor_id':['LR',[298],0],
  'recognition_rule.created_by_id':['RL',[306,668,601],6],
  'seat_assignment.computer_id':['LR',[585],4],
  'seat_assignment.license_id':['LL',[632],-4],
  'seat_assignment.assigned_by_id':['LL',[644],-6],
  'computer.responsible_id':['RL',[578],-2],
  'contract.created_by_id':['RL',[588],2],
  'license.product_id':['LR',[615],0],
  'license.contract_id':['LR',[625],0],
  'request.product_id':['LR',[934,195,593],-6],
  'request.requested_by_id':['LR',[923],-6],
  'request.decided_by_id':['LR',[935],-2],
  'request.license_id':['LR',[903],-4],
  'event.computer_id':['LR',[952,12,578],-4],
  'event.product_id':['LR',[904,436,605],6],
  'event.license_id':['LR',[914],4],
  'event.request_id':['RR',[1224],0],
  'event.assignee_id':['LR',[946],2],
  'event_history.event_id':['RR',[1211],0],
  'event_history.account_id':['LR',[911],6]
};
