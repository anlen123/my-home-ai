from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent/'tablet'))
from pad_info import t,pw
f=next(f for f in t.frames if '/local/home-panel/' in f.url)
assert f.evaluate('()=>!!window.isleTools'), 'Load the updated panel before testing'
for message in sys.argv[1:]:
    print(f.evaluate('''async message=>{const snapshot={...isleTools.snapshot(),lights:Object.fromEntries(fixtures.map(([n],i)=>[n,read(config.lights[i])?.state||'unavailable'])),scenes:Object.fromEntries(presets.map((s,i)=>[s,plan(i)])),temperatures:Object.fromEntries(thermal.map((b,i)=>[zones[i].dataset.room,b.dataset.roomTemp]))};const r=await(await fetch('http://127.0.0.1:1987/chat',{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Chat':'1'},body:JSON.stringify({message,snapshot,auth:load('isleAuth','')})})).json();return r.proposal||r.text?.slice(0,180)||'no answer'}''',message))
pw.stop()
