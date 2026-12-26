from pathlib import Path
import base64,sys,io,wave,array,math
root=Path(__file__).parent
sys.path.insert(0,str(root/'tablet'))
from pad_info import t,pw
f=next(f for f in t.frames if '/local/home-panel' in f.url)
try:
    audio=f.evaluate('''async text=>{const r=await fetch('http://127.0.0.1:1987/speak',{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Chat':'1'},body:JSON.stringify({text,auth:load('isleAuth','')})});if(!r.ok)throw Error('HTTP '+r.status);return new Promise(resolve=>{const fr=new FileReader();fr.onload=()=>resolve(fr.result.split(',')[1]);r.blob().then(b=>fr.readAsDataURL(b))})}''','你好，我是小岛。主卧现在是23.5度，客厅有两盏灯亮着。')
    data=base64.b64decode(audio)
    with wave.open(io.BytesIO(data)) as w:
        samples=array.array('h',w.readframes(w.getnframes()));peak=max(map(abs,samples));rms=math.sqrt(sum(x*x for x in samples)/len(samples));print(w.getframerate(),w.getnframes()/w.getframerate(),peak,rms)
        assert rms>10 and 2<w.getnframes()/w.getframerate()<15
    (root/'isle-melo-preview.wav').write_bytes(data)
finally:pw.stop()
