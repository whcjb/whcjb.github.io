#!/usr/bin/env python3
"""_data/greenhill_items.json：格林希尔以西结印本版式里「纲目分条」逐段怎么排（悬挂 / 普通），layout JS 据此挂 class。

    python3 scripts/greenhill_item_layout.py      # 读 _site 里已生成的中英段落页，先确认 4001 已重建完

原书（各卷证人扫描，2026-12-08 看图 + OCR 词框实测）：
- 列经文纲目的短条（「1. A Vision of dry bones…, from the 1. ver. to the 11.」）多为悬挂排：
  条号缩约 2.8 字，正文与回行齐在约 4.3 字，子条再进一级。第一卷（1-4、5-12）、第五卷（30-1、32-1、33-1、37-1、34–36 章 OCR）都是。
- 第四卷是首行缩 1em、回行顶格（layout 原有 .gh-item 样式）；第三卷两种都有（16-7 一章里就混着）。
- 论述性的编号段（36:21「1. Gifts make not a man a Christian…」）是普通段落，不算分条。
做法：分条＝.gh-item，加上没标 class 的短编号段（< 160 字符，如 32-1「1\\. Is from the beginning…」；
紧跟在分条后面的编号段放宽到 < 400，如 4-1「2. A great famine…」。论述性编号段头一条就长，不会连带进来）。
每条先取卷默认（第一、二、五卷悬挂，第三、四卷普通；第二卷无胶片，照同期第一卷），
再用 OCR 实测覆盖：能匹配到原书那一行（匹配度 ≥ 0.85）、首行缩进在 0–4.5 字之间、且量得到第二行的，
回行缩进 1.5–6 字 → 悬挂，±0.6 字以内（顶格）→ 普通。
不带条号的并列条目没有通则，看过图的才写进 MANUAL。
段号是该页 .gh-content > p 的顺序；中文页与英文页逐段对齐（同一翻译单元），段数或编号段对不上的篇，中文页不套（zh: false）。
"""
import bisect
import difflib
import json
import re
from pathlib import Path

import numpy as np
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / '_site' / 'greenhill' / 'ezekiel'
RAW = ROOT / 'greenhill_raw' / 'ezekiel'
W = RAW / 'witness'
OUT = ROOT / '_data' / 'greenhill_items.json'

HANG_VOLS = {1, 2, 5}
# 看过图才定的不带条号并列条目：篇 → {样式: [英文段首]}；h＝悬挂（同分条），o＝贴边悬挂（首行缩半字、回行 1.6 字）
MANUAL = {
    '30-10': {'h': ['The efficient cause is', 'The instrumental are', 'The judgements repeated are']},   # v5/0025
    '32-1': {'o': ['First, The time of the', 'Secondly, The Tyranny', 'Thirdly, Gods judgements', 'Fourthly, The events']},  # v5/0073
}
RE_NUM = re.compile(r'^\s*\d+\s*\.?\s')


def vol_of(ch):
    return 1 if ch <= 5 else 2 if ch <= 13 else 3 if ch <= 19 else 4 if ch <= 29 else 5


def paras(html_path):
    """.gh-content > p 依次的 (文字, class, 段首所在原书页)。"""
    soup = BeautifulSoup(html_path.read_text(encoding='utf-8'), 'lxml')
    box = next((d for d in soup.select('div.gh-content') if 'cmp-calvin' not in d.get('class', [])), None)
    if box is None:
        return []
    pbs = box.select('span.gh-pb[data-p]')
    page = int(pbs[0]['data-p']) - 1 if pbs else None
    out = []
    for el in box.children:
        if getattr(el, 'name', None) is None:
            continue
        own = el.select('span.gh-pb[data-p]') if el.name != 'span' else [el]
        if el.name == 'p':
            c0 = el.contents[0] if el.contents else None   # 段首就是换页标记 → 这段从新页起
            starts_pb = getattr(c0, 'name', None) == 'span' and 'gh-pb' in c0.get('class', []) and c0.get('data-p')
            pg = int(c0['data-p']) if starts_pb else page
            out.append((el.get_text(' ', strip=True), el.get('class', []), pg))
        if own:
            page = int(own[-1]['data-p'])
    return out


# ── OCR 实测 ──
PL = {v: json.loads((W / f'v{v}/page_leaf.json').read_text()) for v in (1, 3, 4, 5)}
_lines = {}


def leaf_of(v, page):
    a = PL[v]
    i = max(0, bisect.bisect_right([p for p, _ in a], page) - 1)
    return page - a[i][0] + a[i][1]


def lines_of(v, leaf):
    if (v, leaf) in _lines:
        return _lines[v, leaf]
    f = W / f'v{v}/ocr/{leaf:04d}.json'
    L = None
    if f.exists():
        ws = [w for w in json.loads(f.read_text())['words'] if w[4] < 120 and w[3] < 500]
        ws.sort(key=lambda w: w[2] + w[4] / 2)
        hs = np.median([w[4] for w in ws]) if ws else 40
        L = []
        for w in ws:
            yc = w[2] + w[4] / 2
            if L and abs(yc - L[-1]['yc']) < hs * .5:
                L[-1]['w'].append(w)
                L[-1]['yc'] += (yc - L[-1]['yc']) / len(L[-1]['w'])
            else:
                L.append({'yc': yc, 'w': [w]})
        for l in L:   # 旁注与正文同一行时只留正文段（最宽的一段）
            l['w'].sort(key=lambda w: w[1])
            segs = [[l['w'][0]]]
            for w in l['w'][1:]:
                p = segs[-1][-1]
                (segs.append([w]) if w[1] - (p[1] + p[3]) > hs * 1.6 else segs[-1].append(w))
            main = max(segs, key=lambda g: g[-1][1] + g[-1][3] - g[0][1])
            l['w'], l['x'], l['t'] = main, main[0][1], ' '.join(w[0] for w in main)
    _lines[v, leaf] = L
    return L


def norm(s):
    s = s.lower().replace('ſ', 's').replace('s', 'f').replace('v', 'u').replace('j', 'i').replace('w', 'vv')
    return re.sub(r'[^a-z0-9]', '', s)


def measure(v, page, text):
    """(匹配度, 首行缩进字数, 回行缩进字数 or None)。"""
    t = norm(text)[:30]
    if len(t) < 6 or page is None:
        return 0, None, None
    best = None
    for leaf in (leaf_of(v, page), leaf_of(v, page) + 1):
        L = lines_of(v, leaf)
        for j, l in enumerate(L or []):
            q = difflib.SequenceMatcher(None, t, norm(l['t'])[:len(t)]).ratio()
            if best is None or q > best[0]:
                best = (q, L, j)
    if not best:
        return 0, None, None
    q, L, j = best
    near = [l for l in L[max(0, j - 12):j + 13] if len(l['w']) >= 5]
    if len(near) < 6:
        return q, None, None
    margin = np.percentile([l['x'] for l in near], 20)
    em = np.median(np.diff([l['yc'] for l in near])) / 1.3
    cpl = np.median([len(l['t']) for l in near])
    i1 = (L[j]['x'] - margin) / em
    if len(text) > cpl * 1.15 and j + 1 < len(L) and len(L[j + 1]['w']) >= 2:
        return q, i1, (L[j + 1]['x'] - margin) / em
    return q, i1, None


def main():
    order = json.loads((RAW / 'order.json').read_text())['order']
    data, stats = {}, {'h': 0, 'f': 0, 'ocr_h': 0, 'ocr_f': 0, 'zh_off': []}
    for slug in order:
        m = re.match(r'(\d+)-\d+$', slug)
        en_html = SITE / slug / 'index.html'
        if not m or not en_html.exists():
            continue
        v = vol_of(int(m[1]))
        en = paras(en_html)
        rec = {'h': [], 'f': [], 'o': []}
        prev_item = False
        for i, (t, cls, pg) in enumerate(en):
            num = not cls and RE_NUM.match(t)
            item = 'gh-item' in cls or (num and (len(t) < 160 or prev_item and len(t) < 400))
            prev_item = bool(item)
            if not item:
                continue
            hang = v in HANG_VOLS
            if v != 2:
                q, i1, i2 = measure(v, pg, t)
                if q >= .85 and i2 is not None and 0 <= i1 <= 4.5:   # 首行缩进离谱的（卷首页、旁注挤版）不采信
                    if 1.5 <= i2 <= 6:
                        hang = True
                        stats['ocr_h'] += 1
                    elif abs(i2) <= .6 and i1 >= .5:
                        hang = False
                        stats['ocr_f'] += 1
            rec['h' if hang else 'f'].append(i)
        for k, heads in MANUAL.get(slug, {}).items():
            for h in heads:
                i = next(i for i, (t, _, _) in enumerate(en) if t.startswith(h))
                for kk in rec:
                    if i in rec[kk]:
                        rec[kk].remove(i)
                rec[k].append(i)
        rec = {k: sorted(x) for k, x in rec.items() if x}
        if not rec:
            continue
        stats['h'] += len(rec.get('h', [])) + len(rec.get('o', []))
        stats['f'] += len(rec.get('f', []))
        zh_html = SITE / 'zh' / slug / 'index.html'
        if zh_html.exists():
            zh = paras(zh_html)
            ok = len(zh) == len(en) and all(bool(RE_NUM.match(zh[i][0])) == bool(RE_NUM.match(en[i][0]))
                                            for x in rec.values() for i in x)
            rec['zh'] = ok
            if not ok:
                stats['zh_off'].append(slug)
        data[slug] = rec
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f"{len(data)} 篇；悬挂 {stats['h']} 段、普通 {stats['f']} 段（OCR 实测改悬挂 {stats['ocr_h']}、改普通 {stats['ocr_f']}）")
    print('中文页段落对不上、不套：', ' '.join(stats['zh_off']) or '无')


if __name__ == '__main__':
    main()
