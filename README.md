# qiaofeng-jianying · 剪辑总流程 Skill

给 AI 剪辑助手用的「剪辑总流程」Skill：**歌排视频 / 切片视频 / 切片自我介绍** 三种模式统一一个入口，封面单独成节。
规格全部来自真实交付里量出来的参数（贴图 360、三层位坐标、音效逐句对齐、运镜锚点、字幕字体、响度 −13 ~ −14 LUFS 等），不是泛泛的方法论。

## 三种模式

| 模式 | 路线 | 现行规格 | 详版 / 档案 |
|---|---|---|---|
| 歌排视频（中英双语歌词） | OpenFilm 工程 | `references/lyrics.md` | `references/song-lyrics-openfilm.md` |
| 切片视频（直播切片 / 口播切条） | **OpenFilm 工程（默认）**；用户点名剪映才走剪映官方插件通道 | `SKILL.md` 第一部分 + `references/slice.md` + `references/stickers.md` | `references/slice-template.md`、`capability-matrix.md`、`task-prompts.md`、`legacy-full-1214.md` |
| 切片自我介绍（虚拟主播口播） | OpenFilm 工程 | `references/intro.md` | `references/intro-slice-openfilm.md` |
| 封面（全模式） | — | `references/cover-bilibili.md` | — |

## 目录结构

```
qiaofeng-jianying/
├── SKILL.md                # 总入口（唯一真源，先读这个）
├── openfilm.json           # OpenFilm 原生 skill 清单（title / summary / details 多语言）
├── agents/doubao.yaml      # 豆包侧 agent 声明
├── references/             # 各模式流程手册（lyrics / slice / intro / stickers / cover / 档案）
├── scripts/
│   ├── measure_boxes.py    # 贴图 / 字幕位盒测量
│   └── sync_jy_cache.py    # 剪映缓存素材增量同步到 assets/sync
└── assets/
    ├── meme/               # 玩梗贴图库 1593 张 + index.csv
    ├── stickers/           # 自有表情包 103 张 + index.md / index.csv
    ├── sfx/                # 精编音效 19 个
    ├── sfx_cj/             # 剪映音效 246 个 + index.csv
    ├── sync/               # 剪映缓存同步落盘（audio 56 / image 5300 + index.json）
    └── fx-template.html    # 特效模板
```

## 使用

**WorkBuddy / 豆包**：把整个目录放进 skills 目录（例如 `~/.workbuddy/skills/qiaofeng-jianying`），或直接 clone：

```bash
git clone https://github.com/Qiao-920/qiaofeng-jianying.git ~/.workbuddy/skills/qiaofeng-jianying
```

**OpenFilm 客户端**：放到 `~/.openfilm/skills-installed/qiaofeng-jianying/`（需要 `openfilm.json`，已带）。

触发示例：`用这个 skill 剪`、`歌排`、`切片`、`自我介绍视频`、`加表情包贴图`、`每句字幕都配图`、`做封面`。

> 说明：`SKILL.md` 与 `references/` 里写死了作者本机的路径（如 `D:\剪辑ai项目\...`、剪映草稿目录等），换机器用时按自己的环境改路径即可；`assets/sync/` 是本机剪映缓存落盘，本机无需手动维护，跑 `scripts/sync_jy_cache.py` 可增量更新。

## 素材来源与版权

- `assets/meme`、`assets/stickers`、`assets/sfx_cj`、`assets/sync` 的图片 / 音频来自本机剪映缓存与网络表情包，仅作个人学习与剪辑参考，版权归原作者所有；如涉侵权请联系删除。
- 文字规格、脚本与流程文档为作者原创。
