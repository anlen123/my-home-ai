async ({op, index, value, expected}) => {
  const names = fixtures.map(x => x[0]);
  const ids = config.lights;
  if (demo || !config.live || !host()?.connected) throw Error('中控未连接');
  if (names.length !== 15 || new Set(names).size !== names.length || ids.length !== names.length ||
      new Set(ids).size !== names.length || !ids.every(id => /^switch\.[a-z0-9_]+$/.test(id)) ||
      presets.join('/') !== '回家/离家/睡眠/观影') throw Error('面板映射不兼容');
  const states = () => ids.map(id => read(id)?.state ?? 'unavailable');
  const snapshot = () => ({names, ids, scenes: presets.map((_, i) => plan(i)), states: states()});
  if (op === 'read') return snapshot();
  if (busy || dlg.open) throw Error('请先完成平板上的操作或关闭弹窗');
  const now = snapshot();
  if (['names','ids','scenes'].some(k => JSON.stringify(now[k]) !== JSON.stringify(expected[k])))
    throw Error('配置已变，请重新预览');
  if (op === 'edit') {
    store('plan' + index, value);
    if (JSON.stringify(load('plan' + index, null)) !== JSON.stringify(value)) throw Error('保存未验证');
    return {saved: true, executed: false};
  }
  if (op === 'run' && JSON.stringify(value) !== JSON.stringify(now.scenes[index])) throw Error('场景已变');
  const affected = value.map((v, i) => v ? i : -1).filter(i => i >= 0);
  if (affected.some(i => now.states[i] !== expected.states[i])) throw Error('灯状态已变，请重新预览');
  if (op === 'light') {
    const target = value[index] === 1 ? 'on' : 'off';
    if (!['on','off'].includes(now.states[index])) throw Error('灯离线');
    if (now.states[index] !== target) await send(ids[index], 'turn_' + target);
  } else if (op === 'run') await runPlan(index);
  else throw Error('操作不支持');
  const report = {};
  for (const i of affected) {
    const target = value[i] === 1 ? 'on' : 'off';
    const actual = read(ids[i])?.state ?? 'unavailable';
    report[names[i]] = {target, actual, result: !['on','off'].includes(now.states[i]) ? '跳过' :
      actual === target ? '状态相符' : '未确认，请稍后查询，勿自动重试'};
  }
  return {report};
}
