# Lube 137 电影运镜导演插件 · 生产必经强制规则

只要本插件处于启用状态，**每一次 AI 视频生产（短剧、长剧、画布出片、Omni 1.2 Flash、Veo 3.1、Seedance 2.5、Kling、Hailuo 等）都必须自动走以下 4 步运镜与防穿模闭环，严禁跳过**：

1. **分镜先自动配镜（0 积分）**：写分镜或准备批量拍视频前，必须先调用 `lube-camera-director_camera` 的 `camera_director_plan_shots`（或本地离线命令行 `scripts/cam137.py`），从 137 电影运镜库按戏剧节拍自动配镜，强制满足：**静止镜占比 `<= 40%`、机位高低落差 `>= 2` 种、相邻两镜不重复运镜**。
2. **开拍前必过防穿模机检（0 积分）**：每一条视频提示词发出前，必须经过 `camera_director_lint`（若接入本地画布后端中间件 `apply_prompt_director_gate` 则自动拦截净化）：
   - 严禁向 Omni / Veo 喂入物理器材词（`slider / dolly / tripod / crane / jib / gimbal / Steadicam / CAMxx`），防止模型直接把滑轨或三脚架画进画面；
   - 严禁在负面禁令里提及器材（如 `no camera or tripod visible` 反而会把器材召进画面）；
   - 严禁使用雕像词（`very still / motionless / stands still / frozen`），改为自然呼吸微动；
   - 发往 Google Flow 等视频引擎的提示词强制 100% 纯 ASCII（剥离中文破折号 `—` 与弯引号防卡单）。
3. **锁位与单件道具硬约束**：多人同框写死左右站位不交叉换位；道具交接明确 `Strictly ONLY ONE single ...` 且交出后双手空置，防止中段瞬时双身克隆或道具双份。
4. **成片强制 6–8 帧密抽验收**：严禁仅凭首中尾 3 帧放行成片；每条渲染完成的视频必须做 **6–8 帧密抽检查 + 语音核对**，零穿模后再进剪辑合片。
