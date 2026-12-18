# -*- coding: utf-8 -*-
"""
qiaofeng-jianying 启动前置：剪映缓存素材自动同步
================================================
每次调用 skill 先跑本脚本（限流 ≤30s），把本机剪映下载缓存里**新增**的
贴图和音频持久化进 skill 素材库，然后原任务照常执行。

## 比对判定（为什么不会重复导入）
主键 = 文件内容 SHA-256（内容相同即同一素材，与文件名/路径无关）。
- 跨调用：assets/sync/index.json 持久索引，hash 命中 → 跳过
- 同一次调用：内存 set 双去重；跨来源相同文件也只导入一次

## 分类判定
- 音频（mp3/wav/aac/m4a/flac/ogg）：ffprobe 时长 <8s → audio/sfx；≥8s → audio/music；
  ffprobe 失败按大小兜底（<2MB → sfx）
- 图片：png/webp/gif 解码查 alpha → 有透明 → image/sticker；全不透明 → image/frame；
  jpg/jpeg → image/frame
- 特效序列帧（同目录过半文件名带数字序号）整目录跳过——视频特效的中间产物，对剪辑无用
- 单文件上限：音频 30MB / 图片 20MB

## 增量探测
- effect（8.7 万文件的下载缓存）：**目录快照**。剪映每个下载素材占一个独立 ID 目录，
  只对比第一层目录列表，无新增 → 秒回。分批中断按目录记账，未处理目录下次重扫
  （hash 去重让已导入文件快速跳过）。缓存被清理无害：素材已持久化，重下的会是新目录。
- presets / texttpl（文件少）：mtime 增量（last_probe）。
- effect 图片只收近 90 天；配额 effect audio 100MB / image 400MB，收够即停。
"""
import os, sys, json, time, hashlib, subprocess, re
from datetime import datetime, timezone

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYNC = os.path.join(SKILL, "assets", "sync")
INDEX_F = os.path.join(SYNC, "index.json")
STATE_F = os.path.join(SYNC, "_state.json")

LOCALAPPDATA = os.environ.get("LOCALAPPDATA", "")
SOURCES = {
    "effect":   os.path.join(LOCALAPPDATA, r"JianyingPro\User Data\Cache\effect"),
    "presets":  r"D:\剪映\JianyingPro Presets\Combination\Resources",
    "texttpl":  os.path.join(LOCALAPPDATA, r"JianyingPro\User Data\Cache\AITextTemplate\Resource"),
}
SOURCE_ORDER = ("presets", "texttpl", "effect")   # 小而高价值的库优先

AUDIO_EXT = {".mp3", ".wav", ".aac", ".m4a", ".flac", ".ogg"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
AUDIO_MAX, IMAGE_MAX = 30 * 2**20, 20 * 2**20
TIME_BUDGET = 30.0
MAX_FILES = 600
SFX_SEC = 8.0
SEQ_PAT = re.compile(r"\d{2,}\.(?:png|jpe?g|webp)$", re.IGNORECASE)
QUOTA = {("effect", "audio"): 100 * 2**20, ("effect", "image"): 400 * 2**20}


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(2**20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def ffprobe_dur(p):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", p], capture_output=True, timeout=15)
        return float(out.stdout.strip())
    except Exception:
        return None


def has_alpha(p):
    try:
        out = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", p, "-frames:v", "1",
             "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True, timeout=20)
        d = out.stdout
        if not d or len(d) % 4:
            return False
        a = d[3::4]
        return (a < 250).mean() > 0.02
    except Exception:
        return False


def classify(kind, p, ext):
    if kind == "audio":
        d = ffprobe_dur(p)
        if d is None:
            sub = "sfx" if os.path.getsize(p) < 2 * 2**20 else "music"
        else:
            sub = "sfx" if d < SFX_SEC else "music"
        return os.path.join("audio", sub), d
    if ext in (".jpg", ".jpeg"):
        return os.path.join("image", "frame"), None
    return (os.path.join("image", "sticker") if has_alpha(p)
            else os.path.join("image", "frame")), None


def scan_dir_group(dp, img_cutoff):
    """扫描单个目录 → (候选列表, 是否序列帧目录)。序列帧目录只留音频。"""
    hits = []
    for dp2, _, fns in os.walk(dp):
        for fn in fns:
            ext = os.path.splitext(fn)[1].lower()
            kind = "audio" if ext in AUDIO_EXT else ("image" if ext in IMAGE_EXT else None)
            if not kind:
                continue
            fp = os.path.join(dp2, fn)
            try:
                st = os.stat(fp)
            except OSError:
                continue
            if st.st_size <= 0:
                continue
            if kind == "image" and img_cutoff and st.st_mtime < img_cutoff:
                continue
            hits.append((fp, kind, st.st_size, ext))
    if not hits:
        return [], False
    auds = [x for x in hits if x[1] == "audio"]
    imgs = [x for x in hits if x[1] == "image"]
    if imgs and len(imgs) > 60 and sum(1 for x in imgs if SEQ_PAT.search(x[0])) / len(imgs) > 0.6:
        return auds, True
    return hits, False


def effect_new_dirs(root, baseline):
    try:
        cur = set(os.listdir(root))
    except OSError:
        return []
    return sorted(d for d in cur if d not in set(baseline))


def walk_candidates(source_root, since_ts):
    """presets/texttpl：mtime 增量 → {目录: [候选]}，音频排前"""
    groups = {}
    cut = since_ts.timestamp() if since_ts else 0
    if not source_root or not os.path.isdir(source_root):
        return groups
    for dp, _, fns in os.walk(source_root):
        hits = []
        for fn in fns:
            ext = os.path.splitext(fn)[1].lower()
            kind = "audio" if ext in AUDIO_EXT else ("image" if ext in IMAGE_EXT else None)
            if not kind:
                continue
            p = os.path.join(dp, fn)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_size <= 0 or st.st_mtime <= cut:
                continue
            hits.append((p, kind, st.st_size, ext))
        if hits:
            hits.sort(key=lambda x: 0 if x[1] == "audio" else 1)
            groups[dp] = hits
    return groups


def main():
    t0 = time.time()
    index = load_json(INDEX_F, {})
    state = load_json(STATE_F, {})
    done_hashes = set(index.keys())
    used = {}
    for meta in index.values():
        cls = meta.get("class", "")
        if "/" in cls:
            key = (meta.get("source"), cls.split("/")[0])
            used[key] = used.get(key, 0) + meta.get("size", 0)

    report = {"started": now_iso(), "sources": {}, "imported": 0,
              "skipped_known": 0, "skipped_limit": 0, "errors": 0,
              "partial": False, "by_class": {}}
    budget_hit = False

    for src in SOURCE_ORDER:
        root = SOURCES[src]
        st = state.get(src, {})
        rep = {"new_candidates": 0, "imported": 0, "skipped_known": 0}
        processed_dirs = set()
        pending_dirs = 0

        if src == "effect":
            baseline = st.get("dir_list") or []
            img_cutoff = time.time() - 90 * 86400
            new_dirs = effect_new_dirs(root, baseline)
            pending_dirs = len(new_dirs)
            rep["new_candidates"] = len(new_dirs)
            groups = {}
            for d in new_dirs:
                if time.time() - t0 > TIME_BUDGET:   # 扫描阶段也要计入预算
                    budget_hit = True
                    break
                dp = os.path.join(root, d)
                if os.path.isdir(dp):
                    hits, is_seq = scan_dir_group(dp, img_cutoff)
                    if not hits:
                        processed_dirs.add(d)        # 无候选目录直接记账，避免每次重扫
                    else:
                        groups[d] = hits
        else:
            last = datetime.fromisoformat(st["last_probe"]) if st.get("last_probe") else None
            groups = walk_candidates(root, last)
            rep["new_candidates"] = sum(len(v) for v in groups.values())

        for gdir, cands in groups.items():
            if time.time() - t0 > TIME_BUDGET or report["imported"] >= MAX_FILES:
                budget_hit = True
                break
            dir_ok = True
            for p, kind, size, ext in cands:
                if time.time() - t0 > TIME_BUDGET or report["imported"] >= MAX_FILES:
                    budget_hit = True
                    dir_ok = False
                    break
                limit = AUDIO_MAX if kind == "audio" else IMAGE_MAX
                if size > limit:
                    report["skipped_limit"] += 1
                    continue
                try:
                    h = sha256(p)
                except OSError:
                    report["errors"] += 1
                    continue
                if h in done_hashes:
                    report["skipped_known"] += 1
                    rep["skipped_known"] += 1
                    continue
                sub_path, dur = classify(kind, p, ext)
                cls = sub_path.split("/")[0]
                qkey = (src, cls)
                if qkey in QUOTA and used.get(qkey, 0) + size > QUOTA[qkey]:
                    report["skipped_limit"] += 1
                    continue
                dst_dir = os.path.join(SYNC, sub_path.replace("/", os.sep))
                os.makedirs(dst_dir, exist_ok=True)
                dst = os.path.join(dst_dir, f"jy_{src}_{h[:8]}{ext}")
                if os.path.exists(dst):
                    n = 2
                    while os.path.exists(dst.replace(h[:8], f"{h[:8]}_{n}")):
                        n += 1
                    dst = dst.replace(h[:8], f"{h[:8]}_{n}")
                try:
                    with open(p, "rb") as fi, open(dst, "wb") as fo:
                        while True:
                            b = fi.read(2**20)
                            if not b:
                                break
                            fo.write(b)
                except OSError:
                    report["errors"] += 1
                    dir_ok = False
                    continue
                rel = os.path.relpath(dst, SKILL).replace("\\", "/")
                index[h] = {"path": rel, "source": src, "orig": p, "size": size,
                            "class": sub_path.replace("\\", "/"),
                            "duration": round(dur, 2) if dur else None,
                            "imported": now_iso()}
                done_hashes.add(h)
                used[qkey] = used.get(qkey, 0) + size
                report["imported"] += 1
                rep["imported"] += 1
                ck = sub_path.replace("\\", "/")
                report["by_class"][ck] = report["by_class"].get(ck, 0) + 1
            if dir_ok:
                processed_dirs.add(gdir)

        report["sources"][src] = rep

        # 状态更新：effect 只把「处理完的目录」并入基线，没处理完的下次重扫
        if src == "effect":
            state[src] = {"dir_list": sorted(set(baseline) | processed_dirs),
                          "pending": pending_dirs - len(processed_dirs)}
        elif src != SOURCE_ORDER[-1] or not budget_hit:
            state[src] = {"last_probe": now_iso(), "new_candidates": rep["new_candidates"]}

    save_json(INDEX_F, index)
    save_json(STATE_F, state)
    report["finished"] = now_iso()
    report["elapsed_s"] = round(time.time() - t0, 1)
    report["index_total"] = len(index)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    sys.exit(2 if budget_hit else 0)


if __name__ == "__main__":
    main()
