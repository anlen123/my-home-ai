"""Local stdio bridge to the owner's tablet dashboard. No listening socket."""
import asyncio
import os
import secrets
import subprocess
import time
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from playwright.async_api import async_playwright, Error as BrowserError

ROOT = Path(__file__).resolve().parent
SCRIPT = (ROOT / 'panel.js').read_text(encoding='utf8')
HOME = 'http://127.0.0.1:8123/tablet-home/home'
SCENES = ('回家', '离家', '睡眠', '观影')
Scene = Literal['回家', '离家', '睡眠', '观影']
VALUES = {'on': 1, 'off': -1, 'keep': 0}
mcp = FastMCP('pad_home_mcp')
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False, openWorldHint=False)
pending = None


def adb(*args):
    serial = os.getenv('PAD_SERIAL')
    if not serial:
        raise ValueError('请在客户端设置 PAD_SERIAL，指定已授权平板')
    try:
        return subprocess.run([os.getenv('PAD_ADB', 'adb'), '-s', serial, 'forward', *args],
                              check=True, capture_output=True, text=True, timeout=10,
                              env={**os.environ, 'ADB_LIBUSB': '1'}).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        raise ValueError('检查 ADB 路径、USB 授权及设备连接；核对 adb forward --list') from None


async def connect(payload):
    port = await asyncio.to_thread(adb, 'tcp:0', 'localabstract:chrome_devtools_remote')
    if not port.isdigit():
        raise ValueError('无法创建临时转发')
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp('http://127.0.0.1:' + port, timeout=6000)
            frames = [f for ctx in browser.contexts for page in ctx.pages
                      if page.url.split('?')[0].rstrip('/') == HOME for f in page.frames
                      if urlsplit(f.url)._replace(query='', fragment='').geturl() ==
                      'http://127.0.0.1:8123/local/home-panel/index.html']
            if len(frames) != 1:
                raise ValueError('请在平板 Chrome 打开且只保留一个已登录的中控首页')
            return await asyncio.wait_for(frames[0].evaluate(SCRIPT, payload), 38)
    except (BrowserError, asyncio.TimeoutError) as exc:
        for msg in ('中控未连接', '面板映射不兼容', '请先完成平板上的操作或关闭弹窗',
                    '配置已变，请重新预览', '灯状态已变，请重新预览', '灯离线', '保存未验证'):
            if msg in str(exc):
                raise ValueError(msg) from None
        raise ValueError('无法核实结果，请检查中控连接并重新查询，不要自动重试') from None
    finally:
        await asyncio.to_thread(adb, '--remove', 'tcp:' + port)


def describe(data, values):
    return {key: [n for n, v in zip(data['names'], values) if v == code]
            for key, code in VALUES.items()}


@mcp.tool(annotations=READ)
async def pad_status() -> dict[str, object]:
    """读取平板 15 路灯状态和四个当前场景。unavailable 不等于 off。"""
    data = await connect({'op': 'read'})
    return {'lights': dict(zip(data['names'], data['states'])),
            'scenes': {s: describe(data, v) for s, v in zip(SCENES, data['scenes'])}}


def preview(data, op, index, values):
    global pending
    ticket = secrets.token_urlsafe(16)
    pending = (ticket, time.monotonic() + 120, dict(op=op, index=index, value=values, expected=data))
    result = {'ticket': ticket, 'operation': op, 'target': data['names'][index] if op == 'light' else SCENES[index],
              'plan': describe(data, values), 'notice': '仅预览。请向用户展示并获得明确确认；120 秒内仅最新票有效。'}
    if op == 'edit':
        result['before'] = describe(data, data['scenes'][index])
    else:
        result['current'] = {n: s for n, s, v in zip(data['names'], data['states'], values) if v}
    return result


@mcp.tool(annotations=READ)
async def pad_preview_light(name: str, state: Literal['on', 'off']) -> dict[str, object]:
    """按 pad_status 中的完整名称预览设置单路灯。不操作设备，替换上次预览。"""
    data = await connect({'op': 'read'})
    if name not in data['names']:
        raise ValueError('请用 pad_status 返回的准确灯名')
    i = data['names'].index(name)
    if data['states'][i] not in ('on', 'off'):
        raise ValueError('该灯离线或状态未知')
    values = [0] * len(data['names'])
    values[i] = VALUES[state]
    return preview(data, 'light', i, values)


@mcp.tool(annotations=READ)
async def pad_preview_scene(scene: Scene) -> dict[str, object]:
    """预览执行已有场景，不改设置。实际执行跳过离线灯及状态相符的灯。替换上次预览。"""
    data = await connect({'op': 'read'})
    i = SCENES.index(scene)
    return preview(data, 'run', i, data['scenes'][i])


@mcp.tool(annotations=READ)
async def pad_preview_edit(scene: Scene, changes: dict[str, Literal['on', 'off', 'keep']], replace: bool = False) -> dict[str, object]:
    """预览保存场景，不执行。changes 为灯名到动作；keep=保持。replace=false 未列灯沿用旧动作，true 未列灯均保持。替换上次预览。"""
    data = await connect({'op': 'read'})
    if not changes or set(changes).difference(data['names']):
        raise ValueError('请提供至少一路，名称须来自 pad_status')
    i = SCENES.index(scene)
    values = [0] * len(data['names']) if replace else data['scenes'][i].copy()
    for name, state in changes.items():
        values[data['names'].index(name)] = VALUES[state]
    return preview(data, 'edit', i, values)


@mcp.tool(annotations=WRITE)
async def pad_apply(ticket: str) -> dict[str, object]:
    """仅在用户核对预览并明确同意后提交一次。客户端必须逐次人工审批本工具。超时不要重试，先查状态。"""
    global pending
    if os.getenv('PAD_WRITE') != '1':
        raise ValueError('只读模式。需要由机主开启 PAD_WRITE=1 并启用客户端人工审批')
    if not pending or ticket != pending[0] or time.monotonic() >= pending[1]:
        raise ValueError('无效或过期，请重新预览')
    payload = pending[2]
    pending = None
    return await connect(payload)


if __name__ == '__main__':
    mcp.run(transport='stdio')
