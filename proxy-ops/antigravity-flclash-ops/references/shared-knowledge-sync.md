# 跨 Agent 共享知识库架构（Codex ↔ Antigravity）

为了避免切换 AI Agent（如从 Codex 迁移到 Antigravity，或双端协作）时重复搬运上下文，推荐建立一个**独立于任何单个客户端的本地只读/增量共享知识库**（默认 `$AGENT_KNOWLEDGE_DIR`，如 `~/agent-knowledge/`）。

## 1. 目录设计（Single Source of Truth）

```text
~/agent-knowledge/
├── README.md                  # 架构说明、同步方式与冲突处理约定
├── global/
│   └── preferences.md         # 全局研发/编码/安全规范
├── projects/
│   ├── <project-a>/MEMORY.md  # 项目级长期记忆（按项目隔离）
│   └── general/MEMORY.md      # 跨项目运维与工具经验
├── catalog/
│   └── environment_inventory.md  # Skills、MCP、工具链非敏感盘点
├── scripts/
│   └── sync_codex_history.py  # 只读、幂等、自动脱敏的历史同步脚本
└── history/
    └── codex/
        ├── INDEX.md           # 按项目与时间倒序的全局会话索引
        ├── rollout_summaries/ # 阶段摘要镜像（按源目录分文件夹）
        └── sessions/          # 脱敏后的可读 Markdown 会话归档
```

## 2. 五项核心能力设计

1. **自动增量同步**：
   - `sync_codex_history.py` 严格只读扫描多端 Codex 主目录（支持 `.jsonl` 与 `.zst` 压缩归档），**绝不修改原始 SQLite 或会话文件**；
   - 通过 `write_if_changed(..., newline="")` 做精确字节级换行对比，未变更文件零覆写（`written=0`），避免无谓磁盘抖动与 mtime 污染；
   - 通过用户级 `crontab`（如 `15 */2 * * *`）自动定时同步。
2. **两级去重**：
   - **会话级**：跨 WSL / Windows 多源按 `session_id`（UUID）合并，保留 `(msg_count, updated_at)` 更完整/更新的副本，过滤掉 `msg_count == 0` 的空/样板会话；
   - **消息级**：按 `(role, prefix[:200], len)` 去重，防止日志中 `response_item` 与 `event_msg` 双写造成重复段落；
   - **文件名防碰撞**：使用完整 `session_id`（而非 12 位前缀）命名输出 `.md`，彻底消除 UUIDv7 同毫秒并发子会话的文件名覆盖冲突。
3. **项目隔离**：
   - 历史会话按 `cwd` 与标题自动归类到 `sessions/<project>/`；
   - 在 Antigravity 插件中，使用 `glob` 规则按工作区按需注入对应 `projects/<project>/MEMORY.md`，不把无关项目上下文塞进主提示词；
   - 共享 Skills 通过软链接指向单一真源目录（同 inode，改一处双端同步）。
4. **冲突处理约定**：
   - `history/codex/` 属单向只读镜像归档，由确定性规则 `(msg_count, updated_at)` 自动仲裁，无双写冲突；
   - `projects/*/MEMORY.md` 属跨 Agent 协作记忆，约定「写入前先读最新版本、按编号章节追加并标注日期/标记」，避免静默覆盖。
5. **敏感信息过滤**：
   - 落盘前经过 8 类正则脱敏（`Bearer`、`sk-*`、`gh*_*`、JWT、含 Token 的订阅 URL、常见认证 query 参数、常见 `secret/password/api_key` 键值对、PEM 私钥块）；
   - 同步后可执行严格正则扫描验证 `REAL_SECRET_HITS == 0`。

## 3. 双向实读验证（不止检查文件存在）

迁移完成后，建议用最小只读测试验证双端真正可读：
- **Agent A → Agent B**：在 `projects/general/MEMORY.md` 追加一条带唯一标记的待办，以只读沙箱调用另一 Agent（例如 `codex exec --sandbox read-only`）读取该标记、一份 `rollout_summaries/` 摘要及一个共享 `SKILL.md`；
- **Agent B → Agent A**：确认共享插件规则已加载、软链接 Skills 指向同一 inode 且无断链。
