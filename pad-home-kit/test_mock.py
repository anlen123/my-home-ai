"""Local Chrome only. No ADB, HA or physical devices."""
import asyncio
import os
from unittest.mock import patch
from playwright.async_api import async_playwright
import server as s


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel='chrome')
        page = await browser.new_page()
        await page.add_script_tag(content='''
        const fixtures=Array.from({length:16},(_,i)=>['灯'+i]), presets=['回家','离家','睡眠','观影'];
        const config={live:true,lights:fixtures.map((_,i)=>'switch.l'+i)}, demo=false, dlg={open:false}, busy=false;
        const states={}, saved={}, host=()=>({connected:true}), read=id=>({state:states[id]||'off'});
        const store=(key,v)=>saved[key]=v, load=k=>saved[k], plan=i=>saved['plan'+i]||[1,...Array(15).fill(0)];
        async function send(id,svc){states[id]=svc.slice(5)}
        async function runPlan(i){plan(i).forEach((v,k)=>{if(v)states[config.lights[k]]=v===1?'on':'off'})}
        ''')
        async def fake(payload):
            return await page.evaluate(s.SCRIPT, payload)
        async def reject(ticket, reason):
            try:
                await s.pad_apply(ticket)
            except Exception as err:
                assert reason in str(err), str(err)
            else:
                raise AssertionError(reason)
        with patch.object(s,'connect',fake), patch.dict(os.environ,{'PAD_WRITE':'0'}):
            ticket=(await s.pad_preview_light('灯1','on'))['ticket']
            await reject(ticket,'只读')
            os.environ['PAD_WRITE']='1'
            assert (await s.pad_apply(ticket))['report']['灯1']['actual']=='on'
            await reject(ticket,'无效')
            patch_plan=await s.pad_preview_edit('睡眠',{'灯1':'off'})
            assert patch_plan['plan']['on']==['灯0']
            edit=await s.pad_preview_edit('睡眠',{'灯1':'off'},True)
            await reject(patch_plan['ticket'],'无效')
            assert (await s.pad_apply(edit['ticket']))=={'saved':True,'executed':False}
            data=await s.pad_status()
            assert data['lights']['灯1']=='on' and data['scenes']['睡眠']==edit['plan']
            run=await s.pad_preview_scene('睡眠')
            assert (await s.pad_apply(run['ticket']))['report']['灯1']['actual']=='off'
            ticket=(await s.pad_preview_scene('回家'))['ticket']
            await page.evaluate("states['switch.l0']='on'")
            await reject(ticket,'灯状态已变')
            ticket=(await s.pad_preview_scene('离家'))['ticket']
            s.pending=(ticket,0,s.pending[2])
            await reject(ticket,'过期')
            ticket=(await s.pad_preview_scene('离家'))['ticket']
            await page.evaluate('config.lights.reverse()')
            await reject(ticket,'配置已变')
        await browser.close()
        print('Mock checks passed')


if __name__=='__main__':
    asyncio.run(main())
