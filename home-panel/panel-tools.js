
// Local tablet tools. No background camera connection or device actions on load.
const bar=document.querySelector('header');
const clock=document.createElement('button');clock.id='clock';clock.title='万年历';
clock.append(bar.querySelector('time'),$('date'));bar.prepend(clock);
clock.insertAdjacentHTML('afterend','<button id="weather">设置天气</button><button id="scenes">场景</button><button id="monitor">客厅摄像</button><button id="standby">屏保</button>');
bar.insertAdjacentHTML('beforeend','<button id="fs"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 7V2H7 M13 2H18V7 M18 13V18H13 M7 18H2V13"/></svg><span>全屏</span></button>');
document.body.insertAdjacentHTML('beforeend',`<dialog id="panelDialog"><section><b id="heading"></b><button id="done">关闭</button></section><div id="content"></div></dialog><button id="sleep" hidden aria-label="唤醒中控"><time></time><div></div><small></small><span id="guestWifi" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 8Q12 0 22 8M5 12Q12 6 19 12M8.5 16Q12 13 15.5 16" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"/><circle cx="12" cy="19.5" r="1.6" fill="currentColor"/></svg><span id="wifiName"></span><span id="wifiPass"></span></span></button>`);
const dlg=$('panelDialog'),content=$('content');
function showPanel(title){$('heading').textContent=title;content.replaceChildren();if(!dlg.open)dlg.showModal();dlg.scrollTop=0}
$('done').onclick=()=>dlg.close();
function el(tag,text,container=content,cls=''){const node=document.createElement(tag);node.textContent=text;node.className=cls;container.append(node);return node}
function action(name,fn,container=content,cls=''){const b=el('button',name,container,cls);b.onclick=fn;return b}
function store(key,value){try{localStorage.setItem('pad.'+key,JSON.stringify(value))}catch{el('p','本机存储不可用，关闭后不会保留设置。')}}
function load(key,fallback){try{return JSON.parse(localStorage.getItem('pad.'+key))??fallback}catch{return fallback}}
const frame=window.frameElement||document.documentElement;
const fullscreen=()=>frame.getRootNode().fullscreenElement===frame;
const leaveFull=()=>fullscreen()?frame.ownerDocument.exitFullscreen():Promise.resolve();
$('fs').onclick=async()=>{try{if(fullscreen())await leaveFull();else await frame.requestFullscreen({navigationUI:'hide'})}catch{$('note').textContent='当前浏览器不支持全屏，请在 Chrome 中打开中控'}};
const session=new AbortController();window.addEventListener('pagehide',()=>session.abort());
frame.ownerDocument.addEventListener('fullscreenchange',()=>{$('fs').lastElementChild.textContent=fullscreen()?'退出':'全屏';requestAnimationFrame(fitViewport);stayAwake()},{signal:session.signal});
const details=$('detail').onclick;$('detail').onclick=async()=>{await leaveFull();details()};
let lock=null,delay=load('delay',3),lastUse=Date.now();
async function stayAwake(){
 if(document.hidden||(!delay&&!fullscreen())){await lock?.release();lock=null;return}
 if(!navigator.wakeLock||lock&&!lock.released)return;
 try{lock=await navigator.wakeLock.request('screen')}catch{lock=null}
}
function dateLine(d){const l=Solar.fromDate(d).getLunar();return l.getMonthInChinese()+'月'+l.getDayInChinese()+(l.getJieQi()?' · '+l.getJieQi():'')}
function sleepClock(d=new Date()){
 const s=$('sleep'),m=d.getMinutes(),minutes=d.getHours()*60+m;
 const day=[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
 const daily=forecast?.daily,index=daily?.time?.indexOf(day)??-1;
 function solarMinute(key,fallback){
  const hm=daily?.[key]?.[index]?.match(/T(\d\d):(\d\d)/);
  return hm?Number(hm[1])*60+Number(hm[2]):fallback
 }
 const rise=solarMinute('sunrise',420),set=solarMinute('sunset',1140);
 const phase=minutes<rise-32||minutes>=set+32?'night':minutes<rise+42?'dawn':minutes>=set-42?'dusk':'day';
 const code=Math.abs(d.getTime()-forecast?.at)<5400000?forecast?.current?.weather_code:daily?.weather_code?.[index];
 const weather=code==null?'unknown':code===0?'clear':code<=2?'cloudy':code===3?'overcast':code<=48?'fog':code>=95?'storm':code>=71&&code<=77||code===85||code===86?'snow':'rain';
 const stamp=[day,minutes,phase,weather,innerWidth,innerHeight,$('weather').textContent].join('|');
 if(s.dataset.stamp===stamp)return;
 s.dataset.stamp=stamp;s.dataset.phase=phase;s.dataset.sky=weather;
 const progress=Math.min(1,Math.max(0,(minutes-rise)/(set-rise)));
 s.style.setProperty('--sun-x',Math.round(180*(progress-.5))+'px');
 s.style.setProperty('--sun-y',Math.round(118-140*Math.sin(progress*Math.PI))+'px');
 s.dataset.side=Math.floor(minutes/10)%2?'right':'left';
 s.querySelector('time').textContent=d.toTimeString().slice(0,5);
 s.querySelector('div').textContent=d.toLocaleDateString('zh-CN',{month:'long',day:'numeric',weekday:'long'})+(typeof Solar!=='undefined'?'  ·  农历'+dateLine(d):'');
 s.querySelector('small').textContent=(city?$('weather').textContent+'   ·   ':'')+'轻触唤醒';
 s.style.setProperty('--sx',((m%5)-2)*1.5+'vw');s.style.setProperty('--sy',((m%7)-3)*1.25+'vh');
 s.querySelector('.night-art').setAttribute('preserveAspectRatio',innerWidth<innerHeight?'xMaxYMid slice':'xMidYMid slice');
}
async function guestWifi(){
 const auth=load('isleAuth','');if(demo||!auth)return;
 try{
  const response=await fetch('http://127.0.0.1:1987/guest-wifi',{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Chat':'1'},body:JSON.stringify({auth}),signal:AbortSignal.timeout(4000)});
  const data=await response.json();if($('sleep').hidden||!data.ssid||!data.password)return;
  $('wifiName').textContent=data.ssid;$('wifiPass').textContent='密码 '+data.password;$('guestWifi').hidden=false;
 }catch{/* Keep the clock available while the local service is starting. */}
}
function enterSleep(){if(dlg.open)dlg.close();sleepClock();$('sleep').hidden=false;$('sleep').focus({preventScroll:true});guestWifi()}
$('sleep').onclick=e=>{e.stopPropagation();lastUse=Date.now();$('sleep').hidden=true;$('guestWifi').hidden=true;$('wifiName').textContent=$('wifiPass').textContent=''};
for(const type of ['pointerdown','pointerup','keydown','wheel'])document.addEventListener(type,()=>lastUse=Date.now(),{passive:true,capture:true});
document.addEventListener('visibilitychange',()=>{lastUse=Date.now();stayAwake();if(!document.hidden)updateWeather()});
$('standby').onclick=()=>{showPanel('屏保与常亮');el('p','按日出、日落和天气切换风景，时钟每分钟移位，每 10 分钟换边。轻触唤醒，不改系统亮度。');const choices=el('div','',content,'options');for(const minutes of [1,3,5,10,30,0])action(minutes?minutes+' 分钟':'跟随系统',()=>{delay=minutes;store('delay',delay);stayAwake();$('standby').click()},choices,delay===minutes?'on':'');el('p',lock&&!lock.released?'页面常亮已生效 · 长时间使用建议连接电源':'常亮未生效，系统可能先锁屏。');action('立即进入屏保',enterSleep,content,'primary')};
setInterval(()=>{if(document.hidden)return;if(!$('sleep').hidden)sleepClock();else if(delay>0&&!dlg.open&&Date.now()-lastUse>=delay*60000)enterSleep()},2000);
stayAwake();
// Calendar calculations are local, including solar terms.
let focusDay=new Date();
function calendar(){
 showPanel('万年历');const y=focusDay.getFullYear(),m=focusDay.getMonth(),d=focusDay.getDate();
 const nav=el('section','');const jump=delta=>{let end=new Date(y,m+delta+1,0);if(end.getFullYear()<1900||end.getFullYear()>2100)return;focusDay=new Date(y,m+delta,Math.min(d,end.getDate()));calendar()};
 action('‹',()=>jump(-1),nav);const pick=el('input','',nav);pick.type='month';pick.min='1900-01';pick.max='2100-12';pick.value=y+'-'+String(m+1).padStart(2,'0');pick.onchange=()=>{if(pick.value&&pick.validity.valid){const [year,month]=pick.value.split('-').map(Number);jump((year-y)*12+month-1-m)}};action('›',()=>jump(1),nav);action('今天',()=>{focusDay=new Date();calendar()},nav);
 const grid=el('div','',content,'seven');for(const day of '一二三四五六日')el('small',day,grid);
 for(let k=0;k<(new Date(y,m,1).getDay()+6)%7;k++)el('span','',grid);
 for(let k=1;k<=new Date(y,m+1,0).getDate();k++){
  const dt=new Date(y,m,k,12),l=Solar.fromDate(dt).getLunar(),term=l.getJieQi();
  const b=action(k,()=>{focusDay=dt;calendar()},grid,k===d?'on':dt.toDateString()===new Date().toDateString()?'today':term?'seasons':'');el('small',term||(l.getDay()===1?l.getMonthInChinese()+'月':l.getDayInChinese()),b)
 }
 const ln=Solar.fromDate(focusDay).getLunar(),next=ln.getNextJieQi();el('p',`${m+1}月${d}日 · 农历${dateLine(focusDay)} · ${ln.getYearInGanZhi()}${ln.getYearShengXiao()}年`);el('p',`下个节气：${next.getName()} · ${next.getSolar().toYmd()}`)
}
clock.onclick=()=>{focusDay=new Date();calendar()};
// Submit only a selected city to the weather service, not the HA household coordinates.
let city=load('city',null),forecast=load('forecast',null),pendingWeather=false,lastTry=0;
function sky(n){return n===0?'晴':n<=2?'多云':n===3?'阴':n<=48?'雾':n<=57?'毛毛雨':n<=67?'雨':n<=77?'雪':n<=82?'阵雨':n<=86?'阵雪':'雷雨'}
function weatherLabel(){const age=Date.now()-forecast?.at;return !city?'设置天气':!forecast?city.name+' · —':city.name+' '+sky(forecast.current.weather_code)+' '+Math.round(forecast.current.temperature_2m)+'°'+(age>5400000?' · 旧':'')}
async function citySearch(query,hostEl){
 hostEl.replaceChildren();el('p','正在查询…',hostEl);
 try{const res=await fetch('https://geocoding-api.open-meteo.com/v1/search?count=8&language=zh&countryCode=CN&name='+encodeURIComponent(query),{signal:AbortSignal.timeout(12000)});if(!res.ok)throw Error();const {results=[]}=await res.json();hostEl.replaceChildren();if(!results.length)el('p','没找到城市，请试试城市拼音或去掉“市”字。',hostEl);
 for(const c of results)action([c.admin1,c.admin2,c.name].filter(Boolean).join(' · '),()=>{city={name:c.name,lat:+c.latitude.toFixed(1),lon:+c.longitude.toFixed(1)};forecast=null;store('city',city);store('forecast',null);lastTry=0;weatherPane();updateWeather()},hostEl)
 }catch{hostEl.replaceChildren();el('p','城市查询暂不可用，请检查网络后重试。',hostEl)}
}
async function updateWeather(){
 $('weather').textContent=weatherLabel();
 if(!city||pendingWeather||Date.now()-lastTry<300000||(forecast?.daily?.sunrise?.length&&Date.now()-forecast.at<1800000))return;
 const place=city;pendingWeather=true;lastTry=Date.now();
 try{const r=await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${place.lat}&longitude=${place.lon}&timezone=Asia%2FShanghai&current=temperature_2m,relative_humidity_2m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset&forecast_days=5`,{signal:AbortSignal.timeout(15000)});if(!r.ok)throw Error();const data=await r.json();if(place!==city||!Number.isFinite(data.current?.temperature_2m)||!data.daily?.time?.length)return;forecast={current:data.current,daily:data.daily,at:Date.now()};store('forecast',forecast)}catch{}finally{pendingWeather=false;$('weather').textContent=weatherLabel();if(place!==city)updateWeather();else if(dlg.open&&$('heading').textContent==='天气预报'&&!content.querySelector('input'))weatherPane()}
}
function weatherPane(change=false){showPanel('天气预报');if(city&&!change){el('strong',weatherLabel());
 if(forecast){el('p',`湿度 ${forecast.current.relative_humidity_2m}% · 数据时间 ${forecast.current.time.replace('T',' ')}`);const d=forecast.daily;d.time.forEach((date,i)=>{const row=el('div','',content,'line');el('span',date.slice(5),row);el('span',sky(d.weather_code[i]),row);el('strong',Math.round(d.temperature_2m_min[i])+'° / '+Math.round(d.temperature_2m_max[i])+'°',row)})}
 else el('p',pendingWeather||!lastTry?'正在获取天气…':'预报暂不可用，请检查网络。');const row=el('div','',content,'options');action('切换城市',()=>weatherPane(true),row);action('刷新',()=>{if(pendingWeather)return;lastTry=0;if(forecast)forecast.at=0;updateWeather();weatherPane()},row)
 }else{el('p','输入所在城市，点选查询结果。不使用家庭精确位置。');const form=el('form','');const input=el('input','',form);input.placeholder='城市名称或拼音';input.maxLength=30;input.required=true;el('button','搜索',form,'primary');const list=el('div','',content,'stack');form.onsubmit=e=>{e.preventDefault();if(input.value.trim())citySearch(input.value.trim(),list)}}
 const source=el('a','天气数据 · Open-Meteo');source.href='https://open-meteo.com/';source.target='_blank';source.rel='noreferrer';source.style.cssText='font-size:12px;padding:0;border:0;min-height:30px;margin-top:10px'
}
$('weather').onclick=()=>weatherPane();updateWeather();setInterval(()=>{if(!document.hidden)updateWeather()},300000);
// Remove the former entry main light from saved scenes without shifting the last three actions.
function migrateLights(){
 for(let i=0;i<4;i++){
  const v=load('plan'+i,null);
  if(Array.isArray(v)&&v.length===16){store('beforeEntry.plan'+i,v);v.splice(12,1);store('plan'+i,v)}
 }
 for(const key of ['jobs','extras']){
  const data=load(key,null);if(!data)continue;
  let changed=false;
  for(const [id,item] of Object.entries(data)){
   if(item.source==='玄关主灯'){delete data[id];changed=true;continue}
   if(!item.lights||!Object.hasOwn(item.lights,'玄关主灯'))continue;
   delete item.lights['玄关主灯'];changed=true;
   if(!Object.keys(item.lights).length&&!Object.keys(item.climates||{}).length&&!item.reminder)delete data[id];
  }
  if(changed){store('beforeEntry.'+key,load(key,null));store(key,Array.isArray(data)?data.filter(Boolean):data)}
 }
}
migrateLights();
const presets=['回家','离家','睡眠','观影'];
function plan(i){
 const original=fixtures.map(([name])=>{
  if(i===0)return ['客厅大灯','过道灯'].includes(name)?1:0;
  if(i===1)return -1;
  if(i===2)return name==='主卧灯'?-1:0;
  return name==='电视墙'?1:['沙发射灯','阳台射灯','客厅大灯','餐桌灯'].includes(name)?-1:0
 });
 const saved=load('plan'+i,original);
 return Array.isArray(saved)&&saved.length===fixtures.length&&saved.every(x=>[-1,0,1].includes(x))?saved:original
}
function scenes(){
 showPanel('场景');el('p','点场景名称立即执行。要查看或修改灯光，请点右侧编辑。');
 presets.forEach((name,i)=>{
  const row=el('div','',content,'line scene-line');
  action(name,()=>runPlan(i),row,'primary');
  const values=plan(i);el('span',`开 ${values.filter(v=>v===1).length} 路 · 关 ${values.filter(v=>v===-1).length} 路`,row);
  action('编辑',()=>editPlan(i),row).setAttribute('aria-label','编辑'+name);
 });
}
$('scenes').onclick=scenes;
function editPlan(i){const values=plan(i);showPanel('编辑 · '+presets[i]);const row=el('section','');action('取消',()=>$('scenes').click(),row);action('保存',()=>{store('plan'+i,values);$('scenes').click()},row,'primary');fixtures.forEach(([name],k)=>{const line=el('div','',content,'line');el('span',name,line);for(const v of [0,1,-1])action(v===0?'保持':v===1?'开':'关',e=>{values[k]=v;for(const b of line.querySelectorAll('button'))b.classList.toggle('on',b===e.currentTarget)},line,values[k]===v?'on':'')})}
async function runPlan(i){if(busy||(!demo&&(!config.live||!host()?.connected))){$('note').textContent=busy?'已有操作正在执行':'未连接，场景未执行';return}const values=plan(i);if(demo){values.forEach((v,k)=>{if(v)lights[k]=v===1});dlg.close();render();return}
 const actions={on:[],off:[]};let skip=0;
 values.forEach((v,k)=>{if(!v)return;const id=config.lights[k],state=read(id)?.state,target=v===1?'on':'off';if(!id.startsWith('switch.')||!['on','off'].includes(state))skip++;else if(state!==target)actions[target].push(id)});
 dlg.close();busy=true;render();$('note').textContent='正在提交照明场景…';let n=0;
 try{for(const key of ['on','off']){const ids=actions[key];if(!ids.length)continue;await Promise.race([host().callService('switch','turn_'+key,{entity_id:ids}),new Promise((_,reject)=>setTimeout(reject,15000))]);n+=ids.length}
 $('note').textContent=`${presets[i]} · 已提交 ${n} 路，离线跳过 ${skip} 路 · 以灯光回报为准`}
 catch{$('note').textContent='部分操作结果未知，请检查灯光状态'}finally{busy=false;render()}
}
$('monitor').onclick=async()=>{showPanel('客厅摄像机');const h=host();const id=Object.keys(h?.states||{}).find(k=>/^switch\.chuangmi_cn_\d+_069a01_on_p_2_1$/.test(k));const state=read(id)?.state;
 el('p','小米智能摄像机 3 云台版 · '+(state==='on'?'已开启':state==='off'?'已关闭':'状态未知'));
 const cam=Object.keys(h?.states||{}).find(k=>k.startsWith('camera.')&&/客厅|069a01/.test(k+' '+h.states[k].attributes.friendly_name));
 if(cam)action('查看实时画面',async()=>{dlg.close();await leaveFull();parent.document.querySelector('home-assistant').dispatchEvent(new CustomEvent('hass-more-info',{detail:{entityId:cam},bubbles:true,composed:true}))},content,'primary');
 else {
  el('p','点击“查看实时画面”开始播放，关闭窗口即停止。如果画面中断，可再次点击重连。');
  if(demo)return;
  const player=el('div','');
  const options=el('div','',content,'options');
  action('查看实时画面',()=>{
   player.replaceChildren();const frame=el('iframe','',player);frame.title='客厅实时视频';frame.allow='autoplay; fullscreen';frame.style='border:0;width:100%;aspect-ratio:16/9;background:black';frame.src='http://127.0.0.1:1984/stream.html?src=living&mode=mse&background=false';
  },options,'primary');
  const link=el('a','配置摄像机',options);link.href='http://127.0.0.1:1984/add.html';link.target='_blank';link.rel='noopener noreferrer';
  dlg.addEventListener('close',()=>player.replaceChildren(),{once:true});
 }

};
