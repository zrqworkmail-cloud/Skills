# antigravity-flclash-ops

Windows 11 + WSL2（`networkingMode=Mirrored`）与 **Android 手机端 FlClash** 下，基于 **FlClash / Clash Verge Rev (Mihomo Meta)** 的代理稳定性排障、零重启热更新、`geosite:cn` 国内分流、真·Gemini 解锁探测、国家/城市粘性自动选择（url-test + tolerance，非 fallback）与 **Codex ↔ Antigravity 跨 Agent 共享知识库** 运维技能包。

## 安装

将本目录拷贝到对应 Agent 的用户级技能目录（保持目录名一致）：

```bash
cp -r proxy-ops/antigravity-flclash-ops "$AGENT_USER_SKILLS_DIR/antigravity-flclash-ops"
```

## 运行时依赖与环境变量

所有脚本均不写死本机绝对路径，通过环境变量或相对回退路径配置：

| 变量名 | 默认值 | 说明 |
|---|---|---|
| `FLCLASH_DIR` | 自动探测或当前工作目录 | FlClash 配置目录（含 `config.yaml`、`scripts/`） |
| `FLCLASH_WIN_CONFIG_PATH` | 由 `FLCLASH_DIR` 自动推导 | 传给 Mihomo `PUT /configs?force=true` 的 Windows 路径 |
| `FLCLASH_OPS_DIR` | `~/.local/share/flclash-ops` | 独立持久化运维目录（存放 `logs/`、`backups/`，避免依赖临时 scratch 目录） |
| `MIHOMO_PROBE_BIN` | 自动探测 `PATH` 中 `mihomo` | `scripts/probe_3in1.py` 使用的隔离探测内核二进制路径（不干扰线上 FlClash） |
| `ANTIGRAVITY_LOG` | 空（跳过日志扫描） | Antigravity `language_server.log` 路径（用于统计真实 SSE 与网络异常） |
| `CODEX_HOMES` | `~/.codex` | 逗号分隔的 `name=path` 列表，用于只读同步多个 Codex 主目录 |
| `AGENT_KNOWLEDGE_DIR` | `~/agent-knowledge` | 跨 Agent 只读共享知识库根目录 |

Python 依赖：`pyyaml`（以及处理 `.zst` 会话归档时可选 `zstandard`）；JS 语法检查依赖系统 `node`。

## 安全与边界

- **严禁**将真实订阅链接、控制端 `secret`、`config.yaml`、`database.sqlite` 或带凭证的备份提交到 Git 仓库。
- 所有监控脚本与知识库同步脚本对上游配置与原始会话数据库**严格只读**，绝不自动改写网络配置或重启 WSL / 代理进程。
- 本包不含任何私有历史数据、订阅地址或具体机房节点信息。
