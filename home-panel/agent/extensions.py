from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Literal

CST = timezone(timedelta(hours=8))


def register(server, snapshot, proposals):
    air = snapshot.get('air', {})
    lamps = snapshot['lights']
    extras = snapshot.get('extras', {})
    jobs = snapshot.get('jobs', [])
    memory = snapshot.get('memory', {})
    tools = []

    def expose(fn):
        server.tool()(fn)
        tools.append(fn)
        return fn

    def pending(op, **params):
        item = {'operation': op, **params}
        if proposals and proposals[0] != item:
            proposals.append(item)
            raise ValueError('请合并为一个操作，或分次请求')
        proposals[:] = [item]
        return {'pending': True, 'message': '交给面板直接执行，无需再确认'}

    def validate(changes, climates):
        if not (changes or climates) or changes.keys() - lamps.keys() or any(v not in ('on','off') for v in changes.values()):
            raise ValueError('请指定有效操作及准确灯名')
        for room, action in climates.items():
            if room not in air or not isinstance(action,dict) or not action or set(action)-{'mode','temperature','fan'}:
                raise ValueError('空调房间或参数错误')
            a = air[room]
            if 'mode' in action and action['mode'] not in a['modes']:
                raise ValueError('空调不支持该模式')
            if 'fan' in action and action['fan'] not in a['fans']:
                raise ValueError('空调不支持该风速')
            if action.get('mode') == 'off' and len(action)>1:
                raise ValueError('关机不能附加调温或风速')
            if 'temperature' in action:
                t = action['temperature']
                if type(t) not in (int,float) or not a['min'] <= t <= a['max'] or (t-a['min']) % a['step']:
                    raise ValueError('设定温度超出范围或步长')

    @expose
    def devices() -> dict:
        """读取四房空调模式、设定温度、风速及允许值，洗衣机状态、进度、剩余，摄像机开关及天气。"""
        return {k: snapshot.get(k) for k in ('air','washer','camera','weather')}

    @expose
    def control_devices(climates: dict, lights: dict | None = None) -> dict:
        """调节一个或多个房间的空调，允许同时联动灯。climates 如 {"主卧":{"mode":"cool","temperature":26,"fan":"low"}}，lights 为灯名到 on/off。"""
        validate(lights or {}, climates)
        return pending('devices', lights=lights or {}, climates=climates)

    @expose
    def list_rules() -> dict:
        """查看上海时间、已保存的定时任务、条件联动、自定义场景和偏好。"""
        return {'now':datetime.now(CST).isoformat(timespec='minutes'),'jobs':jobs,'extras':extras,'preferences':memory}

    @expose
    def custom_scene(action: Literal['save','run','delete'], name: str, lights: dict | None = None, climates: dict | None = None) -> dict:
        """新增或完整覆盖自定义场景、执行或删除。仅 save 传 lights 和 climates，与 control_devices 格式相同。"""
        if not name.strip() or len(name)>20 or name in snapshot['scenes'] or name.startswith('_'):
            raise ValueError('请换一个自定义场景名')
        if action=='save':
            validate(lights or {}, climates or {})
            return pending('custom_save', name=name, lights=lights or {}, climates=climates or {})
        if name not in extras or lights or climates:
            raise ValueError('请检查已保存的场景')
        if action=='delete':
            return pending('custom_delete',name=name)
        validate(**extras[name])
        return pending('devices',name=name,**extras[name])

    @expose
    def schedule(trigger: Literal['delay','once','daily','above','below','light_on','light_off','washer_end'],
                 when: str, lights: dict | None = None, climates: dict | None = None, reminder: str = '', source: str = '') -> dict:
        """创建定时或联动。delay 的 when 是分钟数字字符串，once 为 YYYY-MM-DD HH:MM，daily 为 HH:MM，above/below 为摄氏阈值且 source 为房间名，light_on/off 的 source 为灯名，washer_end 和灯触发 when 留空。lights/climates 同 control_devices，也可传 reminder 提醒。"""
        if lights or climates:
            validate(lights or {}, climates or {})
        elif not reminder.strip():
            raise ValueError('请指定动作或提醒')
        if len(reminder)>120 or len(jobs)>=40:
            raise ValueError('请缩短提醒或清理旧任务')
        now = datetime.now(CST)
        if trigger=='delay':
            if not 1<=int(when)<=525600: raise ValueError('分钟范围 1 到 525600')
            when=(now+timedelta(minutes=int(when))).isoformat(timespec='seconds')
            trigger='once'
        elif trigger=='once':
            dt=datetime.strptime(when,'%Y-%m-%d %H:%M').replace(tzinfo=CST)
            if dt<=now: raise ValueError('指定时间已过')
            when=dt.isoformat(timespec='seconds')
        elif trigger=='daily':
            when=datetime.strptime(when,'%H:%M').strftime('%H:%M')
        elif trigger in ('above','below'):
            if source not in air or not -10<=float(when)<=55: raise ValueError('温度触发条件错误')
        elif trigger.startswith('light_'):
            if source not in lamps or source in (lights or {}): raise ValueError('不能控制触发灯本身')
        return pending('schedule',trigger=trigger,when=when,source=source,lights=lights or {},climates=climates or {},reminder=reminder)

    @expose
    def cancel_schedule(job_id: str) -> dict:
        """删除 list_rules 中指定 ID 的定时任务或自动化。"""
        if not any(x['id']==job_id for x in jobs): raise ValueError('不存在该任务')
        return pending('cancel',id=job_id)

    @expose
    def preference(name: str, value: str = '') -> dict:
        """保存非敏感家庭偏好供后续对话参考；value 为空删除。只保存偏好，不自动控制设备。"""
        if not name.strip() or len(name)>24 or name.startswith('_') or len(value)>100 or (name not in memory and len(memory)>=20):
            raise ValueError('请检查名称或清理偏好')
        return pending('memory',name=name,value=value)

    return tools


def proxy(fn, invoke):
    @wraps(fn)
    async def call(**kwargs):
        return await invoke(fn.__name__,kwargs)
    return call
