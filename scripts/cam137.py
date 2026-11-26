#!/usr/bin/env python3
"""Zero-dependency offline CLI for the 137 Cinematic Camera Director plugin."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from camera_director_core import (
    compile_move_prompt,
    lint_and_sanitize_video_prompt,
    load_catalog,
    plan_sequence_moves,
    search_moves,
)


def main() -> None:
    ap = argparse.ArgumentParser(description="137 Cinematic Camera Director CLI (Offline)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_s = sub.add_parser("search", help="Search the 137 camera templates")
    p_s.add_argument("query", nargs="?", default="")
    p_s.add_argument("--family", default="")
    p_s.add_argument("--with-result", action="store_true")
    p_s.add_argument("--limit", type=int, default=20)

    p_sh = sub.add_parser("show", help="Show full specs for one move")
    p_sh.add_argument("move_id")

    p_c = sub.add_parser("compile", help="Compile target-safe camera prompt")
    p_c.add_argument("move_id")
    p_c.add_argument("--target", choices=("omni", "veo", "seedance"), default="omni")
    p_c.add_argument("--action", default="")
    p_c.add_argument("--dialogue", default="")

    p_l = sub.add_parser("lint", help="Lint & auto-sanitize a prompt string or file")
    p_l.add_argument("text_or_file")
    p_l.add_argument("--target", choices=("omni", "veo", "seedance"), default="omni")

    p_p = sub.add_parser("plan", help="Auto-plan camera moves from a JSON shot list file")
    p_p.add_argument("shots_json")
    p_p.add_argument("--target", choices=("omni", "veo", "seedance"), default="omni")
    p_p.add_argument("--aspect", default="9:16")

    args = ap.parse_args()
    if args.cmd == "lint":
        p = Path(args.text_or_file)
        raw = p.read_text(encoding="utf-8") if p.is_file() else args.text_or_file
        res = lint_and_sanitize_video_prompt(raw, target=args.target)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    if args.cmd == "plan":
        shots = json.loads(Path(args.shots_json).read_text(encoding="utf-8"))
        res = plan_sequence_moves(shots, target=args.target, aspect_ratio=args.aspect)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    if args.cmd == "search":
        res = search_moves(query=args.query, family=args.family, only_with_result=args.with_result, limit=args.limit)
        print(f"Matched {res['matched']} / {res['total']} moves:")
        for it in res["items"]:
            tag = "[AI对比]" if it["has_result"] else "[3D轨迹]"
            print(f"  {it['id']:<28} {it['family_zh']:<6} {it['seconds']:>4.1f}s {tag} {it['name']} | {it['numbers'][:72]}")
        return

    if args.cmd == "compile":
        res = compile_move_prompt(args.move_id, target=args.target, scene_action=args.action, dialogue=args.dialogue)
        if not res.get("ok"):
            sys.exit(res.get("error", "compile failed"))
        print(res["compiled_prompt"])
        return

    by_id = load_catalog()
    needle = args.move_id.strip().lower()
    hit = next((v for v in by_id.values() if v["id"].lower() == needle or v["short"].lower() == needle), None)
    if not hit:
        sys.exit(f"ERROR: move_id not found: {args.move_id}")
    print(json.dumps({
        **{k: hit[k] for k in ("id", "short", "family", "family_zh", "name", "seconds", "says", "use", "numbers", "avoid", "has_result", "pill_path", "result_path")},
        "prompt_compact": hit["prompt_compact"],
        "prompt_full_len": len(hit["prompt_full"]),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
