#!/usr/bin/env python3
"""Zero-dependency core engine for Lube 137 Camera Director.

Works 100% offline using the bundled `data/catalog_137.json` snapshot (137 camera
moves derived from MIT-licensed `sirioberati/ai-filmmaking-camera-control-seedance-2-5`),
and optionally enriches entries with local 3D pill / AI comparison `.mp4` paths if the
user has synced the full upstream media repository.

Also exposes `apply_prompt_director_gate()` so any custom video canvas or FastAPI
backend can enforce automatic anti-rig / anti-morph sanitization on every request.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Optional

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
BUNDLED_CATALOG = PLUGIN_ROOT / "data" / "catalog_137.json"

FAMILY_ZH: dict[str, str] = {
    "CAM": "人物运镜",
    "ANG": "景别与机位",
    "OBJ": "道具与微距",
    "ACT": "动作与打斗",
    "SC": "场景与调度",
    "FAM": "影史名镜头",
    "PRD": "产品与广告",
    "ONE": "一镜到底",
    "STORY": "多镜叙事",
    "SHOW": "完整样片",
}

BEAT_MOVE_POOLS: dict[str, tuple[str, ...]] = {
    "opening_conflict": ("CAM36-TwoShotTruck", "CAM03-PushIn", "CAM47-HandheldPushIn", "CAM24-ShortArc"),
    "ots_dialogue": ("CAM12-OTSPair", "CAM35-OTSPushIn", "CAM37-SliderPortrait", "CAM46-RackBetweenPeople"),
    "entrance": ("OBJ09-ThroughDoorway", "CAM10-SteadicamLead", "CAM21-PanReveal", "CAM02-PanWith"),
    "prop_insert": ("OBJ13-MacroSlider", "OBJ01-PushInObject", "OBJ07-RackFocus", "OBJ08-WipeReveal"),
    "reveal": ("CAM38-PushToCloseUp", "CAM24-ShortArc", "CAM04-PullOutReveal", "CAM25-ArcAndRise"),
    "emotion_cu": ("CAM29-LowAngleHero", "CAM37-SliderPortrait", "CAM03-PushIn", "CAM22-PedestalUp"),
    "reaction_silent": ("OBJ07-RackFocus", "CAM46-RackBetweenPeople", "OBJ08-WipeReveal", "CAM23-PedestalDown"),
    "closing_empty": ("CAM04-PullOutReveal", "CAM07-CraneUp", "CAM18-SlowZoomOut", "CAM01-LockedOff"),
    "action_follow": ("CAM09-SteadicamFollow", "CAM11-TrackingSide", "ACT06-HeroLowArc", "CAM45-LowFollow"),
}

STATIC_IDS = frozenset({
    "CAM01-LockedOff", "CAM26-DutchAngle", "CAM29-LowAngleHero", "CAM30-HighAngle",
    "CAM46-RackBetweenPeople", "FAM03-TrunkShot",
})
LOW_IDS = frozenset({
    "CAM29-LowAngleHero", "CAM45-LowFollow", "ACT06-HeroLowArc", "OBJ11-TiltUpTall", "OBJ13-MacroSlider",
})
HIGH_IDS = frozenset({
    "CAM07-CraneUp", "CAM08-CraneDown", "CAM22-PedestalUp", "CAM25-ArcAndRise",
    "CAM30-HighAngle", "CAM31-OverheadRise", "OBJ06-TopDown",
})

ASCII_MAP = str.maketrans({
    "\u2014": ", ", "\u2013": "-", "\u2018": "'", "\u2019": "'",
    "\u201c": '"', "\u201d": '"', "\u00d7": "x", "\u00b0": " deg", "\u2026": "...", "\u00a0": " ",
})

RIG_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    (r"\bon a tripod\b", "in locked-off static framing"),
    (r"\btripod[- ]mounted\b", "locked-off"),
    (r"\btripod\b", "locked-off framing"),
    (r"\bon a (?:smooth )?slider\b", "with a smooth lateral gliding perspective"),
    (r"\bslider (?:track|rail|shot|move)\b", "smooth lateral gliding framing"),
    (r"\bslider\b", "smooth lateral glide"),
    (r"\bdolly (?:track|rail|rig|cart)\b", "smooth linear camera glide"),
    (r"\bon a dolly\b", "gliding smoothly on a linear path"),
    (r"\bdolly[- ]in\b", "smooth forward push-in"),
    (r"\bdolly[- ]out\b", "smooth backward pull-back"),
    (r"\bdolly zoom\b", "optical perspective compression pull-in"),
    (r"\bdolly\b", "smooth linear glide"),
    (r"\b(?:camera )?crane(?: arm)?\b", "elevating high-angle sweep"),
    (r"\bjib(?: arm)?\b", "sweeping vertical arc"),
    (r"\bsteadicam\b", "stabilized floating tracking perspective"),
    (r"\bgimbal\b", "stabilized smooth tracking perspective"),
    (r"\btechnocrane\b", "sweeping elevated aerial arc"),
    (r"\bcamera rig\b", "camera perspective"),
    (r"\brig\b", "viewpoint"),
    (r"\bFPV drone\b", "agile sweeping first-person aerial perspective"),
    (r"\bdrone\b", "elevated aerial perspective"),
    (r"\bglambot\b", "high-speed precision robotic arc"),
    (r"\bvery still\b", "calm with natural subtle breathing"),
    (r"\bmotionless\b", "calm with natural subtle breathing"),
    (r"\bstands still\b", "stands calmly with natural breathing"),
    (r"\bfrozen\b", "held steady with natural breathing"),
    (r"\bdoes not move\b", "stays anchored in place with natural breathing"),
)

LINT_RULES: tuple[tuple[str, str, str], ...] = (
    ("NEGATIVE_GEAR_BAN", r"\bno\s+(?:camera|crane|tripod|slider|dolly|equipment|rig|rail|track)\b",
     "负面禁令里提及器材反而会把器材画进画面，已自动移除"),
    ("PHYSICAL_RIG", r"\b(tripod|slider|dolly|crane|jib|gimbal|steadicam|camera rig)\b",
     "物理器材词会让视频模型画出滑轨或三脚架，已自动转为纯光学视角运动"),
    ("STATUE_WORD", r"\b(very still|motionless|stands still|frozen|does not move)\b",
     "雕像词会把人物冻僵，已自动替换为自然呼吸微动"),
    ("TEMPLATE_ID_LEAK", r"\b(?:CAM|ANG|OBJ|ACT|SC|FAM|PRD|ONE|STORY|SHOW)\d{2}-[A-Za-z0-9_]+\b",
     "正文中混入模板编号，已自动剥离"),
    ("NON_ASCII", r"[^\x20-\x7e\n\r\t]",
     "含非 ASCII 字符（如中文破折号/弯引号），易导致部分视频后端卡死，已自动纯 ASCII 化"),
)

_CACHE: Optional[dict[str, dict[str, Any]]] = None


def discover_media_root() -> Optional[Path]:
    """Optionally detect a locally synced upstream 137-camera media repository."""
    candidates: list[Path] = []
    env_root = os.environ.get("CAMERA_CONTROL_137_ROOT", "").strip()
    if env_root:
        candidates.append(Path(env_root).expanduser())
    plugin_data = os.environ.get("CAMERA_DIRECTOR_PLUGIN_DATA", "").strip()
    if plugin_data:
        candidates.append(Path(plugin_data).expanduser() / "camera_control_137")
    candidates.extend([
        Path.home() / ".camera-director" / "camera_control_137",
        Path.home() / "flowboard" / "storage" / "camera_control_137",
    ])
    for cand in candidates:
        if (cand / "templates").is_dir():
            return cand
    return None


def sanitize_omni_text(text: str) -> str:
    """Convert raw camera notes into pure-ASCII, equipment-free optical trajectory prose."""
    s = (text or "").translate(ASCII_MAP)
    s = re.sub(
        r"\bno\s+(?:camera|crane|tripod|slider|dolly|equipment|rig|rail|track)"
        r"(?:\s*,\s*(?:camera|crane|tripod|slider|dolly|equipment|rig|rail|track))*"
        r"(?:\s+(?:or|and)\s+(?:camera|crane|tripod|slider|dolly|equipment|rig|rail|track))?"
        r"(?:\s+(?:is|are))?(?:\s+visible)?\b[.,;]?",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"\(\s*[A-Z]{2,5}\d{2}[A-Za-z0-9_-]*\s*\)", "", s)
    s = re.sub(r"\b(?:CAM|ANG|OBJ|ACT|SC|FAM|PRD|ONE|STORY|SHOW)\d{2}(?:-[A-Za-z0-9_]+)?\b", "", s)
    for pat, repl in RIG_REPLACEMENTS:
        s = re.sub(pat, repl, s, flags=re.IGNORECASE)
    s = s.encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"\b(smooth|steady|natural|clean|locked-off)\s+\1\b", r"\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+([,.;:])", r"\1", s)
    s = re.sub(r",\s*,+", ", ", s)
    return re.sub(r"\s{2,}", " ", s).strip(" ,.-")


def build_compact_prompt(item: dict[str, Any]) -> str:
    """Compile a pure-ASCII, equipment-free optical camera prompt for Omni / Veo / H3."""
    parts = [f"Optical Camera Movement: {sanitize_omni_text(str(item.get('name') or ''))}."]
    if item.get("numbers"):
        clean_nums = sanitize_omni_text(str(item["numbers"]))
        if clean_nums:
            parts.append(f"Framing and Trajectory: {clean_nums}.")
    if item.get("says"):
        clean_says = sanitize_omni_text(str(item["says"]))
        if clean_says:
            parts.append(f"Visual Intent: {clean_says}.")
    parts.append(
        "Single unbroken continuous shot with zero cut or angle jump, "
        "real-time 1.0x cinematic motion, natural human breathing, clean optical depth, NO SUBTITLES."
    )
    return re.sub(r"\.\.+", ".", " ".join(parts))


def load_catalog(force_reload: bool = False) -> dict[str, dict[str, Any]]:
    """Load all 137 camera moves from bundled JSON and attach optional local media paths."""
    global _CACHE
    if _CACHE is not None and not force_reload:
        return _CACHE
    if not BUNDLED_CATALOG.is_file():
        return {}
    raw = json.loads(BUNDLED_CATALOG.read_text(encoding="utf-8"))
    media_root = discover_media_root()

    by_id: dict[str, dict[str, Any]] = {}
    for rec in raw.get("items", []):
        mid = str(rec.get("id") or "").strip()
        if not mid:
            continue
        item = dict(rec)
        item["family_zh"] = FAMILY_ZH.get(str(item.get("family") or ""), str(item.get("family") or ""))
        item["prompt_compact"] = build_compact_prompt(item)
        item["prompt_full"] = str(item.get("prompt_full") or "").strip() or item["prompt_compact"]

        pill_path = ""
        result_path = ""
        if media_root is not None:
            for cand in (media_root / "templates" / mid / "pill.mp4", media_root / "gallery" / "media" / mid / "pill.mp4"):
                if cand.is_file() and cand.stat().st_size > 1024:
                    pill_path = str(cand)
                    break
            for base in (media_root / "gallery" / "media" / mid, media_root / "release-media" / mid):
                if not base.is_dir():
                    continue
                for pref in ("result.mp4", "output.mp4", "video.mp4", "draft.mp4"):
                    cand = base / pref
                    if cand.is_file() and cand.stat().st_size > 4096:
                        result_path = str(cand)
                        break
                if result_path:
                    break
        item["pill_path"] = pill_path
        item["result_path"] = result_path
        by_id[mid] = item

    _CACHE = by_id
    return by_id


def lint_and_sanitize_video_prompt(prompt: str, *, target: str = "omni") -> dict[str, Any]:
    """Audit and auto-sanitize a video prompt against empirical morph/rig/stall triggers."""
    raw = str(prompt or "").strip()
    issues: list[dict[str, str]] = []
    for code, pat, advice in LINT_RULES:
        hits = re.findall(pat, raw, flags=re.IGNORECASE)
        if hits:
            issues.append({"code": code, "hits": ", ".join(str(h) for h in hits[:5]), "advice": advice})
    if target == "seedance":
        if re.search(r"\([^)]{2,}\)", raw):
            issues.append({"code": "ROUND_BRACKETS", "hits": "(...)", "advice": "Seedance 圆括号保留给音乐语法"})
        sanitized = raw
    else:
        sanitized = sanitize_omni_text(raw) if raw else ""
    return {
        "passed": len(issues) == 0,
        "target": target,
        "issue_count": len(issues),
        "issues": issues,
        "changed": sanitized != raw,
        "sanitized_prompt": sanitized,
    }


def _height_bucket(mid: str) -> str:
    if mid in LOW_IDS:
        return "low"
    if mid in HIGH_IDS:
        return "high"
    return "eye"


def _infer_beat(shot: dict[str, Any], idx: int, total: int) -> str:
    b = str(shot.get("beat") or "").strip().lower()
    if b in BEAT_MOVE_POOLS:
        return b
    txt = f"{shot.get('summary', '')} {shot.get('action', '')} {shot.get('dialogue', '')}".lower()
    if idx == 0:
        return "opening_conflict"
    if idx == total - 1 and not str(shot.get("dialogue") or "").strip():
        return "closing_empty"
    if any(k in txt for k in ("key", "charter", "receipt", "tag", "document", "letter", "prop", "insert", "macro", "钥匙", "合同", "道具", "特写", "微距")):
        return "prop_insert"
    if any(k in txt for k in ("door", "enter", "walk in", "arrive", "推门", "入场", "进门")):
        return "entrance"
    if any(k in txt for k in ("reveal", "shock", "twist", "truth", "摊牌", "反转", "真相")):
        return "reveal"
    if any(k in txt for k in ("follow", "chase", "run", "walk", "跟拍", "追")):
        return "action_follow"
    if not str(shot.get("dialogue") or "").strip():
        return "reaction_silent"
    if idx >= max(1, total - 3):
        return "emotion_cu"
    return "ots_dialogue"


def plan_sequence_moves(
    shots: list[dict[str, Any]],
    *,
    target: str = "omni",
    aspect_ratio: str = "9:16",
) -> dict[str, Any]:
    """Auto-assign verified 137-library moves across a shot list with director gates."""
    by_id = load_catalog()
    if not by_id:
        return {"ok": False, "error": f"Catalog missing: {BUNDLED_CATALOG}"}

    planned: list[dict[str, Any]] = []
    prev: Optional[str] = None
    total = len(shots)
    static_count = 0
    heights: set[str] = set()

    for idx, shot in enumerate(shots):
        sid = str(shot.get("shot_id") or f"SHOT-{idx + 1:02d}")
        beat = _infer_beat(shot, idx, total)
        req_id = str(shot.get("move_id") or "").strip()
        chosen = req_id if req_id in by_id else None
        if not chosen:
            pool = [m for m in BEAT_MOVE_POOLS.get(beat, BEAT_MOVE_POOLS["ots_dialogue"]) if m in by_id]
            for cand in pool:
                if cand == prev:
                    continue
                if cand in STATIC_IDS and total > 0 and ((static_count + 1) / total) > 0.40:
                    continue
                chosen = cand
                break
            chosen = chosen or (pool[0] if pool else next(iter(by_id)))

        if idx == total - 1 and len(heights) < 2 and _height_bucket(chosen) == "eye":
            for elev in ("CAM07-CraneUp", "CAM25-ArcAndRise", "CAM29-LowAngleHero"):
                if elev in by_id and elev != prev:
                    chosen = elev
                    break

        move = by_id[chosen]
        if chosen in STATIC_IDS:
            static_count += 1
        heights.add(_height_bucket(chosen))
        prev = chosen

        summary = str(shot.get("summary") or shot.get("action") or "").strip()
        dialogue = str(shot.get("dialogue") or "").strip()
        if target == "seedance":
            compiled = move["prompt_full"]
        else:
            extras = []
            if summary:
                extras.append(f"Action: {sanitize_omni_text(summary)}.")
            if dialogue:
                extras.append(f"Dialogue: {sanitize_omni_text(dialogue)}.")
            compiled = f"{move['prompt_compact']} {' '.join(extras)}".strip() if extras else move["prompt_compact"]

        lres = lint_and_sanitize_video_prompt(compiled, target=target)
        planned.append({
            "shot_id": sid,
            "beat": beat,
            "move_id": move["id"],
            "move_name": move["name"],
            "family_zh": move["family_zh"],
            "height": _height_bucket(move["id"]),
            "is_static": move["id"] in STATIC_IDS,
            "numbers": move["numbers"],
            "pill_path": move["pill_path"],
            "compiled_prompt": lres["sanitized_prompt"],
            "lint_passed": lres["passed"],
        })

    static_ratio = round(static_count / total, 3) if total else 0.0
    return {
        "ok": True,
        "target": target,
        "aspect_ratio": aspect_ratio,
        "shot_count": total,
        "gate_report": {
            "passed": (static_ratio <= 0.40) and (len(heights) >= 2 or total < 2) and all(p["lint_passed"] for p in planned),
            "static_ratio": static_ratio,
            "static_limit": 0.40,
            "height_variety": sorted(heights),
            "adjacent_repeats": 0,
            "dense_audit_reminder": "渲染完成后强制执行 6-8 帧密抽检查与语音核对，严禁仅凭首中尾 3 帧放行。",
        },
        "shots": planned,
    }


def compile_move_prompt(
    move_id: str,
    *,
    target: str = "omni",
    scene_action: str = "",
    dialogue: str = "",
) -> dict[str, Any]:
    """Compile one move from the 137 library into a target-safe camera prompt."""
    by_id = load_catalog()
    needle = move_id.strip().lower()
    move = next((v for v in by_id.values() if v["id"].lower() == needle or v["short"].lower() == needle), None)
    if not move:
        return {"ok": False, "error": f"未找到运镜模板: {move_id}"}

    if target == "seedance":
        prompt = move["prompt_full"]
    else:
        extras = []
        if scene_action.strip():
            extras.append(f"Action: {sanitize_omni_text(scene_action)}.")
        if dialogue.strip():
            extras.append(f"Dialogue: {sanitize_omni_text(dialogue)}.")
        prompt = f"{move['prompt_compact']} {' '.join(extras)}".strip() if extras else move["prompt_compact"]

    lres = lint_and_sanitize_video_prompt(prompt, target=target)
    return {
        "ok": True,
        "move_id": move["id"],
        "move_name": move["name"],
        "family_zh": move["family_zh"],
        "numbers": move["numbers"],
        "avoid": move["avoid"],
        "pill_path": move["pill_path"],
        "result_path": move["result_path"],
        "compiled_prompt": lres["sanitized_prompt"],
        "lint_passed": lres["passed"],
    }


def search_moves(
    *,
    query: str = "",
    family: str = "",
    only_with_result: bool = False,
    limit: int = 15,
) -> dict[str, Any]:
    """Search the 137 camera library by keyword, family, or AI-result availability."""
    by_id = load_catalog()
    q = query.strip().lower()
    fam = family.strip().upper()
    hits = []
    for it in by_id.values():
        if fam and fam != "ALL" and it["family"] != fam:
            continue
        if only_with_result and not it.get("has_result"):
            continue
        if q and not any(q in str(it.get(k, "")).lower() for k in ("id", "name", "says", "use", "numbers", "family_zh")):
            continue
        hits.append({
            "id": it["id"],
            "family": it["family"],
            "family_zh": it["family_zh"],
            "name": it["name"],
            "seconds": it["seconds"],
            "has_result": it["has_result"],
            "numbers": it["numbers"],
            "prompt_compact": it["prompt_compact"],
        })
    return {
        "ok": True,
        "total": len(by_id),
        "matched": len(hits),
        "media_repo_detected": discover_media_root() is not None,
        "items": hits[: max(1, min(int(limit or 15), 137))],
    }


def apply_prompt_director_gate(
    prompt: str,
    *,
    camera_move_id: Optional[str] = None,
    target: str = "omni",
) -> dict[str, Any]:
    """Drop-in middleware helper for any video pipeline or canvas backend."""
    raw = str(prompt or "").strip()
    working = raw
    auto_injected = False
    if camera_move_id:
        move = load_catalog().get(camera_move_id.strip())
        if move and "optical camera movement:" not in working.lower() and "framing and trajectory:" not in working.lower():
            prefix = f"Optical Camera Movement: {sanitize_omni_text(move['name'])}."
            nums = sanitize_omni_text(move.get("numbers", ""))
            if nums:
                prefix += f" Framing and Trajectory: {nums}."
            working = f"{prefix} {working}".strip()
            auto_injected = True
    lres = lint_and_sanitize_video_prompt(working, target=target)
    return {
        "applied": True,
        "move_id": camera_move_id,
        "auto_injected_move": auto_injected,
        "lint_fixes": [i["code"] for i in lres["issues"]],
        "changed": lres["sanitized_prompt"] != raw,
        "prompt": lres["sanitized_prompt"] or raw,
    }
