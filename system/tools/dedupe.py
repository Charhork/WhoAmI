#!/usr/bin/env python3
"""dedupe：语义重复/近重复候选发现（只读）

范围：data/45-learning、data/55-media、data/60-wiki（不含 data/10-journal 和 data/90-archive）
方法：标题 2-gram Jaccard + 内容 5-gram Jaccard
产出：system/reports/dedupe-report.md

只输出候选对，不做聚类/不自动改。
判定：内容高度重叠 或（标题高度相似且内容有重叠）。
"""
import os, re, io, sys, glob

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPORT = os.path.join(ROOT, "system", "reports", "dedupe-report.md")
DIRS = ["data/45-learning", "data/55-media", "data/60-wiki"]


def clean(text):
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`\n]*`", "", text)
    text = re.sub(r"\[\[([^\]|]+)(\|[^\]]+)?\]\]", r"\1", text)
    text = re.sub(r"[#>*_\-|]", "", text)
    return re.sub(r"\s+", "", text)


def shingles(s, n=5):
    return {s[i:i + n] for i in range(0, max(0, len(s) - n + 1))}


def norm_title(t):
    t = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", t)
    t = re.sub(r"[（(].*?[）)]", "", t)
    return re.sub(r"[^\w\u4e00-\u9fff]", "", t.lower())


def title_grams(t, n=2):
    t = norm_title(t)
    return {t[i:i + n] for i in range(0, max(0, len(t) - n + 1))}


def load():
    docs = []
    for d in DIRS:
        for p in glob.glob(os.path.join(ROOT, d, "**", "*.md"), recursive=True):
            txt = io.open(p, encoding="utf-8", errors="replace").read()
            title = ""
            for line in txt.splitlines():
                if line.startswith("# "):
                    title = line[2:].strip()
                    break
            body = clean(txt)
            if len(body) < 200:
                continue
            docs.append({"rel": os.path.relpath(p, ROOT).replace("\\", "/"),
                         "title": title or os.path.basename(p)[:-3],
                         "len": len(body), "sh": shingles(body), "tg": title_grams(title)})
    return docs


def main():
    docs = load()
    pairs = []
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            a, b = docs[i], docs[j]
            cj = len(a["sh"] & b["sh"]) / (len(a["sh"] | b["sh"]) or 1)
            tj = len(a["tg"] & b["tg"]) / (len(a["tg"] | b["tg"]) or 1)
            if cj >= 0.50 or (tj >= 0.70 and cj >= 0.15):
                pairs.append((max(cj, tj), cj, tj, a, b))
    pairs.sort(reverse=True)

    lines = ["# 语义重复候选报告", "", f"扫描 {len(docs)} 篇；候选 {len(pairs)} 对", "",
             "> 判定：内容 5-gram Jaccard ≥0.50，或（标题 2-gram Jaccard ≥0.70 且内容 ≥0.15）。",
             "> 只列候选，不自动改。", ""]
    for n, (score, cj, tj, a, b) in enumerate(pairs, 1):
        canon = a if a["len"] >= b["len"] else b
        lines += [f"## {n}. {a['rel']} ↔ {b['rel']}", "",
                  f"- 内容重叠：{cj:.2f}｜标题相似：{tj:.2f}｜建议主篇：`{canon['rel']}`",
                  f"- 字数：{a['len']} / {b['len']}", ""]
    lines += ["---", "",
              "处理规则：", "",
              "1. 同一主题、内容高度重叠 → 合并到主篇，旧篇移入 `data/90-archive/merged/YYYY-MM-DD/`，原位置留跳转。",
              "2. 互补而非重复 → 建/更新主题索引页，互链，不合并。",
              "3. 事实矛盾 → 保留双方，标 `⚠️ 矛盾待核`，报告中列出，不擅自选。", ""]
    io.open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"docs {len(docs)}｜候选 {len(pairs)}｜报告 {REPORT}")
    for score, cj, tj, a, b in pairs[:8]:
        print(f"  {a['rel']} ↔ {b['rel']}  内容{cj:.2f}/标题{tj:.2f}")


if __name__ == "__main__":
    main()
