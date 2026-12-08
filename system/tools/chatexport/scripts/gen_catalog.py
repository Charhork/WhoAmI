#!/usr/bin/env python3
"""从 channels.json 生成 docs/CHANNEL-CATALOG.md"""
import json, io, os, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "channels.json")
OUT = os.path.join(BASE, "docs", "CHANNEL-CATALOG.md")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

ACQ = {
    "local-jsonl": "本地 JSONL",
    "local-db": "本地数据库",
    "local-sqlite": "本地 SQLite",
    "local-markdown": "本地 Markdown",
    "local-json": "本地 JSON",
    "local-logs": "本地日志",
    "official-cli": "官方 CLI",
    "official-export": "官方导出",
    "official-api": "官方 API",
    "web-private-api": "网页私域 API",
    "browser-extension": "浏览器扩展",
    "dom-scrape": "DOM 抓取",
    "gui-automation": "GUI 自动化",
    "clipboard-ocr": "剪贴板/OCR",
    "manual": "手动复制",
}
STATUS = {"implemented": "✅ 已实现", "catalogued": "📖 已登记", "planned": "🧩 计划中"}
INC = {"message-id": "消息 ID", "offset": "字节 offset", "message-index": "消息序号",
       "session": "会话级", "snapshot": "整包快照", "request": "请求级", "manual": "手动", "unknown": "待定"}

data = json.load(io.open(SRC, encoding="utf-8"))
rows = data["channels"]
cats = data["categories"]

lines = ["# 渠道目录（Channel Catalog）", "",
         f"> 机器可读源：`channels.json`｜共 **{len(rows)}** 个渠道｜更新：{data['updated']}",
         "> 状态：✅ 已实现 · 📖 已登记方案（未实现） · 🧩 计划中",
         "> **说明**：`acquisition` 是候选抓取方式，实际可用性需逐项核实；平台私有接口可能随时变化。", ""]

lines.append("## 总览")
lines.append("")
lines.append("| 类别 | 渠道数 | 已实现 |")
lines.append("|---|---|---|")
for c in cats:
    sub = [r for r in rows if r["category"] == c["id"]]
    lines.append(f"| {c['name']} | {len(sub)} | {sum(1 for r in sub if r['status']=='implemented')} |")
lines.append("")

for c in cats:
    sub = [r for r in rows if r["category"] == c["id"]]
    sub.sort(key=lambda r: (0 if r["status"] == "implemented" else 1, r["name"]))
    lines.append(f"## {c['name']}（{len(sub)}）")
    lines.append("")
    lines.append("| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in sub:
        acq = " / ".join(ACQ.get(a, a) for a in r["acquisition"])
        inc = INC.get(r["incremental"], r["incremental"] or "-")
        lines.append(f"| `{r['id']}` | {r['name']} | {r['vendor']} | {acq} | {inc} | {r['stability']} | {STATUS.get(r['status'], r['status'])} | {r['notes']} |")
    lines.append("")

lines.append("## 怎么新增一个渠道")
lines.append("")
lines.append("1. 在 `channels.json` 里加一条（id 用小写连字符）")
lines.append("2. 按 `docs/ADAPTER-SPEC.md` 判断能否做成 adapter")
lines.append("3. 在 `docs/ACQUISITION-METHODS.md` 里补该平台的抓取路径")
lines.append("4. 跑 `python scripts/gen_catalog.py` 重新生成本页")
lines.append("")

io.open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("wrote", OUT, "channels:", len(rows))
