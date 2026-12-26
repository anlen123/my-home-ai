const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname,'agent/speech.js'),'utf8');

function setup() {
  const audio = [], buttons = [], spoken = [];
  const page = {
    now: 0,
    performance: { now: () => page.now },
    Audio: class {
      constructor(url) { this.url = url; }
      pause(){ this.paused=true; }
      async play() {
        audio.push(this);
        if (page.blocked) throw {name:'NotAllowedError'};
      }
    },
    document: {
      createElement: () => ({style:{}, remove() { buttons.splice(buttons.indexOf(this),1); }}),
      body: {append: button => buttons.push(button)}
    },
    SpeechSynthesisUtterance: class { constructor(text) { this.text = text; } },
    speechSynthesis: { speak: message => spoken.push(message), cancel() {} }
  };
  page.window = page;
  vm.runInNewContext(source, page);
  return {page, audio, buttons, spoken};
}

test('one local 3x recording, no overlap or immediate duplicate', async () => {
  const {page,audio} = setup();
  const first = page.padLaundry();
  page.padLaundry();
  await first;
  assert.equal(audio.length,1);
  assert.equal(audio[0].url,'./fish-assets/laundry-3x.mp3');
  // Deployment audio is supplied by the user; this unit test mocks playback.
  audio[0].onended();
  page.padLaundry();
  assert.equal(audio.length,1);
  page.now = 61000;
  await page.padLaundry();
  assert.equal(audio.length,2);
});

test('blocked playback shows a single actionable reminder and retries synchronously', async () => {
  const {page,audio,buttons} = setup();
  page.blocked = true;
  await page.padLaundry();
  await page.padLaundry();
  assert.equal(buttons.length,1);
  assert.match(buttons[0].textContent,/拦截/);
  assert.equal(audio.length,1);
  page.blocked = false;
  buttons[0].onclick();
  assert.equal(audio.length,2);
  assert.equal(buttons.length,0);
  audio[0].onerror();
  assert.equal(buttons.length,0);
  audio[1].onerror();
  assert.match(buttons[0].textContent,/重试/);
});

test('yu01 fixed responses use local assets, not the synthesis API',async()=>{
  const {page,audio}=setup();const parts=[];
  Object.assign(page,{AbortSignal,URL,load:()=> 'fish',fetch:async url=>{parts.push(url);return new Response('sample')}});
  for(const text of ['好了。','已发送指令。','好的。','你好，我是小岛。']){
    page.padSpeak(text);await new Promise(setImmediate);audio.at(-1).onended();await new Promise(setImmediate)
  }
  assert.deepEqual(parts,['ok','sent','bye','sample'].map(s=>'./fish-assets/'+s+'.wav'));
});

test('first clause starts before the rest of a long fish answer',async()=>{
  const {page,audio}=setup();const parts=[];
  Object.assign(page,{AbortSignal,URL,load:()=> 'fish',fetch:async(url,options)=>{
    parts.push(JSON.parse(options.body).text);return new Response('audio',{headers:{'content-type':'audio/wav'}});
  }});
  const text='地球绕太阳公转一周大约需要三百六十五天。';page.padSpeak(text);await new Promise(setImmediate);
  assert.equal(audio.length,1);assert.equal(parts.join(''),text);assert.ok(parts[0].length<=12);
  audio[0].onended();await new Promise(setImmediate);audio[1].onended();
});

test('MeloTTS plays local WAV chunks in order and ignores duplicate speech', async () => {
  const {page,audio,spoken}=setup();
  const parts=[];
  Object.assign(page,{AbortSignal,URL,load:()=> 'mock',fetch:async(url,options)=>{
    assert.equal(url,'http://127.0.0.1:1987/speak');parts.push(JSON.parse(options.body).text);
    return new Response('mock',{headers:{'content-type':'audio/wav'}});
  }});
  assert.equal(page.padSpeak('  '),false);
  assert.equal(page.padSpeak('你好。天气不错！'),true);
  assert.equal(page.padSpeak('你好。天气不错！'),false);
  await new Promise(setImmediate);assert.equal(audio.length,1);audio[0].onended();
  await new Promise(setImmediate);assert.equal(audio.length,2);audio[1].onended();
  assert.deepEqual(parts,['你好。','天气不错！']);assert.equal(spoken.length,0);
  assert.equal(audio[0].playbackRate,1.18);
  page.padSpeak('继续说。还有下句。');await new Promise(setImmediate);
  page.padInterrupt();await new Promise(setImmediate);
  assert.equal(audio[2].paused,true);assert.equal(audio[3].url,'./fish-assets/wake.wav');assert.equal(audio.length,4);
});
