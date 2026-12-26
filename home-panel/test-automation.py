from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome');page=browser.new_page(viewport={'width':1096,'height':528})
    html=(Path(__file__).parent/'tablet/home.html').read_text(encoding='utf8').replace('demo=window.parent===window.self','demo=false').replace('live:false','live:true').replace('if(!demo)setInterval(()=>navigator.locks','if(false)setInterval(()=>navigator.locks')
    page.route('**/*',lambda r:r.fulfill(content_type='text/html',body=html) if r.request.url.endswith('/index.html') else r.abort())
    page.goto('http://127.0.0.1:8123/index.html')
    print(page.evaluate('''async()=>{
    const check=(v,label)=>{if(!v)throw Error(label)};
    const ha=document.createElement('home-assistant'),calls=[],states={};let laundry=0;
    window.padLaundry=()=>laundry++;
    ha.hass={connected:true,states,callService:async(...args)=>{calls.push(args)}};document.body.append(ha);
    config.lights.forEach(id=>states[id]={state:'on',attributes:{}});
    const attr={hvac_modes:['off','cool'],fan_modes:['low'],min_temp:16,max_temp:30,target_temp_step:0.5,current_temperature:24};
    config.air.forEach(id=>states[id]={state:'off',attributes:attr});
    const {snapshot,commit,tick,due,commands}=isleTools;
    for(const state of ['idle','start','pause','fault','idle','start','end','end','standby','idle']){states[config.washer]={state,attributes:{}};await tick()}
    check(laundry===1,'end dedup');
    const job={operation:'schedule',trigger:'above',source:'主卧',when:'28',lights:{主卧灯:'off'},climates:{主卧:{mode:'cool',temperature:26,fan:'low'}}};
    await commit(job,snapshot());await tick();check(!calls.length,'no premature execution');attr.current_temperature=29;await tick();await tick();
    check(calls.map(x=>x[1]).join()==='turn_off,set_hvac_mode,set_temperature,set_fan_mode','service calls');
    check(calls[1][2].entity_id===config.air[1],'correct AC');
    await commit({operation:'cancel',id:snapshot().jobs[0].id},snapshot());check(snapshot().jobs.length===0,'cancel');
    await commit({...job,operation:'custom_save',name:'晚安'},snapshot());check(snapshot().extras['晚安'].lights['主卧灯']==='off','custom');
    await commit({operation:'memory',name:'温度',value:'25'},snapshot());check(snapshot().memory['温度']==='25','memory');
    const now=Date.parse('2026-12-26T23:00:05+08:00'),daily={trigger:'daily',when:'23:00',id:'a'};
    check(due(daily,{},now)==='run'&&!due(daily,{},now),'daily');
    check(due({trigger:'once',when:'2026-12-26T23:00:00+08:00'},{},now)==='run','once');
    check(due({trigger:'once',when:'2026-12-26T22:00:00+08:00'},{},now)==='missed','late');
    let blocked=false;try{commands({climates:{主卧:{temperature:33}}})}catch{blocked=true}check(blocked,'limits');
    return ['simulated',laundry,calls.length,'OK']
    }'''));browser.close()
