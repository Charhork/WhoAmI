#!/usr/bin/env python3
"""tidy：结构整合体检 + 安全自动修复 + 热状态快照

体检：
  1) 孤儿文件                      2) 断链                  3) 命名违规
  4) 待办标记                      5) 大文件 >1MB           6) 豆包基线
  7) git 状态                      8) 90 天内关键日期       9) journal 断档（git + opencode.db 双源）
  10) 编码（非 UTF-8 的文本文件）  11) inbox 积压           12) auto-tidy 上次运行状态
  13) 热状态快照是否落后于档案

自动修复（--fix，全部是机械操作）：
  A. 断链：唯一模糊匹配则替换
  B. 孤儿：追加到 INDEX「索引补遗」
  C. 统计：INDEX 里 playbooks / answers / concepts 篇数
  D. INDEX 模块表：状态列末尾维护「· 更新 MM-DD」（该文件最近一次提交日；只追加日期，不改写原状态文字）
  E. 热状态快照：重新生成 AGENTS.md 底部 HOT_CONTEXT 区块的动态段
     （在用药 / 近期症状 / 进行中事项 / 最近日记 / 系统提示）；HOT_STATIC 标记之间的人工段原样保留

用法：
  python tidy.py                         # 只体检，生成 system/reports/tidy-report.md
  python tidy.py --fix --dry-run         # 预览可自动修复项
  python tidy.py --fix                   # 应用安全修复
  python tidy.py --snapshot [--dry-run]  # 只刷新热状态快照（存档收尾时用，不写报告）

安全边界：
  - 只改 INDEX、AGENTS.md 的 HOT_CONTEXT 区块及 data/ 内的 wiki、学习、生活、健康、规划和项目目录
  - 不改 data/10-journal / data/90-archive（历史只追加）
  - 只做机械修复；合并重复、矛盾判断仍由 AI/用户完成
"""
import os, re, io, subprocess, json, sys, argparse
from datetime import datetime, date, timedelta

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPORT = os.path.join(ROOT, "system", "reports", "tidy-report.md")
INDEX = os.path.join(ROOT, "INDEX.md")
AGENTS = os.path.join(ROOT, "AGENTS.md")
INBOX = os.path.join(ROOT, "data/00-inbox")
AT_STATUS = os.path.join(ROOT, "system", "logs", "auto-tidy-status.json")

CORE_DIRS = ["data/10-journal", "data/20-health", "data/30-life", "data/35-plans", "data/40-projects",
             "data/45-learning", "data/55-media", "data/60-wiki", "system"]
FIX_DIRS = ("data/60-wiki", "data/45-learning", "data/30-life", "data/20-health", "data/35-plans", "data/40-projects")
BAD_CHARS = re.compile(r"[\s\[\]{}()#!?*]")
LINK_RE = re.compile(r"\[\[([^\]|#]+)(\|[^\]]+)?\]\]")

# AGENTS.md 热状态快照区块的标记（脚本只动 START/END 之间；STATIC 之间永不改）
SNAP_START = "<!-- HOT_CONTEXT_START -->"
SNAP_END = "<!-- HOT_CONTEXT_END -->"
STATIC_START = "<!-- HOT_STATIC_START -->"
STATIC_END = "<!-- HOT_STATIC_END -->"
SNAP_TS_RE = re.compile(r"^> 动态段.*$", re.M)      # 生成时间那一行：比较是否过期时忽略
UPD_RE = re.compile(r"\s*·\s*更新\s*\d{2}-\d{2}$")   # INDEX 状态列末尾的「· 更新 MM-DD」


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def all_md():
    for d in CORE_DIRS:
        base = os.path.join(ROOT, d)
        for root, dirs, files in os.walk(base):
            dirs[:] = [x for x in dirs if x not in (".git", "__pycache__")]
            if rel(root).startswith(("system/tools", "system/reports", "system/logs")):
                continue
            for f in files:
                if f.endswith(".md") and f != "tidy-report.md":
                    yield os.path.join(root, f)


def read(p):
    return io.open(p, encoding="utf-8", errors="replace").read()


def strip_code(text):
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`\n]*`", "", text)
    return text


def norm(s):
    s = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", s)
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "", s.lower())
    return s


# ---------- 小工具：Markdown 表格 / 单元格 ----------

def strip_md(s):
    """去掉加粗标记与反引号"""
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    return s.replace("`", "").strip()


def first_bold(s):
    m = re.search(r"\*\*(.+?)\*\*", s)
    return m.group(1).strip() if m else ""


def cut(s, n):
    s = re.sub(r"\s+", " ", strip_md(s))
    return s if len(s) <= n else s[: n - 1] + "…"


def split_row(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def md_table(text, *must, start=0):
    """找第一张表头同时含 must 关键词的表，返回 (数据行, 关键词→列号)；找不到返回 ([], {})"""
    lines = text[max(start, 0):].split("\n")
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("|") and all(k in s for k in must):
            hdr = split_row(s)
            idx = {k: next(j for j, h in enumerate(hdr) if k in h) for k in must}
            rows = []
            for ln2 in lines[i + 2:]:
                if not ln2.strip().startswith("|"):
                    break
                rows.append(split_row(ln2))
            return rows, idx
    return [], {}


# ---------- 热状态快照 ----------

def snap_meds():
    p = os.path.join(ROOT, "data/20-health", "medications.md")
    if not os.path.exists(p):
        return ["- （缺少 `data/20-health/medications.md`）"]
    rows, idx = md_table(read(p), "药品", "状态")
    out = []
    KW = ("在用", "自用", "常备", "使用", "到货", "应急", "药箱")
    for r in rows:
        if len(r) <= max(idx.values()):
            continue
        st, nm = r[idx["状态"]], r[idx["药品"]]
        if st.startswith("待购") or not any(k in st for k in KW):
            continue
        name = strip_md(nm)
        plain = re.split(r"[（(]", name)[0].strip()
        b = first_bold(nm)
        if not b and name.startswith("→"):              # 子行：药名写在后面几列
            b = first_bold(" ".join(r))
        label = plain + ("·" + b if b and b not in plain else "")
        out.append("- %s：%s" % (cut(label, 34), cut(st, 40)))
    return out or ["- （未能自动解析，请直接读 `data/20-health/medications.md`）"]


def snap_symptoms():
    d = os.path.join(ROOT, "data/20-health", "symptoms")
    files = sorted(f for f in os.listdir(d) if re.fullmatch(r"\d{4}-\d{2}\.md", f)) if os.path.isdir(d) else []
    if not files:
        return ["- （无症状月度日志）"]
    latest = files[-1]
    try:
        y, mo = map(int, latest[:-3].split("-"))
        age = (date.today() - date(y, mo, 1)).days
    except ValueError:
        return ["- （症状日志文件名异常：`symptoms/%s`）" % latest]
    if age > 45:
        return ["- 最近 45 天没有症状记录（最新日志 `symptoms/%s`）" % latest]
    parts = re.split(r"(?m)^## (\d{2}) (.+)$", read(os.path.join(d, latest)))
    found = []
    for i in range(1, len(parts) - 2, 3):
        dd, title, body = parts[i], parts[i + 1], parts[i + 2]
        if "已恢复" in title or "已恢复" in body or ("好转" in title and "✅" in title):
            continue
        deg = re.search(r"程度\s*(\d(?:-\d)?)", title)
        short = re.split(r"[（(]", title)[0].strip()
        found.append((dd, "- %s-%s %s%s" % (latest[:-3], dd, cut(short, 30),
                                            " · 程度 %s" % deg.group(1) if deg else "")))
    found.sort(reverse=True)
    return [x[1] for x in found[:5]] or ["- %s 的症状条目都已标恢复" % latest[:-3]]


def snap_todos():
    if not os.path.exists(INDEX):
        return ["- （缺少 INDEX.md）"]
    txt = read(INDEX)
    rows, idx = md_table(txt, "时间", "状态", start=txt.find("全局提醒"))
    out = []
    for r in rows:
        if len(r) <= max(idx.values()) or len(r) < 2:
            continue
        st = strip_md(r[idx["状态"]])
        # 只有"整件事已完成"的行才跳过（「接收已完成；待落户」这种半完成的要保留）
        if st.startswith("✅") or re.match(r"^(已完成|已修|已结案|已归档)", st):
            continue
        cell = r[1]
        lead = first_bold(cell) or re.split(r"[：:]", strip_md(cell))[0]
        out.append("- %s｜%s｜%s" % (cut(r[idx["时间"]], 20), cut(lead, 26), cut(st, 32)))
    return out or ["- （INDEX「全局提醒」总表为空或无法解析）"]


def snap_journal():
    d = os.path.join(ROOT, "data/10-journal", "notes")
    by_day = {}
    if os.path.isdir(d):
        for f in os.listdir(d):
            m = re.match(r"^(\d{4}-\d{2}-\d{2})(?:-(.+))?\.md$", f)
            if m:
                by_day.setdefault(m.group(1), []).append((m.group(2) or "", f))
    out = []
    for day in sorted(by_day)[-3:][::-1]:
        segs = []
        for topic, f in sorted(by_day[day]):              # 无主题后缀的主文件排最前
            txt = read(os.path.join(d, f))
            tags = re.search(r"(?m)^tags:\s*\[(.*?)\]", txt)
            body = re.sub(r"\A---\n[\s\S]*?\n---\n?", "", txt)
            hs = [strip_md(h) for h in re.findall(r"(?m)^##\s+(.+?)\s*$", body)]
            hs = [re.sub(r"^\d{1,2}:\d{2}\s*", "", h) for h in hs]
            hs = [re.sub(r"^第\s*\d+\s*段\s*[·:：\-—]?\s*", "", h) for h in hs]
            hs = [h for h in hs if h and not re.fullmatch(r"[\d\s]+", h)]
            if hs:
                segs.extend(hs)
            elif topic:
                segs.append(topic)
            elif tags and tags.group(1).strip():
                segs.append(tags.group(1).strip())
        uniq = []
        for s in segs:
            if s not in uniq:
                uniq.append(s)
        if uniq:
            out.append("- %s：%s" % (day, "；".join(cut(s, 24) for s in uniq[:5])))
    return out


def count_inbox():
    n, files = 0, []
    for root, dirs, fs in os.walk(INBOX):
        for f in fs:
            if f.lower() in ("readme.md", ".gitkeep"):
                continue
            n += 1
            files.append(os.path.relpath(os.path.join(root, f), INBOX).replace("\\", "/"))
    return n, sorted(files)


def snap_system():
    out = []
    if os.path.exists(AT_STATUS):
        try:
            st = json.load(open(AT_STATUS, encoding="utf-8"))
        except Exception:
            st = {}
        if st.get("last_run"):
            if st.get("ok"):
                out.append("- 上次 auto-tidy（%s）：正常" % st.get("last_run"))
            else:
                fl = st.get("failures") or []
                fl = [fl] if isinstance(fl, str) else list(fl)
                out.append("- ⚠️ 上次 auto-tidy（%s）有失败项：%s（见 `system/reports/auto-tidy-report.md`）"
                           % (st.get("last_run"), "；".join(fl) or "未知"))
    n, _ = count_inbox()
    if n:
        out.append("- inbox 有 %d 个文件未处理 → 本次存档时按「Inbox 处理 / 外部 AI 对话导入」顺带整理" % n)
    return out


def render_snapshot(txt, ts):
    m = re.search(re.escape(STATIC_START) + r"\n?([\s\S]*?)" + re.escape(STATIC_END), txt)
    static = (m.group(1) if m else "").strip("\n") or "> （静态段为空）"
    meds, sym, todo = snap_meds(), snap_symptoms(), snap_todos()
    jr, sysm = snap_journal(), snap_system()
    L = [
        "## 🔥 当前热状态快照（每次新会话第 0 秒必知）", "",
        "> 动态段（1–5）由 `python system/tools/tidy.py --fix`（或 `--snapshot`）生成，生成时间 " + ts + "。",
        "> 生成之后如有新的 journal / INDEX 改动，以文件为准；引用任何「进行中 / 待办」前先看它记录于哪天。", "",
        "### 0. 长期必知（人工维护，脚本不改）", "",
        STATIC_START, static, STATIC_END, "",
        "### 1. 在用药与常备（`data/20-health/medications.md`）", "",
    ] + meds + [
        "", "### 2. 近期症状（未标恢复的条目，`data/20-health/symptoms/`）", "",
    ] + sym + [
        "", "### 3. 进行中事项（`INDEX.md` ⏰ 总表）", "",
    ] + todo + [
        "", "### 4. 最近 3 个有日记的日子（`data/10-journal/notes/`）", "",
    ] + (jr or ["- （无日记）"]) + [
        "", "### 5. 系统提示（给 AI）", "",
    ] + (sysm or ["- 无异常"])
    return SNAP_START + "\n" + "\n".join(L).rstrip() + "\n" + SNAP_END


def snapshot_summary():
    n, _ = count_inbox()
    return "在用药 %d / 症状 %d / 待办 %d / 日记 %d 日 / inbox %d" % (
        len(snap_meds()), len(snap_symptoms()), len(snap_todos()), len(snap_journal()), n)


def update_snapshot(dry=False):
    """返回 (状态, 说明)。状态：updated / preview / unchanged / error"""
    if not os.path.exists(AGENTS):
        return "error", "AGENTS.md 不存在"
    txt = read(AGENTS)
    m = re.search(re.escape(SNAP_START) + r"[\s\S]*?" + re.escape(SNAP_END), txt)
    if not m:
        return "error", "AGENTS.md 缺少 HOT_CONTEXT_START/END 标记"
    old = m.group(0)
    if STATIC_START not in old or STATIC_END not in old:
        return "error", "快照区块缺少 HOT_STATIC_START/END 标记，为避免覆盖人工内容未改动"
    try:
        new = render_snapshot(txt, datetime.now().strftime("%Y-%m-%d %H:%M"))
        summary = snapshot_summary()
    except Exception as e:                      # 生成失败绝不写文件
        return "error", "生成失败（%s: %s）" % (type(e).__name__, e)
    if SNAP_TS_RE.sub("", new).strip() == SNAP_TS_RE.sub("", old).strip():
        return "unchanged", summary
    if not dry:
        io.open(AGENTS, "w", encoding="utf-8").write(txt[:m.start()] + new + txt[m.end():])
    return ("preview" if dry else "updated"), summary


# ---------- INDEX 模块表的「· 更新 MM-DD」 ----------

def git_file_dates():
    """路径 → 最近一次提交日（一次 git log 取全量）"""
    m = {}
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=false", "log", "--date=short", "--format=@%ad",
                            "--name-only", "--no-merges"], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        cur = None
        for ln in r.stdout.splitlines():
            s = ln.strip()
            if s.startswith("@"):
                cur = s[1:]
            elif s and cur and s not in m:
                m[s] = cur
    except Exception:
        pass
    return m


def resolve_path(p, dates):
    """INDEX 里的路径常省略模块前缀（如 `self/current.md`）；仅在唯一匹配时解析"""
    p = p.strip().lstrip("./")
    if p in dates:
        return p
    cands = [k for k in dates if k.endswith("/" + p)]
    return cands[0] if len(cands) == 1 else None


def index_dates(idx_text, dates):
    """给模块表状态列末尾补「· 更新 MM-DD」。只认表头含「文件」「状态」且不含「时间」的表"""
    lines = idx_text.split("\n")
    n, i = 0, 0
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("|") and "状态" in s and "文件" in s and "时间" not in s:
            hdr = split_row(s)
            si = next((j for j, h in enumerate(hdr) if "状态" in h), None)
            j = i + 2
            while si is not None and j < len(lines) and lines[j].strip().startswith("|"):
                cells = split_row(lines[j])
                if len(cells) > si:
                    m = re.search(r"`([^`]+?\.(?:md|json|py|ps1))`", cells[0])
                    key = resolve_path(m.group(1), dates) if m else None
                    if key:
                        cells[si] = UPD_RE.sub("", cells[si]) + " · 更新 " + dates[key][5:]
                        lines[j] = "| " + " | ".join(cells) + " |"
                        n += 1
                j += 1
            i = j
            continue
        i += 1
    return "\n".join(lines), n


# ---------- 体检 ----------

def scan():
    files = list(all_md())
    texts = {p: read(p) for p in files}
    index_text = read(INDEX) if os.path.exists(INDEX) else ""

    # 1) 孤儿
    orphans = []
    for p in files:
        r = rel(p)
        if r.startswith(("data/10-journal/notes/", "system/", "data/00-inbox/", "data/90-archive/")):
            continue
        base = os.path.basename(p)
        if base.lower() == "readme.md":
            continue
        stem = base[:-3]
        title = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", stem)
        vs = [v for v in {base, stem, title} if len(v) >= 4]
        if not vs:
            continue
        if any(v in index_text for v in vs):
            continue
        if any(any(v in texts[q] for v in vs) for q in files if q != p):
            continue
        orphans.append(p)

    # 2) 断链
    stems = {os.path.basename(p)[:-3]: p for p in files}
    norm_map = {}
    for s, p in stems.items():
        norm_map.setdefault(norm(s), []).append(s)
    broken = []
    for p in files:
        txt = strip_code(texts[p])
        for m in LINK_RE.finditer(txt):
            t = m.group(1).strip()
            if not t or "..." in t:
                continue
            if t in stems:
                continue
            broken.append((p, t, m.group(0)))

    # 3) 命名
    bad_names = [p for p in files if BAD_CHARS.search(os.path.basename(p))]

    # 4) 待办：不含 journal（历史只追加，里面的"待确认"是当时的状态）和"现状待确认"这个状态标签
    marks = {}
    for p in files:
        if rel(p).startswith("data/10-journal/"):
            continue
        n = len(re.findall(r"待确认|待补|待填|待落实|TODO", texts[p])) - texts[p].count("现状待确认")
        if n > 0:
            marks[rel(p)] = n

    # 5) 大文件
    big = []
    for root, dirs, fs in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in (".git", "__pycache__", "node_modules")]
        for f in fs:
            p = os.path.join(root, f)
            try:
                s = os.path.getsize(p)
            except Exception:
                continue
            if s > 1024 * 1024:
                big.append((s, rel(p)))
    big.sort(reverse=True)

    # 6) 豆包基线
    try:
        st = json.load(open(os.path.join(ROOT, "system", "tools", "doubao", "state.json"), encoding="utf-8"))
    except Exception:
        st = {}

    # 7) git
    try:
        r = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True)
        dirty = len([x for x in r.stdout.splitlines() if x.strip()])
    except Exception:
        dirty = 0

    # 8) 90 天内关键日期（data/40-projects / data/30-life / INDEX）
    today = datetime.now().date()
    upcoming = []
    date_re = re.compile(r"\b(202[6-9])-(\d{2})-(\d{2})\b")
    watch_prefixes = ("data/40-projects/", "data/30-life/identity/", "data/30-life/finance/", "data/30-life/people/", "data/30-life/home/")
    for p in files + ([INDEX] if os.path.exists(INDEX) else []):
        r_path = rel(p)
        if not (r_path == "INDEX.md" or r_path.startswith(watch_prefixes)):
            continue
        content = texts.get(p) or read(p)
        for line in content.splitlines():
            if "变更记录" in line or line.strip().startswith("- 2026-11-05："):
                continue
            for m in date_re.finditer(line):
                try:
                    dt = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                except ValueError:
                    continue
                delta = (dt - today).days
                if 0 <= delta <= 90 and dt != today:
                    snippet = re.sub(r"\s+", " ", line.strip())[:80]
                    upcoming.append((delta, str(dt), r_path, snippet))
    upcoming.sort(key=lambda x: (x[0], x[2]))
    seen_up = set()
    dedup_upcoming = []
    for item in upcoming:
        k = (item[1], item[2], item[3][:30])
        if k not in seen_up:
            seen_up.add(k)
            dedup_upcoming.append(item)

    # 9) journal 断档（逐日比对：git 提交 + OpenCode 本地 SQLite 会话活动）
    #    auto-tidy 自己的提交（"auto-tidy: 预提交/收尾"）只是把此前几天的改动扫进 git，不算当天有活动
    journal_gap = []
    try:
        notes_dir = os.path.join(ROOT, "data/10-journal", "notes")
        oc_db = os.path.expanduser("~/.local/share/opencode/opencode.db")
        oc_days = {}
        if os.path.exists(oc_db):
            try:
                import sqlite3
                con = sqlite3.connect(f"file:{oc_db}?mode=ro", uri=True, timeout=2)
                rows = con.execute("SELECT title, directory, time_updated FROM session_v2").fetchall()
                con.close()
                for title, d_path, t_up in rows:
                    if not t_up or not d_path or "whoami" not in d_path.lower():
                        continue
                    ts = t_up / 1000.0 if t_up > 1e11 else float(t_up)
                    dt_s = datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
                    oc_days.setdefault(dt_s, []).append(title or "未命名会话")
            except Exception:
                pass
        for i in range(3):
            dd = (date.today() - timedelta(days=i)).isoformat()
            r = subprocess.run(
                ["git", "-c", "core.quotepath=false", "log", f"--since={dd} 00:00:00", f"--until={dd} 23:59:59",
                 "--name-only", "--pretty=format:@%s"],
                cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
            )
            changed, sweep = set(), False
            for line in r.stdout.splitlines():
                s = line.strip()
                if s.startswith("@"):
                    sweep = s[1:].startswith("auto-tidy")
                elif s and not sweep and not s.startswith("system"):
                    changed.add(s)
            has_note = any(os.path.isfile(os.path.join(notes_dir, f)) for f in os.listdir(notes_dir)
                           if f.startswith(dd)) if os.path.isdir(notes_dir) else False
            oc_cnt = len(oc_days.get(dd, []))
            journal_gap.append((dd, bool(changed), has_note, oc_cnt))
    except Exception:
        pass

    # 10) 编码：文本文件必须是 UTF-8（PowerShell 以系统默认编码写入会混进 GBK 行）
    bad_enc = []
    for root, dirs, fs in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in (".git", "node_modules", "__pycache__")]
        for f in fs:
            if f.lower().endswith((".md", ".json", ".py", ".ps1", ".txt")):
                p = os.path.join(root, f)
                try:
                    txt = open(p, "rb").read().decode("utf-8")
                except UnicodeDecodeError:
                    bad_enc.append(rel(p) + "（非 UTF-8）")
                    continue
                except Exception:
                    continue
                # 合法 UTF-8 但含替换字符 = 曾被按错误编码读出再写回（2026-11-23 log.md 事故）；
                # 归档区与 inbox 的原始材料不查这一项
                if "\ufffd" in txt and not rel(p).startswith(("data/90-archive/", "data/00-inbox/")):
                    bad_enc.append(rel(p) + "（含乱码占位符 U+FFFD）")
    bad_enc.sort()

    # 11) inbox 积压
    inbox_n, inbox_files = count_inbox()

    # 12) auto-tidy 上次状态
    autotidy = {}
    if os.path.exists(AT_STATUS):
        try:
            autotidy = json.load(open(AT_STATUS, encoding="utf-8"))
        except Exception:
            autotidy = {}

    return {"files": files, "texts": texts, "orphans": orphans, "broken": broken,
            "bad_names": bad_names, "marks": marks, "big": big, "doubao": st,
            "dirty": dirty, "upcoming": dedup_upcoming, "journal_gap": journal_gap,
            "stems": stems, "norm_map": norm_map, "bad_enc": bad_enc,
            "inbox_n": inbox_n, "inbox_files": inbox_files, "autotidy": autotidy}


# ---------- 自动修复 ----------

def fix(data, dry=False):
    changes = []
    texts = dict(data["texts"])

    # A. 断链：唯一模糊匹配则替换
    for p, target, raw in data["broken"]:
        r = rel(p)
        if not (r.startswith(FIX_DIRS) or r == "INDEX.md"):
            continue
        cands = data["norm_map"].get(norm(target), [])
        if len(cands) != 1:
            continue
        old = f"[[{target}"
        new = f"[[{cands[0]}"
        if old in texts[p]:
            texts[p] = texts[p].replace(old, new)
            changes.append(f"断链：{r} [[{target}]] → [[{cands[0]}]]")

    # B. 孤儿：追加到 INDEX 的"索引补遗"
    if data["orphans"]:
        idx = texts.get(INDEX) or read(INDEX)
        if "## 索引补遗（tidy 自动）" not in idx:
            idx = idx.rstrip() + "\n\n## 索引补遗（tidy 自动）\n\n"
        add = []
        for p in data["orphans"]:
            r = rel(p)
            if not r.startswith(FIX_DIRS):
                continue
            stem = os.path.basename(p)[:-3]
            if f"[[{stem}]]" in idx:
                continue
            add.append(f"- [[{stem}]]（`{r}`）")
        if add:
            idx = idx.rstrip() + "\n" + "\n".join(add) + "\n"
            texts[INDEX] = idx
            changes.append(f"孤儿：{len(add)} 个已追加到 INDEX 索引补遗")

    # C. 统计：playbooks / answers / concepts 篇数
    idx = texts.get(INDEX) or read(INDEX)
    n_pb = len([p for p in data["files"] if rel(p).startswith("data/60-wiki/playbooks/") and not p.endswith("README.md")])
    n_ans = len([p for p in data["files"] if rel(p).startswith("data/60-wiki/answers/") and not p.endswith("README.md")])
    n_con = len([p for p in data["files"] if rel(p).startswith("data/60-wiki/concepts/") and not p.endswith("README.md")])
    new_idx = idx
    new_idx = re.sub(r"playbooks \d+ 篇", f"playbooks {n_pb} 篇", new_idx)
    new_idx = re.sub(r"answers \d+ 篇", f"answers {n_ans} 篇", new_idx)
    new_idx = re.sub(r"playbooks \d+ \+ answers \d+ \+ concepts \d+",
                     f"playbooks {n_pb} + answers {n_ans} + concepts {n_con}", new_idx)
    if new_idx != idx:
        texts[INDEX] = new_idx
        changes.append(f"统计：playbooks {n_pb} / answers {n_ans} / concepts {n_con}")

    # D. INDEX 模块表状态列：「· 更新 MM-DD」= 该文件最近一次提交日
    try:
        idx0 = texts.get(INDEX) or read(INDEX)
        idx1, n = index_dates(idx0, git_file_dates())
        if n and idx1 != idx0:
            texts[INDEX] = idx1
            changes.append(f"INDEX：{n} 行状态列刷新了「· 更新 MM-DD」")
    except Exception as e:
        changes.append(f"INDEX 更新日期失败（已跳过）：{e}")

    # E. 热状态快照
    snap_state, snap_msg = update_snapshot(dry)
    if snap_state == "updated":
        changes.append("热状态快照：已重新生成（" + snap_msg + "）")
    elif snap_state == "preview":
        changes.append("热状态快照：将重新生成（预览）（" + snap_msg + "）")
    elif snap_state == "error":
        changes.append("热状态快照：未改动——" + snap_msg)

    if not dry:
        for p, t in texts.items():
            if t != data["texts"].get(p):
                io.open(p, "w", encoding="utf-8").write(t)
    return changes, snap_state, snap_msg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--snapshot", action="store_true", help="只刷新 AGENTS.md 热状态快照，不写报告")
    args = ap.parse_args()

    if args.snapshot:
        state, msg = update_snapshot(dry=args.dry_run)
        label = {"updated": "热状态快照已重新生成", "preview": "热状态快照落后于档案（预览，未写入）",
                 "unchanged": "热状态快照已是最新", "error": "热状态快照未改动"}
        print(label[state] + "：" + msg)
        return

    data = scan()
    if args.fix:
        changes, snap_state, snap_msg = fix(data, dry=args.dry_run)
    else:
        changes, (snap_state, snap_msg) = [], update_snapshot(dry=True)

    snap_label = {"unchanged": "已是最新", "preview": "落后于档案（跑 --fix 或 --snapshot 刷新）",
                  "updated": "已刷新", "error": "未改动"}.get(snap_state, snap_state)
    at = data["autotidy"]
    at_fail = at.get("failures") or []
    at_fail = [at_fail] if isinstance(at_fail, str) else list(at_fail)

    lines = ["# 整合体检报告", "", f"生成：{datetime.now():%Y-%m-%d %H:%M}", ""]
    lines += [f"## 1) 孤儿文件：{len(data['orphans'])}", ""]
    lines += [f"- {rel(p)}" for p in sorted(data["orphans"])[:40]] + [""]
    lines += [f"## 2) 断链：{len(data['broken'])}", ""]
    lines += [f"- {rel(p)} → [[{t}]]" for p, t, _ in data["broken"][:40]] + [""]
    lines += [f"## 3) 命名违规：{len(data['bad_names'])}", ""]
    lines += [f"- {rel(p)}" for p in data["bad_names"][:30]] + [""]
    lines += [f"## 4) 待办标记（不含 journal 历史与「现状待确认」标签）：{sum(data['marks'].values())} 处，{len(data['marks'])} 个文件", ""]
    for x, n in sorted(data["marks"].items(), key=lambda kv: -kv[1])[:25]:
        lines.append(f"- {x}（{n}）")
    lines += [""]
    lines += [f"## 5) 大文件 >1MB：{len(data['big'])}", ""]
    lines += [f"- {x}（{s/1048576:.1f}MB）" for s, x in data["big"][:20]] + [""]
    lines += ["## 6) 豆包基线", "", f"- last_run: {data['doubao'].get('last_run', '从未')}",
              f"- 会话数: {len(data['doubao'].get('conversations', {}))}", ""]
    lines += ["## 7) git", "", f"- 未提交变更：{data['dirty']} 个路径", ""]
    lines += [f"## 8) 90天内到期与关键节点：{len(data['upcoming'])} 项", ""]
    for delta, dt_str, r_path, snippet in data["upcoming"][:20]:
        lines.append(f"- **{dt_str}**（剩 {delta} 天）`{r_path}`：{snippet}")
    lines += [""]
    lines += ["## 9) journal 断档检测（git + opencode.db 双源；auto-tidy 自己的提交不计为当天活动）", ""]
    for item in data.get("journal_gap", []):
        dd, has_change, has_note = item[0], item[1], item[2]
        oc_cnt = item[3] if len(item) > 3 else 0
        active = has_change or oc_cnt > 0
        flag = "OK" if has_note else ("⚠️ 有活动无journal（需回补）" if active else "无活动无journal（正常）")
        lines.append(f"- {dd}：{'有git改动' if has_change else '无git改动'} / OpenCode会话 {oc_cnt} 个 / "
                     f"{'有journal' if has_note else '无journal'} → {flag}")
    lines += ["", "## 10) 编码（非 UTF-8，或含乱码占位符 U+FFFD）：%d" % len(data["bad_enc"]), ""]
    lines += [f"- {x}" for x in data["bad_enc"][:20]] + [""]
    lines += [f"## 11) inbox 积压：{data['inbox_n']} 个文件", ""]
    lines += [f"- {x}" for x in data["inbox_files"][:20]] + [""]
    if not at:
        lines += ["## 12) auto-tidy 上次运行：还没有状态文件（新版 auto-tidy.ps1 尚未跑过）", ""]
    else:
        lines += [f"## 12) auto-tidy 上次运行（{at.get('last_run', '?')}）："
                  + ("正常" if at.get("ok") else "⚠️ 有失败项"), ""]
        lines += [f"- {x}" for x in at_fail[:10]] + [""]
    lines += [f"## 13) 热状态快照：{snap_label}（{snap_msg}）", ""]
    if changes:
        lines += ["## 自动修复" + ("（预览）" if args.dry_run else ""), ""] + [f"- {c}" for c in changes] + [""]
    io.open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    print(f"孤儿 {len(data['orphans'])}｜断链 {len(data['broken'])}｜命名 {len(data['bad_names'])}"
          f"｜待办 {sum(data['marks'].values())}｜大文件 {len(data['big'])}"
          f"｜编码 {len(data['bad_enc'])}｜inbox {data['inbox_n']}｜快照 {snap_label}")
    if changes:
        print(f"自动修复 {len(changes)} 项" + ("（预览）" if args.dry_run else ""))
        for c in changes:
            print("  -", c)
    print(f"报告：{REPORT}")


if __name__ == "__main__":
    main()
