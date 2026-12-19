# 从抖音视频 ID 核对官方播放器

只用于你有权保存的公开视频。先确认作品、作者与用途。创作学习时分析镜头节奏、构图与动作。不要把下载的原片、临时媒体地址或任何账号凭据放进公开素材包。制作原创短片时不强制下载参考片。保留当前任务已指定的配乐。

## 第一步　找到视频 ID

复制分享文字里的 HTTPS 链接。去掉多余的反斜线。短链用浏览器正常打开，读取最终作品网址。常见形式为 /video/数字、/share/video/数字 和 ?modal_id=数字。播放器地址用 ?vid=数字。大整数 ID 一律按字符串传递，勿转成 JS Number，勿把用户号、音乐号当成视频 ID。

## 第二步　确认官方播放器确实对应这条视频

原分享短链为 https://v.douyin.com/OLlwkY7S0Q4/ ，实测视频 ID 为 7706828733692934761。

- 作品页为 https://www.douyin.com/video/7706828733692934761
- 播放器为 https://open.douyin.com/player/video?vid=7706828733692934761
- [抖音开放平台的 IFrame 接口说明](https://developer.open-douyin.com/docs/resource/zh-CN/dop/develop/openapi/video-management/douyin/iframe-player/get-iframe-by-video) 给出通过视频 ID 查询播放器的方法。请求 https://open.douyin.com/api/douyin/v1/video/get_iframe_by_video?video_id=7706828733692934761 核对 err_no、data.video_title 和 data.iframe_code 里的地址，只读取数据。播放器链接是网页，不能直接改扩展名当 MP4。

## 第三步　按可用条件保存

优先使用平台提供的下载或作者提供的文件。常规页面提取工具不识别时，先查官方播放器能否公开播放。遇到登录要求、验证码、明确禁用保存、付费或受保护媒体就停止，向用户说明限制。公开播放本身不能推断转载授权。

辅助程序需要 Python、Playwright 和 Chrome 或 Chromium。保存还需要 ffmpeg 与 ffprobe。在包含 scripts 文件夹的目录执行。安装了 Chrome 时用下列命令。只有 Playwright 自带 Chromium 时去掉 --channel chrome。

```sh
python -m pip install playwright
python scripts/douyin_player.py "https://v.douyin.com/OLlwkY7S0Q4/" --channel chrome
python scripts/douyin_player.py "7706828733692934761" --channel chrome --save job/reference
```

第一条脚本命令只列 ID 和播放器地址。第二条才保存，默认文件名为 douyin-视频ID.mp4，已有同名文件时另选目录。也可以把 ID 直接替换成短链或完整分享文字。脚本不读取你的登录浏览器。它在全新浏览器环境中等待官方播放器实际起播，检查 video.currentSrc 是否为可直接返回完整 MP4 的公开 HTTPS 地址。若没有直连、只给 blob 或分段媒体，停止并说明具体限制，不猜拼地址。媒体地址可能过期，不应长期缓存。一次测试遇到媒体响应不完整，程序没有写入成品。重新正常打开原短链后成功。网络故障可重试一次，遇到访问限制不重试。

## 第四步　验收并保留版本差异

验证返回是 MP4，视频流尺寸与播放页一致，时长接近，整片能解码。记下音频轨、大小、分辨率和哈希值。再抽查第一秒、中段、结尾。同一视频 ID 可能有多个编码版本。只对确认的文件报成功，失败不要拿旧文件当本次下载结果。

实测《时代在向前，不要落下任何人》的官方播放器版为 1920 × 1080、30 fps、104 秒、10,284,149 字节，H.264 和 AAC。从短链和直接输入 ID 得到的两份播放器文件 SHA-256 相同，均为 `cb9b871a83037d3527684a060b09cd4ae52b4ff18c4bbd12da5514a43569e4e6`。此前留存的另一版为 1280 × 720、107 秒、16,532,242 字节，结尾多出账号搜索画面。两版的音频包不同。《沂蒙六姐妹》配乐继续使用已确定的原音轨，不能从新下载版重新截取再宣称逐包一致。其他作品以实际结果为准。
