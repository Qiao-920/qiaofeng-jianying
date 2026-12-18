# 切片自我介绍（虚拟主播口播）

实做基准：`D:\剪辑工作\11.30\11`（晓晓Blithe，19.4s，8 句，23 张贴图，六轨）。

## 流程

### 1. 抠像（绿边就回这一步）
- 先**量幕布真实色**，不要默认 `#00FF00`。实测样本是 `#00FEA2`
- `chromakey similarity=0.14 : blend=0.04`
- → `despill` → alpha 腐蚀 1px → 输出 VP9 `yuva420p` 透明 WebM
- 用户反馈绿边，回到这一步，用 `openfilm film look` 出边缘局部图给用户验收

### 2. 背景
两步生图：① 人物不变换背景 ② 去人物补全背景。纯背景垫底放大溢出，人物层叠在上面。

### 3. 音频与字幕
- 提 wav → 转写 → **逐句核对校订**（校订处点名请用户复核，不要静默改）
- 自写 `subtitles.html`：白 900 粗体 64px、紫 `#9D4EDD` / `#8B5CF6` 光晕
- 入场弹入 0.25s / 出场淡出 0.2s，用 `window.film.frame(t)` 驱动

### 4. 密排贴图
- 三轨：主排 / 头顶 / 补位，按时间错开
- 补位外移，不压脸
- 统一 `scale 0.8`
- 素材：梗图库 `assets\meme\`（63 张）优先；`assets\stickers\`（103 张）需客户明说
- 去底：白底 `multiply` / 黑底 `screen`

### 5. 氛围与光效
- `effects.html`：花瓣 / 星光 / 丁达尔光束
- `atmosphere.html`：紫调滤镜层
- 主播 video 加 `drop-shadow` 边缘光
- 背景 `blur(7px)`

### 6. 配乐
`openfilm media get music-search` 按文本情绪选。`--take` 用完整 id，在项目目录内执行。音轨 `volume=0.25`。

### 7. 预览与导出
- 每改一层 `openfilm film look` 一次并发图
- 项目目录内 `openfilm film render --loudness=-14`
- ffprobe + 抽帧核对

### 8. 交付
- 手机端打不开原片 → 必须同时压 720p `crf23` + `faststart` 预览版
- 给用户：URL + 本地路径

### 9. 封面
**先问「标题」和「CV」两项文案**，拿到后再生图。不沿用上一条，不自己拟。

- 从成片挑睁眼帧 + 从抠像源取同时刻干净帧
- 固定口径：人物肩部以上特写不变、紫白边缘光、背景强模糊 + 丁达尔、**中文艺术字**标题
- 尺寸 16:10 / 1920×1200
- 成品存 `cover\`，不覆盖旧版

> 封面生图不在 OpenFilm 里做（OpenFilm 没有生图能力）。如果要用 AI 生图，明确告诉用户"这一步需要外部工具"，不要假装能生成。

## film.html 语法红线

- `<img>` 不写闭合标签
- 静帧 clip 带 `#t=0,秒`
- track 里不放裸 `<div>`
- 遮幅用透明底页面画，不用 PNG
- 动画只用 `scale` / `translate` / `rotate`
