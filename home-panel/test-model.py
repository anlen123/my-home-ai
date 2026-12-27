"""Offline 3D controls regression. Never overwrite the deployed tablet/home.html."""
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile
import subprocess, sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
check = '''()=>{
 const board=world.getBoundingClientRect();
 const items=[...document.querySelectorAll('#world .circuit,#world .wind:not([hidden]),#reset3d')];
 const rects=items.map(el=>el.getBoundingClientRect());
 for(const [i,a] of rects.entries()){
  if(a.left<board.left||a.top<board.top||a.right>board.right||a.bottom>board.bottom)throw Error('outside '+items[i].textContent);
  for(const [j,b] of rects.entries())if(j<i&&a.left<b.right&&a.right>b.left&&a.bottom>b.top&&a.top<b.bottom)throw Error('overlap '+items[i].textContent+' '+items[j].textContent);
 }
 return rects.map(r=>[r.x,r.y]);
}'''
with TemporaryDirectory() as tmp, sync_playwright() as p:
    out = Path(tmp)
    (out/'tablet').mkdir()
    for name in ('build-home.py','model.js','model.css','climate.js','climate.css','night.svg','panel-tools.js','panel-tools.css','island.js','island.css','tablet/v2.html','tablet/lunar.js','tablet/three160.min.js'):
        copyfile(root/name,out/name)
    subprocess.run([sys.executable,out/'build-home.py','--3d','--tools'],check=True)
    browser=p.chromium.launch(channel='chrome',args=['--enable-unsafe-swiftshader'])
    page=browser.new_page(has_touch=True,offline=True,viewport={'width':1096,'height':624})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((out/'tablet/home.html').as_uri())
    def frame():
        page.evaluate('()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok())))')
    page.click('#view3d')
    page.wait_for_selector('#world canvas',timeout=6000)
    frame()
    page.evaluate("renderRooms=()=>{}; thermal.forEach((b,i)=>Object.assign(b.dataset,{hvacLabel:'冷风 '+(24+i)+'°',hvacMode:['cool','heat','auto','dry'][i]}))")
    frame()
    assert page.locator('.wind:visible').all_text_contents()==['24°','25°','26°','27°']
    assert page.evaluate('new Set(Array.from(document.querySelectorAll(".wind"),w=>getComputedStyle(w).backgroundColor)).size')>=3
    start=page.evaluate(check)
    assert len(start)==len(page.locator('.circuit').all())+5
    touch=page.context.new_cdp_session(page)
    box=page.locator('#world').bounding_box()
    for event,d in [('touchStart',60),('touchMove',120),('touchEnd',0)]:
        points=[{'id':i,'x':box['x']+300+s*d,'y':box['y']+230} for i,s in enumerate((-1,1))] if d else []
        touch.send('Input.dispatchTouchEvent',{'type':event,'touchPoints':points})
    frame()
    assert page.evaluate(check)!=start
    page.click('#reset3d')
    frame()
    assert page.evaluate(check)==start
    for btn in page.locator('.circuit').all():
        old=btn.get_attribute('aria-pressed')
        btn.tap(timeout=2000)
        assert btn.get_attribute('aria-pressed')!=old
    for w,h in [(1096,624),(960,540),(720,1056),(390,844),(1440,900)]:
        page.set_viewport_size({'width':w,'height':h})
        frame()
        before=page.evaluate(check)
        box=page.locator('#world').bounding_box()
        page.mouse.move(box['x']+10,box['y']+10)
        page.mouse.down()
        page.mouse.move(box['x']+210,box['y']+165,steps=5)
        page.mouse.up()
        frame()
        rotated=page.evaluate(check)
        assert before!=rotated
        for delta in (1400,-2400):
            page.mouse.wheel(0,delta)
            frame()
            assert page.evaluate(check)!=rotated
        page.click('#reset3d')
        frame()
        assert page.evaluate(check)==before
        print(w,h,'OK')
    page.evaluate('thermal.forEach(b=>delete b.dataset.hvacLabel)')
    frame()
    assert len(page.evaluate(check))==16
    page.click('#view3d')
    assert page.locator('#map .circuit:visible').count()==15
    assert page.locator('#map svg').first.is_visible()
    assert not errors,errors
    browser.close()
