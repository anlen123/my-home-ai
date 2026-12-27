# My Home AI · 小岛

把 Android 平板变成家里的常亮中控。点户型图上的灯就能开关，转动 3D 户型可以找到房间，喊一声「小爱小爱」还能查资料、调空调或安排晚上的亮灯时间。

[预览面板](#5-分钟预览) · [语音与联网](#和小岛对话) · [屏保效果](#从白天到夜晚) · [平板部署](#部署到自己的平板) · [下载 APK](https://github.com/anlen123/my-home-ai/raw/refs/heads/main/home-panel/android/HomePanel.apk)

![2D 家庭中控，左侧是可点击的灯光和室温，右侧是场景、空调和洗衣进度](docs/screenshots/dashboard.webp)

> 本页截图由公开版代码离线渲染，户型、设备、天气、对话和访客网络均为演示数据。截图中的 Wi-Fi 信息不可用于连接真实网络。

## 5 分钟预览

准备好 Git 和 Python 3 后，在终端运行以下命令。预览不需要平板、Home Assistant 账号或模型密钥。

```sh
git clone https://github.com/anlen123/my-home-ai.git
cd my-home-ai
python home-panel/build-home.py --3d --tools --agent
```

用 Chrome 打开生成的 `home-panel/tablet/home.html`。试着点亮一盏灯、切换 **3D 户型**，然后点 **屏保 → 立即进入屏保**。本地预览模拟设备状态，真实语音、对话、联网与摄像头需要相应的后端服务。

## 从户型图控制全屋

![3D 户型上的 15 路灯控和冷暖风标记，右侧保留设备面板](docs/screenshots/floor-3d.webp)

- **灯光** · 示例中有 15 路独立灯控。3D 模式支持旋转、双指缩放和复位，按钮跟随灯具位置，拥挤时用引线指向原位置。
- **空调** · 右侧房间名称后是实测室温。蓝色表示制冷，橙色表示制热，关机时显示米白色。户型图上的风标旁显示设定温度。
- **场景** · 点场景名称立即执行，点「编辑」单独修改每路灯的开、关或保持。还可以用对话创建灯光与空调组合场景。
- **洗衣与视频** · 洗衣机报告完成后播放三遍晾衣提醒。客厅视频通过 go2rtc 按需连接，关闭弹窗即释放播放连接。

| 默认场景 | 打开 | 关闭 |
| --- | --- | --- |
| 回家 | 客厅大灯、过道灯 | — |
| 离家 | — | 全部 15 路灯光 |
| 睡眠 | — | 仅主卧灯 |
| 观影 | 电视墙 | 沙发射灯、阳台射灯、客厅大灯、餐桌灯 |

未列出的灯保持原状。默认场景不操作其他家电。

## 和小岛对话

| 联网回答与来源 | 选择模型服务 |
| :---: | :---: |
| ![小岛回答联网问题，底部可展开来源](docs/screenshots/assistant.webp) | ![麦克风菜单里的局域网 Auto、DeepSeek 官方和语音设置](docs/screenshots/models.webp) |

点顶部麦克风或说「小爱小爱」。语音回答结束后有 **15 秒**可以直接追问。再次喊唤醒词可以打断播报，说「结束对话」即可收起气泡。

| 可以这样问 | 小岛会怎么做 |
| --- | --- |
| “为什么天空是蓝色的？” | 直接回答，不需要调用家居工具 |
| “联网查一下 Python 官网和下载页。” | 搜索公开网页，显示可展开的来源标题和网址 |
| “主卧多少度？”接着问“那次卧呢？” | 结合上文查询两个房间的室温 |
| “半小时后关掉客厅大灯。” | 保存一次性任务，到点执行 |
| “主卧超过 28 度时，打开空调制冷到 26 度。” | 保存温度跨越阈值时触发的联动 |

小岛通过 Agno 调用 **11 个 MCP 工具**。联网搜索使用必应和 360，支持读取无需登录的公开 HTTPS 页面。说「不要联网」可禁用本轮检索。联网回合不会下发家电指令。若模型暂时无法总结，面板会标明并展示已取得的网页摘录。

在 **麦克风 → •••** 切换服务，选择会保存在平板上。默认使用兼容 OpenAI Chat Completions 的局域网 `group/auto`，也可切到 DeepSeek 官方 `deepseek-v4-flash`。两者独立配置，失败时不会自动转发到另一家。局域网模式需要网关主机在线。详见 [模型配置与 Agent 维护](home-panel/agent/README.md)。

## 从白天到夜晚

屏保根据天气和当地日出日落切换色调，时钟每分钟移位，画面每 10 分钟左右换边。缺少日出日落数据时，按 07:00 和 19:00 估算。

| 晴天 | 雨天 |
| :---: | :---: |
| ![白昼的湖畔小屋和太阳](docs/screenshots/day.webp) | ![雨天的湖面和云层](docs/screenshots/rain.webp) |
| **黄昏** | **夜间** |
| ![落日余晖下的山林](docs/screenshots/sunset.webp) | ![夜间星空和暖光小屋](docs/screenshots/night.webp) |

访客 Wi-Fi 默认隐藏。需要展示时，在平板创建仅当前用户可读的 `~/pad-agent/guest-wifi.json`，填写 `ssid` 和 `password` 两个字段，设置权限 `chmod 600 ~/pad-agent/guest-wifi.json`。已配对的中控仅在进入屏保时读取，唤醒后清除显示。**任何能看见屏幕的人都能读到密码**，建议使用独立访客网络。不要提交该文件或真实屏保截图。

## 部署到自己的平板

Home Assistant、中控、Agent、语音识别和视频服务都可以在平板本机运行。模型推理由选定的模型服务提供。**Android APK 是全屏入口**，安装包不内置 Home Assistant、模型权重或服务账号。

| 平板本机入口 | 用途 |
| --- | --- |
| `http://127.0.0.1:8123/tablet-home/home` | Home Assistant 与同源中控页面 |
| `127.0.0.1:1987` | 配对后的 Agent、文字对话、语音和设置 |
| `127.0.0.1:1984` | go2rtc 客厅视频流 `living` |

1. **准备环境** · 安装 Termux、Termux:Boot、tmux 和 proot-distro。启动脚本假定 `padha` 容器里已有 Python、Home Assistant 和 go2rtc。[容器安装脚本](home-panel/tablet/install.sh) 需要自备归档。先备份现有配置。
2. **接入设备** · 参考 [HA 配置](home-panel/tablet/configuration.yaml) 和 [仪表盘配置](home-panel/dashboard.yaml)，完成米家、美的等集成授权。将 `home-panel/tablet/v2.html` 复制为 `v2.local.html`，按 [构建脚本](home-panel/build-home.py) 的 `fixtures` 顺序填写 15 路 `switch`、4 台 `climate` 及洗衣机实体。修改户型时同步调整 SVG、灯光遮罩和 [3D 场景](home-panel/model.js)。
3. **构建实控页面** · 确认映射后运行 `python home-panel/build-home.py --3d --tools --agent --live`。将生成的 `home.html` 放到 HA 的 `www/home-panel/index.html`，同级放 `three160.min.js`、`lunar.js` 和语音资源。[Windows 部署脚本](home-panel/deploy-home.ps1) 仅更新 HTML，需要 `PAD_SERIAL` 及 `home-panel/tablet/platform-tools/adb.exe`。
4. **启动后端** · 按 [Agent 部署说明](home-panel/agent/README.md) 准备 `~/pad-agent/` 和模型服务。将 `home-panel/tablet/` 下的 `home-service`、`video-service`、`boot-home` 分别安装到 `~/start-ha`、`~/video-service`、`~/.termux/boot/10-home`，赋予执行权限。
5. **安装与配对** · [下载家庭面板 APK v1.3](https://github.com/anlen123/my-home-ai/raw/refs/heads/main/home-panel/android/HomePanel.apk)，按 [Android 说明](home-panel/android/README.md) 登录并配对。自编译请使用自己的签名。另有可选的 [电脑端 stdio MCP 与 Skill](pad-home-kit/README.md)，默认只读。

<details>
<summary>从旧版 16 路灯光升级</summary>

在 `v2.local.html` 的 `config.lights` 和 SVG 的 `.glow` 列表中同步移除原第 13 项（玄关主灯），其余顺序保持一致。面板会备份并迁移旧场景和涉及该灯的任务。请同时更新面板和 MCP 服务。
</details>

### 使用前须知

- 实控版的快捷场景和明确的家居指令直接执行。附近的人可能通过语音操作设备。自动任务和洗衣提醒依赖中控页面运行，系统冻结、锁屏或关页时可能错过。
- 语音识别在平板本机运行。对话、偏好和工具返回的状态可能发送给模型服务，搜索词会发送给搜索引擎。只在可信网络使用明文 HTTP，不要把本机服务或 ADB 暴露到公网。
- 语音功能需自备 [Vosk 中文资源](home-panel/voice-assets/NOTICE.txt)、SenseVoice、MeloTTS、sherpa-onnx，以及 `speech-assets/wake.wav` 和含三遍提醒的 `speech-assets/laundry-3x.mp3`。请遵守[可选音色授权说明](home-panel/fish-assets/NOTICE.txt)。仓库不分发第三方声线、私人录音、家庭配置或签名私钥。

## 测试与截图

从仓库根目录构建预览后，用已安装 Chrome 和 Python Playwright 的环境运行以下检查。截图脚本还需要 Pillow，会重新构建**公开示例**并覆盖生成的 `home.html`，请勿将该产物误部署到实控面板。

```sh
python home-panel/test-home.py --3d
python home-panel/test-model.py
python home-panel/test-climate.py
python home-panel/test-agent.py
python home-panel/test-wifi-provider.py
python docs/screenshots.py
```

[截图脚本](docs/screenshots.py) 拦截页面网络请求，使用模拟数据生成上方 8 张 WebP 图片。后端测试 `python home-panel/agent/test_web.py` 和 `python home-panel/test-pair-app.py` 需要 Agent 依赖。带 `--pad` 的脚本只应在已授权的平板上运行。
