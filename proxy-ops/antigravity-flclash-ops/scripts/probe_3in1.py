#!/usr/bin/env python3
"""
Isolated multi-subscription node prober for:
  1. Real measured egress country (Cloudflare trace loc=)
  2. 3-in-1 AI reachability: ChatGPT + Gemini API + Antigravity

Runs a temporary isolated Mihomo binary on ephemeral loopback ports (23100+)
with TUN disabled, causing ZERO interruption to the live FlClash instance.

Environment variables:
  FLCLASH_DIR      Path to FlClash clash directory containing profiles/*.yaml
  MIHOMO_PROBE_BIN Path to standalone mihomo / mihomo-probe binary (or in PATH)
  FLCLASH_OPS_DIR  Persistent ops directory for output JSON (default: ~/.local/share/flclash-ops)
  PROBE_WORKERS    Concurrent probe threads (default: 24)
  PROBE_INTERFACE  Optional physical NIC name (e.g. "以太网" / "eth0") to bypass active TUN
  PROBE_CITY       Set to "1" to also query real exit city via ipinfo.io for unlocked nodes
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

UNSUPPORTED_LOCS = {"CN", "HK", "MO", "RU", "BY", "IR", "KP", "SY", "CU", "VE", ""}
UNSUPPORTED_GEM_REGIONS = {"CHN", "HKG", "MAC", "RUS", "BLR", "IRN", "PRK", "SYR", "CUB", ""}
INFO_RE = re.compile(r"剩余流量|套餐到期|官网|电报|防失联|最新修改|节点全红|过期|重置|距离|邀请|教程|traffic|expire", re.I)


def infer_win_path(path: Path) -> str:
    s = str(path.resolve())
    if s.startswith("/mnt/") and len(s) > 6 and s[6] == "/":
        return f"{s[5].upper()}:\\{s[7:].replace('/', '\\')}"
    return s


def curl_req(port: int, url: str, timeout: int = 6, include_body: bool = False) -> tuple[int, float, str]:
    cmd = ["curl", "-sS", "-m", str(timeout), "-x", f"http://127.0.0.1:{port}"]
    if include_body:
        cmd += ["-w", "\n__CODE__%{http_code}__TIME__%{time_total}", url]
    else:
        cmd += ["-o", "/dev/null", "-w", "__CODE__%{http_code}__TIME__%{time_total}", url]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        return 0, 9.9, ""
    m = re.search(r"__CODE__(\d+)__TIME__([0-9.]+)$", p.stdout)
    if not m:
        return 0, 9.9, p.stdout
    body = p.stdout[: m.start()].strip() if include_body else ""
    return int(m.group(1)), float(m.group(2)), body


def probe_one(item: tuple[str, str, str, dict, int]) -> dict:
    sub_label, orig_name, _, p_dict, port = item
    ptype = str(p_dict.get("type") or "")

    # 1. Real egress country via Cloudflare trace
    code, t_cf, body = curl_req(port, "https://www.cloudflare.com/cdn-cgi/trace", timeout=5, include_body=True)
    if code != 200:
        return {
            "sub": sub_label,
            "name": orig_name,
            "type": ptype,
            "alive": False,
            "loc": "",
            "chatgpt": False,
            "gemini": False,
            "antigravity": False,
        }
    loc_m = re.search(r"^loc=([A-Z]{2})", body, re.M)
    loc = loc_m.group(1) if loc_m else ""
    res = {
        "sub": sub_label,
        "name": orig_name,
        "type": ptype,
        "alive": True,
        "loc": loc,
        "t_cf": round(t_cf, 2),
        "chatgpt": False,
        "gemini": False,
        "antigravity": False,
        "detail": {},
    }
    if loc in UNSUPPORTED_LOCS:
        res["detail"]["skip"] = f"unsupported_loc:{loc}"
        return res

    # 2. True Gemini Web unlock ("45631641":true + supported 3-letter region + no abuse/429) + Gemini API region check
    p_gem = subprocess.run(
        [
            "curl", "-sS", "-L", "-m", "10", "-x", f"http://127.0.0.1:{port}",
            "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "-w", "\n__M__%{http_code}|%{url_effective}|%{size_download}",
            "https://gemini.google.com/",
        ],
        capture_output=True, text=True,
    )
    g_body, _, g_meta = p_gem.stdout.rpartition("\n__M__")
    g_parts = g_meta.strip().split("|")
    c_gem = int(g_parts[0]) if g_parts and g_parts[0].isdigit() else 0
    g_url = g_parts[1] if len(g_parts) > 1 else ""
    g_sz = int(g_parts[2]) if len(g_parts) > 2 and g_parts[2].isdigit() else 0
    m_flag = re.search(r'45631641\\?"\s*:\s*(true|false)', g_body)
    gem_flag = m_flag.group(1) if m_flag else "missing"
    m_reg = re.search(r',2,1,200,"([A-Z]{2,3})"', g_body)
    gem_reg = m_reg.group(1) if m_reg else ""
    gem_web_ok = (
        c_gem == 200
        and g_sz > 200000
        and gem_flag == "true"
        and gem_reg not in UNSUPPORTED_GEM_REGIONS
        and "google_abuse" not in g_url
        and "sorry/index" not in g_url
        and "/faq" not in g_url
    )
    c_gl, _, b_gl = curl_req(
        port,
        "https://generativelanguage.googleapis.com/v1beta/models?key=AIzaSyDummyKeyForRegionCheckOnly12345",
        timeout=6,
        include_body=True,
    )
    gl_ok = (
        c_gl == 400
        and "API key not valid" in b_gl
        and "User location is not supported" not in b_gl
        and "FAILED_PRECONDITION" not in b_gl
    )
    res["gemini"] = gem_web_ok and gl_ok
    res["gemini_region"] = gem_reg
    res["gemini_flag"] = gem_flag
    res["detail"]["gem"] = f"web={c_gem}/{gem_flag}/{gem_reg or '?'},gl={c_gl}/{'ok' if gl_ok else 'no'}"
    if gem_web_ok and os.environ.get("PROBE_CITY") == "1":
        c_ip, _, b_ip = curl_req(port, "https://ipinfo.io/json", timeout=6, include_body=True)
        if c_ip == 200 and b_ip.startswith("{"):
            try:
                j_ip = json.loads(b_ip)
                res["city"] = j_ip.get("city", "")
                res["region_name"] = j_ip.get("region", "")
            except Exception:
                pass

    # 3. ChatGPT login + API reachability (401 Unauthorized proves past WAF & geo check)
    c_oai, _, _ = curl_req(port, "https://auth.openai.com/log-in", timeout=6)
    c_wham, _, b_wham = curl_req(port, "https://chatgpt.com/backend-api/wham/usage", timeout=6, include_body=True)
    res["chatgpt"] = c_oai == 200 and c_wham == 401 and "Unauthorized" in b_wham
    res["detail"]["cgpt"] = f"login={c_oai},wham={c_wham}"

    # 4. Antigravity backend TLS/H2 + web reachability + clean Google API region
    c_cc, t_cc, _ = curl_req(port, "https://daily-cloudcode-pa.googleapis.com/", timeout=6)
    c_ag, _, _ = curl_req(port, "https://antigravity.google/", timeout=6)
    res["antigravity"] = c_cc == 404 and c_ag == 200 and gl_ok and t_cc < 4.5
    res["detail"]["ag"] = f"cc={c_cc}({round(t_cc, 2)}s),web={c_ag}"
    return res


def main() -> int:
    clash_dir = Path(os.environ.get("FLCLASH_DIR", ".")).expanduser()
    profiles_dir = clash_dir / "profiles"
    if not profiles_dir.is_dir():
        print(f"ERROR: profiles directory not found at {profiles_dir}", file=sys.stderr)
        return 1

    mihomo_bin = os.environ.get("MIHOMO_PROBE_BIN", "").strip() or shutil.which("mihomo") or ""
    if not mihomo_bin or not Path(mihomo_bin).exists():
        print("ERROR: set MIHOMO_PROBE_BIN or install mihomo in PATH", file=sys.stderr)
        return 1

    all_items: list[tuple[str, str, str, dict, int]] = []
    base_port = 23100
    for pfile in sorted(profiles_dir.glob("*.yaml")):
        sub_label = pfile.stem
        data = yaml.safe_load(pfile.read_text(encoding="utf-8", errors="replace")) or {}
        for idx, p in enumerate(data.get("proxies") or []):
            orig_name = str(p.get("name") or "")
            if not orig_name or INFO_RE.search(orig_name):
                continue
            probe_name = f"p_{sub_label}_{idx}"
            p_copy = dict(p)
            p_copy["name"] = probe_name
            all_items.append((sub_label, orig_name, probe_name, p_copy, base_port + len(all_items)))

    if not all_items:
        print("No proxies found under profiles/*.yaml", file=sys.stderr)
        return 1

    tmp_dir = Path(tempfile.mkdtemp(prefix="flclash-3in1-probe-"))
    cfg_path = tmp_dir / "probe_config.yaml"
    probe_cfg = {
        "log-level": "silent",
        "allow-lan": False,
        "mode": "rule",
        "ipv6": False,
        "dns": {"enable": True, "enhanced-mode": "redir-host", "nameserver": ["https://doh.pub/dns-query"]},
        "listeners": [
            {"name": f"in_{i}", "type": "http", "port": port, "listen": "127.0.0.1", "proxy": probe_name}
            for i, (_, _, probe_name, _, port) in enumerate(all_items)
        ],
        "proxies": [p for _, _, _, p, _ in all_items],
        "rules": ["MATCH,DIRECT"],
    }
    cfg_path.write_text(yaml.safe_dump(probe_cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")

    is_win_exe = mihomo_bin.lower().endswith(".exe")
    dir_arg = infer_win_path(tmp_dir) if is_win_exe else str(tmp_dir)
    cfg_arg = infer_win_path(cfg_path) if is_win_exe else str(cfg_path)
    proc = subprocess.Popen([mihomo_bin, "-d", dir_arg, "-f", cfg_arg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.5)

    workers = int(os.environ.get("PROBE_WORKERS", "24"))
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(probe_one, all_items))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(tmp_dir, ignore_errors=True)

    ops_dir = Path(os.environ.get("FLCLASH_OPS_DIR", Path.home() / ".local/share/flclash-ops")).expanduser()
    logs_dir = ops_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(logs_dir, 0o700)
    out_json = logs_dir / "probe_3in1_results.json"
    out_json.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(out_json, 0o600)

    subs = sorted({r["sub"] for r in results})
    for sub in subs:
        srows = [r for r in results if r["sub"] == sub]
        alive = [r for r in srows if r["alive"]]
        all3 = [r for r in alive if r["chatgpt"] and r["gemini"] and r["antigravity"]]
        by_loc: dict[str, int] = {}
        for r in alive:
            by_loc[r["loc"] or "UNK"] = by_loc.get(r["loc"] or "UNK", 0) + 1
        print(f"[{sub}] total={len(srows)} alive={len(alive)} 3in1_AI={len(all3)} countries={by_loc}")
    print(f"SAVED: {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
