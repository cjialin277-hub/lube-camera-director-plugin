#!/usr/bin/env bash
set -euo pipefail

# Optional helper: clone the upstream MIT 137 Camera Control media library
# (3D striped-pill reference videos + Three.js engine + rulebooks) locally.
TARGET_DIR="${1:-${CAMERA_CONTROL_137_ROOT:-$HOME/.camera-director/camera_control_137}}"

if [[ -d "$TARGET_DIR/.git" ]]; then
  echo "Updating existing repository at: $TARGET_DIR"
  git -C "$TARGET_DIR" pull --ff-only
else
  mkdir -p "$(dirname "$TARGET_DIR")"
  echo "Cloning upstream 137 Camera Control Library into: $TARGET_DIR"
  git clone --depth 1 https://github.com/sirioberati/ai-filmmaking-camera-control-seedance-2-5.git "$TARGET_DIR"
fi

echo "Done! Local 3D pill videos are now auto-detected by camera_director_mcp.py and cam137.py."
