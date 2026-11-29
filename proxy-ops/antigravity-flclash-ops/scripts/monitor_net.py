#!/usr/bin/env python3
"""
Passive FlClash (Mihomo) + AI Agent network & stability monitor.

Strictly read-only toward proxy configs and processes:
- NEVER modifies config.yaml or calls PUT /configs
- NEVER restarts processes
- NEVER prints or persists secrets or subscription URLs
- Daily log rotation with 7-day retention (chmod 600)

Environment variables (all optional):
  FLCLASH_DIR      Path to FlClash clash directory containing config.yaml
  FLCLASH_OPS_DIR  Persistent ops directory (default: ~/.local/share/flclash-ops)
  ANTIGRAVITY_LOG  Optional path to Antigravity language_server.log
  TRACKED_GROUPS   Optional comma-separated Mihomo proxy group names to track
  RETENTION_DAYS   Log retention days (default: 7)
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

OPS_DIR = Path(os.environ.get("FLCLASH_OPS_DIR", Path.home() / ".local/share/flclash-ops")).expanduser()
LOGS_DIR = OPS_DIR / "logs"
STATE_PATH = LOGS_DIR / "monitor_state.json"
LOG_SYMLINK_PATH = LOGS_DIR / "net_monitor.jsonl"
RETENTION_DAYS = int(os.environ.get("RETENTION_DAYS", "7"))
DAILY_LOG_RE = re.compile(r"^net_monitor-(\d{4}-\d{2}-\d{2})\.jsonl$")

SSE_RE = re.compile(r"streamGenerateContent\?alt=sse")
ANOMALY_PATTERNS = {
    "eof": re.compile(r":\s*EOF\b|unexpected EOF"),
    "connection_reset": re.compile(r"connection reset by peer", re.I),
    "tls_timeout": re.compile(r"TLS handshake timeout|i/o timeout", re.I),
    "http_503": re.compile(r"(?:status|HTTP|code)[=:\s]+503\b|503 Service Unavailable|Model unavailable", re.I),
    "http_429": re.compile(r"(?:status|HTTP|code)[=:\s]+429\b|RESOURCE_EXHAUSTED", re.I),
    "region_precondition": re.compile(r"FAILED_PRECONDITION|User location is not supported", re.I),
}


def resolve_clash_cfg() -> Path:
    env_dir = os.environ.get("FLCLASH_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser() / "config.yaml"
    candidates = [
        Path.home() / ".config/flclash/config.yaml",
        Path.cwd() / "config.yaml",
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


def ensure_secure_dirs() -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(LOGS_DIR, 0o700)


def load_state() -> dict:
    if not STATE_PATH.exists():
        return {}
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_state(state: dict) -> None:
    tmp_path = STATE_PATH.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(tmp_path, 0o600)
    os.replace(tmp_path, STATE_PATH)
    os.chmod(STATE_PATH, 0o600)


def read_controller_auth(cfg_path: Path) -> tuple[str, str]:
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    ec = str(cfg.get("external-controller") or "127.0.0.1:9090").strip()
    secret = str(cfg.get("secret") or "")
    return ec, secret


def query_mihomo(ec: str, secret: str, tracked_groups: list[str]) -> dict:
    headers = {"Authorization": f"Bearer {secret}"} if secret else {}
    out: dict = {"reachable": False, "groups": {}, "runtime": {}}
    try:
        for ep in ("/proxies", "/configs"):
            req = urllib.request.Request(f"http://{ec}{ep}", headers=headers)
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if ep == "/proxies":
                proxies = data.get("proxies") or {}
                targets = tracked_groups or [
                    name for name, info in proxies.items()
                    if info.get("type") in ("Selector", "URLTest", "Fallback") and name != "GLOBAL"
                ]
                for g in targets:
                    if g in proxies:
                        out["groups"][g] = (proxies.get(g) or {}).get("now")
            else:
                tun = data.get("tun") or {}
                out["runtime"] = {
                    "mode": data.get("mode"),
                    "find_process_mode": data.get("find-process-mode"),
                    "ipv6": data.get("ipv6"),
                    "tun_enable": tun.get("enable"),
                    "tun_stack": tun.get("stack"),
                    "tun_mtu": tun.get("mtu"),
                }
        out["reachable"] = True
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as e:
        out["error"] = f"{type(e).__name__}: {str(e)[:120]}"
    return out


def scan_agent_log(log_path_str: str, prev_offset: int | None) -> tuple[dict, int]:
    result = {
        "sse_calls": 0,
        "anomalies": {k: 0 for k in ANOMALY_PATTERNS},
        "scanned_bytes": 0,
    }
    if not log_path_str:
        result["skipped"] = "ANTIGRAVITY_LOG not set"
        return result, 0
    log_path = Path(log_path_str).expanduser()
    if not log_path.exists():
        result["missing"] = True
        return result, 0

    size = log_path.stat().st_size
    if prev_offset is None:
        start_offset = max(0, size - 512 * 1024)
    elif prev_offset > size:
        start_offset = 0
    else:
        start_offset = prev_offset

    with log_path.open("rb") as f:
        f.seek(start_offset)
        raw = f.read()
        new_offset = f.tell()

    result["scanned_bytes"] = len(raw)
    text = raw.decode("utf-8", errors="ignore")
    if prev_offset is None and start_offset > 0 and "\n" in text:
        text = text.split("\n", 1)[1]

    for line in text.splitlines():
        if SSE_RE.search(line):
            result["sse_calls"] += 1
        for key, pat in ANOMALY_PATTERNS.items():
            if pat.search(line):
                result["anomalies"][key] += 1
    return result, new_offset


def rotate_and_prune_logs(today: date) -> Path:
    target = LOGS_DIR / f"net_monitor-{today.isoformat()}.jsonl"
    target_name = target.name

    if LOG_SYMLINK_PATH.exists() and not LOG_SYMLINK_PATH.is_symlink():
        legacy = LOG_SYMLINK_PATH.read_text(encoding="utf-8")
        if legacy:
            with target.open("a", encoding="utf-8") as out:
                out.write(legacy)
            os.chmod(target, 0o600)
        LOG_SYMLINK_PATH.unlink()

    if LOG_SYMLINK_PATH.is_symlink() or LOG_SYMLINK_PATH.exists():
        if not LOG_SYMLINK_PATH.is_symlink() or os.readlink(LOG_SYMLINK_PATH) != target_name:
            LOG_SYMLINK_PATH.unlink()
            os.symlink(target_name, LOG_SYMLINK_PATH)
    else:
        os.symlink(target_name, LOG_SYMLINK_PATH)

    for entry in LOGS_DIR.iterdir():
        m = DAILY_LOG_RE.match(entry.name)
        if not m:
            continue
        try:
            fdate = date.fromisoformat(m.group(1))
        except ValueError:
            continue
        if (today - fdate).days >= RETENTION_DAYS:
            entry.unlink()
    return target


def run_once() -> dict:
    ensure_secure_dirs()
    now_local = datetime.now(timezone.utc).astimezone()
    log_path = rotate_and_prune_logs(now_local.date())
    state = load_state()

    cfg_path = resolve_clash_cfg()
    ec, secret = read_controller_auth(cfg_path)
    tracked = [g.strip() for g in os.environ.get("TRACKED_GROUPS", "").split(",") if g.strip()]
    mihomo = query_mihomo(ec, secret, tracked)

    prev_groups = state.get("groups") or {}
    node_switches = []
    if mihomo.get("reachable"):
        for g, curr_node in mihomo["groups"].items():
            prev_node = prev_groups.get(g)
            if prev_node is not None and curr_node != prev_node:
                node_switches.append({"group": g, "from": prev_node, "to": curr_node})

    ag_scan, new_offset = scan_agent_log(os.environ.get("ANTIGRAVITY_LOG", ""), state.get("ls_log_offset"))

    record = {
        "ts": now_local.isoformat(timespec="seconds"),
        "mihomo": mihomo,
        "node_switches": node_switches,
        "agent_log": ag_scan,
    }
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    os.chmod(log_path, 0o600)

    if mihomo.get("reachable"):
        state["groups"] = mihomo["groups"]
    state["ls_log_offset"] = new_offset
    state["last_run"] = record["ts"]
    save_state(state)
    return record


def print_summary(limit: int = 10) -> int:
    daily_files = sorted(glob.glob(str(LOGS_DIR / "net_monitor-*.jsonl")))
    if not daily_files:
        print("No monitor logs yet. Run with --once first.")
        return 0
    records = []
    for fp in daily_files:
        with open(fp, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))

    totals = {k: 0 for k in ANOMALY_PATTERNS}
    total_sse = 0
    switches = []
    for r in records:
        ag = r.get("agent_log") or {}
        total_sse += ag.get("sse_calls", 0)
        for k, v in (ag.get("anomalies") or {}).items():
            totals[k] = totals.get(k, 0) + v
        for sw in r.get("node_switches") or []:
            switches.append((r.get("ts"), sw))

    print(f"=== FlClash Monitor Summary (days={len(daily_files)}, retention={RETENTION_DAYS}d, records={len(records)}) ===")
    print(f"Total SSE calls observed : {total_sse}")
    print(f"Total anomaly counts     : {totals}")
    print(f"Total node switches      : {len(switches)}")
    if records:
        latest = records[-1]
        print(f"Latest snapshot ({latest.get('ts')}):")
        print(f"  runtime : {latest.get('mihomo', {}).get('runtime')}")
    if switches:
        print("Recent node switches:")
        for ts, sw in switches[-limit:]:
            print(f"  [{ts}] {sw['group']}: {sw['from']} -> {sw['to']}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Passive read-only FlClash/Mihomo network monitor")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--once", action="store_true", help="Collect one snapshot (default)")
    g.add_argument("--summary", action="store_true", help="Summarize retained logs")
    args = ap.parse_args()
    if args.summary:
        return print_summary()
    print(json.dumps(run_once(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
