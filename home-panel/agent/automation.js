;(()=>{
 const rooms=['客厅','主卧','次卧','书房'],names=fixtures.map(x=>x[0]);
 const modes={off:'关闭',auto:'自动',heat:'制热',cool:'制冷',dry:'除湿',fan_only:'送风',low:'低',medium:'中',high:'高',full:'强劲',silent:'静音'};
 Object.assign(statusText,{start:'洗衣中',standby:'待机',end:'已完成',fault:'故障',delay:'预约中'});
 function snapshot(){
  const air=Object.fromEntries(rooms.map((room,i)=>{const x=read(config.air[i]),a=x?.attributes||{};return [room,{mode:x?.state??'unknown',temperature:a.temperature,current:a.current_temperature,fan:a.fan_mode,modes:a.hvac_modes||[],fans:a.fan_modes||[],min:a.min_temp,max:a.max_temp,step:a.target_temp_step||1}]}));
  const remaining=read(config.remaining),sensor=k=>read(config.washer.replace(/_status$/,'_'+k))?.state;
  const cam=Object.keys(host()?.states||{}).find(k=>/^switch\.chuangmi_cn_\d+_069a01_on_p_2_1$/.test(k));
  return {air,washer:{state:read(config.washer)?.state||'unknown',progress:sensor('progress'),program:sensor('program'),remaining:remaining?remaining.state+(remaining.attributes.unit_of_measurement||''):'unknown'},camera:read(cam)?.state||'unknown',weather:$('weather').textContent,jobs:load('jobs',[]),extras:load('extras',{}),memory:load('memory',{})};
 }
 function save(k,v){store(k,v);if(JSON.stringify(load(k,null))!==JSON.stringify(v))throw Error('保存失败')}
 function describe(p){
  const parts=[];
  for(const [lamp,value] of Object.entries(p.lights||{}))parts.push((value==='on'?'开':'关')+' '+lamp);
  for(const [room,a] of Object.entries(p.climates||{}))parts.push([room+'空调',modes[a.mode],a.temperature!=null?a.temperature+'°C':'',a.fan?'风速'+modes[a.fan]:''].filter(Boolean).join(' '));
  if(p.reminder)parts.push('提醒：'+p.reminder);
  const triggers={once:'一次 '+p.when,daily:'每天 '+p.when,above:p.source+'升至高于 '+p.when+'°C',below:p.source+'降至低于 '+p.when+'°C',light_on:p.source+'开启时',light_off:p.source+'关闭时',washer_end:'洗衣完成时'};
  if(p.trigger)parts.unshift(triggers[p.trigger]);return parts.join(' · ')
 }
 function commands(p){
  const calls=[],air=snapshot().air;
  for(const [lamp,value] of Object.entries(p.lights||{})){
   const id=config.lights[names.indexOf(lamp)];if(!id?.startsWith('switch.')||!['on','off'].includes(value)||!['on','off'].includes(read(id)?.state))throw Error('灯状态不可用');
   if(read(id).state!==value)calls.push(['switch','turn_'+value,{entity_id:id}])
  }
  for(const [room,x] of Object.entries(p.climates||{})){
   const id=config.air[rooms.indexOf(room)],a=air[room],t=x.temperature;
   if(!id?.startsWith('climate.')||a.mode==='unknown'||!Object.keys(x).length||Object.keys(x).some(k=>!['mode','temperature','fan'].includes(k))||('mode'in x&&!a.modes.includes(x.mode))||('fan'in x&&!a.fans.includes(x.fan))||('temperature'in x&&(!Number.isFinite(t)||t<a.min||t>a.max||(t-a.min)%a.step!==0))||(x.mode==='off'&&Object.keys(x).length>1))throw Error('空调状态或参数不可用');
   if(x.mode&&x.mode!==a.mode)calls.push(['climate','set_hvac_mode',{entity_id:id,hvac_mode:x.mode}]);
   if(t!=null)calls.push(['climate','set_temperature',{entity_id:id,temperature:t}]);
   if(x.fan)calls.push(['climate','set_fan_mode',{entity_id:id,fan_mode:x.fan}]);
  }
  return calls
 }
 async function execute(p,signal){
  if(demo||busy||!config.live||!host()?.connected)throw Error('设备不可用');
  const calls=commands(p);busy=true;render();
  try{for(const args of calls){signal?.throwIfAborted();await Promise.race([host().callService(...args),new Promise((_,reject)=>setTimeout(reject,12000))])}return calls.length?'已发送指令。':'已经是这个状态了。'}finally{busy=false;render()}
 }
 function condition(j,s){
  if(['above','below'].includes(j.trigger)){const v=s.air[j.source]?.current;if(!Number.isFinite(v))return null;return j.trigger==='above'?v>Number(j.when):v<Number(j.when)}
  if(j.trigger.startsWith('light_')){const state=read(config.lights[names.indexOf(j.source)])?.state;return ['on','off'].includes(state)?state===j.trigger.slice(6):null}
  return null
 }
 function detail(p,s){
  switch(p.operation){
   case 'devices':return '调整设备\n'+describe(p);
   case 'custom_save':return '保存场景「'+p.name+'」，不执行\n'+(Object.hasOwn(s.extras,p.name)?'原设置：'+describe(s.extras[p.name])+'\n新设置：':'')+describe(p);
   case 'custom_delete':return '删除场景「'+p.name+'」\n'+describe(s.extras[p.name]);
   case 'schedule':return '授权自动执行 · 北京时间\n'+describe(p)+'\n仅在中控页面运行时生效。到时不再确认，错过不补执行。';
   case 'cancel':return '删除自动任务\n'+describe(s.jobs.find(j=>j.id===p.id));
   case 'memory':return (p.value?'保存偏好（后续对话会提供给 DeepSeek）':'忘记偏好')+'\n'+p.name+'：'+(p.value||s.memory[p.name]);
   default:throw Error('未知操作')
  }
 }
 async function commit(p,before,signal){
  const now=snapshot(),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  for(const k of ['extras','memory','jobs'])if(!same(now[k],before[k]))throw Error('配置已有变化');
  if(p.operation==='devices'){
   for(const name of Object.keys(p.lights))if(read(config.lights[names.indexOf(name)])?.state!==before.lights[name])throw Error('灯状态已变');
   for(const room of Object.keys(p.climates))if(!same(now.air[room],before.air[room]))throw Error('空调状态已变');
   return execute(p,signal)
  }
  if(['__proto__','prototype','constructor'].includes(p.name))throw Error('名称不可用');
  if(p.operation==='memory'){if(p.value)now.memory[p.name]=p.value;else delete now.memory[p.name];save('memory',now.memory)}
  else if(p.operation==='custom_save'||p.operation==='custom_delete'){
   if(p.operation==='custom_save'){if(Object.keys(now.extras).length>=12&&!Object.hasOwn(now.extras,p.name))throw Error('自定义场景已满');now.extras[p.name]={lights:p.lights,climates:p.climates}}
   else delete now.extras[p.name];save('extras',now.extras)
  }else if(p.operation==='cancel'){save('jobs',now.jobs.filter(x=>x.id!==p.id))}
  else if(p.operation==='schedule'){
   if(p.trigger==='once'&&Date.parse(p.when)<=Date.now())throw Error('时间已过');
   if(p.trigger.startsWith('light_')&&now.jobs.some(j=>j.trigger.startsWith('light_')&&(Object.hasOwn(j.lights,p.source)||Object.hasOwn(p.lights,j.source))))throw Error('联动可能形成循环');
   if(now.jobs.some(j=>describe(j)===describe(p)))throw Error('已有该任务');
   const id=crypto.randomUUID().slice(0,8);save('edge'+id,condition(p,now));save('jobs',[...now.jobs,{...p,id}]);return '已保存自动任务 '+id+'。'
  }else throw Error('未知操作');
  return '配置已更新，未操作设备。'
 }
 function notify(text){
  const b=action(text+'　×',()=>b.remove(),document.body);b.style.cssText='position:fixed;inset:10% 5% auto;max-width:90vw;white-space:normal;z-index:2000;padding:14px';b.popover='manual';b.showPopover?.();setTimeout(()=>b.remove(),60000)
 }
 function due(j,s,now,ended){
  const china=new Date(now+28800000).toISOString(),day=china.slice(0,10),k='edge'+j.id;
  if(j.trigger==='once'){const dt=now-Date.parse(j.when);return dt<0?false:dt<60000?'run':'missed'}
  if(j.trigger==='daily'){if(china.slice(11,16)!==j.when||load(k,'')===day)return false;save(k,day);return 'run'}
  if(j.trigger==='washer_end')return ended?'run':false;
  const v=condition(j,s),old=load(k,null);if(v!==old)save(k,v);return v&&old===false?'run':false
 }
 async function tick(){
  if(demo||!config.live||!host()?.connected)return;
  const s=snapshot(),washer=read(config.washer),state=washer?.state,prev=load('washerState',''),now=Date.now();
  const ended=['end','finished'].includes(state)&&!['end','finished'].includes(prev)&&(!!prev||now-Date.parse(washer.last_changed)<600000);
  if(state&&state!==prev)save('washerState',state);
  if(ended)window.padLaundry();
  const queue=[];let changed=false;
  for(const j of s.jobs){const decision=due(j,s,now,ended);if(!decision)continue;
   if(j.trigger==='once')changed=true;
   if(decision==='run')queue.push(j);else notify('任务已过期，未执行：'+describe(j))
  }
  if(changed)save('jobs',s.jobs.filter(j=>j.trigger!=='once'||Date.parse(j.when)>now));
  for(const j of queue){
   if(j.reminder){notify(j.reminder);window.padSpeak(j.reminder)}
   if(Object.keys(j.lights).length||Object.keys(j.climates).length){try{notify(describe(j)+' · '+await execute(j))}catch{notify('任务未完成或结果未知，请核对：'+describe(j))}}
  }
 }
 if(!demo)setInterval(()=>!document.hidden&&navigator.locks.request('isle-scheduler',{ifAvailable:true},lock=>lock&&tick()).catch(()=>{$('note').textContent='请检查自动任务或本机存储'}),2000);
 const menu=$('scenes').onclick;
 $('scenes').onclick=()=>{menu();const s=snapshot();for(const [name,p] of Object.entries(s.extras)){
  const row=el('div','',content,'line scene-line');
  action(name,async()=>{if(busy||demo)return;dlg.close();try{$('note').textContent=name+' · '+await execute(p)}catch{$('note').textContent=name+' · 请核对设备状态'}},row,'primary');
  el('span',describe(p),row);
 }
 if(s.jobs.length||Object.keys(s.memory).length)action('自动任务与偏好',()=>{showPanel('自动任务与偏好');s.jobs.forEach(j=>el('p',j.id+' · '+describe(j)));Object.entries(s.memory).forEach(([k,v])=>el('p',k+'：'+v));el('p','可在小岛对话中按编号取消任务或删除偏好。')})};
 window.isleTools={snapshot,commit,detail,tick,commands,due}
})();
