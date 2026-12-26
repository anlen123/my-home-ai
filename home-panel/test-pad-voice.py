"""Decode a synthetic WAV with the tablet's own offline model, never using a microphone."""
from pathlib import Path
import base64,sys
root=Path(__file__).parent
sys.path.insert(0,str(root/'tablet'))
from pad_info import t,pw
f=next(f for f in t.frames if '/local/home-panel/' in f.url)
print(f.evaluate('''async wav=>{
 if(!window.Vosk)await new Promise((ok,no)=>{const s=document.createElement('script');s.src='./voice-assets/vosk.js';s.onload=ok;s.onerror=no;document.head.append(s)});
 const m=new Vosk.Model(new URL('./voice-assets/cn-0.22.tar.gz',document.baseURI).href,-1);
 try{
 await new Promise((ok,no)=>{m.on('load',({result})=>result?ok():no('load'));setTimeout(()=>no('timeout'),90000)});
 const ac=new OfflineAudioContext(1,16000,16000),buf=await ac.decodeAudioData(Uint8Array.from(atob(wav),c=>c.charCodeAt(0)).buffer);
 const rec=new m.KaldiRecognizer(buf.sampleRate),heard=[];
 const result=new Promise((ok,no)=>{rec.on('result',e=>{heard.push(e.result.text);if(heard.join('').includes('客厅'))ok(heard)});setTimeout(()=>ok(heard),15000)});
 const pcm=buf.getChannelData(0);for(let i=0;i<pcm.length+32000;i+=4000){const p=ac.createBuffer(1,4000,16000);p.getChannelData(0).set(pcm.slice(i,i+4000));rec.acceptWaveform(p)}
 return await result
 }finally{m.worker.terminate()}
}''',base64.b64encode((root/'test-voice.wav').read_bytes()).decode()))
pw.stop()
