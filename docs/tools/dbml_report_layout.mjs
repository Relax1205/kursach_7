// Расстановка для приложения А. Состав таблиц, полей и связей задаёт 12_database.dbml.
export const layout = {
  installation:[20,115,231], product_policy:[18,367,247], vendor:[72,524,168],
  recognition_rule:[52,603,239], computer:[310,81,232], product:[328,398,222],
  seat_assignment:[667,17,203], request:[706,195,198], account:[662,477,194],
  contract:[615,653,195], event:[1204,105,196], license:[1266,436,179],
  event_history:[1166,630,194]
};

// Стороны FK и PK, абсцисса вертикального участка и смещение в строке PK.
export const routes = {
  'installation.computer_id':['RL',[273],0],
  'installation.product_id':['RL',[283],-6],
  'product_policy.product_id':['RL',[296],0],
  'recognition_rule.product_id':['RL',[310],6],
  'product.vendor_id':['LR',[277],0],
  'recognition_rule.created_by_id':['RL',[564],7],
  'seat_assignment.computer_id':['LR',[600],-4],
  'seat_assignment.license_id':['RL',[1066],-5],
  'seat_assignment.assigned_by_id':['LL',[614],-4],
  'computer.responsible_id':['RL',[601],-7],
  'contract.created_by_id':['RR',[876],6],
  'license.product_id':['LR',[918],6],
  'license.contract_id':['LR',[1040],0],
  'request.product_id':['LR',[579],-6],
  'request.requested_by_id':['LL',[628],0],
  'request.decided_by_id':['LL',[642],4],
  'request.license_id':['RL',[1094],5],
  'event.computer_id':['LR',[562],4],
  'event.product_id':['LR',[1191],0],
  'event.license_id':['RR',[1463],0],
  'event.request_id':['LR',[1054],0],
  'event.assignee_id':['LR',[1025],-6],
  'event_history.event_id':['RR',[1483],0],
  'event_history.account_id':['LR',[1007],0]
};
