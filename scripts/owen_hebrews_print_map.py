#!/usr/bin/env python3
"""欧文《希伯来书》英文页各段对 Goold 印本（1854–55，IA worksofjohnowend00{18..23}owen）的版式对照表
→ owen_raw/hebrews/print_map.json

    python3 scripts/owen_hebrews_print_map.py

读 owen_raw/hebrews/en_pages/（未套版式的英文页，见 owen_hebrews_print.py）的每个 <p>，取段内多处 18 字母片段去该卷 hOCR 字母流里找
唯一命中，量命中行到下一行的行距，取中位数：正文约 54px，字义考证等小号约 45，「Ver.」译文约 62。
同时记下 hOCR 里的节题行（VERSE 13. / VERSES 1, 2.）落在哪一段之前——录入本把节题前的开场白挂在上一经节组末尾，
节题位置只能照印本定。第 22、24 卷（第 6–7、11–13 章）没有扫描，这几页不出条目，由 owen_hebrews_print.py 按规则推定。
行表 owen_raw/hebrews/src/goold/lines/v{N}.json 由本脚本首次运行时从 hOCR 生成（hOCR 不入库，可重新下载）。
"""
import bisect
import html
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'owen_raw' / 'hebrews' / 'src' / 'goold'
BASE = ROOT / 'owen_raw' / 'hebrews' / 'en_pages'
OUT = ROOT / 'owen_raw' / 'hebrews' / 'print_map.json'

# 页 → 卷（Goold 全集卷号）；缺卷的页不列。第 3 章跨卷：1–6 节在第 20 卷末，7 节起在第 21 卷
VOL = {**{f'{c}': 20 for c in (1, 2)}, '3': (20, 21), **{f'{c}': 21 for c in (4, 5)}, **{f'{c}': 23 for c in (8, 9, 10)},
       **{f'exercitations/{n}': 18 for n in range(1, 25)}, **{f'exercitations/{n}': 19 for n in range(25, 41)},
       **{f'prefaces/{n}': 18 for n in range(1, 9)}}
HEAD = re.compile(r'^\W{0,2}(VERSES?|Verses?)\s*[\dIl][\d,\sIl\-–—]*[.,]?(\s+\S{0,4})?$')   # 行尾容许少量认错的杂字


def letters(s):
    return re.sub(r'[^a-z]', '', s.lower())


def load_vols(vs):
    """几卷首尾相接成一条字母流（第 3 章跨卷用）；行距、节题位置一并接上。"""
    if isinstance(vs, int):
        return load_vol(vs)
    stream, idx, pitch, heads = '', [], {}, []
    for v in vs:
        s, i, p, h = load_vol(v)
        off = len(stream)
        heads += [(a + off, b) for a, b in h]
        stream += s
        idx += [(v, pi, li) for pi, li in i]
        pitch.update({(v, pi, li): d for (pi, li), d in p.items()})
    return stream, idx, pitch, heads


def load_vol(v):
    lines = json.load(open(SRC / 'lines' / f'v{v}.json'))
    stream, idx = [], []          # 字母流；每个字母对应 (页, 行)
    pitch = {}
    for pi, ls in enumerate(lines):
        order = sorted(range(len(ls)), key=lambda i: ls[i][0][1])
        for a, b in zip(order, order[1:]):
            d = ls[b][0][1] - ls[a][0][1]
            if 30 <= d <= 80 and ls[a][0][1] > 180:
                pitch[(pi, a)] = d
        for li, (bb, x, s) in enumerate(ls):
            for ch in letters(s):
                stream.append(ch)
                idx.append((pi, li))
    stream = ''.join(stream)
    # 节题行：在字母流里的起点
    heads = []
    pos = 0
    for pi, ls in enumerate(lines):
        for li, (bb, x, s) in enumerate(ls):
            n = len(letters(s))
            if HEAD.match(s.strip()) and bb[0] > 450:          # 只认居中的节题行（正文里的 verse 14, 之类在左边）
                heads.append((pos, re.sub(r'\s+', ' ', s.strip())))
            pos += n
    return stream, idx, pitch, heads


def lis_filter(starts):
    """保留构成最长递增子序列的起点，其余置 None。"""
    idx = [k for k, v in enumerate(starts) if v is not None]
    tails, tail_k, prev = [], [], {}
    for k in idx:
        v = starts[k]
        j = bisect.bisect_left(tails, v)
        if j == len(tails):
            tails.append(v)
            tail_k.append(k)
        else:
            tails[j], tail_k[j] = v, k
        prev[k] = tail_k[j - 1] if j else None
    keep, k = set(), tail_k[-1] if tail_k else None
    while k is not None:
        keep.add(k)
        k = prev[k]
    return [v if k in keep else None for k, v in enumerate(starts)]


def paras(md):
    body = md.split('---\n', 2)[2] if md.startswith('---') else md
    return [html.unescape(re.sub(r'<[^>]+>', '', m.group(2)))
            for m in re.finditer(r'<p( [^>]*)?>(.*?)</p>', body, re.S)]


def main():
    vols, out = {}, {}
    for page, v in VOL.items():
        f = BASE / page / 'index.md'
        if not f.exists():
            continue
        if v not in vols:
            vols[v] = load_vols(v)
        stream, idx, pitch, heads = vols[v]
        hpos = [h[0] for h in heads]
        ps = paras(f.read_text(encoding='utf-8', errors='replace'))
        rows, starts, cur, cnt = [], [], 0, []
        for t in ps:
            lt = letters(t)
            got, first = [], None
            for off in range(0, max(1, len(lt) - 17), 60):
                seg = lt[off:off + 18]
                if len(seg) < 18:
                    break
                p = stream.find(seg, max(0, cur - 50000), cur + 400000)
                if p < 0 or stream.find(seg, p + 1, cur + 400000) >= 0:
                    p = stream.find(seg)
                    if p < 0 or stream.find(seg, p + 1) >= 0:
                        continue
                if first is None:
                    first = p - off
                k = idx[p]
                if k in pitch and (not got or got[-1][0] != k):
                    got.append((k, pitch[k]))
            if first is not None:
                cur = first
            starts.append(first)
            rows.append(round(statistics.median(g[1] for g in got), 1) if got else None)
            cnt.append(len(got))
        # 段起点须随段序递增：同一短语在别处重出时会错定位到后文（如第 9 章 κατὰ συνείδησιν 在第 10 章又出现），
        # 取最长递增子序列，乱序的起点作废（行距照留，只不参与挂节题）
        starts = lis_filter(starts)
        # 节题：每个节题只挂一次，挂给起点在它之后且最近的段；只认落在本页段落范围内的节题（跨页处不重复挂）
        hd = {}
        located = sorted((st, k) for k, st in enumerate(starts) if st is not None)
        if located:
            lo, hi = located[0][0] - 400, located[-1][0]
            for hpos_, htext in heads:
                if not lo <= hpos_ <= hi:
                    continue
                j = bisect.bisect_left(located, (hpos_, -1))
                if j < len(located) and located[j][0] - hpos_ < 20000:
                    hd.setdefault(located[j][1], htext)
        known = [r for r in rows if r]
        out[page] = dict(vol=v, pitch=rows, n=cnt, heads=hd, body=round(statistics.median(known), 1) if known else None,
                         found=f'{len(known)}/{len(rows)}')
        print(f'{page:20s} v{v} 量到 {len(known)}/{len(rows)} 段，正文行距 {out[page]["body"]}，节题 {len(hd)}')
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding='utf-8')


if __name__ == '__main__':
    main()
