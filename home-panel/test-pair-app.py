"""Pairing flow with temporary test data only. Never touches the tablet."""
import asyncio,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from aiohttp.test_utils import TestClient, TestServer
from aiohttp import web
sys.path.insert(0,str(Path(__file__).parent/'agent'))
import app
async def run():
    with tempfile.TemporaryDirectory() as d, patch.object(app,'ROOT',Path(d)):
        (app.ROOT/'paired').write_text('test-session')
        srv=web.Application();srv.router.add_post('/{path}',app.handle)
        async with TestClient(TestServer(srv)) as c:
            async def post(path,**data):
                r=await c.post('/'+path,json=data,headers={'Host':'127.0.0.1:1987','X-Pad-Chat':'1','Origin':app.ORIGIN});return await r.json()
            assert (await post('invite'))['pair']
            a=await post('invite',auth='test-session',settings={'city':{'name':'成都'},'talkBack':True,'ignored':1})
            b=await post('ready',code=a['code']);assert b['settings']=={'city':{'name':'成都'},'talkBack':True}
            assert (await post('ready',code=a['code']))['pair']
            for auth in ['test-session',b['token']]:assert (await post('ready',auth=auth))['ready']
            assert 'error' in await post('invite',auth=b['token'])
            auth=b['token']
            assert (await post('ready',auth=auth))['provider']=='lan'
            assert (await post('provider',provider='deepseek'))['pair']
            assert 'error' in await post('provider',provider='unknown',auth=auth)
            assert 'error' in await post('provider',provider='deepseek',auth=auth)
            (app.ROOT/'deepseek.key').write_text('test-only')
            assert (await post('provider',provider='deepseek',auth=auth))['provider']=='deepseek'
            assert (await post('ready',auth='test-session'))['provider']=='deepseek'
            assert app.make_model().base_url=='https://api.deepseek.com'
            assert (await post('provider',provider='lan',auth=auth))['provider']=='lan'
            assert app.make_model().api_key=='local' and app.make_model().id=='group/auto'
            assert (await post('guest-wifi'))['pair']
            assert (await post('guest-wifi',auth=auth))=={}
            (app.ROOT/'guest-wifi.json').write_text('{"ssid":"Example","password":"mock-only"}')
            assert (await post('guest-wifi',auth=auth))['password']=='mock-only'
            assert 'password' not in await post('ready',auth=auth)
            print('pairing, provider isolation, persistence, guest Wi-Fi OK')
asyncio.run(run())
