const assert = require('node:assert/strict');
global.window = new EventTarget();
global.document = Object.assign(new EventTarget(), {currentScript:{src:'http://localhost/agent/voice.js'}});
let result, partial, node, stopped = 0;
global.load=()=>'';
let recognized='';global.fetch=async()=>({json:async()=>({text:recognized})});
async function speak(text){
  recognized=text;
  for(let i=0;i<14;i++)node.onaudioprocess({inputBuffer:{sampleRate:16000,getChannelData:()=>new Float32Array(1600).fill(i<4?.05:0)}});
  await new Promise(resolve=>setImmediate(resolve));
}
const events = [];
window.addEventListener('pad-voice', e => events.push(e.detail));
window.Vosk = {Model:class {
  worker = new EventTarget();
  on(name, cb) {cb({result:true})}
  KaldiRecognizer = class {
    on(name,cb) {if(name==='partialresult') partial = text => cb({result:{partial:text}});if(name==='result') result = text => cb({result:{text}})}
    acceptWaveform() {}
    remove() {}
  };
}};
global.AudioContext = class {
  resume() {} close() {}
  createMediaStreamSource(){return {connect(){}}}
  createScriptProcessor(){return node={connect(){},disconnect(){}}}
};
Object.defineProperty(global, 'navigator', {value:{mediaDevices:{getUserMedia:async () => ({
  getTracks:()=>[{stop:()=>stopped++}], getAudioTracks:()=>[{}]
})}}});
require('./agent/voice.js');
(async () => {
  const v = window.padVoice;
  await v.toggle();
  result('打开灯'); result('小 爱 小 爱'); await speak('小爱小爱打开客厅灯');result('关灯');
  partial('小爱 小爱'); partial('小爱 小爱 关');
  assert.deepEqual(events,['','打开客厅灯','']);
  result('小爱 小爱 关灯');await speak('小爱小爱关灯');
  assert.deepEqual(events,['','打开客厅灯','','关灯']);
  document.hidden = true;
  document.dispatchEvent(new Event('visibilitychange'));
  assert.equal(v.state,'paused'); assert.equal(stopped,1);
  result('小爱小爱开灯'); assert.equal(events.length,4);
  document.hidden = false;
  document.dispatchEvent(new Event('visibilitychange'));
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(v.state,'listening');
  await v.once(); await speak('手动'); assert.equal(v.state,'listening');
  v.follow();await speak('那次卧呢');assert.equal(events.at(-1),'那次卧呢');
  v.follow();await speak('主播空调调到26.5度。');assert.equal(events.at(-1),'主卧空调调到26.5度');
  v.follow();await speak('结束对话');assert.equal(v.state,'listening');assert.equal(events.at(-1),'主卧空调调到26.5度');
  v.stop(); await v.once(); await speak('打开空调');
  assert.equal(events.at(-1),'打开空调'); assert.equal(v.state,'off');
  assert.equal(stopped,3);
  console.log('voice state tests passed');
})();
