# FlClash / Mihomo 排障根因手册（症状 → 根因 → 修法）

本手册按「症状 → 根因 → 修法」整理 Windows 11 + WSL2（Mirrored 模式）+ FlClash（Mihomo Meta）在 AI 研发工作流中反复验证过的典型故障。

---

## 1. WSL2 下 `--noproxy '*'`（TUN）访问 HTTPS 超时，但 HTTP/80 与 `7890` 代理正常

- **症状**：在 WSL2 内执行 `curl --noproxy '*' http://example.com`（80 端口）几十毫秒返回，但访问任意 HTTPS 站点（包括国内网站）报 `rc=28`（TLS 握手超时）；同时显式走 `-x http://127.0.0.1:7890` 正常。
- **根因**：Mihomo TUN 虚拟网卡默认 `mtu: 9000`（镜像同步到 WSL2 虚拟网卡），大于宿主机物理网卡的 `mtu: 1500`；大尺寸 TLS ClientHello/ServerHello 分片包在物理链路上被丢弃（PMTU 黑洞）。
- **修法**：在覆写脚本与 `config.yaml` 的 `tun` 段显式固定 `mtu: 1500`、`stack: "mixed"`、`strict-route: false`，通过 `PUT /configs?force=true` 热重载。

---

## 2. Antigravity SSE 对话中途断流，日志成批出现 `: EOF` 与 `127.0.0.1:7890: connection reset by peer`

- **症状**：普通网页短请求偶发正常，但 `streamGenerateContent?alt=sse` 长连接频繁在半途中断，日志出现 `EOF` 或本地代理端口 `connection reset by peer`。
- **根因**：出口组全部或主要使用基于 UDP 的 `hysteria2` 节点；在校园网或严格防火墙环境下，UDP 会话表/QoS 周期性丢包导致上游隧道中断，Mihomo 向上游/本地复位 `7890` TCP 连接。
- **修法**：
  1. AI 长连接策略组设置 `exclude-type: "hysteria2"`，优先使用 TCP 系协议节点（VLESS / AnyTLS / VMess）；
  2. 显式开启 `keep-alive-idle: 15`、`keep-alive-interval: 15`（或 `30`）、`disable-keep-alive: false`、`tcp-concurrent: true`。

---

## 3. ChatGPT 登录无限循环或验证失败（Turnstile 失败 / `400` / `451`）

- **症状**：浏览器登录 ChatGPT 卡在人机验证或反复跳转；部分节点访问无 Cookie 端点返回 `451 {"message":"no_biscuit_no_service"}`。
- **根因**：
  1. **双出口 IP 分裂**：`chatgpt.com` 命中 AI 代理组，而 `challenges.cloudflare.com`、`turnstile.com`、`openaiapi-site.azureedge.net` 落入另一策略组，导致验证 Token 绑定 IP 与登录 IP 不一致；
  2. **IPv6 逐连接轮转**：部分机房节点每次连接随机更换 `/128` IPv6，同时 Turnstile 走 IPv4；
  3. **接口语义误判**：无 Cookie 请求 `chatgpt.com/backend-api/ps/plugins/featured` 返回 `451` 属未鉴权响应，需与 `auth.openai.com/log-in`（`200`）和 `wham/usage`（`401`）交叉区分。
- **修法**：
  1. 将 `openai.com`、`chatgpt.com`、`oaistatic.com`、`oaiusercontent.com`、`auth0.com`、`openaiapi-site.azureedge.net`、`challenges.cloudflare.com`、`turnstile.com` 打包进同一独立 AI 组；
  2. 设置 `ipv6: false`，剔除存在 IPv6 轮转或非解锁机房节点；
  3. 用 `https://chatgpt.com/cdn-cgi/trace` 与 `https://challenges.cloudflare.com/cdn-cgi/trace` 验证两者 `ip=` 与 `loc=` 完全一致。

---

## 4. `HTTP 400 FAILED_PRECONDITION: User location is not supported for the API use`

- **症状**：原本正常的账号突然报 `400 FAILED_PRECONDITION`，且监控显示无 `EOF` / `connection reset` / `TLS timeout`。
- **根因**：AI 策略组把「支持解锁的节点」和「普通数据中心节点」混在同一个自动池里；主节点波动切到普通机房 IP 后，被 Google API 网关按 IP 地理/机房信誉拦截。
- **修法**：通过被动监控核对报错前后的节点切换记录，将普通机房节点与合规稳定出口分组隔离；生产/企业场景可优先考虑基于 GCP 项目与计费区域鉴权的 Vertex AI。

---

## 5. 自动选择组切换过慢，或缩短周期后频繁更换 IP

- **症状**：节点超时卡住 10–15 分钟才切；把 `interval` 缩短后又出现主节点时好时坏、IP 反复来回跳动。
- **根因**：
  1. Mihomo 不会因单个业务请求超时立刻切节点，需等待 `interval` 定时测速连续失败 `max-failed-times` 次；最长切走时间 ≈ `interval × max-failed-times`，原配置 `interval: 900`（15 分钟）过长；
  2. **`type: fallback` 没有粘滞状态**——每次评估都取「顺序上第一个存活节点」，排第 1 的节点只要短暂恢复就会被立刻切回，形成“乒乓震荡”换 IP；
  3. 若同组混入跨国节点，故障时会悄悄漂移到其他国家。
- **修法**：把所有故障转移类分组统一改为 `url-test`，按单国家/单城市隔离成员，并让**组名与类型一致**（`· 自动选择`，不要写成 `· 故障转移`）：
  ```yaml
  type: url-test
  interval: 60      # 60 × 2 ≈ 2 分钟完成切换；移动端可用 300 换取省电
  tolerance: 5000
  timeout: 3000
  max-failed-times: 2
  lazy: true
  ```
  `tolerance: 5000` 下，当前活节点只要未真挂，即便其他节点恢复、或延迟差在 `5000ms` 内，都不会切换 IP。详见 [分组语义与粘性](failover-semantics.md)。

---

## 6. 国内 `.com` 新网站（如豆包）误走海外节点被阻断（`SSL_ERROR_SYSCALL`）

- **症状**：部分未写入机场老规则的国内 `.com` 网站在 TLS 握手阶段直接断开（`rc=35 SSL_ERROR_SYSCALL`），即使规则末尾有 `GEOIP,CN,DIRECT` 也没拦住。
- **根因**：`dns.nameserver` 默认全指向海外 DoH（`dns.google` / `cloudflare-dns.com`），而 `nameserver-policy` 只覆盖了 `+.cn`。海外 DoH 将国内大站解析成了海外 CDN IP，导致 `GEOIP,CN,DIRECT` 判定不命中，直接落入 `MATCH` 走海外代理。
- **修法**：启用 Mihomo 内置 `GEOSITE.dat`：
  1. `dns.nameserver-policy` 增加 `"geosite:cn": ["https://doh.pub/dns-query"]`；
  2. 规则列表在 `GEOIP,CN,DIRECT` 之前插入 `GEOSITE,cn,DIRECT`。

---

## 7. 已命中 `DIRECT` 的国内网站仍报 `SSL_ERROR_SYSCALL` / `502`（DNS 返回 `0.0.0.0`）

- **症状**：域名已命中 `DOMAIN-SUFFIX,cn,DIRECT`，但请求仍失败；查询 Mihomo `/dns/query` 发现 A 记录返回 `0.0.0.0`。
- **根因**：`direct-nameserver` 或 `nameserver-policy` 中并发配置了阿里 DoH（`https://dns.alidns.com/dns-query`）与腾讯 DoH（`https://doh.pub/dns-query`）；阿里 DNS 对特定域名返回黑洞地址 `0.0.0.0` 且响应更快抢答成功。
- **修法**：将 `direct-nameserver`、`proxy-server-nameserver` 及国内 `nameserver-policy` 切换为单一腾讯 DoH `["https://doh.pub/dns-query"]`，`default-nameserver` 将 `119.29.29.29` 置于首位。

---

## 8. 频繁重启代理客户端导致伴生桌面监控工具断连 & 冷重启配置漂移

- **症状**：每次改配置重启 FlClash 时，依赖本地 `127.0.0.1:9090` 控制器的伴生工具短暂失联；电脑重启后 `find-process-mode` 或 `tun.mtu` 偶发回退。
- **根因**：
  1. 直接强杀/重启客户端会中断控制器连接并丢失瞬时状态；
  2. FlClash GUI 偏好文件 `shared_preferences.json` 中的 `patchClashConfig` 可能在冷启动时覆盖脚本设置。
- **修法**：
  1. 完整保留原 `config.secret`，改用 `PUT http://127.0.0.1:9090/configs?force=true` 热重载实现**零重启生效**；
  2. 电脑或客户端自然冷重启后，通过被动监控核对 `tun_mtu` 与 `find_process_mode`，必要时跑一次热重载同步即可。

---

## 9. 节点标注了「Gemini 可用」，但连接后无法使用 Antigravity（或实际出口国家与名称不符）

- **症状**：部分带有 `Gemini` 标签的节点能打开 `gemini.google.com/app`，但 Antigravity 仍报 `400 FAILED_PRECONDITION` 或长连接断流；另有一些名称标注为“日本”或“临时节点”的节点，实际出口 IP 位于新加坡或印度。
- **根因**：
  1. `gemini.google.com/app`（消费级网页端）与 `daily-cloudcode-pa.googleapis.com`（Antigravity / Cloud Code Assist 后端 API）域名与风控策略不同，很多节点只解锁了网页端；
  2. 静态名单不会随上游 IP 信誉变化自动失效，且机场节点名称经常与实际落地国家不符。
- **修法**：
  1. 用 `scripts/probe_3in1.py` 在隔离临时内核中并发实测每个订阅所有节点的真实 `loc=`、ChatGPT（`auth.openai.com` + `wham/usage 401`）、Gemini（`app 200` + `generativelanguage` 非地区错误）与 Antigravity（`daily-cloudcode-pa 404` + `antigravity.google 200`）；
  2. 按实测国家严格单国分组，并为每个订阅单独生成「AI全通（ChatGPT+Gemini+Antigravity）」及分国家 AI 全通粘性组（TCP / 专用解锁节点优先）；
  3. 注意：FlClash 单订阅覆写模式一次只展示当前激活配置；如需同屏同时使用多订阅，应将其他订阅以 `proxy-providers` 聚合接入。

---

## 10. Clash Verge Rev 规则模式下 Antigravity 无法联网，但全局模式正常

- **症状**：切换为「全局模式」时 Antigravity 对话和登录均正常；切回「规则模式」后无法连接或报 TLS/超时错误。
- **根因**：
  1. 订阅自带的明文 UDP DNS 覆盖了客户端 DoH，导致海外域名在规则模式下被污染或走错链路；
  2. 订阅规则缺少 `antigravity.google` / `daily-cloudcode-pa.googleapis.com` / `googleapis.com` 等显式代理规则，或夹带了 `safebrowsing.googleapis.com,DIRECT`；
  3. 缺少 `GEOSITE,cn,DIRECT` 导致国内/海外分流边界混乱。
- **修法**：在 Clash Verge Rev 的全局扩展脚本（`profiles/Script.js`）中强制写入 `ENFORCED_DNS`（`doh.pub` + `geosite:cn` + Google/Cloudflare DoH），前置显式 Google/Antigravity/OpenAI/Turnstile 代理规则与常用直连规则，剥离 `safebrowsing.googleapis.com,DIRECT`，并在 `GEOIP,CN,DIRECT` 前插入 `GEOSITE,cn,DIRECT`。

---

## 11. `gemini.google.com/app` 返回 `HTTP 200`，但浏览器打开仍无法使用 Gemini（或临时探测全超时）

- **症状**：简单用 `curl -o /dev/null -w %{http_code} https://gemini.google.com/app` 测得 `200`，但实际打开 Gemini 被拒或被 Clash Verge 内置解锁测试判红；另外在宿主机 TUN 开启时运行独立探测内核，几乎所有节点超时。
- **根因**：
  1. **HTTP 200 假阳性**：Google 即使对送中（`CHN`）、受限区（`HKG`/`IRN`）或风控 IP，访问 `https://gemini.google.com/` 依然返回 `HTTP 200` 与约 930KB HTML；真正的解锁开关是页面内嵌的 **`"45631641":true`** 以及合法三位地区码 `,2,1,200,"([A-Z]{2,3})"`（且不跳转到 `google_abuse` 或 `429 sorry/index`）；
  2. **多出口漂移**：少数节点在两轮实测间于受限区（如 `IRN`）与可用区（如 `USA`）间切换，不能放入稳定组；
  3. **TUN 路由回环**：宿主机 TUN 处于开启状态时，独立探测内核默认发出的出站连接会被回环吸入现有 TUN。
- **修法**：
  1. 独立探测内核配置显式绑定宿主机物理网卡 `interface-name: "<Physical NIC>"`（如 Windows 下 `"以太网"`），彻底绕开活跃 TUN；
  2. 探测逻辑改为跟随跳转（`curl -L`）并同时校验 **`"45631641":true`**、合法三位地区码、无 `google_abuse`/`sorry/index`/`429`，建议两轮复核剔除出口漂移节点；
  3. 定时测速组的健康检查 URL 使用 `https://www.gstatic.com/generate_204`（`expected-status: "204"`），避免高频访问 `gemini.google.com` 反而触发 `google_abuse`。

---

## 12. 节点名与实际出口城市不符，且需要按「国家 + 城市」粘性自动选择

- **症状**：机场标注的地区常与真实出口不符（例如名称为日本/新加坡的节点实际出口在美国圣克拉拉、塔克维拉或印度金奈），且需要按国家或具体城市固定出口并避免恢复回切。
- **根因**：订阅标签由机场自行维护，可能长期不更新；部分机场大量节点共用同一批中转网关，导致数十个节点出口落在同一城市。实测某订阅 63 个有地区标注的节点中 20 个（32%）标注错误，而另两家订阅为 0 错误——**必须逐订阅实测，不能按机场整体推断**。
- **修法**：
  1. 起一个**隔离内核实例**（独立 `-d` 目录 + 独立端口 + 独立 `external-controller`），不触碰线上 7890/TUN；先并发 `GET /proxies/{name}/delay` 探活，再逐个 `PUT /proxies/TEST` 切换并请求 `ip-api.com/json?lang=zh-CN`，抽样用 `ipinfo.io` / `ip.sb` 交叉验证。
  2. 标签统一为 `国旗 国家 城市 · 原节点名 · [能力标记]`，并维护城市字典（新城市如 圣克拉拉 / 塔克维拉 / 荃湾 / 埃尔塞贡多 / 博阿努瓦 / 兰河畔林堡 / 仁川 / 班加罗尔 需补录）。
  3. **解析陷阱**：当国名本身包含城市词（`中国香港` 含 `香港`）时，标签只写「国旗 + 城市」（`🇭🇰 荃湾`），否则分类器会同时命中两个城市而回落到「其他」。
  4. 生成**按城市的 `url-test` 组**（`tolerance: 5000`, `interval: 60`, `max-failed-times: 2`, `lazy: true`），组名用 `· 自动选择`；不要用 `fallback`，也不要命名为「故障转移」。详见 [分组语义与粘性](failover-semantics.md)。
  5. 重建 `proxy-groups` 时**保留订阅原生功能组**（ChatGPT / Netflix / Telegram / 苹果服务 / 哔哩哔哩 …）：先解析规则目标集合，只丢弃「成员覆盖全部节点」的节点池，再把保留组的节点成员重映射到新标签、把指向已丢弃组的引用改到主选择器。整体替换会静默摧毁按服务分流能力。
  6. 订阅每 24 小时自动更新，新节点没有实测数据会落入「未识别 / 其他」组，需定期重跑实测并刷新归属表。
