from pad_info import *
from playwright.sync_api import TimeoutError as BrowserTimeout
import re
try:
 t.bring_to_front();f=next(f for f in t.frames if '/local/home-panel' in f.url)
 if f.locator('#sleep').is_visible():f.locator('#sleep').click(timeout=3500)
 if not f.locator('#panelDialog[open]').count():f.locator('#monitor').click(timeout=3000)
 f.locator('#content .primary').first.click(timeout=3500)
 f.locator('#content iframe').wait_for(timeout=4000)
 v=f.locator('#content iframe').element_handle().content_frame()
 try:v.wait_for_function('''()=>{const vid=document.querySelector('video');return (vid&&vid.currentTime>0.3&&vid.videoWidth>0)||document.querySelector('.mode')?.innerText==='error'}''',timeout=18000)
 except BrowserTimeout:print('no playing signal yet')
 first=v.evaluate('document.querySelector("video")?.getVideoPlaybackQuality()?.totalVideoFrames||0');print('first frames',first)
 v.wait_for_function('n=>document.querySelector("video")?.getVideoPlaybackQuality()?.totalVideoFrames>n+45',arg=first,timeout=12000)
 print(v.evaluate('''()=>{const vid=document.querySelector('video');const text=document.body.innerText;return [vid?.readyState,vid?.videoWidth,vid?.videoHeight,vid?.currentTime,vid?.paused,vid?.getVideoPlaybackQuality()?.totalVideoFrames,vid?.error?.code,document.querySelector('.mode')?.innerText,['timeout','error','unsupported','not found','unauthorized','login','invalid','codec','failed','refused','offline','no route','403','404','dial','ws','EOF','unknown','permission','denied','network','unreachable'].filter(x=>text.toLowerCase().includes(x.toLowerCase()))]}'''))
finally:
 if f.locator('#panelDialog[open]').count():f.locator('#done').click(timeout=3000)
 pw.stop()
