#!/usr/bin/env python3
"""
Read-only, idempotent, secret-redacting sync of Codex sessions & rollout summaries.

Features:
- Never modifies any source Codex database or session file
- Deduplicates across multiple homes by session_id (keeps highest msg_count / updated_at)
- Full-UUID filenames (avoids UUIDv7 same-millisecond filename collisions)
- Exact newline="" content diff writes (zero churn when unchanged)
- 8-pattern secret redaction before writing to disk

Environment variables:
  CODEX_HOMES          Comma-separated name=path entries (default: wsl=~/.codex)
  AGENT_KNOWLEDGE_DIR  Target shared knowledge base root (default: ~/agent-knowledge)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import pathlib
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone

try:
    import zstandard as zstd  # type: ignore
except ImportError:
    zstd = None


MAX_MSG_CHARS = 16000

REDACT_PATTERNS = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-~+/=]{8,}", re.I), r"\1<REDACTED_TOKEN>"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}\b"), "<REDACTED_API_KEY>"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b"), "<REDACTED_GITHUB_TOKEN>"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{6,}\b"), "<REDACTED_JWT>"),
    (re.compile(r"(https?://[^\s\"'<>]*?(?:subscribe|sub|clash|v2ray)[^\s\"'<>]*?[?&](?:token|key|auth|secret)=)[^\s\"'&<>]+", re.I), r"\1<REDACTED_SUB_TOKEN>"),
    (re.compile(r"([?&](?:token|access_token|api_key|secret|password)=)[A-Za-z0-9._\-]{8,}", re.I), r"\1<REDACTED>"),
    (re.compile(r'((?:config\.secret|"?secret"?|\'?secret\'?|api_key|apiKey|secret_key|bearer_token|password|passwd|access_token|refresh_token|oauth_token)\\?["\']?\s*[:=]\s*\\?["\']?)[A-Za-z0-9._\-~+/=]{8,}(\\?["\']?)', re.I), r"\1<REDACTED>\2"),
    (re.compile(r"-----BEGIN [A-Z0-9 ]+PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]+PRIVATE KEY-----"), "<REDACTED_PRIVATE_KEY>"),
]

BOILERPLATE_PREFIXES = (
    "# AGENTS.md instructions",
    "<INSTRUCTIONS>",
    "<environment_context>",
    "<permissions instructions>",
    "<collaboration_mode>",
    "<skills_instructions>",
    "<user_instructions>",
    "Side conversation boundary.",
)


def parse_sources() -> list[tuple[str, pathlib.Path]]:
    raw = os.environ.get("CODEX_HOMES", "").strip()
    if not raw:
        return [("default", pathlib.Path.home() / ".codex")]
    out = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" in item:
            name, path = item.split("=", 1)
            out.append((name.strip(), pathlib.Path(path.strip()).expanduser()))
        else:
            p = pathlib.Path(item).expanduser()
            out.append((p.name or "source", p))
    return out


def redact(text: str) -> str:
    if not text:
        return text
    for pat, repl in REDACT_PATTERNS:
        text = pat.sub(repl, text)
    return text


def open_session_lines(path: pathlib.Path) -> list[str]:
    if path.suffix == ".zst":
        if zstd is None:
            return []
        with path.open("rb") as fh:
            dctx = zstd.ZstdDecompressor()
            with dctx.stream_reader(fh) as reader:
                return io.TextIOWrapper(reader, encoding="utf-8", errors="replace").read().splitlines()
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def extract_text(content) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                itype = item.get("type", "")
                if itype in ("input_text", "output_text", "text") and item.get("text"):
                    parts.append(item["text"])
                elif itype == "input_image":
                    parts.append("[image attachment]")
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts).strip()
    return ""


def classify_project(cwd: str) -> str:
    if not cwd:
        return "general"
    name = pathlib.Path(cwd.replace("\\", "/")).name.strip()
    if not name or name in ("~", "/", "home", "Users"):
        return "general"
    return sanitize_filename(name)


def sanitize_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "session"


def load_session_index(home: pathlib.Path) -> dict[str, dict]:
    idx_file = home / "session_index.jsonl"
    out: dict[str, dict] = {}
    if not idx_file.exists():
        return out
    for line in idx_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            if obj.get("id"):
                out[obj["id"]] = obj
        except Exception:
            continue
    return out


def parse_session_file(path: pathlib.Path, source_name: str, index_map: dict[str, dict]) -> dict | None:
    try:
        lines = open_session_lines(path)
    except Exception:
        return None
    if not lines:
        return None

    meta: dict = {}
    messages = []
    seen_turns = set()
    for line in lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        ts = obj.get("timestamp", "")
        otype = obj.get("type")
        payload = obj.get("payload")
        if not isinstance(payload, dict):
            continue

        if otype == "session_meta" and not meta:
            meta = payload
        elif otype == "response_item":
            role = payload.get("role")
            if payload.get("type") == "message" and role in ("user", "assistant"):
                txt = extract_text(payload.get("content"))
                if not txt or (role == "user" and any(txt.lstrip().startswith(p) for p in BOILERPLATE_PREFIXES)):
                    continue
                if len(txt) > MAX_MSG_CHARS:
                    txt = txt[:MAX_MSG_CHARS] + f"\n\n...[truncated {len(txt) - MAX_MSG_CHARS} chars]"
                key = (role, txt[:200], len(txt))
                if key not in seen_turns:
                    seen_turns.add(key)
                    messages.append((ts, role, txt))
        elif otype == "event_msg" and payload.get("type") in ("user_message", "agent_message"):
            role = "user" if payload.get("type") == "user_message" else "assistant"
            txt = (payload.get("message") or "").strip()
            if not txt or (role == "user" and any(txt.lstrip().startswith(p) for p in BOILERPLATE_PREFIXES)):
                continue
            if len(txt) > MAX_MSG_CHARS:
                txt = txt[:MAX_MSG_CHARS] + f"\n\n...[truncated {len(txt) - MAX_MSG_CHARS} chars]"
            key = (role, txt[:200], len(txt))
            if key not in seen_turns:
                seen_turns.add(key)
                messages.append((ts, role, txt))

    sid = meta.get("id") or meta.get("session_id")
    if not sid:
        m = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", path.name)
        sid = m.group(1) if m else hashlib.sha1(str(path).encode()).hexdigest()[:16]

    idx_entry = index_map.get(sid, {})
    title = idx_entry.get("thread_name") or ""
    if not title:
        for _, role, txt in messages:
            if role == "user":
                title = txt.splitlines()[0][:80]
                break
    title = title or f"Session {sid[:8]}"
    cwd = meta.get("cwd") or ""
    created = meta.get("timestamp") or (messages[0][0] if messages else "")
    updated = idx_entry.get("updated_at") or (messages[-1][0] if messages else created)

    return {
        "id": sid,
        "source": source_name,
        "title": redact(title.replace("\n", " ").strip()),
        "cwd": cwd,
        "project": classify_project(cwd),
        "created_at": created,
        "updated_at": updated,
        "messages": messages,
        "msg_count": len(messages),
    }


def write_if_changed(path: pathlib.Path, content: str, dry_run: bool) -> bool:
    if path.exists():
        try:
            with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
                if f.read() == content:
                    return False
        except OSError:
            pass
    if not dry_run:
        with path.open("w", encoding="utf-8", newline="") as f:
            f.write(content)
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only idempotent Codex history sync")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    out_root = pathlib.Path(os.environ.get("AGENT_KNOWLEDGE_DIR", pathlib.Path.home() / "agent-knowledge")).expanduser() / "history/codex"
    sessions_out = out_root / "sessions"
    summaries_out = out_root / "rollout_summaries"
    sessions_out.mkdir(parents=True, exist_ok=True)
    summaries_out.mkdir(parents=True, exist_ok=True)

    sources = parse_sources()
    written = 0
    unchanged = 0
    copied_summaries = 0

    for src_name, home in sources:
        rdir = home / "memories/rollout_summaries"
        if not rdir.exists():
            continue
        dst_dir = summaries_out / src_name
        dst_dir.mkdir(parents=True, exist_ok=True)
        for md in sorted(rdir.glob("*.md")):
            clean = redact(md.read_text(encoding="utf-8", errors="replace"))
            if write_if_changed(dst_dir / md.name, clean, args.dry_run):
                written += 1
            else:
                unchanged += 1
            copied_summaries += 1

    best_by_id: dict[str, dict] = {}
    scanned = 0
    for src_name, home in sources:
        if not home.exists():
            continue
        idx_map = load_session_index(home)
        for sub in ("sessions", "archived_sessions"):
            sdir = home / sub
            if not sdir.exists():
                continue
            for fp in sorted(sdir.rglob("*")):
                if not fp.is_file() or fp.suffix not in (".jsonl", ".zst"):
                    continue
                scanned += 1
                parsed = parse_session_file(fp, src_name, idx_map)
                if not parsed or parsed["msg_count"] == 0:
                    continue
                prev = best_by_id.get(parsed["id"])
                if prev is None or (parsed["msg_count"], parsed["updated_at"]) > (prev["msg_count"], prev["updated_at"]):
                    best_by_id[parsed["id"]] = parsed

    grouped: dict[str, list[dict]] = defaultdict(list)
    for rec in best_by_id.values():
        grouped[rec["project"]].append(rec)
        date_part = re.sub(r"[^0-9-]", "", (rec["created_at"] or rec["updated_at"] or "unknown")[:10]) or "unknown"
        proj_dir = sessions_out / sanitize_filename(rec["project"])
        proj_dir.mkdir(parents=True, exist_ok=True)
        out_file = proj_dir / f"{date_part}_{sanitize_filename(rec['id'])}.md"
        rec["rel_path"] = f"sessions/{sanitize_filename(rec['project'])}/{out_file.name}"

        lines = [
            f"# {rec['title']}",
            "",
            f"- **Session ID**: `{rec['id']}`",
            f"- **Source**: `{rec['source']}`",
            f"- **Project**: `{rec['project']}`",
            f"- **Created**: `{rec['created_at']}`",
            f"- **Updated**: `{rec['updated_at']}`",
            f"- **Messages**: {rec['msg_count']}",
            "",
            "---",
            "",
        ]
        for ts, role, txt in rec["messages"]:
            lines.append(f"### {'User' if role == 'user' else 'Assistant'} ({ts[:19].replace('T', ' ') if ts else ''})")
            lines.append("")
            lines.append(redact(txt))
            lines.append("")

        if write_if_changed(out_file, "\n".join(lines), args.dry_run):
            written += 1
        else:
            unchanged += 1

    idx_body = [
        f"- 扫描原始文件数: `{scanned}`",
        f"- 有效去重会话数: `{len(best_by_id)}`",
        f"- Rollout 摘要数: `{copied_summaries}`",
        "",
    ]
    for proj in sorted(grouped.keys()):
        items = sorted(grouped[proj], key=lambda r: (r["updated_at"] or r["created_at"] or ""), reverse=True)
        idx_body.extend([f"## {proj} ({len(items)})", "", "| Updated | Source | Messages | Title | Archive |", "| :--- | :--- | ---: | :--- | :--- |"])
        for r in items:
            dt = (r["updated_at"] or r["created_at"] or "")[:16].replace("T", " ")
            idx_body.append(f"| `{dt}` | `{r['source']}` | {r['msg_count']} | {r['title'].replace('|', '\\\\|')[:72]} | [{r['id'][:8]}]({r['rel_path']}) |")
        idx_body.append("")

    idx_path = out_root / "INDEX.md"
    body_text = "\n".join(idx_body)
    need_idx = True
    if idx_path.exists() and written == 0:
        prev_idx = idx_path.read_text(encoding="utf-8", errors="replace")
        parts = prev_idx.split("- 扫描原始文件数:", 1)
        if len(parts) == 2 and ("- 扫描原始文件数:" + parts[1]) == body_text:
            need_idx = False
    if need_idx and not args.dry_run:
        header = f"# Codex 历史会话归档索引\n\n- 同步时间: `{datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')}`\n"
        idx_path.write_text(header + body_text, encoding="utf-8")

    print(f"SYNC_OK: scanned={scanned}, unique_sessions={len(best_by_id)}, summaries={copied_summaries}, written={written}, unchanged={unchanged}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
