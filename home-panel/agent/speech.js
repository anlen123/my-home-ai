;(()=>{
  const source='./fish-assets/laundry-3x.mp3';
  const clips=new Map([['好了。','ok'],['已发送指令。','sent'],['好的。','bye'],['你好，我是小岛。','sample']]);
  let active=null,retry=null,lastStart=-Infinity,utterance=null;
  function offer(message,fn){
    const b=document.createElement('button');b.type='button';b.textContent=message;
    b.style.cssText='position:fixed;inset:auto 0 5% 0;z-index:2147483647;margin:auto;width:max-content;max-width:90vw;height:auto;padding:14px 20px;border:1px solid #7d9ab2;border-radius:18px;background:#152f47;color:white;font-size:17px;white-space:normal';
    b.onclick=()=>{b.remove();fn()};b.popover='manual';document.body.append(b);b.showPopover?.();return b
  }
  function stopSpeech(){
    const old=utterance;utterance=null;
    if(old?.audio){old.audio.pause();old.finish?.()}
  }
  const original=()=>typeof load==='function'&&load('voiceStyle','melo')==='melo';
  const ack=typeof Audio==='function'?new Audio('./fish-assets/wake.wav'):null;
  const basicAck=typeof Audio==='function'?new Audio('./speech-assets/wake.wav'):null;
  if(ack)ack.preload='auto';
  window.padInterrupt=()=>{
    stopSpeech();
    if(active){active.pause();active=null}
    const sound=original()?basicAck:ack;
    if(sound){sound.pause();sound.currentTime=0;sound.playbackRate=1.12;sound.play().catch(()=>{})}
  };
  async function playLaundry(){
    const audio=active=new Audio(original()?'./speech-assets/laundry-3x.mp3':source);stopSpeech();
    function fail(error){
      if(active!==audio)return;active=null;lastStart=-Infinity;
      retry=offer(error?.name==='NotAllowedError'?'衣服洗好啦！浏览器已拦截声音，点此播放提醒':'衣服洗好啦，请及时取出晾晒。点此重试',()=>{retry=null;playLaundry()});
    }
    audio.onended=()=>{if(active===audio)active=null};audio.onerror=fail;
    try{await audio.play();if(active===audio)lastStart=performance.now()}catch(error){fail(error)}
  }
  window.padLaundry=()=>{
    if(active||retry||performance.now()-lastStart<60000)return;
    return playLaundry();
  };
  async function synthesize(text){
    const fish=load('voiceStyle','melo')==='fish',clip=fish&&clips.get(text.trim());
    if(clip){
      const file=await fetch('./fish-assets/'+clip+'.wav').catch(()=>null);
      if(file?.ok)return file.blob();
    }
    const res=await fetch('http://127.0.0.1:1987/speak',{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Chat':'1'},body:JSON.stringify({auth:load('isleAuth',''),text,voice:fish?'fish':'melo'}),signal:AbortSignal.timeout(30000)});
    if(!res.ok||res.headers.get('content-type')!=='audio/wav')throw Error('MeloTTS unavailable');
    return res.blob();
  }
  async function speak(request){
    const parts=request.text.match(/[^。！？；\n]{1,24}[。！？；]?/gu)||[];
    // Start the first clause after one 3 s voice block, then prefetch during playback.
    if(load('voiceStyle','melo')==='fish'&&parts[0]?.length>13){
      const first=parts[0];
      const cut=first.match(/^.{4,11}[，、：,]/u)?.[0].length||first.match(/^.{6,11}?(?=大约|需要|因为|所以|但是|可以|主要|通常)/u)?.[0].length;
      if(cut&&first.length-cut>=3)parts.splice(0,1,first.slice(0,cut),first.slice(cut));
    }
    try{
      let next=parts.length?synthesize(parts[0]):null;
      for(let i=0;i<parts.length;i++){
        const blob=await next;
        if(utterance!==request)return;
        if(!blob)throw Error('Audio unavailable');
        const url=URL.createObjectURL(blob),audio=request.audio=new Audio(url);
        const dynamicFish=load('voiceStyle','melo')==='fish'&&!clips.has(parts[i].trim());
        audio.playbackRate=dynamicFish?1.01:1.18;audio.preservesPitch=true;
        try{
          await new Promise((resolve,reject)=>{
            request.finish=audio.onended=resolve;audio.onerror=reject;
            audio.play().then(()=>{if(utterance===request&&i+1<parts.length)next=synthesize(parts[i+1]).catch(()=>null)}).catch(reject);
          });
        }finally{URL.revokeObjectURL(url)}
        if(utterance!==request)return;
      }
    }catch(error){
      if(utterance!==request)return;
      const b=offer(error.name==='NotAllowedError'?'点击播放女声':'女声暂不可用，点此重试',()=>window.padSpeak(request.text));
      setTimeout(()=>b.remove(),15000);
    }finally{if(utterance===request){utterance=null;request.done?.()}}
  }
  window.padSpeaking=()=>!!(utterance||active);
  window.padSpeak=(text,done)=>{
    text=String(text??'').trim();
    if(!text||active||utterance?.text===text)return false;
    stopSpeech();utterance={text,done};speak(utterance);return true
  };
})();
