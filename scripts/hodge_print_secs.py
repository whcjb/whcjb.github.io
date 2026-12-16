#!/usr/bin/env python3
"""贺智哥林多前后书英文章节页：节题照印本大小写。

AGES 把节题排成粗体全大写（**PAUL’S GRATITUDE FOR THE DELIVERANCE …**），印本是斜体、句首与专名大写
（Paul’s gratitude for the deliverance … Vs. 1-11.）。哪些词大写只能看原书：本脚本在该章 OCR 里找到节题那几行，
逐词抄大小写（词形仍用 md 的，OCR 认错的字母不进来），写 _data/hodge_<书>_secs.json：{章: [节题, …]}，按 md 顺序。
OCR 里找不到的（匹配不足六成）退回句首大写。_includes/hodge-print.html 按顺序取用，词序列对不上就自己退回句首大写。

用法：python3 scripts/hodge_print_secs.py 1cor     （或 2cor；章的 pdf 页范围取自 _data/hodge_<书>_pages.json + 偏移）
"""
import difflib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS = {   # OCR 目录、分页表、md 目录、pdf 页 = 原书页 + 偏移
    '2cor': ('hodge_raw/2cor/print1862_ocr', '_data/hodge_2cor_pages.json', 'hodge/2corinthians', 5, '_data/hodge_2cor_secs.json'),
    '1cor': ('hodge_raw/1cor/print1860_ocr', '_data/hodge_1cor_pages.json', 'hodge/1corinthians', 29, '_data/hodge_1cor_secs.json'),
}


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())


def md_heads(path):
    """md 里的节题：居中段里的粗体，或整段只有粗体（几处 AGES 没居中）。"""
    t = path.read_text().split('---', 2)[2]
    t = t.split('title-block-h2', 1)[1].split('</p>', 1)[1]
    out = []
    for para in re.split(r'\n\s*\n', t):
        para = para.strip()
        if '**' not in para:
            continue
        plain = re.sub(r'<[^>]+>', '', para)
        bold = ''.join(re.findall(r'\*\*(.+?)\*\*', plain))
        rest = re.sub(r'\*\*.+?\*\*', '', plain).strip()
        if 'text-align:center' in para or (not rest and len(bold) > 8 and bold == bold.upper()):
            if re.fullmatch(r'\s*\d+\.\s*', bold):
                continue
            out.append(re.sub(r'\s+', ' ', plain.replace('**', '')).strip())
    return out


def sentence(words):
    return [w.lower() if i else w[:1].upper() + w[1:].lower() for i, w in enumerate(words)]


def main():
    book = sys.argv[1]
    ocr_dir, pages_f, md_dir, off, out_f = BOOKS[book]
    pages = json.loads((ROOT / pages_f).read_text())
    res = {}
    for ch, ents in pages.items():
        if not ch.isdigit():
            continue
        a = ents[0]['p'] + off
        b = ents[-1]['p'] + off
        toks = []
        for n in range(a, b + 1):
            f = ROOT / ocr_dir / f'{n:03d}.txt'
            if not f.exists():
                continue
            lines = [l for l in f.read_text().splitlines() if l.strip()][1:]   # 去书眉
            for l in lines:
                toks += [w for w in l.split() if norm(w)]
        tn = [norm(w) for w in toks]
        heads, pos = [], 0
        for h in md_heads(ROOT / md_dir / f'{ch}.md'):
            words = h.split()
            wn = [norm(w) for w in words]
            keep = [i for i, w in enumerate(wn) if w]
            seq = [wn[i] for i in keep]
            best, bj = 0, None
            for j in range(pos, max(pos, len(tn) - len(seq)) + 1):
                win = tn[j:j + len(seq) + 2]
                sm = difflib.SequenceMatcher(None, seq, win, autojunk=False)
                sc = sum(bl.size for bl in sm.get_matching_blocks())
                if sc > best:
                    best, bj = sc, j
                    if sc == len(seq):
                        break
            cased = sentence(words)
            if bj is not None and best >= .6 * len(seq):
                win = toks[bj:bj + len(seq) + 2]
                sm = difflib.SequenceMatcher(None, seq, [norm(w) for w in win], autojunk=False)
                for bl in sm.get_matching_blocks():
                    for k in range(bl.size):
                        i = keep[bl.a + k]
                        ow = win[bl.b + k]
                        c = next((x for x in ow if x.isalpha()), '')
                        w = words[i]
                        cased[i] = (w[:1].upper() + w[1:].lower()) if c.isupper() else w.lower()
                pos = bj + 1
                tag = ''
            else:
                tag = '  ← OCR 里没找到，句首大写'
            s = ' '.join(cased)
            s = re.sub(r'(^|\s)i(\s)', r'\1I\2', s)
            s = re.sub(r'\bvs\b', 'Vs', s)          # 节数「Vs. 1-9.」印本一律大写（OCR 斜体 V 常认成小写）
            heads.append(s)
            print(f'{ch}: {s}{tag}', file=sys.stderr)
        res[ch] = heads
    res = {k: res[k] for k in sorted(res, key=int)}
    (ROOT / out_f).write_text(json.dumps(res, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    main()
