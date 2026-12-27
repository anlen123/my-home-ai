;(()=>{
 const dlg=el('div','',document.body,'isle');dlg.id='isleBubble';dlg.hidden=true;dlg.setAttribute('role','dialog');dlg.setAttribute('aria-label','小岛对话');
 const open=action('',()=>{if(dlg.open)return dlg.close();start();if(!demo&&load('isleAuth',''))padVoice.once()},bar);
 open.id='isle';open.title='小岛 · 语音对话';open.setAttribute('aria-label','小岛语音对话');open.setAttribute('aria-controls',dlg.id);open.setAttribute('aria-expanded','false');$('weather').after(open);
 open.innerHTML='<svg aria-hidden="true" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"><rect x="10" y="3" width="8" height="14" rx="4" fill="#ffe299" stroke="#ffe299"/><path d="M6 13a8 8 0 0 0 16 0M14 21v4m-4 0h8"/></svg>';
 const head=el('div','',dlg,'isleHead'),title=el('strong','小岛',head),more=action('',()=>{options.hidden=!options.hidden;more.setAttribute('aria-expanded',String(!options.hidden))},head),close=action('×',()=>dlg.close(),head);
 more.innerHTML='<svg aria-hidden="true" viewBox="0 0 22 22" fill="currentColor"><circle cx="4" cy="11" r="2"/><circle cx="11" cy="11" r="2"/><circle cx="18" cy="11" r="2"/></svg>';
 more.setAttribute('aria-label','语音设置');close.setAttribute('aria-label','收起对话');
 const options=el('div','',dlg,'suggest'),content=el('div','',dlg,'isleBody');
 dlg.close=()=>{if(!dlg.open)return;dlg.open=false;dlg.hidden=true;open.setAttribute('aria-expanded','false');dlg.dispatchEvent(new Event('close'))};
 function position(){
  if(!dlg.open)return;
  const r=open.getBoundingClientRect(),center=r.left+r.width/2,left=Math.max(10,Math.min(center-dlg.offsetWidth/2,innerWidth-dlg.offsetWidth-10));
  dlg.style.left=left+'px';dlg.style.top=r.bottom+13+'px';dlg.style.setProperty('--tip',(center-left)+'px');dlg.style.setProperty('--top',(r.bottom+23)+'px');
 }
 window.addEventListener('resize',position);
 document.addEventListener('pointerdown',e=>{if(dlg.open&&!dlg.contains(e.target)&&!open.contains(e.target)&&!content.querySelector('input')?.value)dlg.close()},true);
 document.addEventListener('keydown',e=>{if(dlg.open&&e.key==='Escape')dlg.close()});
 window.addEventListener('pad-voice-end',()=>dlg.close());
 const snapshot=()=>({...isleTools.snapshot(),lights:Object.fromEntries(fixtures.map(([n],i)=>[n,read(config.lights[i])?.state||'unavailable'])),scenes:Object.fromEntries(presets.map((s,i)=>[s,plan(i)])),temperatures:Object.fromEntries(thermal.map((b,i)=>[zones[i].dataset.room,b.dataset.roomTemp]))});
 async function request(route,payload,signal){
  const timeout=AbortSignal.timeout(65000);
  const r=await fetch('http://127.0.0.1:1987/'+route,{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Chat':'1'},body:JSON.stringify({...payload,auth:load('isleAuth','')}),signal:signal?AbortSignal.any([signal,timeout]):timeout});
  if(!r.ok)throw Error();return r.json();
 }
 let interrupt=()=>{},generation=0;
 window.addEventListener('pad-voice-state',()=>{open.dataset.state=dlg.dataset.state=padVoice.state});
 window.addEventListener('pad-voice',async ({detail})=>{
  if(!detail){generation++;interrupt();window.padInterrupt()}
  if($('panelDialog').open)return;
  if(!$('sleep').hidden)$('sleep').click();lastUse=Date.now();
  if(!dlg.open)start();if(!detail)return;
  const id=generation,form=content.querySelector('form'),input=form?.querySelector('input');
  if(!input||input.value)return;
  for(let i=0;i<40&&input.disabled&&id===generation;i++)await new Promise(r=>setTimeout(r,100));
  if(id!==generation||!dlg.open||!form.isConnected||input.disabled||input.value||input.inputMode!=='text')return;
  input.value=detail;form.dataset.voice='1';form.requestSubmit();delete form.dataset.voice;
 });
 async function apply(p,before,signal){
  const {operation:op,scene,values:v}=p,i=presets.indexOf(scene);
  if(demo||!config.live||!host()?.connected)return '中控未连接。';
  for(let n=0;busy&&n<120;n++)await new Promise(r=>setTimeout(r,100));
  signal.throwIfAborted();if(busy)return '设备忙，请稍后再试。';
  if(!['edit','run','lights'].includes(op)){
   try{return await isleTools.commit(p,before,signal)}catch{return '操作未完成，请检查设备或配置。'}
  }
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  if((op!=='lights'&&i<0)||!Array.isArray(v)||v.length!==fixtures.length||!v.every(n=>[-1,0,1].includes(n))||!config.lights.every(id=>/^switch\./.test(id))||new Set(config.lights).size!==fixtures.length)return '灯光配置异常。';
  if(op!=='lights'&&(!same(plan(i),before.scenes[scene])||op==='run'&&!same(v,plan(i))))return '场景已变化，请重说。';
  if(op==='edit'){
   store('plan'+i,v);return same(load('plan'+i,null),v)?scene+'已保存。':'未能保存。'
  }
  busy=true;render();
  try{
   const skipped=[];let sent=0;
   for(const n of [1,-1]){
    signal.throwIfAborted();const target=n===1?'on':'off',ids=[];
    v.forEach((a,j)=>{if(a!==n)return;const id=config.lights[j],state=read(id)?.state;if(!['on','off'].includes(state))skipped.push(fixtures[j][0]);else if(state!==target)ids.push(id)});
    if(ids.length){await Promise.race([host().callService('switch','turn_'+target,{entity_id:ids}),new Promise((_,reject)=>setTimeout(reject,15000))]);sent+=ids.length}
   }
   if(skipped.length)return skipped.join('、')+'离线，已跳过。';
   if(!sent)return '已经是这个状态了。';
   const matched=()=>v.every((a,j)=>!a||read(config.lights[j])?.state===(a===1?'on':'off'));
   for(let n=0;n<5&&!matched()&&!signal.aborted;n++)await new Promise(r=>setTimeout(r,120));
   return matched()?(op==='run'?scene+'已执行。':'好了。'):'已发送，等待设备回报。'
  }catch{return '结果未知，请查灯光状态。'}finally{busy=false;render()}
 }
 function start(){
  content.replaceChildren();options.hidden=true;options.replaceChildren();more.setAttribute('aria-expanded','false');
  dlg.open=true;dlg.hidden=false;open.setAttribute('aria-expanded','true');title.textContent='小岛';position();
  const feed=el('div','',content,'talk'),suggest=options,form=el('form','',content),input=el('input','',form),sendBtn=el('button','发送',form,'primary');
  feed.setAttribute('role','log');
  const live=()=>dlg.open&&feed.isConnected;
  const say=(text,cls='')=>{const b=el('div',text,feed,cls);feed.scrollTop=feed.scrollHeight;return b};
  const disable=v=>{input.disabled=sendBtn.disabled=v;suggest.querySelectorAll('button').forEach(b=>b.disabled=v)};
  const history=[];let pairing=false,current=null;
  interrupt=()=>{if(!current||pairing)return;current.abort();current=null;disable(false)};
  let idle;
  const postpone=()=>{clearTimeout(idle);idle=setTimeout(collapse,15000)};
  function collapse(){
   if(!live())return;
   if(current||input.value||feed.querySelector('details[open]')||padSpeaking()||['awake','recognizing','loading'].includes(padVoice.state)){postpone();return}
   dlg.close();
  }
  const events=new AbortController(),opts={signal:events.signal};
  for(const type of ['input','keydown','pointerdown'])dlg.addEventListener(type,postpone,opts);
  window.addEventListener('pad-voice-idle',collapse,opts);
  window.addEventListener('pad-voice-state',postpone,opts);
  postpone();
  dlg.addEventListener('close',()=>{events.abort();clearTimeout(idle);current?.abort();padVoice.leave();generation++;interrupt=()=>{};content.replaceChildren();options.replaceChildren()},{once:true});
  input.maxLength=360;input.autocomplete='off';input.placeholder='问问小岛…';input.setAttribute('aria-label','小岛消息');
  function setup(r){
   disable(true);suggest.replaceChildren();pairing=false;
   if(r.setup){say('请在平板 Termux 运行 ~/ai-key 设置密钥。');return}
   if(r.pair){pairing=true;input.placeholder='8 位配对码';input.inputMode='numeric';sendBtn.textContent='配对';say(navigator.userAgent.includes('PadHome/')?'请在原 Chrome 中控点麦克风 → ••• → 配对家庭面板，输入显示的 8 位数字。':'请输入 Termux 显示的配对码。');disable(false);return}
   if(r.token){
    store('isleAuth',r.token);
    for(const k of ['city','delay','talkBack','autoWake','voiceStyle','plan0','plan1','plan2','plan3','extras']){
     if(r.settings?.[k]!=null&&load(k,null)===null)store(k,r.settings[k]);
    }
    if(r.settings){location.reload();return}
    if(load('autoWake',true))padVoice.start();
   }
   input.placeholder='问小岛，或说“联网查一下…”';input.inputMode='text';sendBtn.textContent='发送';
   more.title='语音与模型设置';
   const group=el('div','',suggest,'providerChoice');group.setAttribute('role','group');group.setAttribute('aria-label','模型服务');
   const lan=action('局域网 · Auto',()=>selectProvider('lan'),group),official=action('DeepSeek 官方',()=>selectProvider('deepseek'),group);
   function markProvider(provider){lan.setAttribute('aria-pressed',provider==='lan');official.setAttribute('aria-pressed',provider==='deepseek')}
   markProvider(r.provider||'lan');
   async function selectProvider(provider){
    if(current||!live())return;
    padVoice.leave();disable(true);
    try{
     const saved=await request('provider',{provider});if(!live())return;
     if(saved.error||!saved.provider)return say(saved.error||'切换失败，请重新打开助手。');
     markProvider(saved.provider);history.length=0;
     say(saved.provider==='lan'?'已切换到局域网 · group/auto。':'已切换到 DeepSeek 官方 · deepseek-v4-flash。');
    }catch{if(live())say('切换未确认，请重新打开助手。')}finally{if(live())disable(false)}
   }
   const speak=action('',()=>{store('talkBack',!load('talkBack',false));updateSound()},suggest);
   function updateSound(){speak.textContent=load('talkBack',false)?'回答播报：开':'回答播报：关'}updateSound();
   const voiceChoice=action('',()=>{store('voiceStyle',load('voiceStyle','melo')==='fish'?'melo':'fish');voiceTitle()},suggest);
   function voiceTitle(){voiceChoice.textContent=load('voiceStyle','melo')==='fish'?'音色：大肥鱼':'音色：原女声'}voiceTitle();
   action('试听',()=>window.padSpeak('你好，我是小岛。'),suggest);
   if(!navigator.userAgent.includes('PadHome/'))action('配对家庭面板',async()=>{
    padVoice.leave();
    const settings=Object.fromEntries(['city','delay','talkBack','autoWake','voiceStyle','plan0','plan1','plan2','plan3','extras'].map(k=>[k,load(k,null)]));
    try{const r=await request('invite',{settings});if(live())say(r.code?'家庭面板配对码：'+r.code+'（10 分钟内有效）。同时导入城市、屏保、语音选项及场景。请勿分享。':r.error||'请重试。')}catch{if(live())say('配对码获取失败。')}
   },suggest);
   const wake=action('',()=>padVoice.toggle(),suggest);
   function indicate(){
    wake.textContent=padVoice.enabled?'关闭唤醒':'开启唤醒';
    title.textContent='小岛 · '+({awake:'我在听',recognizing:'正在识别…',loading:'准备中…',listening:'等你唤醒',error:'麦克风不可用'}[padVoice.state]||'家庭助手');
    if(padVoice.error)say(padVoice.error)
   }
   indicate();window.addEventListener('pad-voice-state',indicate,opts);
   disable(false)
  }
  form.onsubmit=async e=>{
   e.preventDefault();const text=input.value.trim();if(!text||sendBtn.disabled)return;
   if(/sk-[a-z0-9_-]{12,}/i.test(text)){input.value='';return say('请在 Termux 中设置密钥。')}
   if(pairing&&!/^\d{8}$/.test(text))return say('配对码为 8 位数字。');
   input.value='';disable(true);if(!pairing)say(text,'me');const wait=say('正在处理…');
   const voice=form.dataset.voice==='1',id=generation;
   if(!voice)padVoice.leave();
   const turn=current=new AbortController(),signal=turn.signal;
   try{
    const state=snapshot(),r=await request(pairing?'ready':'chat',pairing?{code:text}:{message:'用户本轮：'+text,history:history.slice(-4),snapshot:state},signal);
    if(!live()||signal.aborted)return;if(pairing||r.pair||r.setup)return setup(r);
    const answer=r.proposal?await apply(r.proposal,state,signal):r.text;
    if(!live()||signal.aborted)return;
    const bubble=say(answer);
    if(r.sources?.length){
     const refs=el('details','',bubble,'webRefs');el('summary','联网来源 · '+r.sources.length,refs);
     for(const [i,src] of r.sources.entries())el('div',`[${i+1}] ${src.title}\n${src.url}`,refs);
     refs.ontoggle=()=>{postpone();if(refs.open)feed.scrollTop+=refs.getBoundingClientRect().top-feed.getBoundingClientRect().top};
    }
    history.push('用户：'+text,'小岛：'+(r.sources?.length?'已联网查询，回答不作为设备指令。':answer));
    const follow=()=>{if(live()&&id===generation&&!signal.aborted){postpone();if(voice)padVoice.follow()}};
    const spoken=r.raw_web?'已找到网页，模型暂不可用，请看屏幕。':answer.replace(/\[\d+\]/g,'').replace(/```[\s\S]*?```/g,'代码请看屏幕。').replace(/https?:\/\/\S+/g,'链接请看屏幕。').replace(/[*_#`~]/g,'').slice(0,240);
    if(!load('talkBack',false)||!window.padSpeak(spoken,follow))follow()
   }catch{if(live()&&!signal.aborted)say('请求未完成，请检查连接。')}
   finally{wait.remove();if(current===turn){current=null;if(live())disable(false)}}
  };
  disable(true);request('ready',{}).then(r=>{if(live())setup(r)}).catch(()=>say('小岛服务未连接。'))
 }
})();
