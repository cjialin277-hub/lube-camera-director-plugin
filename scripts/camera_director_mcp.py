#!/usr/bin/env python3
"""Portable stdio MCP server for Lube 137 Camera Director (`lube-camera-director`)."""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any, Literal, Optional

from mcp.server.mcpserver import MCPServer

from camera_director_core import (
    compile_move_prompt,
    lint_and_sanitize_video_prompt,
    plan_sequence_moves,
    search_moves,
)

FLOWBOARD_API = os.environ.get("FLOWBOARD_API_BASE", "http://127.0.0.1:8434").rstrip("/")

mcp = MCPServer(
    name="lube-camera-director",
    instructions=(
        "137 电影运镜导演与防穿模门禁插件（0 积分，开箱离线可用）。"
        "每次视频生产前自动调用 camera_director_plan_shots 配镜、camera_director_compile 编译、"
        "camera_director_lint 防穿模机检，或 camera_director_search 检索（可选投放到本地 Flowboard 画布）。"
    ),
)


@mcp.tool()
def camera_director_plan_shots(
    shots: list[dict[str, Any]],
    target: Literal["omni", "veo", "seedance"] = "omni",
    aspect_ratio: str = "9:16",
) -> dict[str, Any]:
    """整集分镜自动分配 137 电影运镜轨迹，校验静止占比 <= 40% 与高低机位落差 >= 2，并输出防穿模纯净词（0 积分）。"""
    return plan_sequence_moves(shots, target=target, aspect_ratio=aspect_ratio)


@mcp.tool()
def camera_director_compile(
    move_id: str,
    target: Literal["omni", "veo", "seedance"] = "omni",
    scene_action: str = "",
    dialogue: str = "",
) -> dict[str, Any]:
    """将指定 137 运镜模板编译为 Omni/Veo 零器材防穿模纯 ASCII 提示词，或 Seedance 2.5 完整 6 段词（0 积分）。"""
    return compile_move_prompt(move_id, target=target, scene_action=scene_action, dialogue=dialogue)


@mcp.tool()
def camera_director_lint(
    prompt: str,
    target: Literal["omni", "veo", "seedance"] = "omni",
) -> dict[str, Any]:
    """开拍前 0 积分防穿模雷词硬检：检测器材词、反面器材禁令、雕像词、模板编号与非 ASCII 破折号并返回净化安全词。"""
    return lint_and_sanitize_video_prompt(prompt, target=target)


@mcp.tool()
def camera_director_search(
    query: str = "",
    family: str = "",
    only_with_result: bool = False,
    limit: int = 15,
    spawn_board_id: Optional[int] = None,
    spawn_move_id: Optional[str] = None,
    spawn_mode: Literal["prompt", "pill_video", "combo"] = "combo",
    aspect_ratio: str = "9:16",
) -> dict[str, Any]:
    """检索内置 137 电影运镜库；若同时传入 spawn_board_id 与 spawn_move_id，则尝试投放到本地 Flowboard 画布（0 积分）。"""
    if spawn_board_id is not None and spawn_move_id:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        payload = json.dumps({
            "move_id": spawn_move_id.strip(),
            "mode": spawn_mode,
            "prompt_style": "compact",
            "aspect_ratio": aspect_ratio,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{FLOWBOARD_API}/api/boards/{spawn_board_id}/spawn-camera-move",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with opener.open(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            return {"ok": False, "error": f"投放本地画布失败（请确认本地画布后端 {FLOWBOARD_API} 在线）: {exc}"}

    return search_moves(query=query, family=family, only_with_result=only_with_result, limit=limit)


if __name__ == "__main__":
    mcp.run(transport="stdio")
