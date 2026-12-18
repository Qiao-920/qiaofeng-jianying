# 歌排视频（中英双语歌词）

实做基准：`D:\剪辑工作\12.1\6`（One Of The Girls / 凯文-sink，95.13s，22 句，1920×1080）。

## 交付（最高优先级）

1. 每次导出前**先问主播名**。不沿用上一条、不猜、不用歌手名。
2. 在**当前工程目录下**新建文件夹，命名固定：`B站-主播名-歌曲名`
   例：`D:\剪辑工作\12.1\6\B站-凯文-sink-One Of The Girls`
3. 文件夹里**只放一份** 1080p 分享版。母版和 720p 预览版留在工程根目录，不拷进去。

## 流程

### 1. 工程与音频
音频复制成 `assets/song.wav`，`film.html` 挂 `<audio id="歌曲">`。声音单独一个 `<section>` + `<audio>`，就实现了音视频分离，不用重新编码。

### 2. 转写
优先用 OpenFilm 自带 ASR（需在 Studio 里连服务），或本地 `scripts/asr_to_vtt.py` 出逐字时间戳 VTT。
本地转写**必须用 ffmpeg 自己解码**，新版 PyAV 与 faster-whisper 不兼容会报 `metadata_errors`。

### 3. 歌词校对（关键，别跳）
按歌名上网找官方歌词，逐句修正 ASR 误听。实测改过的例子：I'm no force / Trade my whole life / I broke you / You love it when I break skin / You feel pain without flinchin' / Give me tough love / My kind of love / Push me and choke me / one of your girls。

合并成句后存 `transcripts/歌词中英.csv`，四列：`start,end,en,cn`。

### 4. 双语排版（定式）
- 英文主行：`Segoe UI Black` 斜体 900，玫红 `#EF2650`，字号按长度 96/84/72px
- 中文副行：`Microsoft YaHei` 700，纯白，字距 7px，54/46px
- 两行 flex 列居中，gap 26px
- 底：`#scrim` 中心径向暗底 + 上下渐变
- 文字三层柔光阴影：近 `rgba(0,0,0,.55)`、中 `0 14px 36px rgba(0,0,0,.30)`、远 `0 26px 60px rgba(0,0,0,.14)`

### 5. 入出场动画（必须逐帧驱动）
**必须用 `window.film.frame(t)`**。OpenFilm 是确定性渲染，CSS 动画时钟不可靠，用 `animation` 会出现"贴图全透明消失"。

- 英文入场 0.46s：scale 1.16→1、translateY 34→0、opacity 0→1
- 中文延后 0.11s 跟进
- 出场 0.34s：上飘淡出

### 6. 背景（B 站 MV）
抓取：`python -m yt_dlp -f 30080`（1080p H.264，AV1/HEVC 之外最稳的一档）。

**必须剪掉片头标题卡**。实测《One Of The Girls》卡片区间 26.95–49.25s，整段删掉后 `trim + concat` 拼回。
卡片边界按 0.25s 抽帧确认，**切点宁可早 0.05s**，别留半帧红字。

### 7. 构图与氛围
- 背景放大 **150%**：`width:2880px; height:1620px; left:-480px; top:-270px`，`object-fit: cover`
- 遮幅：上下各 **130px** 黑边。用 `bars.html` 透明底页面画两条黑条，**不要用 PNG**（ffmpeg 生成的透明 PNG 到 OpenFilm 里 alpha 会丢，整屏变黑）
- 滤镜（ffmpeg 烤进素材）：
  ```
  eq=contrast=1.06:saturation=0.88
  colorbalance=bs=0.09:bm=0.05:rh=0.03
  gblur sigma=22 → blend screen 0.18
  noise=alls=6:allt=t+u
  vignette=PI/5
  ```

### 8. 导出
`openfilm film render`，`--loudness=-14`，30fps / 1920×1080 / h264_nvenc。95s 约 90s 出片。
另压 720p 预览版（crf26）——手机端打不开大文件，必须同时给。

## film.html 语法红线

- `<img>` **不能写闭合标签**
- 静帧 clip 必须带 `#t=0,秒`
- track 里**不能放裸 `<div>`**（要遮幅就单独写一个页面）
- 只允许 `scale` / `translate` / `rotate` 做动画，**禁用 `transform`、禁用 `left`/`top`**

## 踩过的坑

- **Studio 会自动重写 film.html**：补 `muted`、把 `#t=0,95.13` 收成素材实际长度 95.136。改完要以磁盘内容为准重新 render，别信页面里的旧状态。
- **桌面版会抢 4747**：`C:\Program Files\OpenFilm\OpenFilm.exe` 一起来，内置浏览器打开就是纯黑屏，控制台报 `Cannot read properties of undefined (reading 'hello')`。正解：杀掉全部 OpenFilm 进程，用 CLI 起 Studio，走带 key 的 `/open?…` 地址。
- 中文文件名加载失败，且 Studio 会把编码还原 → 素材一律用 ASCII 别名。
