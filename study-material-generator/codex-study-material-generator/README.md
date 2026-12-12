# Codex Study Material Generator

本包为 Codex 提供学习资料原文整理和 PDF 排版工作流。

## 安装

将整个 `codex-study-material-generator/` 目录复制到 Codex 用户级技能目录，保留目录名：

~~~bash
cp -r study-material-generator/codex-study-material-generator "$AGENT_USER_SKILLS_DIR/codex-study-material-generator"
~~~

安装后可在对话中调用 `codex-study-material-generator`，也可直接描述任务，例如：

- “按我的六级翻译样稿整理这份 DOCX，保留中文原文和英文译文，去掉广告。”
- “把这几份作文预测按原文顺序合并成 A4 PDF，不要改写。”
- “检查这份 PDF 的空白页和广告内容，只保留正文。”

## 文件结构

- `SKILL.md`：技能入口与完整工作流。
- `references/pdf-layout-rules.md`：用户认可的 PDF 版式规范和检查清单。

## 内容边界

本技能只整理用户有权使用的来源材料。默认不改写原文；如需润色、翻译或改写，必须由用户明确提出。
