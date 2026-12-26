from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
root=Path(__file__).parent.resolve()
with sync_playwright() as p:
 real='--pad' in sys.argv
 if real:
  b=p.chromium.connect_over_cdp('http://127.0.0.1:63410');t=next(t for t in b.contexts[0].pages if '/tablet-home/' in t.url);t.bring_to_front();f=next(f for f in t.frames if '/local/home-panel' in f.url)
 else:
  b=p.chromium.launch(channel='chrome',args=['--enable-unsafe-swiftshader']);t=b.new_page(has_touch=True,viewport={'width':1096,'height':528});t.on('pageerror',lambda e:print('ERROR',str(e)));t.goto((root/'tablet/home.html').as_uri());f=t
 def hit(s):f.locator(s).first.click(timeout=3500)
 print(f.evaluate('''()=>[typeof Solar,document.querySelectorAll('.circuit').length,document.documentElement.scrollWidth,innerWidth,document.body.scrollHeight,innerHeight]'''))
 hit('#clock');print('calendar',f.locator('.seven button').count());hit('#done');hit('#weather');print('weather',f.locator('#heading').inner_text());hit('#done');hit('#scenes');print('scenes',f.locator('.scene-line').count());hit('.scene-line button:last-child');assert f.locator('#heading').inner_text()=='编辑 · 回家';hit('#done');
 if not real:
  hit('#scenes');hit('.scene-line .primary');assert not f.evaluate('dlg.open');print('return',f.locator('.onlight').count())
 hit('#standby');hit('#content .primary');hit('#sleep');assert f.locator('#sleep').is_hidden();hit('#monitor');print(f.locator('#content p').first.inner_text());hit('#done');hit('#fs');t.wait_for_timeout(600);print('full',f.evaluate('[fullscreen(),!!lock&&!lock.released,innerWidth,innerHeight]'))
 if real:t.screenshot(path=root/'tools-pad.png')
 if f.evaluate('fullscreen()'):hit('#fs')
 if not real:b.close()
