# 平板家庭中控 Skill + MCP

## 交给其他 AI

只教经验：复制 `pad-home/` 到 AI 客户端的 skills 目录，或把其中两个 Markdown 一起给它阅读。只发 Skill 不会授予设备权限。给外人分享前，注意这些文字包含房间和设备布局信息。

要控制本人平板：在可信电脑的本地 MCP 客户端注册 `server.py`（stdio），另加载 Skill。不是通用 HA 驱动，要求此项目的 15 路、四场景和同源页面接口。只支持已有场景的修改和执行，不创建新场景、不控制其他家电。**无需改平板 HA 配置。** 电脑断开只影响 AI 工具，平板照常运行。

## Windows 安装

本机已经有 `.pad-mcp` 环境时可跳过安装。其他电脑安装 Python 3.11、Android 官方 Platform Tools。解压后在 `pad-home-kit` 的上级目录运行：

```powershell
python -m venv .pad-mcp
.\.pad-mcp\Scripts\python.exe -m pip install -r .\pad-home-kit\requirements.txt
```

已测试 mcp 1.30.0、playwright 1.66.1。通过 USB 接入平板，平板上只授权自己的电脑，Chrome 只保留一个已登录的 `http://127.0.0.1:8123/tablet-home/home` 中控页。不要切换到无痕窗口或清除网站存储。关闭编辑弹窗后再提交。连接时 USB 调试权限很高，勿在不可信主机使用；不用时可断开并撤销授权。

```powershell
$env:PAD_ADB=(Resolve-Path .\home-panel\tablet\platform-tools\adb.exe).Path # 新电脑换成 adb.exe 实际路径
$env:ADB_LIBUSB='1'
& $env:PAD_ADB devices -l
$env:PAD_SERIAL='替换为本人平板序列号'
.\.pad-mcp\Scripts\python.exe -X utf8 .\pad-home-kit\check.py
```

`check.py` 通过 MCP 客户端只读查询和预览；`test_mock.py` 仅用电脑 Chrome 模拟写操作，需要已安装 Chrome。不需要下载浏览器。若连接失败，先检查 USB 授权、页面是否打开、HA 是否在线。服务每次调用临时转发 Chrome 调试端口，正常结束自动清除。若异常终止用 `adb forward --list` 仅检查并移除本次遗留转发。

## 注册和权限

复制 `client.example.json` 中的条目到支持 mcpServers 的客户端，替换三个绝对路径和序列号，合并而非覆盖既有配置。其他客户端在本地 stdio 选项中分别填写 command、args、env。不要把填好序列号的配置再外发。重启 MCP 后先问“查一下哪些灯亮着，睡眠模式会做什么，不执行”。

默认 `PAD_WRITE=0`，仅允许查询和预览。需要实控时，先在客户端给 **pad_apply 设置每次人工批准**，确认客户端可以显示预览并拒绝调用，再把本地环境变量 PAD_WRITE 改成字符串 `1` 并重启 MCP。若客户端不支持人工审批，请保持只读。票据不能证明人已确认，不能把开启写权限的服务交给不可信 AI。只使用本地 stdio，不开放网络服务。撤销写权限改回 0 并重启。

- `pad_status`：当前状态、四个场景的 on/off/keep 列表。
- `pad_preview_light`：例如 `{"name":"主卧灯","state":"off"}`。
- `pad_preview_scene`：例如 `{"scene":"观影"}`。
- `pad_preview_edit`：例如 `{"scene":"睡眠","changes":{"主卧灯":"off"},"replace":true}`，未列灯保持；false 为局部更新。保存写入当前平板 Chrome 的 pad.planN，不改源码默认值。换浏览器或清数据会丢失自定义值。
- `pad_apply`：在同一服务进程中提交最新预览的 ticket，120 秒一次有效。核对前后配置、目标和受影响灯状态。编辑只保存，不开关灯。执行可能部分成功，不保证所有灯同时完成，稍后再查 `pad_status`，不要自动重试。每次预览会取代上一次，勿多用户共享同一服务进程。
