# 纸偶故事动画 · paper-story-video 1.2

> [自动选题制作版 1.9 · 可直接转发给其他 AI 的任务书与 ZIP](./start/README.md)  
> 下文保留 1.2 教学版的使用方法。

用 DeepSeek 或其他对话模型写三列分镜，用本地 Canvas 绘制，再导出视频。内置 28 个山村、家庭和支前题材的动作，另有一个片名镜头。字幕只改变文字，新地点、人物和动作要单独绘制。和相邻的 Remotion 剪纸包各自独立。

## 抖音故事开头怎样出片名

**先讲出关键情节，再亮片名。** 开头三至五秒给疑点和新线索。等观众看清第一个关键动作或读完意外回答，单独出一次短片名，随后用具体动作接住悬念。按剧情选切点，别卡死在第 5 秒。片名计入总时长，音乐保持连续。

在片场单独写 `片名 / 2 / 留灯`，点「连看片名」看完问答、片名和山路。

先读 [故事设计](references/douyin.md)，再把 [新版练习](assets/story.txt) 放进片场，或点「恢复抖音版」。点「试播前 5 秒」看第一个动作和早期回答，再核对结尾能否解释开头。命令行可用 `python scripts/render.py --story assets/story.txt --preview 5 --out hook-test.mp4`。

## 先跑 18 秒示例

1. 下载本目录。要作为 Skill 安装时，把整个目录复制到所用工具的技能目录，文件夹命名为 `paper-story-video`，确认下一层就是 [SKILL.md](SKILL.md)。
2. 普通聊天可直接复制 [提示词](references/chat.txt)，按主题修改任务栏。只需模型输出三列文本。
3. 本地打开 [assets/studio.html](assets/studio.html)，点「检查并预览」和「播放」。内置 [练习分镜](assets/story.txt) 共七镜（含一次片名）、540 帧。需要音乐时选本地文件，录制完再保存。
4. 需要新增镜头时参照 [手册第 08 章](references/guide.md) 和 [点灯函数](references/light.js)。脚本只执行本地画布，输入框中的字幕按文本处理。

## 逐帧导出

在本目录运行。准备 Python、Playwright、本机 Chrome 或 Edge、中文字体，以及支持 libx264 的 FFmpeg 和 ffprobe。浏览器预演无需 Python。默认输出静音，有配乐时显式使用 `--music`，AAC 可再加 `--copy-aac` 核对原始音频包。

```powershell
python -m pip install -r requirements.txt
python scripts/render.py --story assets/story.txt --preview 8.5 --out preview.mp4
python scripts/render.py --story assets/story.txt --out story.mp4
```

可用 `--browser msedge` 选择 Edge。FFmpeg 和 ffprobe 默认从 PATH 查找，也可设置环境变量 `FFMPEG`、`FFPROBE` 指向程序。浏览器录制的帧率可能波动，脚本按 1280 × 720、30 fps 输出并完整解码检查。文件已存在时换一个输出名。

## 来源与范围

本包整理自《沂蒙六姐妹·一张合影，六个名字》的原创 Canvas 工程和《留灯》练习。保留 31 镜分解与可核对的史料链接。GitHub 公开版不含案例文件夹、历史照片、参考片画面、成片和音乐。手册中注明完整包的操作仅适用于另有案例素材的版本。按[音轨指引](../assets/audio/README.md)自备可以使用的录音。原创代码与文档适用[仓库许可](../../LICENSE)。
