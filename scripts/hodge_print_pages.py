#!/usr/bin/env python3
"""贺智《哥林多后书注释》《哥林多前书注释》英文章节页：1862 印本（Google Books 扫描，hodge_2cor_1862.pdf）分页表。

印本版式由 _includes/hodge-print.html 套在网页上；本脚本只算「原书每页从网页正文哪几个词起」
与该页书眉，写进 _data/hodge_2cor_pages.json，layout JS 照表插入页头。md 不动（翻译底本）。

OCR：hodge_raw/2cor/print1862_ocr/NNN.txt（NNN = pdf 页号，tesseract eng+grc --psm 4，300dpi）。
  第一行 = 书眉（页码 + II. CORINTHIANS 章, 节.），第二行起正文。
对位：OCR 首行正文的前几个词（去掉上页行末连字号断下来的词尾），在 md 正文词序列里向后找最佳匹配，
  输出 md 里对应的 5 个规整词（只留拉丁字母数字、小写；希腊文、纯数字规整后为空，两边都跳过）。

用法：python3 scripts/hodge_print_pages.py 4 85 111 80
       （章号  pdf 起页  pdf 止页  起页的原书页码）
     哥林多前书加 --book 1cor：python3 scripts/hodge_print_pages.py --book 1cor 1 30 50 1
       （1860 本 hodge_1cor_1860.pdf，OCR 在 hodge_raw/1cor/print1860_ocr/，写 _data/hodge_1cor_pages.json；
        导言同哥后共用 intro1860_ocr，preface 一样跑）

序言（preface.md）：AGES 从哥林多前书合订本借来的导言，1862 哥后单行本没有；照的是哥林多前书 1860 本
  （hodge_1cor_1860.pdf，Carter）的 INTRODUCTION，pdf 10–28 = 原书 iii–xxi，OCR 在 hodge_raw/2cor/intro1860_ocr/。
  python3 scripts/hodge_print_pages.py preface 10 28 3
  页码记罗马数字、书眉一律 INTRODUCTION.，首页（iii）原书不印书眉。

"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS = {
    '2cor': ('hodge_raw/2cor/print1862_ocr', '_data/hodge_2cor_pages.json', 'hodge/2corinthians'),
    '1cor': ('hodge_raw/1cor/print1860_ocr', '_data/hodge_1cor_pages.json', 'hodge/1corinthians'),
    'eph': ('hodge_raw/eph/print1856_ocr', '_data/hodge_eph_pages.json', 'hodge/ephesians'),
}
BOOK = '2cor'
if len(sys.argv) > 2 and sys.argv[1] == '--book':
    BOOK = sys.argv[2]
    del sys.argv[1:3]
OCR, OUT, MD = (ROOT / x for x in BOOKS[BOOK])
OCR_INTRO = ROOT / 'hodge_raw/2cor/intro1860_ocr'

# OCR 认错的书眉，照影像改（键 = 原书页码）
RH_FIX = {
    '2cor': {
        '4': {96: '4, 12, 13.'},
    },
    '1cor': {},
    'eph': {},
}[BOOK]


# OCR 把两词认成一词等，对位前改（键 = pdf 页号）
TXT_FIX = {
    'eph': {22: [('isa ', 'is a ')], 282: [('every thing', 'everything')], 312: [('1. 6. ἴο', 'i.e. to')],
            369: [('slave-laws', 'slave laws')], 389: [('any one', 'anyone')]},
}.get(BOOK, {})


def norm(w):
    w = re.sub(r'[^a-z0-9]', '', w.lower())
    return w if re.search('[a-z]', w) else ''   # 纯数字不算：AGES 把 Ps. 44, 3 展成 Psalms 44:3，数字对不齐


def md_words(ch):
    t = (MD / f'{ch}.md').read_text()
    t = t.split('---', 2)[2]
    t = re.sub(r'<!--.*?-->', ' ', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'[*_#]', '', t)
    return [w for w in (norm(x) for x in t.split()) if w]


def same(md, oc, abbr):
    """印本缩写、AGES 展开（Lev. / Leviticus、Deut. / Deuteronomy）：大写带点的短词按词头算对上。"""
    return md == oc or (abbr and len(oc) >= 3 and md.startswith(oc))


# 书眉数字 OCR 常见误认：3↔8、1↔7
SWAP = {'3': '8', '8': '3', '1': '7', '7': '1'}
if BOOK == 'eph':
    SWAP['9'] = '2'                       # 1856 本书眉的 2 常认成 9（991 = 221）


def variants(n):
    out = {n}
    for i, c in enumerate(n):
        if c in SWAP:
            out |= {v[:i] + SWAP[c] + v[i + 1:] for v in list(out)}
    if len(n) > 1:                       # 多认出一位（38-5 = 3-5）
        out |= {n[1:], n[:-1]}
        if BOOK == 'eph':                # 先去一位再换形（381 = 31）
            for d in (n[1:], n[:-1]):
                out |= {int(v) for v in variants(d)} and {str(v) for v in variants(d)}
    return {int(v) for v in out}


def fix_rh(raw, ch, prev, first, last):
    """书眉「章, 节.」。章号：认不出（字形常被认成 ἢ、ὁ）或不合理就用本章，只有章首页可印上一章、章末页可印下一章。
    节号：须落在上一页首节 … 末节+3 之间（同页内递增），不合的在误认替换里挑，挑不出就沿用上一页末节。
    prev = 上一页（首节, 末节）；返回（书眉，本页（首节, 末节））。"""
    raw = raw.replace('%', '').replace(']', '1').replace('l', '1')
    head, _, tail = raw.partition(',')
    hd = re.findall(r'\d+', head)
    c = int(hd[0]) if hd else ch
    if not (c == ch or (first and c == ch - 1) or (last and c == ch + 1)):
        c = next((v for v in variants(hd[0]) if v == ch), ch) if hd else ch
    nums = re.findall(r'\d+', tail) if tail else hd[1:]
    if c != ch:
        return (f'{c}, ' + '. '.join(nums) + '.' if nums else f'{c}.'), prev
    if not nums:
        return f'{c}.', prev
    seps = re.findall(r'\d+(\D*)', tail)
    lo, hi = prev
    out = []
    for n in nums:
        ok = lambda v: lo <= v <= hi + 3 and (not out or v > out[-1])
        v = int(n) if ok(int(n)) else next((v for v in sorted(variants(n)) if ok(v)), None)
        if v is None:
            continue                                  # 书眉尾上的残字（la、lly）
        out.append(v)
        lo, hi = (out[0], v)
    if not out:
        out = [prev[1]]
    seps = [('-' if '-' in sp else '. ') for sp in seps][:len(out)]
    rh = f'{c}, ' + ''.join(str(v) + sp for v, sp in zip(out, seps[:-1] + [''])) + '.'
    return rh, (out[0], out[-1])


ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI']
EPH_VV = [0, 23, 22, 21, 32, 33, 24]      # 各章节数


def eph_rh(raw, ch, prev):
    """以弗所右页书眉「CHAP. I. VER. 1.」「CHAP. I. VS. 3-14.」「CHAP. IV.」（只印章号的也有，p247、371）。
    章号用本章；节号比上页小很多（≤3，上页已过 10）算下一章（第四章末两页印 CHAP. V. VS. 1. 2.）。
    节号校验同 fix_rh；区段首页的「3-14」整段范围，后一个数只要比前一个大就收。返回（书眉，本页（首节, 末节））。"""
    m = re.search(r'(VER|VRR|V[SAa8]|ys)\W*(.*)$', raw, re.I)
    tail = (m.group(2) if m else '').split()
    if tail and not tail[-1].endswith('.'):
        tail = tail[:-1]                          # 页码（节号后都带点；页码常认成 ἡ、ae、18)）
    tail = ' '.join(tail)
    kind = 'VER.' if m and m.group(1).upper() in ('VER', 'VRR') else 'VS.'
    nums = re.findall(r'\d+', tail)
    seps = [('-' if re.search('[-—~]', sp) else '. ') for sp in re.findall(r'\d+(\D*)', tail)]
    if not m:
        return f'CHAP. {ROMAN[prev[2] if len(prev) > 2 else ch]}.', prev
    c = prev[2] if len(prev) > 2 else ch
    if nums and int(nums[0]) <= 3 and prev[0] > 10:
        c, prev = ch + 1, (0, 0)
    lo, hi = prev[:2]
    out = []
    for i, n in enumerate(nums):
        rng = i and seps[i - 1] == '-'
        ok = lambda v: (out and out[-1] < v <= EPH_VV[c]) if rng else (lo <= v <= hi + 4 and (not out or v > out[-1]))
        v = int(n) if ok(int(n)) else next((v for v in sorted(variants(n)) if ok(v)), None)
        if v is None:
            continue
        out.append(v)
        lo, hi = out[0], v
    if not out:
        out = [prev[1]]
    if len(out) > 1:
        kind = 'VS.'
    seps = seps[:len(out)]
    rh = f'CHAP. {ROMAN[c]}. {kind} ' + ''.join(str(v) + sp for v, sp in zip(out, seps[:-1] + [''])) + '.'
    return rh, (out[0], out[-1], c)


def ocr_page(n, ocr=OCR):
    lines = [l.strip() for l in (ocr / f'{n:03d}.txt').read_text().splitlines() if l.strip()]
    return lines[0], lines[1:]


def roman(n):
    out = ''
    for v, r in ((10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')):
        while n >= v:
            out, n = out + r, n - v
    return out


def write(data):
    data = {k: data[k] for k in sorted(data, key=lambda k: int(k) if k.isdigit() else 0)}
    OUT.write_text('{\n' + ',\n'.join(f' "{k}": [\n' + ',\n'.join('  ' + json.dumps(e, ensure_ascii=False) for e in v) + '\n ]' for k, v in data.items()) + '\n}\n')


def main():
    ch, a, b, p0 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    words = md_words(ch)
    intro = ch == 'preface'
    ocr = OCR_INTRO if intro and BOOK != 'eph' else OCR
    pages, pos, prev_last, prev_v = [], 0, '', (0, 0)
    if BOOK == 'eph':
        prev_v = (0, 6)                      # 第五章从第 3 节起，首个右页书眉放宽
    for i, n in enumerate(range(a, b + 1)):
        head, body = ocr_page(n, ocr)
        pno = p0 + i
        if intro:
            ent = {'p': roman(pno), 'r': pno % 2, 't': 'INTRODUCTION.'}
        elif BOOK == 'eph':
            ent = {'p': pno}
            if not i:
                ent['nohead'] = 1             # 章首页不印书眉
            elif pno % 2:
                rh, prev_v = eph_rh(head, int(ch), prev_v)
                ent['t'] = RH_FIX.get(ch, {}).get(pno) or rh
            else:
                ent['t'] = 'EPHESIANS,'
                if n == b and ch == '6':      # 全书末页（398）左页单印，两半书眉同在一页
                    ent['t'] = 'EPHESIANS, ' + eph_rh(head, 6, prev_v)[0]
            if not i:
                ent['nohead'] = 1             # 导言首页原书不印书眉
        # 页码：奇数页在行末，偶数页在行首（行末的数字是节号，不能剥）
        else:
            m = re.search(r'CORIN\w*\s*(.*?)\s*\d*\s*$' if pno % 2 else r'CORIN\w*\s*(.*?)\s*$', head)
            rh, prev_v = fix_rh(m.group(1) if m else '', int(ch), prev_v, i == 0, n == b)
            rh = RH_FIX.get(ch, {}).get(pno) or rh
            ent = {'p': pno, 'rh': rh}
            if pno == 1:
                ent['nohead'] = 1             # 正文第 1 页印书题「I. CORINTHIANS.」，不印书眉
        if i and BOOK == 'eph' and not intro and not body[0].strip():
            sys.exit(f'pdf {n} 空页')
        if i:
            # 以弗所：首行多希腊文，连第二行一起取词；AGES 偶有漏掉原书一两行的（p323），首行对不上就往下挪一行再找
            for skip in ((0, 1, 2) if BOOK == 'eph' else (0,)):
                first = body[skip] + (' ' + body[skip + 1] if BOOK == 'eph' and len(body) > skip + 1 else '')
                for a_, b_ in TXT_FIX.get(n, []):
                    first = first.replace(a_, b_)
                toks = re.sub(r'\b([ie])\. ?([eg])\.', r'\1.\2.', first).split()   # 印本「i. e.」AGES 作「i.e.」
                if BOOK == 'eph':   # 「V.5.」拆开（md 作「V. 5.」）；Kai / Kal / va 是 OCR 认成拉丁字母的希腊文
                    toks = [t for t in ' '.join(toks).replace('V.', 'V. ').split() if t not in ('Kai', 'Kal', 'va')]
                if prev_last.endswith('-') and not skip:
                    toks = toks[1:]              # 上页断词的词尾
                # 带非 ASCII 字母的是 OCR 认成拉丁字母的希腊文（aé9avov），md 那边希腊文已规整掉，不拿来对
                want = [(norm(x), bool(re.fullmatch(r'[A-Z][a-z]{1,4}\.', x))) for x in toks if not any(c.isalpha() and ord(c) > 127 for c in x)]
                want = [w for w in want if w[0]][:6]
                best, bi = -1, None
                for j in range(pos, len(words) - 6):
                    s = sum(1 for k, (w, ab) in enumerate(want) if same(words[j + k], w, ab))
                    if s > best:
                        best, bi = s, j
                    if best == len(want):
                        break
                if best >= 4:
                    break
            if best < 4:
                sys.exit(f'p{pno} (pdf {n}) 对不上：{body[0]!r} best={best}')
            if skip:
                print(f'  ! p{pno} (pdf {n}) 首行 md 里没有，从第 {skip + 1} 行起对', file=sys.stderr)
            elif best < len(want):
                print(f'  ? p{pno} (pdf {n}) {best}/{len(want)}：{first[:60]!r}', file=sys.stderr)
            # 首词没对上（OCR 把希腊文认成 Kal、va 之类拉丁字母）：从第一个对上的词起，免得把上页末词拉到本页
            k0 = next(k for k, (w, ab) in enumerate(want) if same(words[bi + k], w, ab))
            bi += k0
            ent['w'] = words[bi:bi + 5]
            pos = bi + 1
        pages.append(ent)
        prev_last = [l for l in body if 'google' not in l.lower() and len(l) > 25][-1]
        print(ent['p'], ent.get('rh', ent.get('t', '')), ' '.join(ent.get('w', [])), file=sys.stderr)
    data = json.loads(OUT.read_text()) if OUT.exists() else {}
    data[ch] = pages
    write(data)


if __name__ == '__main__':
    main()
