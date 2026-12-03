#!/usr/bin/env python3
"""博纳尔《诗篇》1859 印本里哪些段是小号缩排的引文（诗体引文逐行、少数散文引文）→ bonar_raw/psalms/print_quotes.json

    python3 scripts/bonar_print_quotes.py      # 读 bonar_raw/psalms/en_chapters/*.md（未套版式的正文）的段落，对 hOCR 定字号

录入本把印本的小号引文录成了普通段落，单看文字分不出来。做法：每段取开头 16–22 个字母去 hOCR 全书字母流里找唯一命中，
取命中行的 x_size 与相对本页正文左界的缩进。正文 x_size≈55，引文 41–48 且左缩，判据：x≤45，或 x≤50 且左缩≥80px。
hOCR 对不上的短段（<100 字符）：前后有引文段的随之归引文（逐轮传开）；孤立的，以引号起头或以引号/(Ver. n) 收尾的归引文。
篇末小结 `.bn-sum` 不参与。结果按页存「段号 → 段首 30 字」，发布脚本核对段首一致才套用，段落变了会报错而不是错套。
"""
import collections
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOCR = ROOT / 'bonar_raw' / 'psalms' / 'src' / 'ia1859' / 'hocr.html'
PAGES = ROOT / 'bonar_raw' / 'psalms' / 'en_chapters'   # 未套版式的英文正文（发布页套了印本版式）
OUT = ROOT / 'bonar_raw' / 'psalms' / 'print_quotes.json'


def hocr_lines():
    h = HOCR.read_text(encoding='utf-8')
    out = []
    for p in re.split(r"<div class=['\"]ocr_page['\"]", h)[1:]:
        lines = []
        for m in re.finditer(r"<span class=['\"]ocr_(?:line|caption|header|textfloat)['\"][^>]*title=['\"]([^'\"]*)['\"][^>]*>(.*?)"
                             r"(?=<span class=['\"]ocr_(?:line|caption|header|textfloat)|</p>)", p, re.S):
            t, s = m.groups()
            s = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s))).strip()
            bb = tuple(map(int, re.search(r'bbox (\d+) (\d+) (\d+) (\d+)', t).groups()))
            xs = re.search(r'x_size ([\d.]+)', t)
            lines.append((bb, float(xs.group(1)) if xs else 0.0, s))
        out.append(lines)
    return out


def paras_of(md):
    body = md.split('---\n', 2)[2].split('<div class="bn-notes">')[0]
    return re.findall(r'<p( class="[^"]*")?>(.*?)</p>', body, re.S)


def letters(p):
    t = re.sub(r'<span class="bn-vr">.*?</span>|<sup.*?</sup>|<span class="bn-he".*?</span>', '', p)
    return re.sub(r'[^a-z]', '', html.unescape(re.sub(r'<[^>]+>', '', t)).lower())


def plain(p):
    return html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<sup.*?</sup>', '', p))).strip()


def main():
    L = hocr_lines()
    stream, idx = [], []
    for pi, lines in enumerate(L):
        xs = [bb[0] for bb, x, s in lines if 50 <= x <= 60]
        left = collections.Counter(round(v / 20) * 20 for v in xs).most_common(1)[0][0] if xs else None
        for li, (bb, x, s) in enumerate(lines):
            for ch in re.sub(r'[^a-z]', '', s.lower()):
                stream.append(ch)
                idx.append((pi, li, left))
    stream = ''.join(stream)
    res, stat = {}, collections.Counter()
    for f in sorted(PAGES.glob('*.md'), key=lambda f: (not f.stem.isdigit(), int(f.stem) if f.stem.isdigit() else 0)):
        ps = paras_of(f.read_text(encoding='utf-8'))
        cls = []   # True 引文 / False 正文 / None 未定
        for c, p in ps:
            if c and 'bn-sum' in c:
                cls.append(False)
                continue
            t, hit = letters(p), None
            for off in (0, 8, 16, 30):
                for ln in (22, 16):
                    seg = t[off:off + ln]
                    if len(seg) == ln:
                        pos = stream.find(seg)
                        if pos >= 0 and stream.find(seg, pos + 1) < 0:
                            hit = pos
                            break
                if hit is not None:
                    break
            if hit is None:
                cls.append(None)
                continue
            pi, li, left = idx[hit]
            bb, x, _ = L[pi][li]
            ind = bb[0] - (left if left is not None else bb[0])
            cls.append(x <= 45 or (x <= 50 and ind >= 80))
        # 未定的短段：随相邻引文传开；孤立的看引号
        for _ in range(6):
            for k, v in enumerate(cls):
                if v is None and len(plain(ps[k][1])) < 100:
                    if (k and cls[k - 1]) or (k + 1 < len(cls) and cls[k + 1]):
                        cls[k] = True
        for k, v in enumerate(cls):
            if v is None:
                t = plain(ps[k][1])
                cls[k] = len(t) < 100 and bool(re.match(r'^["“‘\']', t) or re.search(r'["”’]\s*(\(Ver[^)]*\)\.?)?$', t))
        q = {k: plain(ps[k][1])[:30] for k, v in enumerate(cls) if v}
        if q:
            res[f.stem] = q
        stat['quote'] += len(q)
        stat['para'] += len(ps)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding='utf-8')
    print(f"{stat['quote']} / {stat['para']} 段判为印本小号引文 → {OUT.relative_to(ROOT)}")


if __name__ == '__main__':
    main()
