"""Remote ASR + local isolated browser. Synthetic audio only; no chat or HA calls."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'tablet'))
from pad_info import pw,t
f=next(f for f in t.frames if '/local/home-panel/' in f.url)
model=pw.chromium.launch(channel='chrome',args=['--autoplay-policy=no-user-gesture-required'])
page=model.new_page()
page.route('http://127.0.0.1:8123/local/home-panel/',lambda r:r.fulfill(content_type='text/html',body='<meta charset=utf-8>'))
page.goto('http://127.0.0.1:8123/local/home-panel/')
page.add_script_tag(content=(root/'voice-assets/vosk.js').read_text(encoding='utf8'))
page.add_script_tag(content=(root/'agent/voice.js').read_text(encoding='utf8'))
page.evaluate('''()=>{window.events=[];window.load=()=>'';window.pcmQueue=[];window.resolvers=[];
 Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>out.stream.clone()}});
 window.ac=new AudioContext();window.out=ac.createMediaStreamDestination();
 window.fetch=(u,o)=>new Promise(resolve=>{pcmQueue.push(JSON.parse(o.body).pcm);resolvers.push(a=>resolve({json:async()=>a}))});
 addEventListener('pad-voice',e=>events.push(e.detail));window.padSpeak=()=>true;
 window.play=async a=>{const src=ac.createBufferSource();src.buffer=await ac.decodeAudioData(Uint8Array.from(atob(a),x=>x.charCodeAt(0)).buffer);src.connect(out);src.start(ac.currentTime+.45)};
}''')
# Serve the model to its dedicated worker locally.
model_path=root/'voice-assets/cn-0.22.tar.gz'
page.context.route('**/cn-0.22.tar.gz',lambda r:r.fulfill(path=model_path,headers={'Access-Control-Allow-Origin':'*'}))
page.on('pageerror',lambda e:print(str(e)[:160]))
import base64
try:
    assert page.evaluate('padVoice.start()'),page.evaluate('padVoice.error')
    for i,clip in enumerate(['test-voice.wav','test-follow.wav','test-exit.wav']):
        if i:page.evaluate('padVoice.follow()');assert page.evaluate('padVoice.state')=='awake'
        audio=base64.b64encode((root/clip).read_bytes()).decode()
        page.evaluate('a=>play(a)',audio);page.wait_for_function('pcmQueue.length>0',timeout=13000)
        result=f.evaluate('''async pcm=>await(await fetch('http://127.0.0.1:1987/listen',{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Chat':'1'},body:JSON.stringify({auth:load('isleAuth',''),pcm})})).json()''',page.evaluate('pcmQueue.shift()'))
        page.evaluate('a=>resolvers.shift()(a)',result);page.wait_for_timeout(100);print(result,page.evaluate('[events,padVoice.state]'))
    assert page.evaluate("events.length===3&&events[0]===''&&events[1].includes('客厅')&&events[2].includes('次卧')&&padVoice.state==='listening'")
finally:
    model.close();pw.stop()
