# 小岛：平板版

小岛是通用对话助手。日常问答、翻译和编程不需要家居 MCP；明确的家居指令才交给中控执行。`test-general.py` 在安装环境内用模拟设备调用真实模型，仅手工运行，会消耗 API 额度。`bench_voice.py` 测量后台合成时间，不播放音频。动态音色仍是 MeloTTS → RVC，不是直接 TTS；启动后预热，最近 12 个分句仅保存在进程内存，重启 `pad-melo` 清除。

## 语音与自动化

- 本机运行 `app.py`、`extensions.py` 和 `SKILL.md`，9 个 MCP 工具分别为 status、propose、devices、control_devices、list_rules、schedule、cancel_schedule、preference、custom_scene。内置四场景定义和自定义场景分开保存。自定义场景支持多灯和多台空调；偏好按用户指令直接保存在浏览器，后续对话随请求提供给模型。不要保存敏感信息。
- 语音资源 `voice-assets/`、`speech-assets/` 必须与生成页面同级部署，保留 NOTICE 和许可文件。页面前台默认自动开启唤醒，手动关闭会记住选择。麦克风仍需浏览器允许。Vosk 仅检出“小爱小爱”，指令由 pad-sense 会话中的 sense.py 使用本地 SenseVoice 中文模型识别。语音回答结束后继续听 15 秒，说“结束对话”可退回待唤醒。音频只在平板内存中处理，指令文本和对话上下文发送给 DeepSeek。安装时将 sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09 的 model.int8.onnx 和 tokens.txt 放在 ~/pad-agent/sense/，共用 melo 目录的 Android arm64 动态库。动态回答先使用 MeloTTS，再经 fish.py 和 ~/pad-agent/fish3.onnx（HuBERT + yu01）在本地转换，模型不可用时回退原声。「麦克风 → ••• → 音色」可切换。固定语句直接播放 fish-assets/，请保留 [署名和非商业使用说明](../fish-assets/NOTICE.txt)。洗衣机仍使用预先录好的三遍音频。`agent-start` 启动独立 Termux `pad-melo` 会话，`melo.py` 经私有 Unix socket 供经配对的 `/speak` 使用，不另开网络端口。必须使用 [sherpa-onnx v1.12.20 Android](https://github.com/k2-fsa/sherpa-onnx/releases/download/v1.12.20/sherpa-onnx-v1.12.20-android.tar.bz2) 的 arm64-v8a libonnxruntime.so、libsherpa-onnx-c-api.so 及 [MeloTTS 中英文模型](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-melo-tts-zh_en.tar.bz2) 的 model.onnx、lexicon.txt、tokens.txt、fst 和许可证，放在 ~/pad-agent/melo/。更新 ABI 前先核对 ctypes 布局；在 Termux 用 `python ~/pad-agent/melo.py --check` 验证。旧版语音备份在 ~/panel-backups/pre-melo/。
- 中控前台每两秒检查一次设备和任务，由浏览器锁防止多个标签重复触发。明确指令会直接写入 pad.jobs、pad.extras、pad.memory；清理网站数据会丢失。日程按北京时间，延时和一次性过期 60 秒跳过，条件在阈值跨越或灯状态变化时触发，不追溯历史。设备离线或繁忙时不盲目重试。关页、系统冻结、锁屏或网络异常时不能保证触发。面板内时钟屏保可继续运行。
- 洗衣状态来自美的 DB 驱动，正常完成为 end。仅完成边沿触发本地 laundry-3x.mp3，一次录音包含 3 遍晾晒提醒，独立于助手回答播报开关。被浏览器阻止播放时点提示。不得靠 idle、关机或剩余时间为零推测完成。
- 本次部署前备份在 ~/panel-backups/pre-voice/。测试脚本 test-automation.py、test-agent.py、test-speech.cjs、test-voice.cjs、test-voice.py 用于模拟。test-pad-voice.py 仅在已连接的平板解码合成 WAV，不使用麦克风。test-real-assistant.py 仅预览但会调用付费模型。

与电脑 stdio 版互相独立。Termux:Boot 的 `10-home` 尝试启动 tmux 会话 `pad-ai` 再执行原 HA 脚本。`~/pad-agent/agent-start` 在已有 padha 容器内独立运行 Python，挂载 `~/pad-agent:/agent`，不挂载 HA 配置。Agno 每次请求读入启动时加载的 SKILL.md 指令，工具经 MCP SDK 的内存传输调用 FastMCP。它不是可供局域网其他客户端连接的 MCP 端口。对话 API 仅监听 127.0.0.1:1987，要求 HA Origin 及配对。MCP 不持有 HA 密钥，只有只读状态和生成提案两种能力。小岛语音和文字指令由同源中控校验并直接调用 HA 或写入配置，不弹确认框。右侧快捷场景、场景菜单和自定义场景均为点按即执行，查看和修改请单击编辑。唤醒词默认触发本地 fish-assets/wake.wav，停止播报、取消在途对话并中止后续未发送动作。已下发的动作不能撤销。小岛播报速率 1.18 倍。附近说话的人均可操作。

- 平板 Termux 新建会话运行 `~/ai-key`，在隐藏提示粘贴 DeepSeek 官方独立密钥。回原中控「小岛」输入一次性 8 位配对码（10 分钟有效）。重新运行会更换密钥并使旧配对失效。不要把密钥发给聊天机器人。删除 `~/pad-agent/deepseek.key` 及 `paired` 可停用，密钥泄露应到官方吊销。不要分享该目录备份。对话不写入应用日志；最近对话及工具返回的家庭状态可能发往 DeepSeek，按官方计费。
- `tmux ls` 查看；`~/pad-agent/agent-start` 启动；`tmux kill-session -t =pad-ai` 停止。先检查服务再排查 HA。仅回滚本次改动：恢复 `~/panel-backups/pre-agent/` 的 index.html 和 10-home 至原路径，停止该会话，刷新中控。若后续有更新，勿直接覆盖。
- 构建务必使用 `python home-panel/build-home.py --3d --tools --agent`。`test-agent.py` 在本地浏览器模拟确认，`mock.py` 使用 127.0.0.1:1988 临时模拟模型测工具链，不发外部请求。运行时为 Alpine 3.24 ARM64 Python 3.14，复用镜像内 aiohttp，独立 lib 可用 uv pip install --target 新目录 --python-platform aarch64-unknown-linux-musl --python-version 3.14 --only-binary :all: agno==3.3.6 openai==3.76.1 mcp==1.30.0 构建。更换依赖先单独验证，不修改 HA 依赖。
