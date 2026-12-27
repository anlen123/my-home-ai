from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome');t=b.new_page(viewport={'width':1096,'height':528});t.set_default_timeout(5000)
 html=(root/'tablet/home.html').read_text(encoding='utf8').replace('demo=window.parent===window.self','demo=false')
 def serve(r):
  url=r.request.url
  if url.endswith('index.html'):return r.fulfill(body=html,content_type='text/html')
  if url.endswith('lunar.js'):return r.fulfill(path=root/'tablet/lunar.js')
  headers={'Access-Control-Allow-Origin':'http://127.0.0.1:8123'}
  if url.endswith('ready'):return r.fulfill(json={'ready':True,'provider':'lan'},headers=headers)
  if url.endswith('guest-wifi'):return r.fulfill(json={'ssid':'Example','password':'test1234'},headers=headers)
  if url.endswith('provider'):return r.fulfill(json={'provider':r.request.post_data_json['provider']},headers=headers)
  r.abort()
 t.route('**/*',serve);t.goto('http://127.0.0.1:8123/index.html');t.evaluate("store('isleAuth','mock');padVoice.once=()=>{};enterSleep()")
 t.wait_for_selector('#guestWifi');assert t.inner_text('#wifiPass')=='密码 test1234'
 assert t.evaluate('''()=>{const r=$('guestWifi').getBoundingClientRect();return r.bottom<innerHeight&&r.left>0&&r.right<innerWidth&&!JSON.stringify(isleTools.snapshot()).includes('test1234')}''')
 t.click('#sleep');assert t.text_content('#wifiPass')==''
 t.click('#isle');t.click('.isleHead button');t.wait_for_selector('.providerChoice button');assert t.locator('.providerChoice button[aria-pressed=true]').inner_text()=='局域网 · Auto'
 for i in [1,0]:
  t.locator('.providerChoice button').nth(i).click();t.wait_for_function('i=>document.querySelectorAll(".providerChoice button")[i].getAttribute("aria-pressed")==="true"',arg=i)
 print('Wi-Fi screen only, button switching and external snapshot isolation OK');b.close()
