from pathlib import Path
import sys
root = Path(__file__).parent
folder = root / 'tablet'
live = '--live' in sys.argv
html = (folder/('v2.local.html' if live else 'v2.html')).read_text(encoding='utf8')
def section(start, end, replacement):
    global html
    i=html.index(start)
    html=html[:i]+replacement+html[html.index(end,i):]

if live and 'switch.example_light_' in html:
    raise SystemExit('Replace example entities in v2.local.html before --live')
if live and (html.count('class="glow"') != 15 or html.partition('const config=')[2].partition(']')[0].count('switch.') != 15):
    raise SystemExit('Expected 15 light switches and matching glow elements; see README.md')
html=html.replace('live:false', 'live:true' if live else 'live:false').replace('我家  /  02','我家')
html=html.replace('点室温查看空调 · 暖光表示灯已开','点灯名直接开关 · 点室温切换空调').replace('点房间预览照明','点灯名切换照明')
section('const groups=', 'function flip(', '''// Array order follows the tested device bindings and matching SVG light masks.
const fixtures=[["门口射灯", 22, 36], ["主卧灯", 13, 13], ["主卫灯带", 37, 14], ["主卫灯", 37, 30], ["次卧灯", 13, 70], ["电视墙", 57, 14], ["沙发射灯", 78, 13], ["阳台射灯", 88, 30], ["客厅大灯", 57, 31], ["厨房灯", 61, 83], ["餐桌灯", 61, 66], ["书房灯", 86, 67], ["玄关射灯", 36, 70], ["洗漱台灯", 12, 52], ["过道灯", 36, 51]];
const lights=fixtures.map((_,i)=>demo&&[1,8,9,10,12].includes(i));
''')
section('function choose(', 'let ac=', '')
section('const buttons=', 'async function send', '''const buttons=fixtures.map(([label,x,y],i)=>{
 const b=document.createElement('button');
 b.className='circuit'; b.textContent=label; b.dataset.index=i;
 b.style.left=x+'%'; b.style.top=y+'%';
 b.onclick=()=>flip(i);
 $('map').append(b);return b;
});
''')
html=html.replace('[[48,47],[24,32],[24,90],[82,79]]','[[70, 45], [13, 25], [13, 85], [86, 84]]')
section('const active=[];','const unknown=', '''const active=[];
 buttons.forEach((b,i)=>{
  b.disabled=locked||!available[i];
  b.classList.toggle('on',lights[i]);
  b.setAttribute('aria-pressed',lights[i]);
  b.setAttribute('aria-label',fixtures[i][0]+(!available[i]?' 未连接':lights[i]?' 已开':' 已关'));
  if(lights[i])active.push(fixtures[i][0]);
 });
 ''')
html=html.replace("active.join(' · ')","(active.length>3?active.slice(0,3).join(' · ')+' 等':active.join(' · '))")
html=html.replace('点室温选择空调','点温度选择空调')
section('function render(){thermal.forEach(', 'const d=new Date();document.querySelector(\'time\')', (root/'climate.js').read_text(encoding='utf8')+'\nfunction render(){renderRooms();')
css='''
#map{container-type:inline-size;min-width:0;width:min(100%,106vh)}
#map button.circuit,#map button.thermal{font-size:clamp(13px,1.84cqw,18px);padding:0 1.2cqw;gap:.7cqw;min-height:clamp(39px,6.25cqw,52px);border-radius:24px;letter-spacing:0;touch-action:manipulation;line-height:1.2}
#map button.circuit:before{width:clamp(6px,.88cqw,9px);height:clamp(6px,.88cqw,9px)}
#map button.thermal{font-size:clamp(13px,1.7cqw,17px);min-height:clamp(35px,5.6cqw,46px)}
#map button:active{filter:brightness(1.3)}
#map button:disabled{opacity:.78}
#map button:disabled[aria-label$="未连接"]{border-style:dashed;opacity:.5}
#map button{font-weight:500}#summary{min-height:1.5em;font-size:13px}main>div{min-width:0}
@media(orientation:portrait){aside{display:grid;grid-template-columns:1fr 1.2fr;gap:0 4vw;padding:0 3vw}article:nth-child(2){grid-column:2;grid-row:1/3;border:0}article{justify-content:center;padding:10px 0;gap:6px}header{height:8vh}main{display:block}#map{margin:1vh auto}#note{margin:1vh 0}}
@container (width < 600px){#map button.circuit,#map button.thermal{font-size:2.12cqw;min-height:6.7cqw;padding:0 .95cqw}#map button.circuit:before{height:1cqw;width:1cqw}}
@media(max-width:560px){#map button.thermal{display:flex!important}aside{display:block}}
'''
css+='''
body{--screen:100vh;min-height:var(--screen);padding-block:calc(var(--screen)*.014)}
header{height:calc(var(--screen)*.10);min-height:44px;padding-bottom:6px}main{min-height:calc(var(--screen)*.865)}
@media(orientation:landscape){#map{width:min(100%,calc(var(--screen)*1.115))}#note{min-height:0;margin:0;line-height:1.2;font-size:12px}article{padding-block:clamp(6px,calc(var(--screen)*.016),20px);gap:clamp(4px,calc(var(--screen)*.011),12px)}#map button.circuit{padding-inline:1cqw}header time{font-size:clamp(31px,calc(var(--screen)*.066),55px)}}
@media(orientation:portrait){header{height:calc(var(--screen)*.072)}main{min-height:0}}
'''
html=html.replace('</style>',css+'</style>')
html=html.replace('const fixtures=', '''function fitViewport(){
 const outer=window.frameElement;
 const space=outer?parent.innerHeight-outer.getBoundingClientRect().top:innerHeight;
 document.body.style.setProperty('--screen',Math.max(360,Math.min(innerHeight,space))+'px');
}
fitViewport();window.addEventListener('resize',fitViewport);
if(window.frameElement)parent.addEventListener('resize',fitViewport,{signal:(()=>{const c=new AbortController();window.addEventListener('pagehide',()=>c.abort());return c.signal})()});
const fixtures=''')
if '--3d' in sys.argv:
    html=html.replace('</style>',(root/'model.css').read_text(encoding='utf8')+'</style>')
    html=html.replace('</header>', '<button id="view3d" aria-pressed="false">3D 户型</button></header>')
    html=html.replace('</script></html>',(root/'model.js').read_text(encoding='utf8')+'</script></html>')
if '--tools' in sys.argv:
    html=html.replace('</style>',(root/'panel-tools.css').read_text(encoding='utf8')+'</style>')
    html=html.replace('</script></html>',"</script><script src='./lunar.js'></script><script>"+(root/'panel-tools.js').read_text(encoding='utf8')+'</script></html>')
    html=html.replace('aria-label="唤醒中控">','aria-label="唤醒中控">'+(root/'night.svg').read_text(encoding='utf8'))
    html=html.replace("weekday:'long'});", "weekday:'long'})+(typeof Solar!=='undefined'?'\\n农历 '+dateLine(d):'');")
    html=html.replace('const locked=!demo', "document.body.classList.toggle('connected',!demo&&!!host()?.connected&&config.live);$('power').classList.toggle('running',ac);const locked=!demo")
    html=html.replace('</style>',(root/'island.css').read_text(encoding='utf8')+(root/'climate.css').read_text(encoding='utf8')+'</style>')
    html=html.replace('</script></html>',(root/'island.js').read_text(encoding='utf8')+'</script></html>')
    if '--agent' in sys.argv:
        html=html.replace('</style>',(root/'agent/chat.css').read_text(encoding='utf8')+'</style>')
        for module in ('speech','voice','automation','chat'):
            html=html.replace('</script></html>',(root/f'agent/{module}.js').read_text(encoding='utf8')+'</script></html>')
(folder/'home.html').write_text(html,encoding='utf8')
