from playwright.sync_api import sync_playwright
from pathlib import Path
import re
root=Path(__file__).parent
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome');t=b.new_page(viewport={'width':1096,'height':528});t.goto((root/'tablet/home.html').resolve().as_uri())
 assert t.evaluate('''()=>[buttons.length,config.lights.length,lamps.length,new Set(config.lights).size]''')==[15]*4
 assert t.evaluate('fixtures.slice(-3).map(x=>x[0])')==['玄关射灯','洗漱台灯','过道灯']
 assert t.evaluate('presets.map((_,i)=>plan(i).map((v,j)=>v===1?fixtures[j][0]:null).filter(Boolean))')==[['客厅大灯','过道灯'],[],[],['电视墙']]
 assert t.evaluate('''()=>{store('plan2',[...Array(12).fill(0),1,-1,0,1]);store('extras',{'测试':{lights:{'玄关主灯':'on','玄关射灯':'off'}}});store('jobs',[{source:'玄关主灯',trigger:'light_on',lights:{'主卧灯':'on'}},{lights:{'玄关主灯':'off'},reminder:'测试'}]);migrateLights();migrateLights();return [plan(2).slice(-3),load('extras',{}),load('jobs',[])]}''')==[[-1,0,1],{'测试':{'lights':{'玄关射灯':'off'}}},[{'lights':{},'reminder':'测试'}]]
 for w,h in [(1096,528),(1152,696),(960,540),(720,1056),(1440,900)]:
  t.set_viewport_size({'width':w,'height':h});t.evaluate('fitViewport()')
  gaps=t.evaluate('''()=>{const map=$('map').getBoundingClientRect(),a=buttons[2].getBoundingClientRect(),b=buttons[3].getBoundingClientRect(),e=buttons[12].getBoundingClientRect();return [a.left-map.left-204*map.width/800,b.top-a.bottom,map.left+366*map.width/800-b.right,a.top-map.top-24*map.height/600,map.top+246*map.height/600-b.bottom,map.top+493*map.height/600-e.bottom]}''');print(w,[round(x,1) for x in gaps]);assert min(gaps)>0
 b.close()
