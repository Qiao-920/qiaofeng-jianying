# 切片自我介绍（OpenFilm 工程流程）

虚拟主播自我介绍口播的完整包装：绿幕抠像 → AI 背景 → 转写字幕 → 密排表情包 → 氛围/光效 → 配乐 → 导出 → B 站封面。
2026-11-30 实做样本：`D:\剪辑工作\11.30\11`（1920×1080 / 30fps / 19.4s，8 句字幕，23 张贴图）。

目录：1 工具与目录 · 2 绿幕抠像 · 3 AI 背景 · 4 音频与字幕 · 5 密排贴图 · 6 氛围与光效 · 7 配乐 · 8 film.html 语法 · 9 预览导出 · 10 交付 · 11 封面 · 12 核验清单

## 1. 工具与目录（Windows）

- OpenFilm CLI：`C:\Users\Administrator\AppData\Roaming\OpenFilm\bin\openfilm.cmd`（不在 PATH，必须完整路径）。`get` / `render` 必须 `Set-Location` 到项目目录再执行，否则报 not in a project。
- FFmpeg：`C:\Program Files\OpenFilm\resources\runtime\ffmpeg\ffmpeg.exe`（同目录有 ffprobe）。
- 直接双击 `OpenFilm.exe` 内置浏览器 4747 会黑屏（`openfilmNative` 未定义）；用 CLI `open` 启动独立 Studio。语法拿不准先 `openfilm.cmd --help` / `openfilm.cmd skill film` 重读，不凭记忆。
- 项目目录约定：

```
<项目>/
├── film.html            主工程（OpenFilm 时间线）
├── subtitles.html       字幕页     ├── effects.html    花瓣/星光/丁达尔
├── atmosphere.html      氛围滤镜页
├── assets/              主播-抠像.webm · 背景.png · 音频.wav · 配乐.mp3 · stickers/ · petal*.png
├── transcripts/         原始转写.vtt
├── cover/               封面候选帧 + 成品封面
└── .film/cache/look/    look 渲染缓存
```

PowerShell 坑：`foreach($t in 7.0)` 拼文件名会变成 `7.jpg`（数值被规范化），抽帧文件名用 `('{0:00.0}' -f $t).Replace('.','_')`。

## 2. 绿幕抠像

1. 先取一帧量幕布真实色，不要默认 `#00FF00`（实测 `#00FEA2`，按纯绿键控无效）。
2. 裁掉底部杂边（1920×1080 → 1920×1040），再按真实色 chromakey：`similarity 0.14`、`blend 0.04`。
3. 用户反馈"边缘锯齿有绿描边"两次后的终案：键控 → despill 去绿边 → alpha 腐蚀约 1px → 合并，输出 **VP9 / yuva420p 透明 WebM** `assets\主播-抠像.webm`（含原声，上轨时 `muted`，声音走独立音轨）。
4. 每次改参数都要 `look` 抽人物边缘局部给用户看，让用户明确验收绿边；用户没说"可以"就记为未验收。

## 3. AI 背景（两步法，保人物不变）

1. 选一帧睁眼正面帧 → 生图"人物不变，绿幕换同风格背景"。
2. 再对结果"去掉人物、补全背景" → 得到纯背景 `assets\背景.png`。
3. 纯背景垫底并放大溢出（top:-40, h:1160），避免边缘露底。

## 4. 音频与字幕

- 提取 `assets\音频.wav`；Whisper Large v3 Turbo 转写，原文存 `transcripts\原始转写.vtt`。
- **必须逐句核对**：ASR 错的按发音+语义校订（样本："愿意沉浮在姐姐妹里下的" → "愿意臣服在姐姐魅力之下的"），校订处在回报里点名请用户复核。
- 整理成句，记录每句起止秒数（样本 8 句：1.12–1.64 / 1.64–3.68 / 3.68–5.62 / 5.62–8.10 / 8.10–10.70 / 10.70–12.84 / 12.84–15.54 / 15.54–18.50）。
- 不用自动字幕轨，自写 `subtitles.html`：白 900 粗体 64px，紫光晕 `#9D4EDD` / `#8B5CF6`，黑 25% 阴影，弹入 0.25s、淡出 0.2s（用户给的截图样式）。

## 5. 密排贴图（每句 2–3 张）

- 用户说"没有表情包文件夹，你自己加"时，自行搜图下载（样本 23 张：句 1 两张、其余各 3 张），统一 300px 宽，存 `assets\stickers\`。
- 去背：`mediakit-cli image remove-image-background --image-url <path> --scene general`，返回 URL **24h 有效**，立刻下载落盘。
- 同轨 clip 不能重叠 → 贴图拆三条轨：**主排**（整句，奇句左/偶句右）、**头顶**（0→72%）、**补位**（28%→100%）。句长 <1.5s 只放 2 张。
- 1920×1080 参考位：主排左 (−700,−300) / 右 (520,−300)，头顶 (奇 −239 / 偶 221, y=−685)，补位原参考位会压脸 → 外移到奇句 x=1100、偶句 x=520、y≈140。统一 scale 0.8。
- 深色线条贴图加白描边 drop-shadow（`.stk`），否则在暗背景上看不见。
- 单批贴图操作 ≤34 个。

## 6. 氛围与光效

- `effects.html`：12 花瓣 + 24 光点 + 6 四角星；丁达尔光束 4 条 `.ray`（clip-path 梯形、blur 10px、呼吸 opacity）。
- `atmosphere.html`（顶层 iframe）：紫调 tone 0.16、人物 glow、顶部 beam、噪点 0.045、暗角。用户说"没氛围感"就加这一层，不要只调贴图。
- 人物边缘打光（要自然）：主播 video `filter: drop-shadow(-3px -2px 8px rgba(200,164,255,.5)) drop-shadow(0 0 22px rgba(150,110,230,.28))`。
- 背景模糊：背景 img `filter: blur(7px)`。

## 7. 配乐

- `openfilm get music-search <关键词>` 按文本情绪选（样本：温柔口播 → "八音盒梦境" 60bpm，CC0）。
- `--take` 必须用**完整 id**（`openfilm/audio/music/music-box-ambient-1d39c2.mp3`），短 id 失败；且在项目目录内执行。
- 落在 `assets/`，上轨 `volume="0.25"`；混音后配乐 peak 应比口播低约 8dB（样本 −27 vs −19）。

## 8. film.html 语法（已验证）

- `<section>` = 轨道，只允许 hidden/muted/locked/id/class/title/data-*/aria-*；clip = `<iframe|video|img|audio>`，clip 只允许 id/src/at/speed/volume/muted/class/style。
- 时间：`src="x.mp4#t=in,out"`，out 不得超文件长度；`at` 为入点。
- 动画：CSS `@keyframes`（只能 translate/scale/rotate）+ `animation`，贴图用 `popIn`（0→0.8 scale, 0.2s）和 `fadeOut`（`calc(var(--clip-length) - .2s)`）。
- 同轨 clip 重叠、`allowtransparency` 属性都会被校验拒绝。
- 轨道顺序（上→下）：氛围 iframe → 字幕 → 贴图主排 → 头顶 → 补位 → 主播 video（muted + 边缘光）→ effects → 背景 img → 口播 audio → 配乐 audio。

## 9. 预览与导出

- 预览：`openfilm film look` 可传多个时刻输出拼图；每次改层都 look 一次，上传后用 `<RichMediaCard>` 给用户看。
- 导出：项目目录内 `openfilm.cmd render --loudness=-14` → MP4 生成在 film.html 旁（582 帧 / 4 workers 约 70s）。
- 导出后 `ffprobe` 核对分辨率/帧率/时长，`ffmpeg -v error -i x.mp4 -f null -` 确认无解码错误，再抽 4 帧拼图核对与预览一致。

## 10. 交付

- `FileBatchUpload` 取 URL → `<RichMediaCard>` 展示；同时给本地绝对路径。
- 30MB+ 原片的分享链接在手机内置浏览器会**空白页**（用户截图反馈）。必须同时压一版手机预览：`-c:v libx264 -preset fast -crf 23 -vf scale=1280:720 -c:a aac -b:a 128k -movflags +faststart`（33.7MB → 2.6MB），并说明"预览看效果、原片用于发布"。

## 11. 封面（B 站）

**硬规则：进入封面环节前，必须先向用户询问「标题」和「CV」两项文案**（`interaction_ask` 两题或正文直接问）。用户没给就不生图，不沿用上一条的文案。

1. 选帧：从成片抽 3–5 帧（间隔取），拼图后挑**睁眼、表情正、脸没被贴图压**的一帧（样本 2.5s）。
2. 同一时刻从抠像源取干净人物：`ffmpeg -ss <t> -i assets\主播-抠像.webm -frames:v 1 -pix_fmt rgba cover\clean_<t>.png`，避免字幕/贴图被烤进封面。
3. 生图走 `image_edit`，模型按用户指定（用户说"5.5"→ Seedream 5.5，先读 `seedream-55`）；参考图 = 成片帧（人物与字体风格依据）+ 干净帧（人物不变依据）。
4. 固定要求（用户两轮反馈后的口径）：人物**肩部以上特写**、下缘截到肩膀；五官/发型/服装/配饰不变；紫白边缘光；背景强模糊 + 丁达尔；标题**必须是设计过的中文艺术字**（渐变填充 + 描边 + 外发光 + 笔画装饰），副标题同风格小一号；16:10 → 1920×1200；文字不遮脸。文案用中文引号标注。
5. 成品下载到 `cover\B站封面-<标题>.png`，不覆盖上一版；交付时列出改了什么、留了哪些可选方向。

## 12. 核验清单

- [ ] 绿边：用户明确验收
- [ ] 字幕：逐句核对，校订处已点名
- [ ] 贴图：三轨条目数、每句 ≥2 段重叠、三层起止错开、不压脸/字幕
- [ ] look：字幕/贴图/特效/滤镜/光效/配乐全部在画面里；底部无黑条
- [ ] 导出：ffprobe 参数正确、无解码错误、抽帧与预览一致
- [ ] 交付：手机预览版 + 原片路径都在对话里
- [ ] 封面：标题与 CV 已向用户确认；人物未改；肩部特写；艺术字
