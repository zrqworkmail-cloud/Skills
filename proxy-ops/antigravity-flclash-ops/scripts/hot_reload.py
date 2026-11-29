#!/usr/bin/env python3
"""
Zero-restart Mihomo hot-reload helper with JS syntax check and automatic rollback.

Environment variables:
  FLCLASH_DIR              Path to FlClash clash directory (containing config.yaml)
  FLCLASH_WIN_CONFIG_PATH  Optional Windows path string passed to PUT /configs?force=true
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import yaml


def infer_win_path(linux_path: Path) -> str:
    env_win = os.environ.get("FLCLASH_WIN_CONFIG_PATH", "").strip()
    if env_win:
        return env_win
    s = str(linux_path.resolve())
    if s.startswith("/mnt/") and len(s) > 6 and s[6] == "/":
        drive = s[5].upper()
        rest = s[7:].replace("/", "\\")
        return f"{drive}:\\{rest}"
    return s


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate JS (optional) and hot-reload Mihomo config without restart")
    ap.add_argument("--config", default="", help="Path to live config.yaml (default: $FLCLASH_DIR/config.yaml)")
    ap.add_argument("--js", default="", help="Optional override JS script to syntax-check with node --check")
    args = ap.parse_args()

    cfg_path = Path(args.config).expanduser() if args.config else Path(os.environ.get("FLCLASH_DIR", ".")).expanduser() / "config.yaml"
    if not cfg_path.exists():
        print(f"ERROR: config.yaml not found at {cfg_path}", file=sys.stderr)
        return 1

    if args.js:
        node = shutil.which("node")
        if not node:
            print("ERROR: node not found in PATH for JS syntax check", file=sys.stderr)
            return 1
        subprocess.run([node, "--check", str(Path(args.js).expanduser())], check=True)

    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    ec = str(cfg.get("external-controller") or "127.0.0.1:9090").strip()
    secret = str(cfg.get("secret") or "")
    headers = {"Content-Type": "application/json"}
    if secret:
        headers["Authorization"] = f"Bearer {secret}"

    win_cfg = infer_win_path(cfg_path)
    tmp_bak = Path(tempfile.gettempdir()) / "flclash_hot_reload_prev.yaml"
    shutil.copy2(cfg_path, tmp_bak)

    try:
        req = urllib.request.Request(
            f"http://{ec}/configs?force=true",
            data=json.dumps({"path": win_cfg}).encode("utf-8"),
            method="PUT",
            headers=headers,
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"HOT_RELOAD_OK: status={resp.status}")
            return 0
    except Exception as e:
        shutil.copy2(tmp_bak, cfg_path)
        print(f"HOT_RELOAD_FAILED (restored previous config.yaml): {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
