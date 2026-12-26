from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',args=['--enable-unsafe-swiftshader'])
    t=browser.new_page(viewport={'width':1152,'height':696});t.set_default_timeout(4500)
    html=(root/'tablet/home.html').read_text(encoding='utf8').replace('demo=window.parent===window.self','demo=false').replace('live:false','live:true')
    def serve(route):
        filename=route.request.url.split('/')[-1]
        if filename=='index.html':return route.fulfill(content_type='text/html',body=html)
        if filename in ['lunar.js','three160.min.js']:return route.fulfill(path=root/'tablet'/filename)
        return route.abort()
    t.route('**/*',serve);t.goto('http://127.0.0.1:8123/index.html')
    t.evaluate('''()=>{const ha=document.createElement('home-assistant');window.calls=[];const states={};
    for(const id of config.lights)states[id]={state:'on',attributes:{}};
    config.air.forEach((id,i)=>states[id]={state:['cool','heat','off','unavailable'][i],attributes:{current_temperature:23+i,temperature:25+i/2,min_temp:16,max_temp:30,target_temp_step:.5}});
    ha.hass={connected:true,states,callService:(...args)=>calls.push(args)};document.body.append(ha);render()}''')
    assert t.evaluate('thermal.map(n=>n.dataset.hvacLabel)')==['冷风 25°','热风 25.5°','','']
    assert t.evaluate('zones.map(n=>n.querySelector("span").textContent)')==['23°C','24°C','25°C','—']
    t.wait_for_function('new Set(zones.map(n=>getComputedStyle(n).backgroundColor)).size===4')
    t.click('#zones button:nth-child(2)');assert t.locator('#temp').inner_text()=='25.5°C'
    t.click('#quick button:nth-child(3)');assert t.evaluate("calls.length===1&&calls[0][2].entity_id.join()===config.lights[1]&&!dlg.open")
    t.click('#scenes');t.click('.scene-line:nth-child(4) .primary');assert t.evaluate('calls.length===2&&!dlg.open')
    t.click('#view3d');t.wait_for_selector('.wind:visible');assert t.locator('.wind:visible').count()==2
    t.evaluate("host().states[config.air[0]].state='off';render()")
    t.wait_for_function('document.querySelectorAll(".wind:not([hidden])").length===1')
    print('4 zones; heat/cool/off/unavailable; both direct sleep shortcuts; 3D update OK');browser.close()
