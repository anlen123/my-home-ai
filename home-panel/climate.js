// Use the same state and labels for the floor plan, model, and room selector.
const roomNames=['客厅','主卧','次卧','书房'];
const airLabels={cool:'冷风',heat:'热风',auto:'自动',dry:'除湿',fan_only:'送风',heat_cool:'自动'};
const windIcon='<svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M3 8h9a3 3 0 1 0-3-3M2 12h17a2.5 2.5 0 1 0-2.5-2.5M5 16h9a3 3 0 1 1-3 3"/></svg>';
const roomUI=thermal.map((b,i)=>{
 const z=zones[i];z.dataset.room=roomNames[i];z.textContent=roomNames[i];
 const roomTemp=document.createElement('span');z.append(roomTemp);
 const actual=document.createElement('span'),target=document.createElement('span');
 target.className='air-set';target.innerHTML=windIcon;const label=document.createElement('span');target.append(label);b.append(actual,target);
 return {z,b,roomTemp,actual,target,label};
});
function renderRooms(){
 roomUI.forEach(({z,b,roomTemp,actual,target,label},i)=>{
  const e=demo?null:read(config.air[i]),a=e?.attributes||{};
  const current=demo?[23.5,24.5,23,21.5][i]:a.current_temperature;
  const enabled=demo?(i===selected?ac:samples[i].ac):e&&e.state!=='off';
  const setting=demo?(i===selected?temp:samples[i].temp):a.temperature;
  const mode=demo?(enabled?['cool','heat','dry','auto'][i]:'off'):e?.state||'unknown';
  const wind=enabled?(airLabels[mode]||'开启'):'';
  const indoors=Number.isFinite(current)?current+'°C':'—';
  const detail=enabled?wind+(Number.isFinite(setting)&&mode!=='fan_only'?' '+setting+'°':''):'';
  const summary=roomNames[i]+' · 室温 '+indoors+' · '+(detail|| (mode==='off'?'空调关闭':'空调状态未知'));
  for(const node of [b,z]){
   if(node.dataset.hvacMode!==mode)node.dataset.hvacMode=mode;
   if(node.dataset.hvacLabel!==detail)node.dataset.hvacLabel=detail;
   node.setAttribute('aria-pressed',selected===i);node.setAttribute('aria-label',summary);
  }
  z.disabled=busy;z.title=summary;
  if(b.dataset.roomTemp!==indoors){b.dataset.roomTemp=roomTemp.textContent=actual.textContent=indoors}
  if(label.textContent!==detail)label.textContent=detail;
  target.hidden=!detail;
 });
}
