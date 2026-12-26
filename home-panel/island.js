// Both entry points execute the same saved scene. Editing is separate.
const islandIcons={
 home:`<path fill="#fff4cb" d="M6 15v12h20V15L16 6z"/><path fill="#f88a61" d="M2 15L15 4q1-1 2 0l13 11-3 3L16 9 5 18z"/><path fill="#54b8aa" d="M13 27v-7a3 3 0 0 1 6 0v7z"/><path d="M22 8V4h3v7" fill="#ffb671"/>`,
 leave:`<path fill="#fff5df" d="M4 27V5h16v22z"/><path fill="#74d2bc" d="M4 5l12-2v26L4 27z"/><circle cx="12" cy="16" r="1.35" fill="#fcda6b"/><path d="M19 16h11m-5-5 5 5-5 5" stroke="#238b81" stroke-width="3.5"/>`,
 sleep:`<path d="M22 23C11 22 8 12 13 4A13 13 0 1 0 28 22z" fill="#ffcf52"/><path fill="#fff7c1" d="M22 3l2.1 5.7 5.9 2-5.9 2.1L22 19l-2.1-6.2-5.9-2.1 5.9-2z" stroke="#8a6d95"/>`,
 movie:`<rect x="4" y="12" width="25" height="16" rx="3" fill="#5d8891"/><path d="M4 13L2 7l24-5 2 6z" fill="#ffbc9b"/><path d="M8 6l4 4m4-6 4 4" stroke="#fff6de" stroke-width="3.4"/><path fill="#fff3ce" d="M14 16l7 4-7 4z" stroke="none"/>`,
 bulb:`<path fill="#ffd860" d="M12 23c0-6-5-5-5-12a9 9 0 0 1 18 0c0 7-5 6-5 12z"/><path d="M12 23h8v4h-8z" fill="#74cfc4"/><path d="M15 30h2M16 23v-7l-3-3m3 3 3-3"/><path d="M11 10q0-3 4-4" stroke="white" stroke-width="2.6"/>`,
 air:`<rect x="2" y="4" width="28" height="16" rx="4" fill="#bde8ed"/><path d="M6 19v-5h20v5z" fill="#659aaa"/><path d="M22 9h3" stroke="#40ac93" stroke-width="3"/><path d="M10 23q0 5-5 4m11-4v6m6-6q0 5 5 4" stroke="#399caa" stroke-width="2.4"/>`,
 wash:`<rect x="5" y="2" width="22" height="28" rx="4" fill="#e1f3ef"/><path d="M6 10h20M10 6h5m6 0h1"/><circle cx="16" cy="19" r="7" fill="#81c9d9"/><path d="M11 19q2-2 5 0t5 0" stroke="white"/>`,
 camera:`<rect x="2" y="7" width="21" height="18" rx="5" fill="#90dace"/><path fill="#5dafa8" d="M23 13l7-4v14l-7-4z"/><circle fill="#fff2ca" cx="12" cy="16" r="5"/><circle cx="12" cy="16" r="2" fill="#678ba0"/>`,
 leaf:`<path d="M27 4C15 5 4 8 4 18c0 8 10 11 16 6l-2-5 5 2q6-7 4-17z" fill="#8acc78"/><path d="M3 29Q10 18 21 11" stroke="#477650"/>`,
 clock:`<circle cx="16" cy="17" r="12" fill="#f9b8a9"/><circle cx="16" cy="17" r="9" fill="#fff6d6"/><path d="M16 11v6l4 2M7 3 3 7M25 3l4 4"/>`,
 cube:`<path fill="#93d9c8" d="M3 9l13-7 13 7v14l-13 7-13-7z"/><path fill="#fff3cb" d="M3 9l13 7 13-7-13-7z"/><path d="M16 16v14"/>`
};
function stamp(key){const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 32 32');svg.setAttribute('aria-hidden','true');svg.classList.add('stamp');svg.innerHTML=`<g fill="none" stroke="#654d3c" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${islandIcons[key]}</g>`;return svg}
const quick=document.createElement('nav');quick.id='quick';quick.setAttribute('aria-label','快捷场景');
presets.forEach((name,i)=>{const b=action(name,()=>runPlan(i),quick);b.prepend(stamp(['home','leave','sleep','movie'][i]))});
const side=document.querySelector('aside');side.prepend(quick);
const cards=side.querySelectorAll('article');cards.forEach((card,i)=>card.querySelector('b').prepend(stamp(['bulb','air','wash'][i])));
cards[0].querySelector('section').append($('off'));$('off').textContent=demo?'模拟全关':'全关';$('off').setAttribute('aria-label','关闭已接入照明');
const lightInfo=document.createElement('div');lightInfo.className='light-info';lightInfo.append($('count'),$('summary'));cards[0].append(lightInfo);
$('monitor').prepend(stamp('camera'));$('scenes').prepend(stamp('leaf'));$('standby').prepend(stamp('clock'));
const weatherSymbol=()=>{const text=$('weather').textContent;const icon=text.includes('雪')?'🌨️':text.includes('雷')?'⛈️':text.includes('雨')?'🌧️':text.includes('雾')?'🌫️':text.includes('阴')?'☁️':text.includes('晴')?'☀️':'⛅';if($('weather').dataset.icon!==icon)$('weather').dataset.icon=icon};
weatherSymbol();new MutationObserver(weatherSymbol).observe($('weather'),{childList:true});
const cube=stamp('cube');$('view3d').prepend(cube);new MutationObserver(()=>{if(!cube.isConnected)$('view3d').prepend(cube)}).observe($('view3d'),{childList:true});
