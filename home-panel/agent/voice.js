;(() => {
  'use strict';
  const assets = document.currentScript?.src ? new URL('../voice-assets/', document.currentScript.src) : new URL('./voice-assets/',document.baseURI);
  const wake = /^(?:小[爱艾]|晓爱){2}/;
  let modelPromise, session, timer;
  let enabled = false, manual = false, state = 'off', error = '';

  function report(next, message = '') {
    state = next;
    error = message;
    window.dispatchEvent(new CustomEvent('pad-voice-state', {detail: {state, enabled, error}}));
  }
  function send(detail) {
    window.dispatchEvent(new CustomEvent('pad-voice', {detail}));
  }
  async function loadModel() {
    if (!window.Vosk) await new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = new URL('vosk.js', assets).href;
      script.onload = resolve;
      script.onerror = reject;
      document.head.append(script);
    });
    return new Promise((resolve, reject) => {
      const model = new window.Vosk.Model(new URL('cn-0.22.tar.gz', assets).href, -1);
      const timeout = setTimeout(fail, 90000);
      function fail() {
        clearTimeout(timeout);
        model.worker.terminate();
        reject(new Error('离线语音模型加载失败'));
      }
      model.worker.addEventListener('error', fail, {once: true});
      model.on('load', ({result}) => {
        if (!result) return fail();
        clearTimeout(timeout);
        model.worker.removeEventListener('error', fail);
        resolve(model);
      });
    });
  }
  function release() {
    clearTimeout(timer);
    const s = session;
    session = null;
    manual = false;
    if (!s) return;
    if (s.node) {
      s.node.onaudioprocess = null;
      s.node.disconnect();
    }
    s.stream?.getTracks().forEach(track => track.stop());
    s.rec?.remove();
    s.ctx?.close();
  }
  function stop() {
    enabled = false;
    release();
    report('off');
  }
  function finish(text) {
    clearTimeout(timer);
    manual = false;
    if (enabled) report('listening');
    else stop();
    if (text) send(text);
  }
  function reset(s) {
    s.epoch++; s.frames=[]; s.silence=0; s.speech=0; s.combined=false; s.exitHint=false;
  }
  function arm(combined=false) {
    const s=session;
    if(!s?.rec)return;
    clearTimeout(timer);reset(s);
    if(combined){s.combined=true;s.frames=s.ring.slice();s.speech=.25}
    s.ring=[];
    timer=setTimeout(()=>{finish('');window.dispatchEvent(new Event('pad-voice-idle'))},15000);
    report('awake');
  }
  function recognize(s,text,partial=false){
    if(wake.test((text||'').replace(/\s+/g,''))&&!s.woken){
      s.woken=true;arm(true);send('');
    }
    if(!partial)s.woken=false;
    if(state==='awake'&&/^(结束对话|退出对话|停止对话|结束聊天|不用了|再见|没事了)$/.test((text||'').replace(/\s+/g,'')))s.exitHint=true;
  }
  function clean(text){
    return text.replace(/[\s，。！？、,!?]/g,'').replace(/\.$/,'').replace(wake,'').replace(/^我在呢?$/,'')
      .replace(/主播(?=灯|空调|的|现在|多少度|温度|里|$)/g,'主卧').replace(/次握(?=灯|空调|的|温度)/g,'次卧')
      .replace(/^(那|啊|阿)?[次刺瓷兹斯][卧沃握窝我](呢|现在多少度|多少度|温度多少)$/,'那次卧$2');
  }
  async function transcribe(s){
    clearTimeout(timer);report('recognizing');
    const id=s.epoch,combined=s.combined;
    const samples=new Int16Array(3200+s.frames.reduce((n,f)=>n+f.length,0));
    let offset=3200;for(const frame of s.frames){samples.set(frame,offset);offset+=frame.length}
    s.frames=[];
    const bytes=new Uint8Array(samples.buffer);let raw='';
    for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));
    try{
      const r=await fetch('http://127.0.0.1:1987/listen',{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Chat':'1'},body:JSON.stringify({auth:load('isleAuth',''),pcm:btoa(raw)}),signal:AbortSignal.timeout(16000)});
      const a=await r.json();if(session!==s||s.epoch!==id)return;
      if(typeof a.text!=='string')throw Error();
      const words=a.text.replace(/[\s，。！？、,!?]/g,'');
      const text=clean(words);
      if(!text||/^(嗯+|啊+|我在呢?|小[爱艾]|好的?|谢谢|我在我在)$/.test(text)||combined&&!wake.test(words)){arm();return}
      if(s.exitHint||/^(结束对话|退出对话|停止对话|别墅对话|结束聊天|不用了|再见|没事了|退下吧)$/.test(text)){finish('');window.dispatchEvent(new Event('pad-voice-end'));window.padSpeak?.('好的。');return}
      finish(text);
    }catch{if(session===s&&s.epoch===id){finish('');report(enabled?'listening':'off','识别服务暂不可用，请重说。')}}
  }
  function capture(s,buffer){
    const data=buffer.getChannelData(0),step=buffer.sampleRate/16000;
    const frame=new Int16Array(Math.floor(data.length/step));let power=0;
    for(let i=0;i<frame.length;i++){
      const left=Math.floor(i*step),right=Math.max(left+1,Math.floor((i+1)*step));let sum=0;
      for(let j=left;j<right;j++)sum+=data[j];
      const v=sum/(right-left);power+=v*v;frame[i]=Math.max(-32768,Math.min(32767,v*32767));
    }
    const seconds=frame.length/16000;
    s.ring.push(frame);if(s.ring.length*seconds>2.8)s.ring.shift();
    if(state!=='awake')return;
    if(window.padSpeaking?.()&&!s.combined){s.frames=[];s.speech=s.silence=0;return}
    const voiced=power/frame.length>0.000036;
    if(voiced){s.speech+=seconds;s.silence=0}else s.silence+=seconds;
    s.frames.push(frame);
    if(!s.speech&&s.frames.length*seconds>.36)s.frames.shift();
    if(s.frames.length*seconds>14.7){finish('');return}
    if(voiced&&s.speech>=.16)clearTimeout(timer);
    if(s.silence>.74&&s.speech>=.16)transcribe(s);
    else if(s.silence>.74&&s.speech>0){s.speech=0;s.frames=[]}
  }
  function leave(){if(session){reset(session);finish('')}}
  function follow(){if(enabled&&session?.rec&&state==='listening')arm()}
  function fail(s, message) {
    if (s !== session) return;
    enabled = false;
    release();
    report('error', message);
  }
  async function listen() {
    if (document.hidden) {
      manual = false;
      report(enabled ? 'paused' : 'off');
      return false;
    }
    if (session) {
      if (manual && session.rec) arm();
      return session.ready;
    }
    const s = session = {epoch:0,ring:[]};
    report('loading');
    s.ready = (async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia ||
            document.featurePolicy?.allowsFeature('microphone') === false) {
          throw new Error('请在安全页面打开并允许 iframe 使用麦克风');
        }
        s.ctx = new AudioContext();
        modelPromise ??= loadModel().catch(() => {
          modelPromise = null;
          throw new Error('离线语音资源加载失败，请检查本地文件');
        });
        const model = await modelPromise;
        if (session !== s) return false;
        const stream = await navigator.mediaDevices.getUserMedia({audio: {
          channelCount: 1, echoCancellation: true, noiseSuppression: true
        }});
        if (session !== s) {
          stream.getTracks().forEach(track => track.stop());
          return false;
        }
        s.stream = stream;
        await s.ctx.resume();
        if (session !== s) return false;
        stream.getAudioTracks()[0].onended = () => fail(s, '麦克风已断开');
        s.rec = new model.KaldiRecognizer(s.ctx.sampleRate);
        s.rec.on('partialresult', ({result}) => {
          if (session === s) recognize(s, result.partial, true);
        });
        s.rec.on('result', ({result}) => {
          if (session === s) recognize(s, result.text);
        });
        s.rec.on('error', () => fail(s, '普通话识别失败'));
        s.node = s.ctx.createScriptProcessor(4096, 1, 1);
        s.node.onaudioprocess = e => {
          if (session === s) {capture(s,e.inputBuffer);s.rec.acceptWaveform(e.inputBuffer)}
        };
        s.ctx.createMediaStreamSource(stream).connect(s.node);
        s.node.connect(s.ctx.destination);
        if (manual) arm();
        else report('listening');
        return true;
      } catch (e) {
        fail(s, e.name === 'NotAllowedError' ? '请允许浏览器和 HA 框架使用麦克风' : e.message);
        return false;
      }
    })();
    return s.ready;
  }
  function start() { enabled = true; return listen(); }
  function once() { manual = true; return listen(); }
  window.padVoice = {
    start, stop, once, follow, leave, toggle: () => {
      if(typeof store==='function')store('autoWake',!enabled);
      return enabled ? stop() : start();
    },
    get enabled() { return enabled; },
    get state() { return state; },
    get error() { return error; }
  };
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      release();
      report(enabled ? 'paused' : 'off');
    } else if (enabled) listen();
  });
  function autoStart(){
    if(typeof demo!=='undefined'&&!demo&&load('autoWake',true)&&load('isleAuth','')&&!enabled)start();
  }
  window.addEventListener('pagehide', stop);
  window.addEventListener('pageshow',autoStart);
  queueMicrotask(autoStart);
})();
