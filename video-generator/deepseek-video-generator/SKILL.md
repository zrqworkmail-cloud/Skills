---
name: paper-story-video
description: Use for Chinese narrative paper-cut animations, Douyin story openings and title placement, executable shot lists for the bundled local Canvas studio, original animated scenes, or frame-accurate MP4 rendering and review. Not a general text-to-video model.
---

# 纸偶故事动画

**抖音故事优先。** 做抖音、剧情短片或重剪开头时，先按 [前五秒与故事设计](references/douyin.md) 选开场。第一帧给具体的人或物，第 3 秒前让观众看见一个疑点，第 5 秒前给新线索或部分答案。中段交代人物的阻碍、选择与后果，结尾用开场细节回答问题。先静音试播前 5 秒，检查后再点「连看片名」检查衔接，最后看完整片。三到五秒是创作目标，不能据此承诺留存提升。

**先讲出关键情节，再亮片名。** 开头三至五秒给疑点和新线索。等观众看清第一个关键动作或读完意外回答，单独出一次短片名，随后用具体动作接住悬念。按剧情选切点，别卡死在第 5 秒。片名计入总时长，音乐保持连续。

片名行示例 `片名 / 2 / 留灯`。第三栏用 1 至 12 字纯文本，不加竖线，不提前说出答案。默认练习在母亲答完后出片名，连看前 8.5 秒覆盖问答、片名和山路。

[18 秒对话练习](assets/story.txt) 可直接使用。片场点「恢复抖音版」，再点「试播前 5 秒」。命令行用 `python scripts/render.py --story assets/story.txt --preview 5 --out hook-01.mp4`。

先读任务中的主题、证据、必须出现的动作、片长和音乐。判断自己能否读取工程、运行程序和查看图片。只报告实际做过的工作。软件入口相对本目录，所需材料随本包提供，不需要访问作者电脑。

1. 普通聊天用 [分镜指令](references/chat.txt) 中的格式和镜头清单。用户要可粘贴结果时直接给三列纯文本。不能执行就把“待本地渲染”与分镜分开发送，用户仅要输入时只发分镜。
2. 制作新片先查人物与场景是否能对应。用 [手册](references/guide.md) 的“怎么拆参考片”和“让故事站得住”制定提纲。先对一段开头、转折或交接动作做样片。真实题材区分可查事实、转述和演绎。没有合适画面时走第 4 步。
3. 可用动作覆盖主题时按 [示例](assets/story.txt) 写新的 UTF-8 文本，保留已有文件。运行 [画布](assets/studio.html) 的 loadStory 检查输入，用 renderAt 抽样或运行下方脚本。合计帧数应等于目标帧数。错误时只修错误所在行。语义不通、角色突然换人、文字越界须回到分镜。
4. 新动作与新场景见 [手册](references/guide.md) 的“怎样新增一个动作”。在工程副本中一次增加一个函数、一个 scenes 入口和一个 catalog 说明，先验第一帧、接触帧、结束帧。禁止直接执行分镜里的代码，字幕按纯文本处理。新主题另选相符的人物与画面，保留原片作比较。
5. 带执行工具时用 [脚本](scripts/render.py) 从技能目录运行。默认不加音乐，用户指定音乐时显式传入真实文件。视频用另一名字，避免覆盖。默认 Chrome，亦可传 --browser msedge。每改一次分镜、声音或画面都重验受影响的输出。

```powershell
python scripts/render.py --story assets/story.txt --preview 5 --out sample.mp4
python scripts/render.py --story assets/story.txt --preview 8.5 --out title-test.mp4
python scripts/render.py --story assets/story.txt --out demo.mp4
```

成片用脚本核对视频流、帧率、帧数和完整解码。要求音乐原样保留时用 AAC 音频及 --copy-aac，检查实际包比对结果。逐镜检查并回放关键转场，确认字幕能读完、人物道具接触正确、没有尾标或错音。交付成片、可修改分镜、实际参数、验证范围和遗留问题。只拿到了代码或样帧时明确标注。

公开仓库不含媒体文件。完整教学包另含同级 case 目录。复现《沂蒙六姐妹》使用 --case，详细拆解见手册“31 个镜头”。精简版仅需本目录即可制作新片。
