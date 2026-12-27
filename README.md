# My Home AI · 小岛

Android 平板上的 Home Assistant 家庭中控。小岛是基于 Agno 的通用对话助手，智能家居是它可以选择调用的 MCP 工具。支持中文语音、2D / 3D 户型、灯路和空调控制、照明场景、日程联动、洗衣提醒与独立 Android WebView 入口。

这是**公开示例版**。原家庭的户型、实体 ID、序列号、私有配置、登录数据、API Key、APK 签名私钥、真实截图、语音样本和大模型权重不在仓库内。示例使用虚拟设备和演示户型，不能直接控制原家庭。APK 不包含 HA 或 AI 服务器。

## 运行面板预览

```sh
python home-panel/build-home.py --3d --tools --agent
```

在电脑浏览器直接打开 `home-panel/tablet/home.html`。独立页面是模拟模式，没有真实设备。使用 `--3d --tools` 可省略助手。Three.js 和农历库带原始许可；语音模型及音频请按下文另备。

## 本版变化

- 玄关仅保留射灯，示例户型的下方入口显示内开门。默认回家场景开启客厅大灯和过道灯。灯光按钮缩小，主卫按钮与墙体留有间距。
- 从旧版升级时，在 `v2.local.html` 的 `config.lights` 和 SVG 的 `.glow` 列表中同步移除原第 13 项（玄关主灯），其余顺序不变。面板会备份并迁移旧场景和涉及该灯的任务。请同时更新面板和 MCP 服务。
- 屏保按天气预报中的当地日出、日落切换晨间、白天、黄昏和夜景，支持晴、云、雾、雨雪等效果。时钟每分钟移位，每十分钟切换左右构图。没有日出日落数据时按 07:00 和 19:00 估算。

## 真实部署

1. 在平板上准备 Termux、Termux:Boot、tmux 和 proot-distro。此项目的运行脚本假设 `padha` 容器内已有 Python、Home Assistant、go2rtc。`tablet/install.sh` 使用自备本地容器归档，不能直接在空白环境执行。不要覆盖已有 HA 配置。
2. 参考 `home-panel/tablet/configuration.yaml`、`home-panel/dashboard.yaml` 配置本机 `127.0.0.1:8123/tablet-home/home`。米家和美的集成需自己授权，视频使用 `127.0.0.1:1984` 下的 `living`。不要公开服务端口。
3. 把 `home-panel/tablet/v2.html` 复制为 `home-panel/tablet/v2.local.html`，按 `build-home.py` 中 fixtures 顺序填写 15 路 switch 和 4 台 climate 的 HA 实体，核对真实回路及房间。2D 布局在模板 SVG、构建脚本坐标中，3D 锚点和家具在 `model.js` 中。修改后重新构建。仅本地副本配合 `--live` 才启用实控。**保护真实配置，不要提交生成页面。**
4. 把 `home.html` 作为 HA 的 `www/home-panel/index.html`，同级放 `lunar.js`、`three160.min.js` 和所需语音资源。Windows 可用已授权的 ADB 维护：设置 `PAD_SERIAL`，自行安装 Platform Tools 至 `home-panel/tablet/platform-tools/`。`deploy-home.ps1` 仅更新 HTML，要求有适用的 Termux 环境。部署前备份并核对目标设备。
5. 参考 [Agent 文档](home-panel/agent/README.md) 配置 `~/pad-agent`。`tablet/home-service`、`tablet/video-service`、`tablet/boot-home` 分别对应 `~/start-ha`、`~/video-service`、`~/.termux/boot/10-home`。在本机运行 `~/ai-key` 输入独立的 DeepSeek 密钥。文字会话、偏好和工具查询结果可能发往模型提供商。模型访问需网络和有效余额。
6. [独立 APK 与配对说明](home-panel/android/README.md) · [安装包](home-panel/android/HomePanel.apk)。自编译请使用自己的签名和 Android SDK；不同签名无法覆盖安装。可选 [电脑端 stdio MCP 和 Skill](pad-home-kit/README.md) 是另一个入口，默认只读，不是平板运行的必要条件。

## 权限与语音资源

- 面板通过同源 HA 登录控制设备。实控版场景和明确的助手指令直接执行；自动任务需要页面运行。默认麦克风唤醒仅适用于已配对的实控前台；附近其他人也可能触发控制。请先在隔离的测试环境确认。不要将 HA、Agent、ADB 或 go2rtc 暴露到公网。
- [Vosk 资源说明](home-panel/voice-assets/NOTICE.txt)：需要额外准备中文模型 `cn-0.22.tar.gz`。SenseVoice、MeloTTS 与 sherpa-onnx 的版本、路径见 Agent 文档。自备 `speech-assets/wake.wav` 和 `speech-assets/laundry-3x.mp3`，后者需自行包含三遍提醒。未配置可选音色时使用原声。
- [可选音色说明](home-panel/fish-assets/NOTICE.txt)：仅保留接入代码和归属说明，未分发第三方声线、转换后的模型或音频。仅使用自己有权使用的素材，遵守适用许可和声音授权要求。

## 测试

从仓库根目录先执行上面的构建，再用安装了 Chrome 和 Python Playwright 的环境运行 `python home-panel/test-home.py --3d`、`python home-panel/test-island.py`、`python home-panel/test-model.py`、`python home-panel/test-agent.py`、`python home-panel/test-climate.py`、`python home-panel/test-automation.py`。`node home-panel/test-voice.cjs` 只使用模拟输入。语音集成测试需要自备音频及模型；带 `--pad` 的测试需授权连接平板，勿在不熟悉的实控页面上直接运行。