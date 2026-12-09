---
name: antigravity-flclash-ops
description: Diagnose and safely maintain FlClash / Clash Verge Rev (Mihomo Meta) on Windows + WSL2 Mirrored networking for AI coding agents (Antigravity/Codex), including TUN MTU fixes, SSE stability, sticky url-test selection (never fallback), geosite:cn + DoH split DNS, zero-restart hot-reload, passive 7-day monitoring, and read-only cross-agent knowledge sync.
---

# Antigravity + FlClash / Clash Verge Rev (Mihomo) Ops & Cross-Agent Sync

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
- **Sticky selection without IP flapping**: Never use `type: fallback` for AI/login traffic — `fallback` is **not** sticky: it returns the first alive member on every evaluation, so a recovered node #1 takes traffic back within one health-check cycle (verified in an isolated core: fail-back in 3 s at `interval: 5`). Convert **all** failover-style groups (native + country + city + AI) to **`type: url-test`** (`tolerance: 5000`, `interval: 60`, `timeout: 3000`, `max-failed-times: 2`, `lazy: true`). mihomo switches only when `currentDelay > bestDelay + tolerance`, so a healthy node is never displaced by a marginally faster one, and a failed one is replaced after `interval × max-failed-times` (60 s × 2 ≈ 2 min). Use `https://www.gstatic.com/generate_204` (`expected-status: "204"`) for periodic probes. **Name groups after the type** (`· 自动选择`, not `· 故障转移`): Clash Verge labels `url-test` as 自动选择 and `fallback` as 故障转移, and misnaming is the most common source of "I assumed it was failover" confusion. See [Group Semantics & Stickiness](references/failover-semantics.md).
- **True Gemini unlock & per-country / per-city grouping**: Never trust airport node names or naive `gemini.google.com/app == 200` checks (Google returns `HTTP 200` + ~930KB HTML even for geo-blocked/risk-flagged IPs). Run `scripts/probe_3in1.py` in an isolated temporary Mihomo core bound to the physical NIC (`PROBE_INTERFACE="<Physical NIC>"` to bypass live TUN) to verify:
  1. Real egress country & city (`ipinfo.io` / Cloudflare `loc=`)
  2. True Gemini web unlock: Google feature flag `"45631641":true` + supported 3-letter region `,2,1,200,"([A-Z]{2,3})"` (not `CHN`/`HKG`/`IRN`, no `google_abuse` / `429 sorry/index`) + clean `generativelanguage` API region
  3. ChatGPT (`auth.openai.com` + `wham/usage 401`) & Antigravity (`daily-cloudcode-pa 404` + `antigravity.google 200`)
  Then rename nodes from the measured evidence and build **city-level `url-test`** groups (never `fallback`), while preserving subscription-native functional groups:
  4. Label format `flag country city · originalName · [tags]`, backed by a city dictionary (extend it for newly observed cities such as 圣克拉拉 / 塔克维拉 / 荃湾 / 埃尔塞贡多). When the country display name itself contains a city term (`中国香港` contains `香港`), emit `flag + city` only — otherwise the classifier sees two candidate cities and silently falls back to `· 其他`.
  5. When rebuilding `proxy-groups`, keep native groups that rules reference (ChatGPT / Netflix / Telegram / 苹果服务 …), drop only all-node pools (`节点选择` / `自动选择` / `故障转移`), remap their node members to the renamed nodes and references to dropped groups to the main selector. Replacing `proxy-groups` wholesale silently destroys per-service routing.
- **Clash Verge Rev Global Override Script**: Enforce `ENFORCED_DNS` (encrypted DoH + `geosite:cn`) and explicit AI proxy rules (`antigravity.google`, `daily-cloudcode-pa.googleapis.com`, `googleapis.com`, `google.com`, `openai.com`, `chatgpt.com`, `challenges.cloudflare.com`, `turnstile.com`) before subscription rules, and strip any `safebrowsing.googleapis.com,DIRECT` rule so Rule Mode works identically to Global Mode.
- **Android FlClash Mobile Adaptation**: The same Mihomo override logic works 1:1 on Android FlClash (`scripts/flclash_mobile_template.js`) with two mobile adjustments: use standard single-arg `function main(config)` (matching subscriptions by main selector name, not `profileName`), disable `use-hosts` / `use-system-hosts` with battery-friendly `keep-alive-idle: 30` and `interval: 300` (`lazy: true`), and disable FlClash's built-in UI "Override DNS" toggle if you want the script's `ENFORCED_DNS` to take effect.
- **Cold-restart drift check**: GUI preferences (`shared_preferences.json`) may reset `find-process-mode` or `tun.mtu` after a cold OS/client restart. Verify with `scripts/monitor_net.py --once` and resync via `scripts/hot_reload.py` when needed.
- **Passive 7-day monitoring**: Schedule `scripts/monitor_net.py --once` every 30 minutes via cron (`*/30 * * * *`) with daily log rotation and 7-day retention (`chmod 600`). Monitor only—never auto-mutate configs.
- **Cross-agent shared knowledge base**: Schedule `scripts/sync_codex_history.py` via cron (`15 */2 * * *`) to mirror Codex sessions/summaries read-only with secret redaction, full-UUID filenames, and `newline=""` idempotent diff writes.

## Supporting References & Scripts

Load only what the current task requires:
- [Troubleshooting Root Causes (症状 → 根因 → 修法)](references/troubleshooting-root-causes.md)
- [Group Semantics & Stickiness (url-test / fallback / tolerance)](references/failover-semantics.md)
- [Cross-Agent Shared Knowledge Base Architecture](references/shared-knowledge-sync.md)
- `scripts/probe_3in1.py`: Isolated multi-subscription prober for real egress country + 3-in-1 AI (ChatGPT + Gemini + Antigravity).
- `scripts/monitor_net.py`: Read-only passive monitor (Mihomo runtime, node switches, SSE anomalies, 7-day log rotation).
- `scripts/hot_reload.py`: Syntax validation + `PUT /configs?force=true` zero-restart hot-reload with auto-rollback.
- `scripts/flclash_mobile_template.js`: Sanitized Android FlClash single-arg `main(config)` override template (encrypted DoH + `geosite:cn`, country/city sticky url-test selection, `CUSTOM_NOTES` annotation).
- `scripts/sync_codex_history.py`: Read-only, idempotent, secret-redacting Codex history sync.
