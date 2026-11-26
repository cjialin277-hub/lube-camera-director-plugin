---
name: camera-director-137
description: >-
  137 电影运镜导演与防穿模门禁技能（每次 AI 视频生产强制调用）：内置 137 套电影运镜离线库（The Pill Pipeline，
  10 大门类、镜头语言与焦段轨迹），提供整集戏剧节拍自动配镜、Omni / Veo 零器材词纯 ASCII 防穿模编译、
  Seedance 2.5 完整 6 段药丸词输出、开拍前高危雷词机检，以及可选对接本地影视画布一键投放 3D 药丸参考节点。
  凡进入视频分镜设计、运镜规划、提示词撰写或批量出片环节即刻激活。
---

# 137 电影运镜导演插件 · 生产必经标准流程

本插件开箱即用、0 积分离线运行（内置 137 套运镜索引 `data/catalog_137.json`），同时支持按需对接本地 3D 药丸视频库与影视画布中间件。

## 1. 4 个 0 积分 MCP 导演工具（每次生产必调）

| 工具名 | 作用 | 何时必调 |
| :--- | :--- | :--- |
| `camera_director_plan_shots` | 输入整集镜头节拍列表，自动从 137 套实测模板分配运镜、校验静止占比 `<= 40%` 与高低落差 `>= 2`、输出每镜防穿模纯净词 | 每次开拍新剧/新场次分镜时 |
| `camera_director_compile` | 指定单套 `move_id`（如 `CAM37-SliderPortrait` / `OBJ09-ThroughDoorway`）+ 场景动作 + 目标引擎（`omni` / `veo` / `seedance`），生成安全提示词 | 单镜微调或重拍问题镜时 |
| `camera_director_lint` | 扫描任意提示词的 5 大穿模/器材/雕像/破折号雷区，返回问题列表与自动重写后的纯 ASCII 安全词 | 任意手写提示词发往视频模型前 |
| `camera_director_search` | 按门类（`CAM/ANG/OBJ/ACT/SC/FAM/PRD/ONE/STORY/SHOW`）或关键词查 137 套模板；若本地运行 Flowboard 画布可传 `spawn_board_id` 直接投放节点 | 挑选参考运镜或投放画布节点时 |

## 2. 戏剧节拍 -> 137 运镜库自动映射基准

- `opening_conflict`（开场冲突）：`CAM36-TwoShotTruck` / `CAM03-PushIn` / `CAM47-HandheldPushIn` / `CAM24-ShortArc`
- `ots_dialogue`（180° 过肩正反打）：`CAM12-OTSPair` / `CAM35-OTSPushIn` / `CAM37-SliderPortrait` / `CAM46-RackBetweenPeople`
- `entrance`（推门/入画调度）：`OBJ09-ThroughDoorway` / `CAM10-SteadicamLead` / `CAM21-PanReveal` / `CAM02-PanWith`
- `prop_insert`（道具/文件微距）：`OBJ13-MacroSlider` / `OBJ01-PushInObject` / `OBJ07-RackFocus` / `OBJ08-WipeReveal`
- `reveal`（真相摊牌/反转揭示）：`CAM38-PushToCloseUp` / `CAM24-ShortArc` / `CAM04-PullOutReveal` / `CAM25-ArcAndRise`
- `emotion_cu`（情绪压迫特写）：`CAM29-LowAngleHero` / `CAM37-SliderPortrait` / `CAM03-PushIn` / `CAM22-PedestalUp`
- `reaction_silent`（无台词悬念暗流）：`OBJ07-RackFocus` / `CAM46-RackBetweenPeople` / `OBJ08-WipeReveal` / `CAM23-PedestalDown`
- `closing_empty`（空镜升格/收尾）：`CAM04-PullOutReveal` / `CAM07-CraneUp` / `CAM18-SlowZoomOut` / `CAM01-LockedOff`

## 3. 十大实证防穿模硬规

1. **绝不在 Omni / Veo 提示词里写物理器材词**：把 `slider / dolly / tripod / crane / jib / gimbal / Steadicam / CAMxx` 转为纯光学视角运动（`smooth lateral glide`、`locked-off framing`、`elevating aerial sweep`）。
2. **绝不在负面禁令里提及器材**：删掉 `no camera / tripod / crane visible`（提及反而召唤进画面）。
3. **强制纯 ASCII**：去除中文破折号 `—` 与弯引号，避免视频生成后端卡在排队态。
4. **禁用雕像词**：把 `very still / motionless / stands still / frozen` 换成 `calm with natural subtle breathing`。
5. **多人锁位 + 单件道具**：多人同框锁死左右锚点不交叉；道具交接声明 `Strictly ONLY ONE single ...` 且交出后双手空置。
6. **一镜一动**：单镜聚焦 1 个核心运动，避免单条 8 秒里塞入多次交接与大幅转身。
7. **写明起止方向与焦段体感**：起幅方位 -> 运动方向 -> 落幅景别 -> 焦段体感（如 `50mm` / `85mm`）。
8. **台词逐字锁死**：说话人明确张嘴发声；Seedance 模式禁用圆括号 `()`。
9. **Seedance 2.5 药丸参考必带 3 条真实感护栏**：映射彩色条纹药丸到具体人物、声明条纹仅为标签、以真实材质重建场景。
10. **强制 6–8 帧密抽质检**：每条成片严禁只看首中尾 3 帧，必须 6–8 帧密抽排查中段瞬时重影与道具双份。
