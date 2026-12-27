import asyncio, json
from aiohttp import web
from app import chat, OpenAIChat, SCENES

async def test():
    calls=[]
    async def answer(req):
        data=await req.json()
        assert {x['function']['name'] for x in data['tools']} >= {'status','propose','devices','schedule','control_devices','cancel_schedule','preference','custom_scene','list_rules','web_search','web_read'}
        message={'role':'assistant','content':'等待确认'}
        if len(calls)<2:
            name=['status','propose'][len(calls)]
            args={} if not calls else {'operation':'edit','scene':'睡眠','changes':{'主卧灯':'off'},'replace':True}
            message.update(content=None,tool_calls=[dict(id='x'+str(len(calls)),type='function',function=dict(name=name,arguments=json.dumps(args)))])
        calls.append(data)
        return web.json_response(dict(id='mock',object='chat.completion',model='mock',created=1,choices=[dict(index=0,message=message,finish_reason='tool_calls' if 'tool_calls' in message else 'stop')]))
    app=web.Application();app.router.add_post('/chat/completions',answer)
    runner=web.AppRunner(app);await runner.setup();await web.TCPSite(runner,'127.0.0.1',1988).start()
    model=OpenAIChat(id='mock',api_key='local',base_url='http://127.0.0.1:1988',max_retries=0)
    data=dict(lights={'主卧灯':'on',**{str(i):'off' for i in range(14)}},scenes={k:[1]*15 for k in SCENES},temperatures={})
    result=await chat(dict(snapshot=data,message='睡眠只关主卧灯'),model)
    assert result['proposal']['values']==[-1]+[0]*14 and len(calls)==3, result
    print('Agno -> MCP status + edit OK')
    await runner.cleanup()
asyncio.run(test())
