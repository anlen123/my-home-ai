"""Render README images from the public template only. Never connect to HA or the network."""
import io
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / 'home-panel'
out = Path(__file__).parent / 'screenshots'
out.mkdir(exist_ok=True)
subprocess.run([sys.executable, root/'build-home.py', '--3d', '--tools', '--agent'], check=True)
html = (root/'tablet/home.html').read_text(encoding='utf8')
assert html.count('switch.example_light_') == 15 and 'live:false' in html
html = html.replace('demo=window.parent===window.self', 'demo=false').replace('live:false','live:true')
origin='http://127.0.0.1:8123'


def serve(route):
    url=route.request.url
    if url==origin+'/index.html':return route.fulfill(content_type='text/html',body=html)
    for file in ('lunar.js','three160.min.js'):
        if url==origin+'/'+file:return route.fulfill(path=root/'tablet'/file)
    mocks={
        'ready':{'ready':True,'provider':'lan'},
        'guest-wifi':{'ssid':'Island-Guest','password':'DEMO-ONLY'},
        'chat':{'text':'Python 官网是 python.org，下载页可按操作系统选择安装包。 [1]',
                'sources':[{'title':'Welcome to Python.org','url':'https://www.python.org/'},
                           {'title':'Download Python','url':'https://www.python.org/downloads/'}]},
    }
    for path,data in mocks.items():
        if url=='http://127.0.0.1:1987/'+path:
            return route.fulfill(json=data,headers={'Access-Control-Allow-Origin':origin})
    return route.abort()


with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',args=['--enable-unsafe-swiftshader'])
    t=b.new_page(viewport={'width':1216,'height':720},device_scale_factor=1.5,timezone_id='Asia/Shanghai')
    t.set_default_timeout(12000)
    t.route('**/*',serve)
    t.clock.set_fixed_time(datetime(2026,5,16,10,26,tzinfo=timezone.utc))
    t.goto(origin+'/index.html')
    t.add_style_tag(content='*{animation:none!important;transition:none!important}')
    t.evaluate('''()=>{
      const ha=document.createElement('home-assistant'),states={};
      config.lights.forEach((id,i)=>states[id]={state:[1,5,8,10,12].includes(i)?'on':'off',attributes:{}});
      config.air.forEach((id,i)=>states[id]={state:['cool','off','off','heat'][i],attributes:{current_temperature:[27,24.5,23,20][i],temperature:[25,25,24,23][i],target_temp_step:.5,min_temp:16,max_temp:30}});
      states[config.washer]={state:'start',attributes:{}};states[config.remaining]={state:'32',attributes:{unit_of_measurement:'min'}};
      ha.hass={connected:true,states};document.body.append(ha);
      city={name:'示例市'};forecast={at:Date.now(),current:{temperature_2m:24,weather_code:1},daily:{time:['2026-05-16'],sunrise:['2026-05-16T06:05'],sunset:['2026-05-16T19:20']}};
      $('weather').textContent=weatherLabel();$('note').textContent='点灯名直接开关 · 点室温切换空调';store('isleAuth','offline-demo');padVoice.once=()=>{};render();render();
    }''')
    def save(name,clip=None):
        t.evaluate('()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok())))')
        im=Image.open(io.BytesIO(t.screenshot(clip=clip))).convert('RGB')
        im.save(out/(name+'.webp'),quality=90,method=6)
    save('dashboard')
    t.click('#view3d');t.wait_for_selector('#world canvas')
    t.locator('#world').dispatch_event('wheel',{'deltaY':175})
    t.wait_for_timeout(800);save('floor-3d');t.click('#view3d')
    t.click('#isle');t.locator('.isle input:enabled').fill('联网查一下 Python 官网和下载页');t.click('.isle form button');t.wait_for_selector('.webRefs')
    def detail(name):
        r=t.locator('#isleBubble').bounding_box();save(name,{'x':r['x']-35,'y':0,'width':r['width']+70,'height':389})
    detail('assistant');t.click('#isle');t.click('#isle');t.wait_for_selector('.isle input:enabled');t.click('.isleHead button');t.wait_for_selector('.providerChoice');detail('models');t.click('#isle')
    for name,h,m,code,temp in [('day',11,24,0,22),('rain',14,14,63,17),('sunset',19,15,2,20),('night',22,1,0,16)]:
        t.clock.set_fixed_time(datetime.fromisoformat(f'2026-05-16T{h:02}:{m:02}:00+08:00'))
        t.evaluate('''([code,temp])=>{forecast.current={weather_code:code,temperature_2m:temp};forecast.at=Date.now();$('weather').textContent=weatherLabel();enterSleep()}''',[code,temp]);t.wait_for_selector('#guestWifi');assert t.inner_text('#wifiPass')=='密码 DEMO-ONLY';save(name);t.click('#sleep')
    b.close()
