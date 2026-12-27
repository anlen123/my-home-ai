"""Read-only end-to-end MCP check. Never enables writes."""
import asyncio
import os
import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check():
    config = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name('server.py'))],
        env={k: v for k, v in os.environ.items() if k in ('PAD_SERIAL','PAD_ADB','SYSTEMROOT','PATH','TEMP','TMP','LOCALAPPDATA')} | {'PAD_WRITE':'0'})
    async with stdio_client(config) as (r, w), ClientSession(r, w) as session:
        await session.initialize()
        print([t.name for t in (await session.list_tools()).tools])
        async def call(tool, **kw):
            res = await session.call_tool(tool, kw)
            if res.isError:
                raise RuntimeError(res.content[0].text)
            return res.structuredContent
        data = await call('pad_status')
        print(len(data['lights']), list(data['scenes']))
        name = next(k for k,v in data['lights'].items() if v in ('on','off'))
        light = await call('pad_preview_light', name=name, state='off')
        assert light['plan']['off'] == [name]
        scene = await call('pad_preview_scene', scene='睡眠')
        assert scene['plan'] == data['scenes']['睡眠']
        print('睡眠', scene['plan']['off'], len(scene['plan']['keep']))
        edit = await call('pad_preview_edit', scene='回家', changes={name:'off'}, replace=True)
        assert edit['plan']['off'] == [name] and len(edit['plan']['keep']) == len(data['lights'])-1
        print('Read-only checks passed')


if __name__ == '__main__':
    asyncio.run(check())
