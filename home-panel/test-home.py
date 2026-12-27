from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
root=Path(__file__).parent.resolve()
check='''()=>{let all=[...document.querySelectorAll('#map button:not([hidden])')].filter(b=>b.offsetWidth);return [innerWidth,innerHeight,document.body.scrollHeight,document.querySelectorAll('.circuit').length,all.flatMap((b,i)=>all.slice(i+1).filter(y=>{const a=b.getBoundingClientRect(),r=y.getBoundingClientRect();return a.left<r.right&&a.right>r.left&&a.bottom>r.top&&a.top<r.bottom}).map(y=>[b.textContent,y.textContent]))]}'''
with sync_playwright() as p:
 real='--pad' in sys.argv
 if real:
  b=p.chromium.connect_over_cdp('http://127.0.0.1:63410');t=next(t for t in b.contexts[0].pages if '/tablet-home/' in t.url);t.bring_to_front();cdp=t.context.new_cdp_session(t);cdp.send('Network.enable');cdp.send('Network.setCacheDisabled',{'cacheDisabled':True});t.reload(wait_until='domcontentloaded');t.wait_for_timeout(2300);f=next(f for f in t.frames if '/local/home-panel' in f.url);cdp.send('Network.setCacheDisabled',{'cacheDisabled':False});cdp.detach()
  print('pad',f.evaluate(check),f.locator('#mode').inner_text(),f.locator('#count').inner_text(),f.locator('.circuit:enabled').count(),f.locator('.thermal').all_inner_texts());assert f.locator('.circuit').count()==15
  t.screenshot(path=root/'pad-home.png')
 else:
  b=p.chromium.launch(channel='chrome',args=['--enable-unsafe-swiftshader']);t=b.new_page(has_touch=True);t.on('pageerror',lambda e:print(e));t.goto((root/'tablet/home.html').as_uri());f=t
  for w,h in [(1440,900),(1280,720),(960,540),(720,1056),(1096,624)]:
   t.set_viewport_size({'width':w,'height':h});t.evaluate('fitViewport()');print(t.evaluate(check));
  t.screenshot(path=root/'new-home.png')
  for i in range(15):
   button=f.locator('.circuit').nth(i);old=button.get_attribute('aria-pressed');button.tap(timeout=1600);assert button.get_attribute('aria-pressed')!=old;button.tap();assert button.get_attribute('aria-pressed')==old
  assert f.locator('dialog[open]').count()==0
 if '--3d' in sys.argv:
  f.locator('#view3d').click();f.locator('#world canvas').wait_for(timeout=9000);t.wait_for_timeout(650);print(f.evaluate(check));t.screenshot(path=root/('pad-3d.png' if real else 'house-3d.png'));f.locator('#reset3d').click();f.locator('#view3d').click();assert f.locator('#map .circuit').count()==15
 if not real:b.close()
