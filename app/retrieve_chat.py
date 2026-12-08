#!/usr/bin/env python3
"""网页问答的本地候选证据；输入和输出均使用 JSON，不调用模型。"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'system' / 'tools'))
import retrieve
import search

FILLERS = re.compile(r'我(?:的|曾经|之前|最近|上次|以前|会|是|有|在|对|想|要|和|跟|为什么|怎么|什么时候|哪些|什么)?|请问|帮我|帮忙|一下|告诉|记录|资料|问题|是否|有没有|怎么样|为什么|什么时候|哪些|什么|如何|怎么|觉得|关于|有关|最近|之前|以前|多少|这个|那个|可以|一下|以及|一下|了吗|吗|呢|的|了|和|与|是|有|过|在')


def keywords(question):
    clean = FILLERS.sub(' ', question.casefold())
    chunks = re.findall(r'[a-z0-9][a-z0-9_-]*|[\u4e00-\u9fff]+', clean)
    words = []
    for chunk in chunks:
        if len(chunk) < 2:
            continue
        if re.fullmatch(r'[\u4e00-\u9fff]+', chunk) and len(chunk) > 4:
            words.extend(chunk[i:i + 2] for i in range(len(chunk) - 1))
        else:
            words.append(chunk)
    return list(dict.fromkeys(words))[:12]


def run(request):
    question = request['question']
    words = keywords(question + ' ' + request.get('context', '') + ' ' + ' '.join(request.get('terms', [])))
    if not words:
        return {'results': [], 'notice': '未能提取有效关键词，请使用更具体的词语重新提问。', 'level': request['level'], 'errors': 0}
    level = request['level']
    if level == 'auto':
        level = retrieve.initial_level(question)
    stages = ['quick', 'detail'] if level == 'quick' else [level]
    all_errors = set()
    for stage in stages:
        candidates = {}
        for word in words:
            hits, errors, _ = search.search(search.ROOT, [word], include_sensitive=request.get('include_sensitive', False), limit=50, scopes=retrieve.LEVELS[stage])
            all_errors.update(error['path'] for error in errors)
            for hit in hits:
                key = (hit['path'], hit['line'])
                if key not in candidates:
                    candidates[key] = dict(hit, score=0)
                candidates[key]['score'] += len(word)
        if candidates or stage == stages[-1]:
            selected = sorted(candidates.values(), key=lambda h: (-h['score'], h['path'], h['line']))[:8]
            results = []
            for item in selected:
                try:
                    lines = (search.ROOT / item['path']).read_text(encoding='utf-8').splitlines()
                    start, end = max(0, item['line'] - 3), min(len(lines), item['line'] + 2)
                    excerpt = '\n'.join(f'{i + 1}: {lines[i][:500]}' for i in range(start, end))[:1800]
                    results.append({'path': item['path'], 'line': item['line'], 'heading': item['heading'][:300], 'excerpt': excerpt})
                except (OSError, UnicodeError):
                    all_errors.add(item['path'])
            return {'results': results, 'level': stage, 'errors': len(all_errors), 'keywords': words,
                    'notice': '关键词匹配可能遗漏换种说法的记录；仅搜索文本文件，结果不代表已查全。'}


if __name__ == '__main__':
    try:
        request = json.load(sys.stdin)
        print(json.dumps(run(request), ensure_ascii=False))
    except (KeyError, TypeError, ValueError):
        sys.exit(1)
