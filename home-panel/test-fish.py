"""Synthetic test phrases only: check the tablet TTS endpoint and ASR round trip without playing."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent/'tablet'))
from pad_info import t,pw
f=next(f for f in t.frames if '/local/home-panel/' in f.url)
try:
    for phrase in ['主卧温度二十三度。','客厅的灯已经打开了，书房空调现在是关闭状态。']:
        info=f.evaluate('''async text=>{
         const call=(route,data)=>fetch('http://127.0.0.1:1987/'+route,{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Chat':'1'},body:JSON.stringify({auth:load('isleAuth',''),...data})});
         const start=performance.now(),res=await call('speak',{voice:'fish',text});if(!res.ok)throw Error(res.status);
         const wav=await res.arrayBuffer(),rate=new DataView(wav).getUint32(24,true),elapsed=(performance.now()-start)/1000;
         const a=await new OfflineAudioContext(1,16000,16000).decodeAudioData(wav),v=a.getChannelData(0),pcm=Int16Array.from(v,n=>n*32767);
         const buf=new Uint8Array(pcm.buffer);let raw='';for(let i=0;i<buf.length;i+=8192)raw+=String.fromCharCode(...buf.subarray(i,i+8192));
         const reply=await(await call('listen',{pcm:btoa(raw)})).json();return [rate,elapsed,a.duration,reply.text];
        }''',phrase)
        print(phrase,info,flush=True);assert info[0]==40000 and info[3]
finally:pw.stop()
