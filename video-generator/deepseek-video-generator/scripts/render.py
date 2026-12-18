"""Render local storyboards or the bundled historical example. Run from paper-story-video/."""
import os, argparse, base64, json, shutil, subprocess as sp, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FPS = 30
FFMPEG=os.getenv('FFMPEG') or 'ffmpeg'
FFPROBE=os.getenv('FFPROBE') or 'ffprobe'
def probe(path):
    return json.loads(sp.check_output([FFPROBE,'-v','error','-of','json','-show_entries',
        'stream=codec_type,codec_name,width,height,duration,nb_frames,r_frame_rate:format=duration,size',str(path)]))
def audio_len(path):
    info=probe(path)
    track=next((x for x in info['streams'] if x['codec_type']=='audio'),None)
    if not track:
        raise ValueError('没有音轨，请检查音乐文件')
    return float(track.get('duration',info['format'].get('duration',0)))
def audio_hashes(path):
    out=sp.check_output([FFPROBE,'-v','error','-select_streams','a:0','-show_packets',
       '-show_data_hash','sha256','-show_entries','packet=data_hash','-of','csv=p=0',str(path)])
    return [row.split(b'SHA256:')[-1] for row in out.splitlines() if b'SHA256:' in row]
def run(args):
    for app in [FFMPEG,FFPROBE]:
        if not shutil.which(app):raise ValueError('未找到 '+app+'，请将 FFmpeg 的 bin 文件夹加入 PATH。')
    case=ROOT.parent/'case'
    dest=args.out.resolve()
    if dest.suffix.lower()!='.mp4':raise ValueError('输出名称应以 .mp4 结尾')
    if dest.exists():raise ValueError('文件已存在。请用 --out 换个新名字，原文件将保留。')
    source=args.story or ROOT/'assets'/'story.txt'
    if args.case and (args.story or args.music or args.copy_aac):raise ValueError('--case 使用案例自带的素材，请勿另传分镜或音乐。')
    if args.case and not (case/'film.html').is_file():raise ValueError('复现案例需完整包，保留同级 case 文件夹。')
    music=case/'score.m4a' if args.case else args.music
    copy=args.copy_aac or args.case
    if copy and not music:raise ValueError('--copy-aac 需要 --music')
    if copy and not any(s['codec_type']=='audio' and s['codec_name']=='aac' for s in probe(music)['streams']):
        raise ValueError('原样复制需要 AAC 音轨。其他音频请去掉 --copy-aac。')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder,sync_playwright() as pw:
        folder=Path(folder)
        browser=pw.chromium.launch(channel=args.browser,headless=True,args=['--disable-gpu'])
        page=browser.new_page()
        errors=[]
        page.on('pageerror', lambda exc:errors.append(str(exc)))
        if args.case:
            data=base64.b64encode((case/'group.jpg').read_bytes()).decode()
            page.set_content((case/'film.html').read_text(encoding='utf-8-sig').replace('group.jpg','data:image/jpeg;base64,'+data))
            page.evaluate('pic.decode()')
            total=page.evaluate('Math.round(times[times.length-1]*30)')
            draw='draw(i/30)'
        else:
            page.goto((ROOT/'assets'/'studio.html').as_uri())
            info=page.evaluate('src=>loadStory(src)',source.read_text(encoding='utf-8-sig'))
            total=info['frames'];draw='renderAt(i)'
            if info['notes']:print('提示', '，'.join(info['notes']))
        if errors:raise ValueError(errors[0])
        count=min(total,round(args.preview*FPS)) if args.preview is not None else total
        if count<1:raise ValueError('预览时长过短')
        duration=count/FPS
        if music and audio_len(music)+.005<duration:raise ValueError('音乐短于当前导出时长。请换用足够长的音频或缩短分镜。')
        print(f'{count} frames / {duration:.3f} s',flush=True)
        video=folder/'silent.mp4'
        cmd=[FFMPEG,'-v','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-threads','2','-i','pipe:0',
             '-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264',
             '-crf','17','-preset','fast','-threads','5','-colorspace','bt709','-color_primaries','bt709',
             '-color_trc','bt709','-movflags','+faststart',str(video)]
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            try:
                frame="i=>{"+draw+";return cv.toDataURL('image/jpeg',.954).split(',')[1]}"
                for i in range(count):
                    proc.stdin.write(base64.b64decode(page.evaluate(frame,i)))
                    if (i+1)%300==0:print(i+1,'/',count,flush=True)
            finally:
                proc.stdin.close()
        if proc.returncode:raise ValueError('FFmpeg 视频编码失败')
        browser.close()
        output=video
        if music:
            output=folder/'movie.mp4'
            codec=['-c:a','copy'] if copy else ['-c:a','aac','-b:a','192k']
            sp.run([FFMPEG,'-v','error','-i',str(video),'-i',str(music),'-map','0:v:0','-map','1:a:0','-c:v','copy',
                    *codec,'-t',f'{duration:.9f}','-movflags','+faststart',str(output)],check=True)
        sp.run([FFMPEG,'-v','error','-xerror','-i',str(output),'-f','null','-'],check=True)
        result=probe(output)
        v=next(s for s in result['streams'] if s['codec_type']=='video')
        if (v['width'],v['height'],int(v['nb_frames']),v['r_frame_rate'])!=(1280,720,count,'30/1'):
            raise ValueError('画幅、帧数或帧率异常')
        if music and abs(audio_len(output)-duration)>.06:raise ValueError('音轨长度异常，请检查音乐文件的起点与持续时间。')
        if copy:
            hashes=audio_hashes(output)
            if not hashes or hashes!=audio_hashes(music)[:len(hashes)]:raise ValueError('AAC 包与输入前缀不一致')
            print('AAC packets identical:',len(hashes))
        output.rename(dest)
        print(dest, result['format']['size'],'bytes | decode OK')
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--story',type=Path,help='UTF-8 镜头表，默认 assets/story.txt')
    cli.add_argument('--case',action='store_true',help='渲染完整案例工程')
    cli.add_argument('--music',type=Path,help='本地背景音乐，从零秒开始')
    cli.add_argument('--copy-aac',action='store_true',help='原样保留 AAC 音频包')
    cli.add_argument('--preview',type=float,help='只导出开头若干秒')
    cli.add_argument('--out',type=Path,default=Path('result.mp4'))
    cli.add_argument('--browser',choices=['chrome','msedge','chromium'],default='chrome')
    try:run(cli.parse_args())
    except Exception as err:sys.exit(str(err))
