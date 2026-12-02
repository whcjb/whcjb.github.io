#!/usr/bin/env python3
"""司布真《大卫的宝库》各卷卷首「INDEX OF AUTHORS QUOTED OR REFERRED TO」：两证人 OCR 互校 → 改正表 → 页面。

    python3 scripts/spurgeon_author_index.py diff 2       # 列第 2 卷两证人分歧（按印本叶分组）
    python3 scripts/spurgeon_author_index.py crops 2      # 分歧处按词框裁行拼图（每叶一张，读图账防重读）
    python3 scripts/spurgeon_author_index.py build        # 底稿 + 改正表 → spurgeon_raw/psalms/src/frontmatter/index/vN.txt

证人 F：F&W 版 PDF 文字层（pdftohtml -xml，带词框；与伦敦版同版同页码），作底稿；
证人 L：伦敦版扫描件（frontmatter/scans.txt）的 tesseract 检索文本，只作比对。
两证人一致即采；不一致处看图定，结论落 frontmatter/index_fixes.tsv（卷、底稿原串、改作、依据）。
索引页码是印本页码，照录。
"""
import html as H
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN = Path.home() / 'spurgeon_scans'
FM = ROOT / 'spurgeon_raw' / 'psalms' / 'src' / 'frontmatter'
sys.path.insert(0, str(ROOT / 'scripts'))
import spurgeon_print_format as PF  # noqa: E402

F_TAG = {1: 'v1', 2: 'v2', 3: None, 4: 'v4', 5: 'v5', 6: 'v6', 7: 'v7'}
WIT_PAGES = {1: True, 2: True, 3: True, 4: True, 5: True, 6: True, 7: False}   # F&W 第 7 卷重排过，页码不同


def f_pages(v):
    """证人 F：索引各叶 → [(叶, [(x, top, w, h, 文)])]"""
    tag = F_TAG[v]
    t = PF.extract(tag).read_text(encoding='utf-8')
    out, on = [], False
    for pg in re.finditer(r'<page number="(\d+)"[^>]*width="(\d+)"(.*?)</page>', t, re.S):
        runs = [(int(m.group(2)), int(m.group(1)), int(m.group(3)), int(m.group(4)),
                 H.unescape(re.sub(r'<[^>]+>', '', m.group(6))))
                for m in re.finditer(r'<text top="(\d+)" left="(\d+)" width="(\d+)" height="(\d+)" font="(\d+)">(.*?)</text>',
                                     pg.group(3))]
        body = ' '.join(r[4] for r in runs)
        if re.search(r'INDEXO[FP]AUTHORS', re.sub(r'\s+', '', body)):
            on = True
        if on and (re.search(r'^PSALM[IVXLC]+\.|TITLE', re.sub(r'\s+', '', body)[:40]) or not body.strip()):
            break
        if on:
            out.append((int(pg.group(1)), int(pg.group(2)), runs))
    return out


def entries_of_page(width, runs, tol=5, indent=6):
    """一叶 → 两栏 → 条目（左栏先右栏后）。新条目 = 栏左缘起行；缩进行接上条。"""
    mid = width / 2
    cols = [[r for r in runs if r[0] + r[2] / 2 < mid], [r for r in runs if r[0] + r[2] / 2 >= mid]]
    ents = []
    for col in cols:
        lines = {}
        for r in col:
            key = min([k for k in lines if abs(k - r[1]) <= tol] or [r[1]])
            lines.setdefault(key, []).append(r)
        rows = []
        for k in sorted(lines):
            rs = sorted(lines[k])
            txt = re.sub(r'\s+', ' ', ' '.join(r[4] for r in rs)).strip()
            sq = re.sub(r'[\s•.·]+', '', txt)
            if not txt or re.fullmatch(r'[ivxlcyzIXVL1]{0,5}INDEX[ivxlcyzIXVL1]{0,5}|INDEXO[FP]AUTHORSQUOTEDORREFERREDTO|[ivxlc]+', sq, re.I) \
                    or re.fullmatch(r'I?N?D?E?X?O[FP]AUTHORSQUOTEDORREFERREDTO|INDEX', sq):
                continue
            rows.append((rs[0][0], txt))
        if not rows:
            continue
        xs = sorted(x for x, _ in rows)
        left = xs[len(xs) // 5]
        for x, txt in rows:
            if x - left > indent and ents:
                prev = ents[-1]
                ents[-1] = prev[:-1] + txt if prev.endswith('-') and txt[:1].isdigit() is False else prev + ' ' + txt
            else:
                ents.append(txt)
    return ents


def f_entries(v):
    out = []
    for leaf, w, runs in f_pages(v):
        for e in entries_of_page(w, runs):
            e = re.sub(r'^[856$§]\s?(?=[a-z]{2})', 'S', e)          # 条目首字 S 常认作 8 / 6 / $
            e = re.sub(r'^([A-Z])\s(?=[a-z]{2,},)', r'\1', e)     # J ebb → Jebb
            out.append((leaf, e))
    return out


IDX = FM / 'index'


def snapshot(v):
    """互校结果固化为底稿：index/base_vN.txt（叶\t条目），坐标框与疑点 → index/base_vN.json。之后只改这份。"""
    IDX.mkdir(exist_ok=True)
    r = collate(v)
    for x in r:                                   # 串条、乱码也进看图清单
        t = x['text']
        if (re.search(r'\d,? [A-Z][a-z]+, [A-Z]', t) and len(t) < 300) or \
                sum(c.isalnum() or c in ' ,.()—-’' for c in t) / max(1, len(t)) < .85:
            x['flags'].append((0, t[:20], None, '串条/乱码'))
    (IDX / f'base_v{v}.txt').write_text(''.join(f'{x["leaf"]}\t{x["text"]}\n' for x in r), encoding='utf-8')
    (IDX / f'base_v{v}.json').write_text(json.dumps([dict(box=x['box'], flags=x['flags']) for x in r], ensure_ascii=False),
                                         encoding='utf-8')
    print(v, len(r), '条，疑', sum(1 for x in r if x['flags']))


def load_base(v):
    rows = [l.split('\t', 1) for l in (IDX / f'base_v{v}.txt').read_text(encoding='utf-8').splitlines()]
    meta = json.loads((IDX / f'base_v{v}.json').read_text(encoding='utf-8'))
    return [dict(leaf=int(a), text=b, box=m['box'], flags=m['flags']) for (a, b), m in zip(rows, meta)]


def fixes(v):
    rows = [l.split('\t') for l in (IDX / 'index_fixes.tsv').read_text(encoding='utf-8').splitlines()
            if l and not l.startswith('#')]
    return [(r[1], r[2]) for r in rows if r[0] == str(v)]


def build(v, check=True):
    """底稿 + 改正表 → [(叶, 条目)]；改正表里找不到原条的报出来。"""
    r = load_base(v)
    fx = fixes(v)
    texts = [x['text'] for x in r]
    fixed = set()
    for old, new in fx:
        if texts.count(old) != 1:
            print(f'  ⚠ 第 {v} 卷改正表：原条命中 {texts.count(old)} 次：{old[:60]}')
            continue
        i = texts.index(old)
        texts[i] = new
        fixed.add(i)
    for i, t in enumerate(texts):                  # 未经改正表的条目做机械清理（改正表定过的照录不动）
        if i in fixed or not t.strip():
            continue
        if re.fullmatch(r'[\W\dxivl]*\s*(?:[A-Z]{1,5}|INDEX\.?)\s*[\W]*', t):
            texts[i] = ''                          # 页眉残片（INDEX / IND / EX …）
            continue
        t = re.sub(r'(\d,)\s+[a-z]{1,2}\s+(?=\d)', r'\1 ', t)          # 页码间夹的杂字
        t = re.sub(r'(\d|\))\s+[a-z]{1,3}\W{0,3}$', r'\1', t)           # 末尾两三个小写杂字
        t = re.sub(r'[‘“]\s*', '“', t)
        t = re.sub(r'\s*”', '”', t)
        m = re.search(r'(\d|\)|”|\])(?!.*[\d)”\]])(.*)$', t)
        if m and len(m.group(2)) <= 6 and not re.search(r'[A-Za-z]{2}', m.group(2)):
            t = t[:m.end(1)]                       # 末尾杂字（右栏首字母、污点）
        texts[i] = t
    out = [(x['leaf'], s) for x, t in zip(r, texts) for s in t.split('\\n') if s.strip()]   # 「\n」= 一条拆两条
    from collections import Counter
    good = Counter(l for l, t in out if re.match(r'[“A-Z]', t) and re.search(r'\d|see', t))
    tot = Counter(l for l, t in out)
    out = [(l, t) for l, t in out if good[l] >= tot[l] * .5]               # 乱码叶（非索引页）整叶剔
    if check:
        print(v, len(out), '条；改', len(fx))
    return out


def crops(v):
    """带疑条目按叶裁图拼长图（标号），并打印清单。每叶一张，读图账防重读。"""
    r = load_base(v)
    out = IMG / 'crops'
    out.mkdir(exist_ok=True)
    byleaf = {}
    for i, x in enumerate(r):
        if x['flags']:
            byleaf.setdefault(x['leaf'], []).append((i, x))
    for leaf, items in sorted(byleaf.items()):
        img = l_img(v, leaf)
        parts = []
        for n, (i, x) in enumerate(items, 1):
            x0, y0, x1, y1 = x['box']
            pf = IMG / f'_c{n}.png'
            rr = subprocess.run(['magick', str(img), '-crop', f'{max(10, x1 - x0)}x{max(10, y1 - y0)}+{max(0, x0)}+{max(0, y0)}', '+repage',
                                 '-background', 'white', '-gravity', 'west', '-splice', '60x0',
                                 '-fill', 'red', '-pointsize', '34', '-annotate', '+4+0', str(n), str(pf)])
            if rr.returncode == 0:
                parts.append(str(pf))
        dst = out / f'v{v}_leaf{leaf}.jpg'
        subprocess.run(['magick', *parts, '-background', 'white', '-splice', '0x6', '-append', '-quality', '80', str(dst)], check=True)
        print(f'== 第 {v} 卷 叶 {leaf} → {dst}')
        for n, (i, x) in enumerate(items, 1):
            print(f'  {n}. [{i}] {x["text"]}')
            print(f'       疑：' + '; '.join(f'{f[3]} 骨架「{f[1]}」证人「{f[2]}」' for f in x['flags']))


# ───────────────────────── 证人 L 与页面文本 ─────────────────────────

def l_leaves(v):
    idx = json.loads((SCAN / f'L{v}_pageindex.json').read_text())
    txt = (SCAN / f'L{v}_search.txt').read_bytes().decode('utf-8')
    return [re.sub(r'\s+', ' ', txt[a:b]) for a, b, *_ in idx]


def l_index_range(v):
    pg = l_leaves(v)
    ix = [i for i in range(1, 40) if re.search(r'INDEX OF AUTHORS|INDEX[.,]', pg[i - 1][:80])]
    p1 = next(i for i in range(ix[-1] + 1, 60) if re.search(r'T[IRr]+[TI1]?[LTl]?[ET]', pg[i - 1][:120]) or 'PSALM' in pg[i - 1][:40])
    return ix[0], p1                      # 索引首叶、印本第 1 页所在叶


def f_offset(v):
    """证人 F：印本第 1 页所在叶"""
    tag = F_TAG[v]
    t = PF.extract(tag).read_text(encoding='utf-8')
    seen_index = False
    for pg in re.finditer(r'<page number="(\d+)"[^>]*>(.*?)</page>', t, re.S):
        body = re.sub(r'\s+', '', H.unescape(re.sub(r'<[^>]+>', ' ', pg.group(2))))
        if re.search(r'INDEXO[FP]AUTHORS', body):
            seen_index = True
        elif seen_index and re.search(r'^(PSALM|P?SALM|TITLE|EXPOSITIONS)', body[:30]):
            return int(pg.group(1))


_ptext = {}


def page_texts(v):
    """印本页码 → 该页文字（L 与 F 两证人合并，小写）。"""
    if v in _ptext:
        return _ptext[v]
    out = {}
    pg = l_leaves(v)
    _, p1 = l_index_range(v)
    for i in range(p1, len(pg) + 1):
        out[i - p1 + 1] = pg[i - 1].lower()
    if F_TAG[v]:
        t = PF.extract(F_TAG[v]).read_text(encoding='utf-8')
        f1 = f_offset(v)
        for m in re.finditer(r'<page number="(\d+)"[^>]*>(.*?)</page>', t, re.S):
            n = int(m.group(1)) - f1 + 1
            if n >= 1:
                out[n] = out.get(n, '') + ' ' + H.unescape(re.sub(r'<[^>]+>', ' ', m.group(2))).lower()
    _ptext[v] = out
    return out


def surname_on(v, name, page):
    t = page_texts(v).get(page, '')
    s = re.sub(r'[^a-z]', '', name.lower())
    if len(s) < 3:
        return False
    if s in re.sub(r'[^a-z]', '', t):
        return True
    words = set(re.findall(r'[a-z]{3,}', t))
    return any(len(w) == len(s) and sum(a != b for a, b in zip(w, s)) <= 1 for w in words if abs(len(w) - len(s)) == 0)


def wit_text(v):
    """第二证人（与骨架独立）：F&W 文字层；第 3 卷用另一份伦敦版扫描（1872，p3x5）的检索文本。"""
    if F_TAG[v]:
        return ' '.join(e for _, e in f_entries(v))
    idx = json.loads((SCAN / 'W3_hocr_pageindex.json').read_text())
    txt = (SCAN / 'W3_hocr_searchtext.txt').read_bytes().decode('utf-8')
    pg = [re.sub(r'\s+', ' ', txt[a:b]) for a, b, *_ in idx]
    i0 = next(i for i, t in enumerate(pg[:40]) if re.search(r'AUTHORS QUOTED', t))
    i1 = next(i for i in range(i0 + 1, 60) if re.search(r'T[IRr]+[TI1]?[LTl]?[ET]', pg[i][:120]) or 'PSALM' in pg[i][:40])
    return ' '.join(pg[i0:i1])


def l_index_text(v):
    pg = l_leaves(v)
    a, p1 = l_index_range(v)
    return ' '.join(pg[a - 1:p1 - 1])


# ───────────────────────── 互校 ─────────────────────────

TOK = re.compile(r"\d[\dOlISBT]*|[A-Za-zÀ-ÿ'’][A-Za-zÀ-ÿ'’]*|\S")
CONF = {'0': '9806', '1': '74', '2': '7', '3': '8', '4': '1', '5': '6S8', '6': '58b0', '7': '1', '8': '3069B', '9': '04',
        'O': '0', 'l': '1', 'I': '1', 'S': '5', 'B': '8', 'T': '7'}
_lex = {}


def lexicon(v):
    """本卷正文词表（网站已校文字，小写）"""
    if v not in _lex:
        rng = {1: (1, 26), 2: (27, 52), 3: (53, 78), 4: (79, 103), 5: (104, 118), 6: (119, 124), 7: (125, 150)}[v]
        words = set()
        pages = [str(n) for n in range(rng[0], rng[1] + 1) if n != 119] + (['119'] + [f'119/{a}-{a + 7}' for a in range(1, 177, 8)]
                                                                            if v == 6 else [])
        for s in pages:
            t = PF.base_body(s)
            words |= {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ'’]+", re.sub(r'<[^>]+>', ' ', t))}
        _lex[v] = words
    return _lex[v]


def variants(tok):
    """数字 OCR 混淆候选（单字替换）"""
    tok = ''.join(CONF[c][0] if c in 'OlISBT' else c for c in tok)
    out = {tok}
    for i, c in enumerate(tok):
        for r in CONF.get(c, ''):
            if r.isdigit():
                out.add(tok[:i] + r + tok[i + 1:])
    return {x for x in out if x.isdigit()}


def fuzzy(w, lex):
    """词表里编辑距离 ≤ 2、首字母相同（OCR 常错首字母则放宽）的唯一词 → 原样大小写"""
    lw = w.lower()
    if len(lw) < 5:
        return None
    best = sorted(x for x in lex if abs(len(x) - len(lw)) <= 2 and SequenceMatcher(None, x, lw).ratio() >= .8)
    if len(best) != 1:
        return None
    x = best[0]
    return x[:1].upper() + x[1:] if w[:1].isupper() else x


def norm(t):
    return re.sub(r'[^a-z0-9]', '', t.lower().replace('’', "'"))


def collate(v):
    """→ [dict(leaf, text, flags=[(位置, F 读法, L 读法, 原因)])]"""
    ents3 = skel_entries(v, boxes=True)
    ents = [(l, e) for l, e, b in ents3]
    ftoks = []                                   # (条目号, 词)
    for i, (leaf, e) in enumerate(ents):
        for m in TOK.finditer(e):
            ftoks.append((i, m.group(0)))
    ltoks = [m.group(0) for m in TOK.finditer(wit_text(v))]
    lex = lexicon(v)
    okw = lambda t: t.lower() in lex or re.fullmatch(r'[A-Z]\.?|[,.()\-—&]|of|de|la|du|von|van|the|and', t) is not None
    a = [norm(t) for _, t in ftoks]
    b = [norm(t) for t in ltoks]
    # 人名段：骨架是怪词、证人对应段全是词表词 → 整段换证人读法（左缘近书脊处骨架常认坏）
    for op, i1, i2, j1, j2 in reversed(SequenceMatcher(None, a, b, autojunk=False).get_opcodes()):
        if op != 'replace' or i2 - i1 == j2 - j1 or j2 - j1 > 6 or i2 - i1 > 6:
            continue
        ent = {ftoks[k][0] for k in range(i1, i2)}
        if len(ent) != 1 or any(t[:1].isdigit() for _, t in ftoks[i1:i2]) or any(t[:1].isdigit() for t in ltoks[j1:j2]):
            continue
        if all(okw(t) for t in ltoks[j1:j2]) and not all(okw(t) for _, t in ftoks[i1:i2]):
            e = ent.pop()
            ftoks[i1:i2] = [(e, t) for t in ltoks[j1:j2]]
    a = [norm(t) for _, t in ftoks]
    sm = SequenceMatcher(None, a, b, autojunk=False)
    lmap = {}                                    # F 词序 → L 读法（replace 1:1 或相等）
    extra = {}                                   # F 词序 → L 多出的词（插在其后）
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
            for d in range(i2 - i1):
                lmap[i1 + d] = ltoks[j1 + d]
        elif op == 'insert' and i1 > 0:
            extra[i1 - 1] = ltoks[j1:j2]
    ltoks2 = [m.group(0) for m in TOK.finditer(l_index_text(v))]          # 第三证人：archive 伦敦版检索文本
    b2 = [norm(t) for t in ltoks2]
    lmap2 = {}
    for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b2, autojunk=False).get_opcodes():
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
            for d in range(i2 - i1):
                lmap2[i1 + d] = ltoks2[j1 + d]
    lex = lexicon(v)
    maxp = max(page_texts(v))
    out = []
    for ei, (leaf, e) in enumerate(ents):
        idxs = [k for k, (i, t) in enumerate(ftoks) if i == ei]
        name = next((t for k in idxs for t in [ftoks[k][1]] if t[:1].isalpha()), '')
        res, flags, depth = [], [], 0
        last_p, last_tok = 0, None

        def nxt_ok(k, fd):
            nx = next((ftoks[j][1] for j in idxs if j > k and ftoks[j][1].isdigit()), None)
            return nx is None or int(nx) >= int(fd) or len(nx) < len(fd)
        for k in idxs:
            ft = ftoks[k][1]
            lt = lmap.get(k)
            if lt and lt[:1].isdigit() and not WIT_PAGES[v] and depth == 0:
                lt = lmap2.get(k)                         # 证人页码体系不同：改用 archive 伦敦版读法作页码证据
            if ft == '(':
                depth += 1
            elif ft == ')':
                depth -= 1
            num = ft[:1].isdigit()
            if not num and not ft[:1].isalpha():
                res.append(ft)
            elif lt is not None and norm(lt) == norm(ft) and (not num or ft.isdigit()) and not (
                    num and depth == 0 and (int(ft) > maxp or (last_p and int(ft) <= last_p and ft != last_tok))):
                res.append(ft)
                if num and depth == 0:
                    last_p, last_tok = int(ft), ft
            elif num and depth > 0:                       # 年份
                cands = {c for c in variants(ft) | (variants(lt) if lt and lt[:1].isdigit() else set())
                         if len(c) in (3, 4) and 100 <= int(c) <= 1886}
                plaus = lambda c: c and c.isdigit() and len(c) == 4 and 1200 <= int(c) <= 1886
                if lt and norm(lt) == norm(ft) and (plaus(ft) or len(ft) < 4):
                    res.append(ft)
                elif plaus(lt) and not plaus(ft):
                    res.append(lt)
                elif plaus(ft) and not plaus(lt):
                    res.append(ft)
                elif len(cands) == 1:
                    res.append(sorted(cands)[0])
                else:
                    prevy = next((int(x) for x in reversed(res) if x.isdigit() and len(x) == 4), None) \
                        if res and res[-1] in ('—', '-') else None
                    fits = [c for c in (ft, lt) if plaus(c) and (prevy is None or 20 <= int(c) - prevy <= 100)]
                    if prevy and len(set(fits)) == 1:
                        res.append(fits[0])
                    else:
                        res.append(ft)
                        flags.append((len(res) - 1, ft, lt, '年份'))
            elif num and res and res[-1] in ('-', '—') and ft.isdigit() and last_p and \
                    int(str(last_p)[:len(str(last_p)) - len(ft)] + ft) > last_p:   # 缩写区间尾 165-6 / 212-13
                res.append(ft)
            elif num:                                     # 页码
                cands = {c for c in variants(ft) | (variants(lt) if lt and lt[:1].isdigit() else set())
                         if 1 <= int(c) <= maxp}
                ok = [c for c in sorted(cands, key=lambda c: (c != lt, c != ft, int(c)))
                      if (surname_on(v, name, int(c)) or surname_on(v, name, int(c) + 1)) and int(c) >= last_p]
                fd = ''.join(CONF[c][0] if c in 'OlISBT' else c for c in ft)
                good = lambda c: c and c.isdigit() and last_p <= int(c) <= maxp
                if fd in ok:
                    res.append(fd)
                elif not good(fd) and good(lt):
                    res.append(lt)
                elif lt and lt in ok and len(ok) >= 1 and (len(ok) == 1 or lt == next(iter(ok))):
                    res.append(lt)
                elif len(ok) == 1:
                    res.append(ok[0])
                elif good(fd) and (lt is None or norm(lt) == norm(fd)) and nxt_ok(k, fd):
                    res.append(fd)                        # 唯一读法、范围内、与后一页码递增：采
                else:
                    res.append(fd)
                    flags.append((len(res) - 1, ft, lt, '页码'))
                if res[-1].isdigit():
                    last_p, last_tok = int(res[-1]), res[-1]
            else:                                         # 词
                fz = fuzzy(ft, lex) if ft[:1].isupper() else None
                if ft.lower() in lex or (lt and norm(lt) == norm(ft)):
                    res.append(ft)
                elif lt and lt.lower() in lex:
                    res.append(lt)
                elif fz and (not lt or fuzzy(lt, lex) == fz):
                    res.append(fz)
                else:
                    res.append(ft)
                    if len(ft) > 2 and not (lt and norm(lt) == norm(ft)):
                        flags.append((len(res) - 1, ft, lt, '词'))
            # 三证人投票：被标疑的这一处，若 archive 读法与骨架或证人之一相同（且合理），采之、撤疑
            if flags and flags[-1][0] == len(res) - 1 and flags[-1][3] in ('页码', '年份', '词'):
                t2 = lmap2.get(k)
                if t2 is not None and (not t2[:1].isdigit() or WIT_PAGES[v] or depth > 0 or True):
                    pick = None
                    n2 = norm(t2)
                    if n2 and n2 == norm(ft):
                        pick = ft
                    elif lt and n2 and n2 == norm(lt):
                        pick = lt
                    if pick is not None:
                        okp = True
                        if flags[-1][3] == '页码':
                            pd = ''.join(CONF[c][0] if c in 'OlISBT' else c for c in pick)
                            okp = pd.isdigit() and (res[-2] in ('-', '—') if len(res) > 1 else False or True) and int(pd) <= maxp
                            pick = pd
                        elif flags[-1][3] == '年份':
                            okp = pick.isdigit()
                        if okp:
                            res[-1] = pick
                            flags.pop()
                            if pick.isdigit() and depth == 0:
                                last_p, last_tok = int(pick), pick
            for x in (extra.get(k, []) if WIT_PAGES[v] else []):   # 证人多出的页码：页上真有此人才补
                if x.isdigit() and 1 <= int(x) <= maxp and (surname_on(v, name, int(x)) or surname_on(v, name, int(x) + 1)):
                    res += [',', x]
                    flags.append((len(res) - 1, '', x, '补页码'))
        text = ''
        for t in res:
            if t in ',)];:.' or (text.endswith(('(', '[')) ) or t == '—' or text.endswith('—') or (t == '-' or text.endswith('-')):
                text += t
            else:
                text += (' ' if text else '') + t
        text = re.sub(r'(\d)\s*[.;:]\s+(?=\d)', r'\1, ', text)        # 页码间分隔一律逗号
        text = re.sub(r'[,.;\s]+$', '', text)
        out.append(dict(leaf=leaf, text=text, f=e, flags=flags, box=ents3[ei][2]))
    return out


# ───────────────────────── 伦敦版 hOCR（按页 Range 取）作骨架 ─────────────────────────

def l_ident(v):
    return (FM / 'scans.txt').read_text().split('\n')[v - 1].split()[1]


def l_hocr_page(v, leaf):
    """伦敦版 hOCR 该叶：整份下载（断点续传；Range 请求在此主机上不可靠），按 ocr_page id 切出。"""
    full = SCAN / f'L{v}_hocr.html'
    if not (SCAN / f'L{v}_hocr.html.ok').exists():
        ident = l_ident(v)
        subprocess.run(['curl', '-sL', '--retry', '5', '-C', '-', '-o', str(full),
                        f'https://archive.org/download/{ident}/{ident}_hocr.html'], check=True)
        (SCAN / f'L{v}_hocr.html.ok').touch()
    if not hasattr(l_hocr_page, 'cache'):
        l_hocr_page.cache = {}
    if v not in l_hocr_page.cache:
        t = full.read_text(encoding='utf-8', errors='replace')
        l_hocr_page.cache[v] = {int(m.group(1)) + 1: m.group(0) for m in
                                re.finditer(r'<div class=.ocr_page. id=.page_(\d+).*?(?=<div class=.ocr_page.|\Z)', t, re.S)}
    return l_hocr_page.cache[v].get(leaf, '')


def l_entries(v):
    """伦敦版索引各叶 → [(叶, 条目)]：用 hOCR 原生行（ocr_line）；行按中心分左右栏，栏内自上而下，缩进行接上条。"""
    a, p1 = l_index_range(v)
    out = []
    for leaf in range(a, p1):
        h = l_hocr_page(v, leaf)
        lines = []
        for m in re.finditer(r"<span class=['\"]ocr_(?:line|caption|textfloat|header)['\"][^>]*title=['\"]bbox (\d+) (\d+) (\d+) (\d+)[^>]*>(.*?)</span>\s*</span>", h, re.S):
            x0, y0, x1, y1 = map(int, m.groups()[:4])
            ws = [H.unescape(re.sub(r'<[^>]+>', '', w)) for w in
                  re.findall(r"<span class=['\"]ocrx_word['\"][^>]*>(.*?)</span>", m.group(5) + '</span>', re.S)]
            t = ' '.join(w for w in ws if w.strip())
            if t:
                lines.append((x0, y0, x1, y1, t))
        if not lines:
            continue
        W = max(l[2] for l in lines)
        runs = [(x0, y0, x1 - x0, y1 - y0, t) for x0, y0, x1, y1, t in lines]
        hs = sorted(r[3] for r in runs)
        hmed = hs[len(hs) // 2]
        for e in entries_of_page(W, runs, tol=hmed * .3, indent=hmed * .6):
            e = re.sub(r'^[856$§]\s?(?=[a-z]{2})', 'S', e)
            e = re.sub(r'^([A-Z])\s(?=[a-z]{2,},)', r'\1', e)
            out.append((leaf, e))
    return out


# ───────────────────────── 骨架：伦敦版索引页图像本机 tesseract（分栏、带行左缘） ─────────────────────────

IMG = SCAN / 'idximg'


def l_img(v, leaf):
    IMG.mkdir(exist_ok=True)
    f = IMG / f'L{v}_n{leaf - 2}.jpg'                  # archive 图像页号 = 叶号 − 2
    if not f.exists() or f.stat().st_size < 10000:
        ident = l_ident(v)
        subprocess.run(['curl', '-sL', '--retry', '3', '-o', str(f),
                        f'https://archive.org/download/{ident}/page/n{leaf - 2}_w2400.jpg'], check=True)
    return f


def gutter(img):
    """两栏分界：中间区域若有贯穿的竖线（墨迹列最高）就取竖线，否则取墨迹最少的列"""
    out = subprocess.run(['magick', str(img), '-colorspace', 'Gray', '-threshold', '60%', '-negate',
                          '-scale', 'x1!', '-depth', '16', 'txt:-'], capture_output=True, text=True).stdout
    vals = [int(float(m.group(1))) for m in re.finditer(r':\s*\((\d+(?:\.\d+)?)', out)]
    W = len(vals)
    lo, hi = int(W * .35), int(W * .65)
    peak = max(range(lo, hi), key=lambda x: vals[x])
    if vals[peak] > 3 * (sum(vals[lo:hi]) / (hi - lo)):
        return peak, W
    return min(range(lo, hi), key=lambda x: sum(vals[max(0, x - 4):x + 5])), W


def ocr_lines(v, leaf):
    """→ [(栏, 左缘 x, 行文)]。先 --psm 3 自动版面定中缝（左栏行右缘 / 右栏行左缘之间），再按中缝切两栏各 --psm 6（行序稳）"""
    cache = IMG / f'L{v}_n{leaf - 2}.lines.json'
    if cache.exists():
        return json.loads(cache.read_text())
    img = l_img(v, leaf)
    W = int(subprocess.run(['magick', 'identify', '-format', '%w', str(img)], capture_output=True, text=True).stdout)
    tsv = subprocess.run(['tesseract', str(img), '-', '--psm', '3', 'tsv'], capture_output=True, text=True).stdout
    L = []
    for ln in tsv.splitlines()[1:]:
        c = ln.split('\t')
        if len(c) >= 12 and c[0] == '4':
            L.append((int(c[6]), int(c[6]) + int(c[8])))
    rights = sorted(x for x, r in L if x >= W * .45)
    lefts = sorted(r for x, r in L if x < W * .3 and r - x < W * .55)
    rl = rights[int(len(rights) * .1)] if len(rights) > 5 else W // 2      # 右栏各行左缘的低位数
    lr = lefts[int(len(lefts) * .9)] if len(lefts) > 5 else rl - 40        # 左栏各行右缘的高位数
    g = (lr + rl) // 2 if lr < rl else rl - 10
    for attempt in range(2):
        out = _ocr_cols(img, W, g)
        rc = [t for c, x, t, *_ in out if c == 1 and t[:1].isalpha()]
        lc = [t for c, x, t, *_ in out if c == 0]
        junk = sum(1 for t in lc if re.search(r'\s\S{1,2}$', t) and not re.search(r'\d$', t)) / max(1, len(lc))
        if rc and sum(t[:1].islower() for t in rc) / len(rc) > .3 and junk < .2:   # 右栏首字母被切掉：中缝左移
            g -= 30
            continue
        if junk > .2:                                                         # 左栏尾带右栏首字母：中缝右移
            g += 25
            continue
        break
    cache.write_text(json.dumps(out, ensure_ascii=False))
    return out


def _ocr_cols(img, W, g):
    out = []
    for col, (x0, w) in enumerate([(0, g), (g, W - g)]):
        part = IMG / f'_col{col}.png'
        subprocess.run(['magick', str(img), '-crop', f'{w}x100000+{x0}+0', '+repage', str(part)], check=True)
        tsv = subprocess.run(['tesseract', str(part), '-', '--psm', '6', 'tsv'], capture_output=True, text=True).stdout
        rows, hh = {}, {}
        for ln in tsv.splitlines()[1:]:
            c = ln.split('\t')
            if len(c) < 12 or c[0] != '5' or not c[11].strip():
                continue
            key = (int(c[2]), int(c[3]), int(c[4]))
            r = rows.setdefault(key, [[], 0])
            r[0].append((int(c[6]), c[11]))
            r[1] = int(c[7]) if not r[1] else min(r[1], int(c[7]))
            hh[key] = max(hh.get(key, 0), int(c[7]) + int(c[9]) - r[1])
        for key in sorted(rows):
            ws, y = rows[key]
            hh[key] = hh.get(key, 30)
            ws.sort()
            while ws and re.fullmatch(r"[|!\]\[\\/'‘’\"“”,.:;_—\-]+", ws[0][1]):   # 行首竖线碎片
                ws.pop(0)
            if ws:
                out.append((col, ws[0][0], ' '.join(w for _, w in ws), x0, y, hh[key]))
    return out


def skel_entries(v, boxes=False):
    """→ [(叶, 条目)]；boxes=True 时 → [(叶, 条目, (x0, y0, x1, y1))]（图上坐标，供裁图）"""
    a, p1 = l_index_range(v)
    out = []
    for leaf in range(a, p1):
        lines = ocr_lines(v, leaf)
        if sum(1 for c, x, t, *_ in lines if re.match(r'[A-Z][a-z]+,.*\d', t)) < 5:
            continue                                   # 不是索引页（插图 / 空页 OCR 出的乱码）
        for col in (0, 1):
            rows = [(x, t, x0, y, h) for c, x, t, x0, y, h in lines if c == col and t.strip()]
            head = lambda i, t: (i < 2 and (re.search(r'I ?N ?D ?E ?X|AUTHORS|QUOTED', t) or re.fullmatch(r'[\W\divxlcVIXL]{1,8}', t))) \
                or re.fullmatch(r'[\W_]*', t)
            rows = [r for i, r in enumerate(rows) if not head(i, r[1])]
            if not rows:
                continue
            xs = sorted(r[0] for r in rows)
            left = xs[len(xs) // 5]
            for x, t, x0, y, h in rows:
                box = (x0 + x - 6, y - 4, x0 + x + 900, y + h + 4)
                if x - left > 18 and out and out[-1][0] == leaf:
                    pl, prev, pb = out[-1]
                    out[-1] = (leaf, prev[:-1] + t if prev.endswith('-') and t[:1].isdigit() is False else prev + ' ' + t,
                               (min(pb[0], box[0]), min(pb[1], box[1]), max(pb[2], box[2]), max(pb[3], box[3])))
                else:
                    t = re.sub(r'^[856$§]\s?(?=[a-z]{2})', 'S', t)
                    out.append((leaf, t, box))
    out = [(l, re.sub(r'\s+', ' ', re.sub(r'(?<!\S)[|¦](?!\S)', ' ', t)).strip(), b) for l, t, b in out]
    # 串条拆开：页码 / 右括号后紧跟「姓, 名」——行首判断漏了的
    split = []
    for l, t, b in out:
        t = re.sub(r'^(?:[A-Z]{2,4}|[A-Z]{1,3}\W?\s?I?N?D?E?X?)[,.]?\s+(?=[A-Z][a-z])', '', t) if re.match(r'^(JEX|INI|IND|DEX|NDE)\b', t) else t
        parts = re.split(r'(?<=[\d)])\s+(?=(?:[A-Z][a-z’\'\-]+|[A-Z][a-z]+ [A-Z][a-z]+|Mc [A-Z][a-z]+), (?:[A-Z][a-z]|[A-Z]\.|Mrs?\.|Sir|Dr|Lady))', t)
        for k, pt in enumerate(parts):
            split.append((l, pt, b))
    out = split
    out = [x for x in out if not re.fullmatch(r'\W{0,3}[xivlXIVL1]{0,5}\W{0,3}\s*[{(]?\s*[I1]?\s*N\s*D?\s*E?\s*X?\W*|[\W\d]{0,4}', x[1])]
    return out if boxes else [(l, t) for l, t, b in out]


if __name__ == '__main__':
    cmd, v = sys.argv[1], int(sys.argv[2])
    if cmd == 'show':
        for leaf, e in f_entries(v):
            print(leaf, e)
    elif cmd == 'crops':
        crops(v)
    elif cmd == 'snapshot':
        snapshot(v)
    elif cmd == 'build':
        build(v)
