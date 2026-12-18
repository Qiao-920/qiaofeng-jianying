# 剪映官方插件通道·能力矩阵与传参口径

实测环境：JianyingPro 11.9.0.14848（进程 JianyingProTray），通道 `mcp__jianying_mcp__*`（`editor` 类，legacy channel）。

## 一、工具族

| 工具 | 作用 | 关键参数 |
|---|---|---|
| `list_projects` | 列工程 | 可返回 totalMatched（量产账号动辄几千个） |
| `open_project` | 打开/就绪工程 | `kind="editor"`, `projectId`, `hostConversationId` |
| `get_agent_sessions` | 读会话/上下文版本 | `projectId`, `hostConversationId`, 可选 `resumeBoundSession=true` |
| `switch_agent_session` | 改绑宿主对话→工程会话 | `agentSessionId`, `expectedAgentSessionId`, `confirmed=true`, `requestId` |
| `create_project` | 只建空白工程 | `kind="editor"` |
| `create_and_submit_task` | 新建工程并跑任务 | 同上 + `prompt`, `attachments[]` |
| `open_and_submit_task` | 已有工程提交任务 | + `requestId`（唯一）、`prompt`、`attachments[{name,path}]` |
| `get_task` | 轮询 | `taskId`, `cursor`（用回执里的值） |
| `preview_video` | 发工程预览卡（不导出） | `projectId` + `editorPreview`（原样复制回执） |
| `export_video` | 导出 | 本 skill 不主动导出，导出由用户确认 |

## 二、剪映 Agent 内部动作（出现在 `steps[].title` / `events[].message`）

这些是**剪映 Agent 侧的动作名**，不是我们直接调用的一等工具。写 prompt 时用这些词命中率高：

`添加原始素材`、`分离音频`、`字幕识别`、`添加音效、音乐、音频`、`添加贴纸`、`移动片段在画布中的位置`、`片段画面缩放与比例`、`全局画面特效`、`调整音量`、`添加动画`、`更新文本字体配置`、`ASR语音理解`、`获取扩展工具的完整参数结构`。

## 三、真实传参口径（Agent 回报过的原始参数）

### 字幕样式（`更新文本字体配置`）

工具字段集合只有 5 项：**字体、字号、颜色、透明度、描边**。

```
font_description = "胶片感"          # 字体名直接写中文名
font_size        = "*=1.6"           # 注意是字符串表达式：*=倍数，不是磅值
trans_x          = 0                 # 绝对坐标，原点=画布中心
trans_y          = -900              # 绝对坐标；1920×1080 纵向口径按 1080 有效域
```

**不支持的**：阴影（不透明度/模糊/距离/颜色/角度）、发光（颜色/强度/范围）。传了也不会生效——不要假装成功，走 §8 的预设法。

### 贴纸/片段变换

```
scale_type = 0                       # 0=绝对缩放
scale_x    = 0.342                   # 与 scale_y 保持等值才不变形
scale_y    = 0.342
位置：像素坐标 (x, y) 或画布占比，两者都给更稳；原点画布左上角
```

倍率与像素无固定换算（工具读不回素材原始尺寸与外框 px）。经验：0.342 在 1920×1080 上不如 0.19 精确，最终以用户目视为准，按"大一号/小一号"按比例调整。

**trans 口径（实测确认，易写反）**：`trans_x/trans_y` 是相对**画布中心**的偏移，**y 轴反向**。

```
trans_x = cx − W/2
trans_y = H/2 − cy
```

1280×720 实测三处（「11月24日 (11)」三层位，scale 0.195/0.26）：

| 位 | trans_x | trans_y | 中心像素 |
|---|---|---|---|
| L 左 | −200 | −108 | (440, 468) |
| R 右 | 457 | −159 | (1097, 519) |
| T 头顶 | 35 | 148 | (675, 212) |

（对照历史值：trans_x=−476 / trans_y=−153 → 中心 (164, 513)，可反推公式成立。）

### 音量

```
背景音乐轨（轨道ID 例 1024）： -15 dB
原声轨（轨道ID 例 1001）：不动
```
回报必须带轨道 ID，防止误改原声。

### 画面特效

- 全局氛围特效（光斑飘落）：透明度 34、速度 2，覆盖 0~end，落在独立特效轨（例第 7 轨）。
- 限时开场特效（超大光斑）：只给时间范围 0~3s。
- 加之前先查重：Agent 会读时间线判断是否已存在同特效，避免叠两层。

### 动画

`添加动画`，类型分入场/出场；"渐显"字面属于入场动画，"渐隐"才是出场动画的淡出。用户说"末尾出场动画：渐显"时按淡出实现并回报实际动画名。

## 四、已知失败与对策

| 现象 | 原因 | 对策 |
|---|---|---|
| `agent_project_binding_mismatch` | 对话绑着别的工程 | §1 三步改绑 |
| `409 agent_session_changed` | expected 会话过期 | 重读 activeAgentSessionId 再用 |
| `editor_request_id_conflict` | requestId 跨入口复用 | 换新 requestId |
| `failed to resolve segment_id to long id ... segment_ids[7]` | Agent 拼错片段 ID | 无需人工；Agent 会重试，核对它是否重试成功 |
| `completed` 但时间线空 | 首轮新工程偶发不落盘 | 让用户目视；必要时同工程重跑一次 |
| `failed` + `failed to receive stream chunk: unexpected end of JSON input` | 单任务贴纸操作过多（实测 98 个片段：34 move + 64 add 必炸）；剪映侧流中断 | 拆成 ≤34 个操作/批串行提交（move / 头顶 / 补位），每批确认终态再下一批；失败轮通常**工程未被改动**，先 plan 只读盘点再补 |
| 一次提交 3 批合成 prompt | 同上，且部分完成难核对 | 一批一个动作组，回报可逐批验收 |
| 特效/音量/缩放读不回实际值 | 工具不回传生效值 | 只能用户看属性面板 |
| 贴纸 trans/scale 与 BGM 音量"读不到" | 只读工具不回传存储值，草稿也读不回 | 只读盘点只能给条目数与时间码；参数需回看上一轮回报 + 用户目视，不要声称回读确认 |
| 预览区截图带灰边（RGB≈38,38,38） | 不是纯黑边，黑边检测漏判 | 先打印首尾行/列均值定内容区，再换算坐标 |
