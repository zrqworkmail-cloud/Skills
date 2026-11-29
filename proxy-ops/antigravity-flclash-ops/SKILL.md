---
name: antigravity-flclash-ops
description: Diagnose and safely maintain FlClash (Mihomo Meta) on Windows + WSL2 Mirrored networking for AI coding agents (Antigravity/Codex), including TUN MTU fixes, SSE stability, sticky url-test selection, geosite:cn + DoH split DNS, zero-restart hot-reload, passive 7-day monitoring, and read-only cross-agent knowledge sync.
---

# Antigravity + FlClash (Mihomo) Ops & Cross-Agent Sync

Use this skill whenever diagnosing proxy/TUN connectivity, SSE streaming drops, ChatGPT/Gemini regional or Turnstile failures, domestic site misrouting, failover IP flapping, or maintaining a shared Codex ↔ Antigravity knowledge base on Windows + WSL2 (`networkingMode=Mirrored`).

## Non-Negotiable Safety Invariants

1. **Read-only diagnosis first**: Never modify proxy scripts, `config.yaml`, or `.wslconfig` until the root cause is verified with live Mihomo API, DNS query, and curl/log evidence.
2. **Never disrupt live workloads**: Do not restart WSL2, kill background training/monitoring jobs, or modify companion desktop apps.
3. **Backup before every edit**: Take a timestamped snapshot (`chmod 700` dirs, `chmod 600` files) into an independent persistent ops directory (`$FLCLASH_OPS_DIR`, never an ephemeral scratch folder).
4. **Zero-restart hot-reload**: Validate JS with `node --check`, then reload Mihomo via `PUT http://127.0.0.1:9090/configs?force=true` instead of killing/restarting the GUI client (which interrupts local controller consumers).
5. **No secrets anywhere**: Never print, log, or commit subscription URLs, tokens, or Mihomo `config.secret`.

## Four-Dimension Diagnostic Framework

Always separate failures into four distinct layers before changing any routing rule:

1. **Basic Connectivity & MTU**: Compare `curl -x http://127.0.0.1:7890` (system proxy) vs `curl --noproxy '*'` (TUN). If HTTP/80 works while HTTPS/443 times out (`rc=28`) on WSL2 TUN, check `tun.mtu` (must match physical NIC `1500`, not default `9000`).
2. **Long-Connection / SSE Stability**: Inspect agent logs (`streamGenerateContent?alt=sse`) for `: EOF`, `connection reset by peer`, or `i/o timeout`. On campus/strict networks, UDP-based `hysteria2` tunnels frequently suffer QoS state drops; route long-lived AI streams over TCP protocols (`VLESS` / `AnyTLS` / `VMess`) with explicit `keep-alive-idle` / `keep-alive-interval`.
3. **Server / Auth Status vs Network Error**: Distinguish expected unauthenticated responses (`401 Unauthorized`, `404`, `451 no_biscuit_no_service` on cookie-gated endpoints) and upstream capacity (`429`, `503`) from proxy transport errors.
4. **Region & Anti-Bot Consistency**: Verify `https://chatgpt.com/cdn-cgi/trace` and `https://challenges.cloudflare.com/cdn-cgi/trace` exit from the **exact same IPv4** in a supported region. Bundle Auth0/Turnstile/Cloudflare challenge domains with OpenAI, disable `ipv6` if nodes rotate per-connection IPv6, and exclude non-unlock datacenter nodes from AI pools.

## Standard Operating Procedures

- **Domestic sites misrouted or blocked**: Query Mihomo `/dns/query?name=<domain>&type=A`. Enable `geosite:cn` in `dns.nameserver-policy` and insert `GEOSITE,cn,DIRECT` immediately before `GEOIP,CN,DIRECT`. If a domestic DoH provider (e.g. AliDNS) returns `0.0.0.0` for specific domains, switch `direct-nameserver` and domestic policy DoH to Tencent DNSPod (`https://doh.pub/dns-query`).
- **Sticky selection without IP flapping**: Do **not** use `type: fallback` with short intervals for AI/login traffic—`fallback` automatically failbacks to the #1 node whenever it briefly recovers, causing IP ping-pong. Convert **all** failover groups (native + regional + AI) to **sticky `type: url-test`** (`tolerance: 5000`, `interval: 240`, `timeout: 3000`, `max-failed-times: 2`, `lazy: true`) and keep regional pools strictly single-country.
- **Per-subscription measured-country & 3-in-1 AI grouping**: Never trust airport node names or `gemini.google.com/app`-only tags (nodes named Japan may exit in Singapore, temporary nodes may exit in India, and web-only Gemini unlock does not guarantee `daily-cloudcode-pa.googleapis.com` Antigravity support). Run `scripts/probe_3in1.py` in an isolated temporary Mihomo core to measure actual Cloudflare `loc=` plus ChatGPT + Gemini API + Antigravity reachability, then generate per-subscription groups:
  - `<subName> · AI全通（ChatGPT+Gemini+Antigravity）` (sticky `url-test`, TCP/unlock nodes prioritized)
  - `<subName> · AI全通 · <Country>` (single-country 3-in-1 AI sticky groups)
  - `<subName> · AI全通（手动）` (manual selector)
  - `<subName> · 按国家分组` + `<subName> · <Country>故障转移` (strict single-country sticky groups)
- **Cold-restart drift check**: GUI preferences (`shared_preferences.json`) may reset `find-process-mode` or `tun.mtu` after a cold OS/client restart. Verify with `scripts/monitor_net.py --once` and resync via `scripts/hot_reload.py` when needed.
- **Passive 7-day monitoring**: Schedule `scripts/monitor_net.py --once` every 30 minutes via cron (`*/30 * * * *`) with daily log rotation and 7-day retention (`chmod 600`). Monitor only—never auto-mutate configs.
- **Cross-agent shared knowledge base**: Schedule `scripts/sync_codex_history.py` via cron (`15 */2 * * *`) to mirror Codex sessions/summaries read-only with secret redaction, full-UUID filenames, and `newline=""` idempotent diff writes.

## Supporting References & Scripts

Load only what the current task requires:
- [Troubleshooting Root Causes (症状 → 根因 → 修法)](references/troubleshooting-root-causes.md)
- [Cross-Agent Shared Knowledge Base Architecture](references/shared-knowledge-sync.md)
- `scripts/probe_3in1.py`: Isolated multi-subscription prober for real egress country + 3-in-1 AI (ChatGPT + Gemini + Antigravity).
- `scripts/monitor_net.py`: Read-only passive monitor (Mihomo runtime, node switches, SSE anomalies, 7-day log rotation).
- `scripts/hot_reload.py`: Syntax validation + `PUT /configs?force=true` zero-restart hot-reload with auto-rollback.
- `scripts/sync_codex_history.py`: Read-only, idempotent, secret-redacting Codex history sync.
