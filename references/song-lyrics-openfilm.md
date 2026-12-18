# 歌排视频（中英双语歌词）— OpenFilm 可复用命令与参数

来源实做：`D:\剪辑工作\12.1\6`（One Of The Girls / 凯文-sink 翻唱，95.13s，22 句，1920×1080）。
主流程与硬规则见 SKILL.md §12；本篇只放可直接复制的命令。

## 0. 交付命名（每次都要）

```
导出前先问：主播名是什么？
文件夹：<工程目录>\B站-<主播名>-<歌曲名>
放进去：只放 6-1080p-web.mp4（一份成品）
不进文件夹：6.mp4（母版）、6-preview-720p.mp4（预览）→ 都留在工程根目录
```

## 1. 起 Studio（必须先关桌面版）

```powershell
Get-Process -Name OpenFilm -ErrorAction SilentlyContinue | Stop-Process -Force
$mjs='C:\Users\Administrator\AppData\Local\npm-cache\_npx\ab5ca1f87d8cabd8\node_modules\openfilm\bin\openfilm.mjs'
Set-Location '<工程目录>'
Start-Process node -ArgumentList "`"$mjs`" open" -WorkingDirectory '<工程目录>' -RedirectStandardOutput "$env:TEMP\of_open.log" -RedirectStandardError "$env:TEMP\of_open.err" -PassThru -WindowStyle Hidden
Get-Content "$env:TEMP\of_open.log"   # 取 /open?key=…&to=%2Fprojects%2F<id>
```

渲染用：`C:\Users\Administrator\AppData\Roaming\OpenFilm\bin\openfilm.cmd`（先 `Set-Location` 到工程目录）。

## 2. 转写

```
mediakit-cli video asr-subtitles --audio-url "<工程目录>\assets\song.wav" --content-type singing --language eng-US --enable-confidence
mediakit-cli shared query-task --task-id <id>
```

结果落 `transcripts/asr.json`，逐句对照官方歌词改错，合并成句。

## 3. 歌词 CSV

`transcripts/歌词中英.csv`，四列，无表头亦可：

```
start,end,en,cn
6.32,9.85,Lock me up and throw away the key,把我锁起来 把钥匙丢掉
```

## 4. lyrics.html 定式

- 外层：`html,body{background:transparent}`；`#stage` 1920×1080。
- 英文：`font-family:'Segoe UI Black','Arial Black'; font-style:italic; font-weight:900; color:#EF2650;` 字号按句长 96/84/72。
- 中文：`Microsoft YaHei` 700、`#fff`、`letter-spacing:7px`、54/46。
- 阴影（三层，柔而不脏）：

```css
text-shadow:
  0 2px 0 rgba(120,6,26,.55),
  0 8px 22px rgba(0,0,0,.55),
  0 14px 36px rgba(0,0,0,.30),
  0 26px 60px rgba(0,0,0,.14),
  0 0 46px rgba(239,38,80,.35);
```

- 动画只能靠 `window.film = { duration, frame(t) }` 逐帧算：英文 0.46s `scale 1.16→1 / translateY 34→0 / opacity 0→1`，中文 +0.11s 跟进，出场 0.34s 上飘淡出。

## 5. B 站背景抓取与去标题卡

```powershell
# 列清晰度
python -m yt_dlp -F "<url>"
# 抓 1080p H.264（B 站音视频分离，只取画面）
python -m yt_dlp -f 30080 -o "assets\bg_src.%(ext)s" "<url>"
```

去标题卡（按 0.25s 抽帧定位切点，本支为 26.95 / 49.25）：

```powershell
ffmpeg -y -i assets\bg_src.mp4 -filter_complex `
"[0:v]trim=0:26.95,setpts=PTS-STARTPTS[a];[0:v]trim=49.25:117.43,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[cat];[cat]eq=contrast=1.06:saturation=0.88:brightness=0.01,colorbalance=bs=0.09:bm=0.05:rh=0.03,split[x][y];[y]gblur=sigma=22,curves=all='0/0 0.45/0.60 1/1'[gl];[x][gl]blend=all_mode=screen:all_opacity=0.18,noise=alls=6:allf=t+u,vignette=PI/5[out]" `
-map "[out]" -an -c:v libx264 -preset slow -crf 20 -tune grain -pix_fmt yuv420p -g 12 -keyint_min 12 -sc_threshold 0 -movflags +faststart assets\bg_cut.mp4
```

`-g 12` 是为了 OpenFilm 逐帧 seek 快，别省。段长相加必须正好等于音频时长。

## 6. 遮幅页面 bars.html

```html
<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=1920, height=1080">
<style>
  html,body{margin:0;padding:0;background:transparent;overflow:hidden}
  #stage{position:relative;width:1920px;height:1080px}
  .bar{position:absolute;left:0;width:1920px;height:130px;background:#000}
  #top{top:0} #bottom{bottom:0}
</style></head><body>
<div id="stage"><div class="bar" id="top"></div><div class="bar" id="bottom"></div></div>
<script type="module">window.film = { duration: 95.13, frame(){} };</script>
</body></html>
```

## 7. film.html 定式

```html
<section><iframe id="遮幅" src="bars.html#t=0,95.13" style="left:0;top:0;width:1920px;height:1080px;border:0;background:transparent"></iframe></section>
<section><iframe id="歌词" src="lyrics.html#t=0,95.13" style="left:0;top:0;width:1920px;height:1080px;border:0;background:transparent"></iframe></section>
<section><video id="背景" src="assets/bg_cut.mp4#t=0,95.13" volume="0" class="bgv" style="left:-480px;top:-270px;width:2880px;height:1620px"></video></section>
<section><audio id="歌曲" src="assets/song.wav"></audio></section>
```

`<style>.bgv{object-fit:cover}</style>` 放 head。轨序即层序，第一节在最上。

## 8. 导出与压片

```powershell
& openfilm.cmd look 10 40 70      # 每改一层先看三帧
& openfilm.cmd render --loudness=-14
ffmpeg -i 6.mp4 -c:v libx264 -preset medium -crf 24 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart 6-1080p-web.mp4
ffmpeg -i 6.mp4 -vf scale=1280:720 -c:v libx264 -preset medium -crf 26 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart 6-preview-720p.mp4
```

收尾核验：`ffprobe` 看时长/分辨率/帧率，抽 6–8 帧拼图确认没有残留标题字、歌词没进黑边。
