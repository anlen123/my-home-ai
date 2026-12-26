from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
root=Path(__file__).parent.resolve()
real='--pad' in sys.argv
with sync_playwright() as p:
 if real:
  b=p.chromium.connect_over_cdp('http://127.0.0.1:63410');t=next(t for t in b.contexts[0].pages if '/tablet-home/' in t.url);t.bring_to_front();f=next(f for f in t.frames if '/local/home-panel' in f.url)
 else:
  b=p.chromium.launch(channel='chrome');t=b.new_page(has_touch=True);t.on('pageerror',lambda e:print('ERROR',str(e)));t.goto((root/'tablet/home.html').as_uri());f=t
 for w,h in ([(1096,528)] if real else [(720,1056),(960,540),(1152,584),(1440,900),(1096,528)]):
  if not real:t.set_viewport_size({'width':w,'height':h});t.evaluate('fitViewport()')
  print(w,f.evaluate('''()=>{const rect=e=>e.getBoundingClientRect();const all=[...document.querySelectorAll('button')].filter(n=>n.offsetWidth);const max=window.frameElement?parent.innerHeight-window.frameElement.getBoundingClientRect().top:innerHeight;return [innerWidth,max,document.body.scrollWidth,Math.round(rect(document.querySelector('aside')).bottom),all.flatMap((e,i)=>all.slice(i+1).filter(b=>{const a=rect(e),c=rect(b);return a.left<c.right&&a.right>c.left&&a.top<c.bottom&&a.bottom>c.top}).map(b=>[e.textContent,b.textContent]))]}'''))
  if w in [1096,720]:t.screenshot(path=root/f'island-{w}-{real}.png')
 for i,title in enumerate(['回家','离家','睡眠','观影']):
  assert f.locator('#quick button').nth(i).inner_text()==title
  if not real:
   f.evaluate('lights.fill(false)');f.locator('#quick button').nth(i).click(timeout=2800)
   assert f.evaluate('i=>!dlg.open&&lights.every((v,j)=>v===(plan(i)[j]===1))',i)
  f.locator('#scenes').click();f.locator('.scene-line button:last-child').nth(i).click();assert f.locator('#heading').inner_text()=='编辑 · '+title;f.locator('#done').click()
 print('verified shortcuts + scene editor')
 if not real:b.close()
