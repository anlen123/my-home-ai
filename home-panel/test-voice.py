"""Headless offline test. Supply a WAV saying 小爱小爱，打开客厅的灯."""
from pathlib import Path
import sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
files = {f'/{name}': root/name for name in ('agent/voice.js', 'voice-assets/vosk.js', 'voice-assets/cn-0.22.tar.gz')}
files['/speech.wav'] = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root/'test-voice.wav'

def serve(route):
    path = urlsplit(route.request.url).path
    if path == '/':
        route.fulfill(content_type='text/html', body='<link rel="icon" href="data:,"><iframe src="/panel"></iframe>')
    elif path == '/panel':
        route.fulfill(content_type='text/html', body='<meta charset=utf-8><script src="/agent/voice.js"></script>')
    elif path == '/listen':
        import base64, json
        pcm=base64.b64decode(route.request.post_data_json['pcm'])
        assert len(pcm)>16000
        route.fulfill(json={'text':'小爱小爱打开客厅的灯'},headers={'Access-Control-Allow-Origin':'http://127.0.0.1:8123'})
    elif path in files:
        route.fulfill(path=files[path])
    else:
        route.abort()

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', headless=True, args=['--autoplay-policy=no-user-gesture-required'])
    page = browser.new_page()
    page.route('**/*', serve)
    page.on('pageerror', lambda e: print(e))
    page.on('console', lambda m: print(m.text[:240]))
    page.goto('http://127.0.0.1:8123/', wait_until='networkidle')
    page = page.frames[1]
    page.evaluate('''async () => {
        window.load=()=>'';
        window.events = [];
        addEventListener('pad-voice', e => events.push(e.detail));
        addEventListener('pad-voice-state', e => console.log(JSON.stringify(e.detail)));
        const ac = new AudioContext();
        const out = ac.createMediaStreamDestination();
        navigator.mediaDevices.getUserMedia = async () => out.stream.clone();
        const audio = await ac.decodeAudioData(await (await fetch('/speech.wav')).arrayBuffer());
        window.playSpeech = () => {
            const src = ac.createBufferSource(); src.buffer = audio; src.connect(out); src.start();
        };
        await padVoice.start(); playSpeech();
    }''')
    page.wait_for_function('events.length >= 2', timeout=15000)
    events = page.evaluate('events.slice()')
    print(events)
    assert events[0] == '' and '客厅' in events[1]
    page.evaluate('async () => {padVoice.stop(); events.length=0; await padVoice.once(); playSpeech()}')
    page.wait_for_function('events.some(Boolean)', timeout=15000)
    assert page.evaluate('!padVoice.enabled && padVoice.state === "off" && events.some(s=>s.includes("客厅"))')
    browser.close()
