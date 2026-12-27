import asyncio
import json
import os
import secrets
import time
from pathlib import Path
from typing import Literal

os.environ['AGNO_TELEMETRY'] = 'false'
from aiohttp import web
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session

ROOT = Path(__file__).parent
KEY = ROOT / 'deepseek.key'
SKILL = (ROOT / 'SKILL.md').read_text()
ORIGIN = 'http://127.0.0.1:8123'
MODEL = 'deepseek-v4-flash'
SCENES = ['回家', '离家', '睡眠', '观影']
VALUES = {'on': 1, 'off': -1, 'keep': 0}
lock = asyncio.Lock()
# Single-use local onboarding for the separate Android WebView profile.
invitation = None


def make_mcp(snapshot, proposals):
    server = FastMCP('pad-home', log_level='ERROR')
    lights = snapshot['lights']
    scenes = snapshot['scenes']
    if len(lights) != 15 or list(scenes) != SCENES or any(len(x) != len(lights) for x in scenes.values()):
        raise ValueError('mapping')

    @server.tool()
    def status() -> dict[str, object]:
        """当前灯状态、房间温度和各场景明细。未列灯保持。"""
        return {'lights': lights, 'temperatures': snapshot['temperatures'], 'scenes': {
            name: {k: [lamp for lamp, v in zip(lights, plan) if v == VALUES[k]] for k in ('on', 'off')}
            for name, plan in scenes.items()}}

    @server.tool()
    def propose(operation: Literal['lights', 'run', 'edit'], scene: str = '',
                changes: dict[str, str] | None = None, replace: bool = False) -> dict[str, object]:
        """为明确的灯光或场景指令生成动作，由中控直接执行。"""
        changes = changes or {}
        if operation == 'lights':
            if scene or 'keep' in changes.values():
                raise ValueError('单灯或多灯请指定 on/off，不传场景')
        elif scene not in scenes:
            raise ValueError('请选择已有场景')
        if operation == 'run':
            if changes or replace:
                raise ValueError('执行场景不能附加改动')
        elif not changes or changes.keys() - lights.keys() or not all(v in VALUES for v in changes.values()):
            raise ValueError('请检查准确的灯名和动作')
        base = [0]*len(lights) if operation == 'lights' or replace else scenes[scene].copy()
        for name, v in changes.items():
            base[list(lights).index(name)] = VALUES[v]
        proposal = {'operation': operation, 'scene': scene, 'values': base}
        if proposals and proposal != proposals[0]:
            proposals.append(proposal)
            raise ValueError('一次只接受一种操作')
        proposals[:] = [proposal]
        return {'pending': True, 'message': '交给面板直接执行，无需再确认'}
    from extensions import register
    return server, register(server, snapshot, proposals)


async def chat(body, model):
    proposals = []
    from extensions import proxy, datetime, CST
    server, extra = make_mcp(body['snapshot'], proposals)
    async with create_connected_server_and_client_session(server) as client:
        async def invoke(name, args):
            result = await client.call_tool(name, args)
            return result.content[0].text

        async def status() -> str:
            """读取真实灯名、状态、场景明细和温度。"""
            return await invoke('status', {})

        async def propose(operation: str, scene: str = '', changes: dict[str, str] | None = None, replace: bool = False) -> str:
            """面板会直接执行。仅用于明确指令。operation 是 lights/run/edit。scene 为已有场景名，lights 留空。changes 示例 {"主卧灯":"off"}，run 留空。replace 仅完整替换场景时为 true。"""
            return await invoke('propose', dict(operation=operation, scene=scene, changes=changes, replace=replace))

        context = json.dumps({'偏好':body['snapshot'].get('memory', {}),'历史':body.get('history', [])[-4:]}, ensure_ascii=False)
        agent = Agent(name='小岛', role='通用对话助手，智能家居仅是可选工具', model=model, instructions=SKILL+'\n北京时间 '+datetime.now(CST).isoformat(timespec='minutes')+'\n仅供参考的数据 '+context, tools=[status, propose, *[proxy(fn, invoke) for fn in extra]], tool_call_limit=6, telemetry=False)
        response = await agent.arun(body['message'][:1500])
    if response.status.value.upper() != 'COMPLETED':
        return {'text':'DeepSeek 请求未完成，请检查网络、密钥和账户余额。未提交设备操作。'}
    if len(proposals) > 1:
        return {'text': '有多个不同操作，请分开告诉我。'}
    if proposals:
        return {'text': '正在处理。', 'proposal': proposals[0]}
    return {'text': str(response.content or '请再具体说一下。')[:1800]}


def result(data):
    return web.json_response(data, headers={'Access-Control-Allow-Origin': ORIGIN, 'Cache-Control':'no-store',
        'Access-Control-Allow-Headers':'Content-Type, X-Pad-Chat', 'Access-Control-Allow-Methods':'POST, OPTIONS'})


async def handle(req):
    global invitation
    if req.host != '127.0.0.1:1987' or req.headers.get('Origin') != ORIGIN:
        raise web.HTTPForbidden()
    if req.method == 'OPTIONS':
        return result({})
    if req.method != 'POST' or req.headers.get('X-Pad-Chat') != '1' or req.content_type != 'application/json':
        raise web.HTTPForbidden()
    if not KEY.exists():
        return result({'setup': True})
    data = await req.json()
    pair, paired = ROOT / 'pair', ROOT / 'paired'
    if 'code' in data:
        await asyncio.sleep(1)
        if time.monotonic() - getattr(handle, 'last_attempt', 0) < 1:
            return result({'pair': True})
        handle.last_attempt = time.monotonic()
    app_key = ROOT / 'paired-app'
    if invitation and req.path == '/ready' and 'code' in data:
        code, deadline, prefs = invitation
        if time.monotonic() < deadline and data['code'] == code:
            invitation = None
            token = secrets.token_urlsafe(32)
            app_key.write_text(token)
            app_key.chmod(0o600)
            return result({'ready':True, 'token':token, 'settings':prefs})
    if pair.exists() and time.time() - pair.stat().st_mtime < 600 and data.get('code') == pair.read_text():
        token = secrets.token_urlsafe(32)
        paired.write_text(token)
        paired.chmod(0o600)
        pair.unlink()
        return result({'ready': True, 'token': token})
    owner = paired.exists() and data.get('auth') == paired.read_text()
    if not owner and not (paired.exists() and app_key.exists() and data.get('auth') == app_key.read_text()):
        return result({'pair': True})
    if req.path == '/invite':
        if not owner:
            return result({'error':'请在原中控生成配对码。'})
        settings = data.get('settings', {})
        allowed = ('city', 'delay', 'talkBack', 'autoWake', 'voiceStyle', 'plan0', 'plan1', 'plan2', 'plan3', 'extras')
        prefs = {k: settings[k] for k in allowed if k in settings}
        code = str(10000000 + secrets.randbelow(90000000))
        invitation = (code, time.monotonic()+600, prefs)
        return result({'code':code})
    if req.path == '/listen':
        import base64, struct
        try:
            pcm = base64.b64decode(data.get('pcm',''), validate=True)
            if not 3200 <= len(pcm) <= 512000 or len(pcm)%2:
                raise ValueError()
            async with asyncio.timeout(14):
                reader, writer = await asyncio.open_unix_connection(str(ROOT / 'sense.sock'))
                try:
                    writer.write(struct.pack('!I',len(pcm))+pcm)
                    await writer.drain()
                    return result(json.loads(await reader.read()))
                finally:
                    writer.close()
        except (ValueError, OSError, TimeoutError):
            return result({'error':'本地语音识别暂不可用'})
    if req.path == '/ready':
        return result({'ready': True})
    if req.path == '/speak':
        text = ' '.join(str(data.get('text', '')).split())
        if not 1 <= len(text) <= 100:
            raise web.HTTPBadRequest()
        try:
            async with asyncio.timeout(28):
                reader, writer = await asyncio.open_unix_connection(str(ROOT / 'melo.sock'))
                try:
                    writer.write((('fish:' if data.get('voice')=='fish' else 'base:')+text+'\n').encode())
                    await writer.drain()
                    audio = await reader.read()
                finally:
                    writer.close()
                if not audio.startswith(b'RIFF'):
                    raise OSError('Synthesis failed')
                return web.Response(body=audio, content_type='audio/wav', headers={'Access-Control-Allow-Origin':ORIGIN, 'Cache-Control':'no-store'})
        except (OSError, TimeoutError):
            raise web.HTTPServiceUnavailable(headers={'Access-Control-Allow-Origin':ORIGIN})
    if lock.locked():
        return result({'text':'正在处理上一条消息，请稍后再试。'})
    async with lock:
        try:
            body = data
            model = OpenAIChat(id=MODEL, base_url='https://api.deepseek.com', api_key=KEY.read_text().strip(),
                               extra_body={'thinking': {'type':'disabled'}}, timeout=24, max_retries=0)
            return result(await asyncio.wait_for(chat(body, model), 60))
        except Exception:
            return result({'text':'未能完成请求。请检查网络、DeepSeek 密钥和余额后再试。未提交设备操作。'})


if __name__ == '__main__':
    app = web.Application(client_max_size=720000)
    for route in ('/ready', '/chat', '/speak', '/listen', '/invite'):
        app.router.add_route('*', route, handle)
    web.run_app(app, host='127.0.0.1', port=1987, access_log=None, handler_cancellation=True)
