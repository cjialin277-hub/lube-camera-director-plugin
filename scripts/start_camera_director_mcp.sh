#!/usr/bin/env zsh
set -euo pipefail

# Strict stdio hygiene: NEVER write to stdout before exec'ing the MCP server.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
export NO_PROXY="localhost,127.0.0.1,::1"
export no_proxy="localhost,127.0.0.1,::1"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PLUGIN_ROOT="${CAMERA_DIRECTOR_PLUGIN_ROOT:-$(cd "$SCRIPT_DIR/.." && pwd)}"
DATA_DIR="${CAMERA_DIRECTOR_PLUGIN_DATA:-$HOME/.camera-director}"
VENV_DIR="$DATA_DIR/venv"
BOOT_LOG="$DATA_DIR/bootstrap.log"

mkdir -p "$DATA_DIR"

# Pick an existing Python with `mcp` installed if available; otherwise bootstrap an isolated venv.
PY_BIN=""
for cand in \
  "$VENV_DIR/bin/python" \
  "$HOME/flowboard/agent/.venv/bin/python" \
  "$(command -v python3.12 2>/dev/null || true)" \
  "$(command -v python3.11 2>/dev/null || true)" \
  "$(command -v python3.10 2>/dev/null || true)" \
  "$(command -v python3 2>/dev/null || true)"; do
  if [[ -n "$cand" && -x "$cand" ]] && "$cand" -c "import mcp" >/dev/null 2>&1; then
    PY_BIN="$cand"
    break
  fi
done

if [[ -z "$PY_BIN" ]]; then
  {
    echo "[$(date)] Bootstrapping isolated MCP venv at $VENV_DIR ..."
    if command -v uv >/dev/null 2>&1; then
      uv venv --python 3.12 "$VENV_DIR"
      uv pip install --python "$VENV_DIR/bin/python" "mcp>=1.2.0"
    else
      BASE_PY=""
      for p in python3.12 python3.13 python3.11 python3.10 python3; do
        if command -v "$p" >/dev/null 2>&1; then
          ok=$("$p" -c 'import sys; print(1 if sys.version_info >= (3, 10) else 0)' 2>/dev/null || echo 0)
          if [[ "$ok" == "1" ]]; then
            BASE_PY="$(command -v "$p")"
            break
          fi
        fi
      done
      if [[ -z "$BASE_PY" ]]; then
        echo "ERROR: Python >= 3.10 is required to run camera_director_mcp.py"
        exit 1
      fi
      "$BASE_PY" -m venv "$VENV_DIR"
      "$VENV_DIR/bin/pip" install --upgrade pip
      "$VENV_DIR/bin/pip" install "mcp>=1.2.0"
    fi
    echo "[$(date)] MCP venv ready."
  } >>"$BOOT_LOG" 2>&1
  PY_BIN="$VENV_DIR/bin/python"
fi

export PYTHONPATH="$SCRIPT_DIR${PYTHONPATH:+:$PYTHONPATH}"
exec "$PY_BIN" "$SCRIPT_DIR/camera_director_mcp.py"
