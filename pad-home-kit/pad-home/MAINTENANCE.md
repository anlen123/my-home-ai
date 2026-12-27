# 中控维护手册

## 本机架构与排查顺序

1. 小米 Pad 6 Pro / Android 15，Termux + proot-distro，ARM64 HA 镜像运行于 padha，无 Root。原工程 `home-panel/` 是维护源，不在分享包内。HA 仅监听平板回环 `127.0.0.1:8123`，Chrome 打开 `http://127.0.0.1:8123/tablet-home/home`，同源 iframe `/local/home-panel/index.html` 读取 HA。电脑上的 localhost 不是平板。不要启动旧虚拟机替代本机服务。
2. 访问异常先在平板本地 `curl -fsS -o /dev/null -w '%{http_code}' http://127.0.0.1:8123/`，再看 HA 前端连接和实体是否 unavailable。HyperOS 可能冻结后台，先打开 Termux，检查不限电量、后台自启、唤醒锁。Termux:Boot 应先手动打开一次，检查 `~/.termux/boot/10-home` → `~/start-ha boot`、锁和重试。HA 已就绪时脚本会提前返回，不能据此推断视频正常。整机冷启动和长期保活需另行验收，不能只凭安装成功下结论。
3. Xiaomi Home 官方集成负责米家设备，Midea AC LAN 负责美的。核对实体域、设备和回路映射，未知/离线跳过；不要删除重绑。灯是独立的 switch 回路；先只读查状态，再按用户授权测试。中文别名不能当成实体 ID。

## 修改与发布（有原工程时）

- `tablet/v2.html` 是底图；`build-home.py` 组装控制页；`model.js/.css` 负责 3D；`panel-tools.js/.css` 管场景、天气日历、全屏屏保和视频；`island.js/.css` 管海岛风快捷入口。不要只改生成文件 `tablet/home.html`。保留 15 路直控、四房温度、顶部场景布局及右侧快捷入口；图标避免遮挡按钮，检查横屏可视高度而不是只看 iframe 高度。
- `plan(i)` 的顺序是回家、离家、睡眠、观影；15 个值与 fixtures 同序，1 开、-1 关、0 保持。Chrome 对应源中的 `pad.plan0`…`pad.plan3` 覆盖源码默认值。用户改配置用面板或 MCP，不用重编译。调整灯序需同步迁移保存值。不要清浏览器数据、切换源或覆盖 `pad.city`。天气检查城市与预报缓存，不能把示例温度当实况。
- 发布前在平板 `~/panel-backups/` 建独立目录备份 `~/ha/www/home-panel/index.html`，记录哈希并与本地比较，差异不明先停。原工程脚本可能写死设备序列号和路径，先核对。项目上级目录执行 `python home-panel/build-home.py --3d --tools`、`python -X utf8 home-panel/test-island.py`、`python -X utf8 home-panel/test-home.py --3d`、`python -X utf8 home-panel/test-tools.py`。仅本地模拟允许自动切灯。
- 通过后用原工程 `deploy-home.ps1` 分阶段上传、核验哈希、原子替换，检查 HA 返回哈希。先确认没有未保存编辑或正在看视频，再禁用缓存重载，恢复缓存后再刷新一次。核验两个场景入口、按钮重叠、2D/3D、全屏、屏保、天气；不要点确认执行。失败则恢复备份并重新校验。仅移除自己创建的 ADB 转发。

## 摄像机

- `chuangmi.camera.069a01` 的米家控制实体不等于视频实体。平板 `~/video-service` 独立启动 go2rtc，检查 `http://127.0.0.1:1984/add.html`、账号地区及设备匹配、是否已绑定 `living`。用户自行授权；不要输出完整流地址、设备清单或 `~/pad-video/go2rtc.yaml`，权限 600。不用电脑模板覆盖登录配置。
- 旧版 go2rtc 1.10.0 初始 `streams: {}` 曾导致添加时 HTTP 400 但仅内存可播。仅在确认同一故障、私下备份后处理空映射，保留登录及其他流。验证写入成功、单独重启视频服务后仍有 living，勿重复绑定或重启整机。
- 客厅摄像 → 查看实时画面。MSE 按需播放；检查 readyState、非零宽高、播放时间递增、无错误、连续新增至少 45 个解码帧，关窗后无其他观看者时 consumers 应为 0。不要截图、录音或录制。当前接入未验证云台方向控制，不把图像翻转当云台；调方向用米家。
