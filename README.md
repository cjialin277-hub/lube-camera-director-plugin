# Lube 137 电影运镜导演插件 (`lube-camera-director-plugin`)

> 一套专为 AI 影视创作者打造的 **Antigravity 原生插件 + 离线 CLI + 画布自动拦截中间件**：把 **137 套电影级运镜库（The Pill Pipeline）** 与实战沉淀的 **防穿模 / 零器材词门禁** 固化进每一次 AI 视频生产。

基于开源 MIT 项目 [`sirioberati/ai-filmmaking-camera-control-seedance-2-5`](https://github.com/sirioberati/ai-filmmaking-camera-control-seedance-2-5) 二次封装与工程化改造，开箱即用、零云端依赖、0 积分离线运行。

---

## 核心特性

- **137 套电影运镜开箱离线可用**：内置 `data/catalog_137.json`（覆盖 `CAM / ANG / OBJ / ACT / SC / FAM / PRD / ONE / STORY / SHOW` 10 大门类、焦段与轨迹参数、完整 6 段词），无需先下载数百 MB 视频即可在 0.1 秒内启动使用。
- **每次生产自动触发（Antigravity 常驻规则 + MCP）**：
  - 安装启用后，插件内置的 `rules/AGENTS.md` 强制每次写分镜、写视频提示词或进入出片环节前自动调用 4 个 0 积分 MCP 工具；
  - `camera_director_plan_shots` 按戏剧节拍（开场冲突 / 过肩正反打 / 推门入场 / 道具微距 / 真相揭示 / 情绪特写 / 悬念静默 / 空镜收尾）自动配镜，强制校验 **静止镜占比 `<= 40%`、机位高低落差 `>= 2` 种、相邻两镜不重复**。
- **Omni 1.2 Flash / Veo 3.1 防穿模纯 ASCII 编译器**：
  - 自动剥离会诱发画面长出滑轨/三脚架的物理器材词（`slider / dolly / tripod / crane / jib / gimbal / Steadicam / CAMxx`）并改写为纯光学视角运动；
  - 自动移除“越禁越画出来”的反面器材禁令（如 `no tripod/crane visible`）；
  - 自动把雕像词（`very still / motionless / frozen`）替换为自然呼吸微动；
  - 自动清洗中文破折号 `—` 等非 ASCII 字符，防止 Google Flow 等后端卡单。
- **Seedance 2.5 完整 6 段药丸词直出**：切 `--target seedance` 原样保留 3D 条纹药丸参考工作流 6 段式提示词结构。
- **可嵌入任意视频画布/后端的 3 行中间件**：直接 `from camera_director_core import apply_prompt_director_gate` 即可在任何视频请求入口实现“点生成自动过门禁”。

---

## 快速安装（Antigravity 桌面端 / CLI）

### 1. 克隆到 Antigravity 全局插件目录

```bash
git clone https://github.com/cjialin277-hub/lube-camera-director-plugin.git \
  ~/.gemini/config/plugins/lube-camera-director
```

无需修改任何配置文件，Antigravity 会自动发现插件、常驻规则、技能与 MCP 服务（首次启动 MCP 时会自动在 `${PLUGIN_DATA}/venv` 准备隔离 Python 3.10+ 环境并安装 `mcp`）。

### 2. （可选）同步原仓 3D 药丸参考视频（`.mp4`）

如果你希望在本地同时查看 3D 条纹药丸预览视频（`pill.mp4`）或与 Seedance 2.5 配合使用，运行一键同步脚本即可：

```bash
bash ~/.gemini/config/plugins/lube-camera-director/scripts/sync_137_media.sh
```

脚本会将上游仓库浅克隆到 `~/.camera-director/camera_control_137`（也可通过环境变量 `CAMERA_CONTROL_137_ROOT` 自定义路径），插件会自动识别。

---

## 使用方式

### 方式 A · 在 Antigravity 对话中自动触发（推荐）

启用插件后，直接像平时一样让 Agent 写分镜或生成视频提示词，或使用以下指令：
- `给这 8 场戏的分镜自动分配 137 套电影运镜，校验静止占比并输出 Omni 1.2 Flash 防穿模提示词`
- `帮我用 camera_director_lint 检查这段提示词有没有穿模雷词`
- `在 137 电影运镜库里查适合“推门入场”和“道具微距”的镜头`

### 方式 B · 独立离线命令行（零依赖，仅需 Python 3.9+）

```bash
CLI="$HOME/.gemini/config/plugins/lube-camera-director/scripts/cam137.py"

# 1) 搜索 137 套运镜
python3 "$CLI" search "orbit" --limit 10
python3 "$CLI" search "" --family OBJ --with-result

# 2) 查看单套运镜完整规格与焦段
python3 "$CLI" show CAM37-SliderPortrait

# 3) 编译目标引擎提示词（omni / veo 自动防穿模，seedance 保留 6 段词）
python3 "$CLI" compile CAM37-SliderPortrait --target omni
python3 "$CLI" compile CAM06-Orbit --target seedance

# 4) 开拍前 0 积分扫雷与自动净化
python3 "$CLI" lint "Smooth slider on a tripod — no crane visible, stands very still (CAM37-SliderPortrait)"
```

### 方式 C · 接入自己的视频画布 / FastAPI 后端（3 行代码强制拦截）

```python
import sys
sys.path.insert(0, "/path/to/lube-camera-director/scripts")
from camera_director_core import apply_prompt_director_gate

# 在视频生成请求入队前统一拦截：自动注入绑定运镜 + 零器材词纯 ASCII 净化
gated = apply_prompt_director_gate(
    user_prompt,
    camera_move_id=node_camera_move_id,  # 可选，如 "CAM37-SliderPortrait"
    target="omni",
)
safe_prompt = gated["prompt"]
```

---

## 目录结构

```text
lube-camera-director-plugin/
├── plugin.json                      # Antigravity 插件清单
├── mcp_config.json                  # 本地离线 MCP 注册配置（lube-camera-director_camera）
├── assets/logo.svg                  # 插件图标
├── data/catalog_137.json            # 137 套实测电影运镜离线索引（零本机路径）
├── rules/AGENTS.md                  # 常驻强制规则（4 步运镜与防穿模闭环）
├── skills/camera-director-137/
│   └── SKILL.md                     # 完整导演操作技能
├── scripts/
│   ├── camera_director_core.py      # 零依赖核心引擎（配镜 / 编译 / 扫雷 / 中间件）
│   ├── camera_director_mcp.py       # Antigravity stdio MCP 服务
│   ├── cam137.py                    # 离线命令行工具
│   ├── start_camera_director_mcp.sh # 跨环境自动拉起脚本
│   └── sync_137_media.sh            # 可选：同步上游 3D 药丸参考视频
├── LICENSE                          # MIT License
└── NOTICE.md                        # 上游 137 运镜库 MIT 署名声明
```

---

## 开源协议与致谢

- 本插件基于 **MIT License** 开源，详见 [LICENSE](LICENSE)。
- 137 套运镜模板元数据、镜头参数与 Seedance 2.5 提示词结构源自 [Sirio Berati — ai-filmmaking-camera-control-seedance-2-5](https://github.com/sirioberati/ai-filmmaking-camera-control-seedance-2-5)（MIT License），详见 [NOTICE.md](NOTICE.md)。
