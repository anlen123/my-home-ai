from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import io
root=Path(__file__).parent
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome');t=b.new_page(viewport={'width':1152,'height':696});t.goto((root/'tablet/home.html').resolve().as_uri());t.add_style_tag(content='*{transition:none!important;animation:none!important}')
 t.evaluate('''()=>{city={name:'成都'};window.showTest=(h,m,code)=>{const d=new Date(2026,11,27,h,m);forecast={at:+d,current:{temperature_2m:9,weather_code:code},daily:{time:['2026-12-27'],sunrise:['2026-12-27T08:00'],sunset:['2026-12-27T18:10']}};$('weather').textContent='成都 '+sky(code)+' 9°';$('sleep').hidden=false;sleepClock(d);return [$('sleep').dataset.phase,$('sleep').dataset.sky,$('sleep').dataset.side]}}''')
 im=Image.new('RGB',(1440,1305))
 for i,(h,m,code,phase,sky) in enumerate([(8,1,1,'dawn','cloudy'),(11,14,0,'day','clear'),(13,1,63,'day','rain'),(15,15,73,'day','snow'),(18,1,2,'dusk','cloudy'),(22,17,0,'night','clear')]):
  got=t.evaluate(f'showTest({h},{m},{code})');assert got[:2]==[phase,sky],got
  tile=Image.open(io.BytesIO(t.screenshot())).resize((720,435));im.paste(tile,(i%2*720,i//2*435));print(got)
 im.save(root/'weather-screen-demo.png');b.close()
