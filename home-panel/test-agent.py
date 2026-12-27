from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome');t=b.new_page(viewport={'width':1096,'height':528});t.set_default_timeout(4000)
    html=(Path(__file__).parent/'tablet/home.html').read_text(encoding='utf8').replace('demo=window.parent===window.self','demo=false').replace('live:false','live:true')
    def serve(r):
        if r.request.url=='http://127.0.0.1:8123/index.html':return r.fulfill(content_type='text/html',body=html)
        if r.request.url=='http://127.0.0.1:1987/ready':return r.fulfill(json={'ready':True},headers={'Access-Control-Allow-Origin':'http://127.0.0.1:8123'})
        if r.request.url=='http://127.0.0.1:1987/chat':
            if op=='query':
                return r.fulfill(json={'text':'23度','sources':[{'title':'示例来源','url':'https://example.com/'}]},headers={'Access-Control-Allow-Origin':'http://127.0.0.1:8123'})
            if op=='interrupt':
                t.evaluate("window.dispatchEvent(new CustomEvent('pad-voice',{detail:''}))")
            return r.fulfill(json={'text':'ok','proposal':{'operation':op if op!='interrupt' else 'lights','scene':'睡眠' if op=='edit' else '','values':[0,-1]+[0]*13}},headers={'Access-Control-Allow-Origin':'http://127.0.0.1:8123'})
        r.abort()
    t.route('**/*',serve);t.goto('http://127.0.0.1:8123/index.html')
    t.evaluate('''()=>{window.calls=[];const ha=document.createElement('home-assistant');ha.hass={connected:true,states:Object.fromEntries(config.lights.map(id=>[id,{state:'on',attributes:{}}])),callService:(...args)=>calls.push(args)};document.body.append(ha)}''')
    t.click('#isle');t.locator('.isle input:enabled').wait_for()
    for op in ['interrupt','edit','lights']:
        t.fill('.isle input','测试');t.click('.isle form button');t.wait_for_function("!document.querySelector('.isle input').disabled")
        assert t.locator('.proposal').count()==0
        assert t.evaluate('calls.length')==(1 if op=='lights' else 0)
        if op=='interrupt':assert t.evaluate('load("plan2",null)') is None
        else:assert t.evaluate('load("plan2",null)')==[0,-1]+[0]*13
    assert t.evaluate("calls[0][1]==='turn_off' && calls[0][2].entity_id.join()===config.lights[1]")
    op='query'
    t.evaluate('''()=>{window.followed=0;padVoice.follow=()=>followed++;store('talkBack',true);window.padSpeak=(text,done)=>{window.spoken=done;return true};window.dispatchEvent(new CustomEvent('pad-voice',{detail:'主卧几度'}))}''')
    t.wait_for_function('typeof window.spoken==="function"');assert t.evaluate('followed')==0
    t.evaluate('spoken()');assert t.evaluate('followed')==1
    t.click('.webRefs summary');assert 'https://example.com/' in t.locator('.webRefs').inner_text()
    print('mock UI interrupt + direct edit + light + follow after speech OK');b.close()
