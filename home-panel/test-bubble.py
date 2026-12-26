from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome');page=browser.new_page(viewport={'width':1096,'height':528});page.set_default_timeout(3000)
    html=(Path(__file__).parent/'tablet/home.html').read_text(encoding='utf8').replace('demo=window.parent===window.self','demo=false')
    def route(r):
        if r.request.url.endswith('/index.html'):return r.fulfill(content_type='text/html',body=html)
        if r.request.url.endswith('/ready'):return r.fulfill(json={'ready':True},headers={'Access-Control-Allow-Origin':'http://127.0.0.1:8123'})
        r.abort()
    page.route('**/*',route);page.goto('http://127.0.0.1:8123/index.html');page.clock.install()
    page.evaluate('''()=>{store('isleAuth','mock');window.taps=0;padVoice.once=()=>taps++}''')
    b=page.locator('#isleBubble');mic=page.locator('#isle');mic.click();b.locator('input:enabled').wait_for()
    assert page.evaluate('taps')==1 and mic.bounding_box()['height']==mic.bounding_box()['width']
    assert not b.locator('.suggest').is_visible() and not page.locator('#panelDialog').is_visible()
    more=b.locator('.isleHead button').first
    assert more.evaluate('''button=>{const r=button.getBoundingClientRect(),dots=[...button.querySelectorAll('circle')].map(c=>c.getBoundingClientRect());return dots.length===3&&dots[0].left-r.left>=8&&r.right-dots[2].right>=8&&Math.abs(dots[1].left+dots[1].right-r.left-r.right)<1}''')
    more.click();assert b.locator('.suggest').is_visible();more.click()
    page.clock.fast_forward(14000);assert b.is_visible();page.clock.fast_forward(1500);assert not b.is_visible()
    mic.click();b.locator('input:enabled').fill('未完成');page.clock.fast_forward(16000);assert b.is_visible()
    b.locator('input').fill('');page.evaluate('window.padSpeaking=()=>true');page.clock.fast_forward(16000);assert b.is_visible()
    mic.click();assert not b.is_visible();page.evaluate("window.dispatchEvent(new CustomEvent('pad-voice',{detail:''}))");assert b.is_visible()
    page.evaluate("window.dispatchEvent(new Event('pad-voice-end'))");assert not b.is_visible()
    print('tap, auto-close, draft, speech, toggle, wake, exit OK');browser.close()
