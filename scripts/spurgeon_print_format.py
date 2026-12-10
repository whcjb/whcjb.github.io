#!/usr/bin/env python3
"""司布真《大卫的宝库》英文页 → 按印本版式校准（结构证人：扫描件 PDF 文字层的行、缩进、斜体、粗体）。

    python3 scripts/spurgeon_print_format.py extract 2        # 第 2 卷 PDF → ~/spurgeon_scans/fmt/v2.xml
    python3 scripts/spurgeon_print_format.py show 28          # 列第 28 篇拟改处（不写）
    python3 scripts/spurgeon_print_format.py write 28 [29 …]  # 写 spurgeon_raw/psalms/print_fmt/<篇>.json

原则：词一律用网站已校好的（录入本 + manual_fixes + scan_fixes），印本只取结构——
  经文大字块（印本 14 号粗体行，文字取 KJV 2006 USFM，\\add 斜体、\\nd 小型大写）、节号体例（诠释「1.」，
  注释/提纲「Verse 1.—」）、引句引号、破折号、经文出处写法（Prov. x. 18）、提纲序号（I. 1.）、分段、诗行。
  句读 . , ; : ! ? 不随印本改（OCR 易混），引号与破折号只增不删（印本上抬的小号引号 OCR 常丢）。
产物 print_fmt/<篇>.json = 对该篇已发布正文的编辑表，publish_spurgeon_psalms_en.py 最后一步套用，
套前核对正文与生成时一致（不一致即报错，须重跑 write）。
"""
import hashlib
import html as H
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN = Path.home() / 'spurgeon_scans'
FMT = SCAN / 'fmt'
OUT = ROOT / 'spurgeon_raw' / 'psalms' / 'print_fmt'
USFM = ROOT / 'foote_raw' / 'luke' / 'src' / 'kjv' / '20-PSAeng-kjv2006.usfm'
sys.path.insert(0, str(ROOT / 'scripts'))
import spurgeon_scan_diff as SD  # noqa: E402

PIECE = re.compile(r'[A-Za-z0-9]+')
DASH = '—'


# ───────────────────────── 印本：PDF 文字层 → 行 ─────────────────────────

def extract(tag):
    FMT.mkdir(exist_ok=True)
    dst = FMT / f'{tag}.xml'
    if not dst.exists():
        subprocess.run(['pdftohtml', '-xml', '-hidden', '-i', '-q', str(SCAN / f'{tag}.pdf'), str(FMT / tag)],
                       check=True, stderr=subprocess.DEVNULL)
    return dst


def runs_chars(s):
    """run 的 HTML（只含 <i> <b>）→ [(字, 斜, 粗)]"""
    out, it, bd = [], 0, 0
    for m in re.finditer(r'<(/?)([ib])>|([^<]+)', s):
        if m.group(3) is not None:
            for c in H.unescape(m.group(3)):
                out.append((c, it, bd))
        elif m.group(2) == 'i':
            it = 0 if m.group(1) else 1
        else:
            bd = 0 if m.group(1) else 1
    return out


_lines = {}
UNIT_W = 628          # 统一坐标：页宽折成 628（pdftohtml 1.5 倍缩放下的八开页宽），各判据的阈值按此定


def pages_pdftohtml(tag):
    t = extract(tag).read_text(encoding='utf-8')
    fs = {}
    for pg in re.finditer(r'<page number="(\d+)"[^>]*width="(\d+)"(.*?)</page>', t, re.S):
        sc = UNIT_W / int(pg.group(2))
        L, small = {}, []
        runs = list(re.finditer(r'<text top="(\d+)" left="(\d+)" width="(\d+)" height="(\d+)" font="(\d+)">(.*?)</text>',
                                pg.group(3)))
        hs = sorted(int(m.group(4)) for m in runs)
        hmed = hs[len(hs) // 2] * sc if hs else 14
        for m in runs:
            top, h = int(m.group(1)) * sc, int(m.group(4)) * sc
            run = (int(m.group(2)) * sc, int(m.group(3)) * sc, h, m.group(6))
            if h <= hmed * .67:
                small.append((top, run))
                continue
            key = min([k for k in L if abs(k - top) <= 4 * hmed / 14] or [top])
            L.setdefault(key, []).append(run)
        for top, run in small:                        # 小号引号等挂到所在行；孤立的上抬小字丢掉
            mid = top + run[2] / 2
            key = next((k for k in L if k - 2 * hmed / 14 <= mid <= k + 16 * hmed / 14), None)
            if key is not None:
                L[key].append(run)
        page = []
        for k in sorted(L):
            r = sorted(L[k])
            chars = []
            for x, w, h, s in r:
                chars += runs_chars(s)
            page.append(dict(page=int(pg.group(1)), top=k, x=r[0][0], x1=max(a[0] + a[1] for a in r),
                             h=max(a[2] for a in r), chars=chars))
        yield page


def pages_abbyy(tag):
    """ABBYY 原始 XML（archive.org *_abbyy.gz）→ 每页行；字级斜体 / 粗体。"""
    import gzip
    t = gzip.open(SCAN / f'{tag}_abbyy.gz', 'rt', encoding='utf-8').read()
    for no, pg in enumerate(re.finditer(r'<page width="(\d+)"[^>]*>(.*?)</page>', t, re.S), 1):
        sc = UNIT_W / int(pg.group(1))
        page = []
        for ln in re.finditer(r'<line baseline="\d+" l="(\d+)" t="(\d+)" r="(\d+)" b="(\d+)">(.*?)</line>', pg.group(2), re.S):
            chars, fsl = [], []
            for fm in re.finditer(r'<formatting([^>]*)>(.*?)</formatting>', ln.group(5), re.S):
                it = int('italic="true"' in fm.group(1))
                bd = int('bold="true"' in fm.group(1))
                fz = re.search(r'fs="([\d.]+)"', fm.group(1))
                for c in re.finditer(r'<charParams([^>]*)>([^<]*)</charParams>', fm.group(2)):
                    ch = H.unescape(c.group(2)) or ' '
                    if 'wordStart="true"' in c.group(1) and chars and chars[-1][0] != ' ' and ch != ' ':
                        chars.append((' ', it, bd))
                    chars.append((ch, it, bd))
                    if fz and ch.isalpha():
                        fsl.append(float(fz.group(1)))
            if not ''.join(c[0] for c in chars).strip():
                continue
            l, t_, r, b_ = (int(ln.group(i)) * sc for i in range(1, 5))
            d = dict(page=no, top=t_, x=l, x1=r, h=b_ - t_, chars=chars)
            if fsl:
                d['fs'] = sorted(fsl)[len(fsl) // 2]
            page.append(d)
        page.sort(key=lambda d: d['top'])
        yield page


def pages_hocr(tag):
    """tesseract hOCR（archive.org *_hocr.html）→ 每页行；无字体信息（斜体粗体全 0）。"""
    t = (SCAN / f'{tag}_hocr.html').read_text(encoding='utf-8', errors='replace')
    for no, pg in enumerate(re.split(r"<div class=['\"]ocr_page['\"]", t)[1:], 1):
        m = re.search(r'bbox 0 0 (\d+) (\d+)', pg)
        sc = UNIT_W / int(m.group(1))
        page = []
        for ln in re.finditer(r"<span class=['\"]ocr_(?:line|caption|header|textfloat)['\"][^>]*title=['\"]bbox (\d+) (\d+) (\d+) (\d+)[^>]*>(.*?)</span>\s*(?=<span class=['\"]ocr_(?:line|caption|header|textfloat)|</p>|</div>)", pg, re.S):
            ws = re.findall(r"<span class=['\"]ocrx_word['\"][^>]*x_fsize (\d+)[^>]*>(.*?)</span>", ln.group(5), re.S)
            words = [(int(f), H.unescape(re.sub(r'<[^>]+>', '', w))) for f, w in ws]
            words = [w for w in words if w[1].strip()]
            txt = ' '.join(w for f, w in words)
            if not txt:
                continue
            fsz = sorted(f for f, w in words)[len(words) // 2]
            l, t_, r, b_ = (int(ln.group(i)) * sc for i in range(1, 5))
            page.append(dict(page=no, top=t_, x=l, x1=r, h=b_ - t_, fs=fsz, chars=[(c, 0, 0) for c in txt]))
        # 碎行按纵向重叠拼回整行
        page.sort(key=lambda d: (d['top'] + d['h'] / 2))
        rows = []
        for d in page:
            mid = d['top'] + d['h'] / 2
            if rows and abs(mid - rows[-1][0]) < min(d['h'], rows[-1][1][0]['h']) * .45:
                rows[-1][1].append(d)
            else:
                rows.append((mid, [d]))
        merged = []
        for mid, ds in rows:
            ds.sort(key=lambda d: d['x'])
            chars = []
            for d in ds:
                if chars:
                    chars.append((' ', 0, 0))
                chars += d['chars']
            fsz = sorted(d['fs'] for d in ds)[len(ds) // 2]
            merged.append(dict(page=no, top=min(d['top'] for d in ds), x=ds[0]['x'], x1=max(d['x1'] for d in ds),
                               h=max(d['top'] + d['h'] for d in ds) - min(d['top'] for d in ds), fs=fsz, chars=chars))
        yield merged


SOURCES = {'v1': pages_hocr, 'T1': pages_abbyy, 'T2': pages_abbyy, 'T3': pages_abbyy}
# 每篇的版式证人：F&W 版 PDF（ABBYY 文字层带字体）；第 1 卷那件是 Readiris 粘词本、第 3 卷那件无 OCR，
# 改用多伦多大学 Marshall 六卷本的 ABBYY 原始 XML（T1：1–26 篇，T2：27–57，T3：58–87）。
BOOK_SRC = [(1, 'T1'), (27, 'v2'), (53, 'T2'), (58, 'T3'), (79, 'v4'), (104, 'v5'), (119, 'v6'), (125, 'v7')]


def src_of(n):
    return [t for s0, t in BOOK_SRC if s0 <= n][-1]


_titles = {}


def titles(tag):
    """整卷篇题行 → {篇号: 行序}；OCR 认花的按前后已认出的篇夹定。"""
    if tag in _titles:
        return _titles[tag]
    L = print_lines(tag)
    cand = []
    for i, l in enumerate(L):
        if line_kind(l) == 'title':
            t = re.sub(r'[\s.]', '', ''.join(c[0] for c in l['chars']))[5:]
            t = t.replace('1', 'I').replace('l', 'I').replace('H', 'II').replace('U', 'II')
            cand.append((i, t))
    rng = {'T1': (1, 26), 'v1': (1, 26), 'v2': (27, 52), 'T2': (27, 57), 'T3': (58, 87), 'v4': (79, 103),
           'v5': (104, 118), 'v6': (119, 124), 'v7': (125, 150)}[tag]
    ns = list(range(rng[0], rng[1] + 1))
    head = {i: bool(re.match(r'\s*(TITLE|SUBJECT|DIVISION|EXPOSITION)', ''.join(c[0] for c in L[i + 1]['chars'])))
            for i, t in cand if i + 1 < len(L)}
    cb = {id(x): .3 if head.get(x[0]) else 0 for x in cand}
    simr = lambda n, t: SequenceMatcher(None, roman(n), t).ratio() if t else 0
    # 单调对齐（候选篇题 ↔ 应有篇号），得分 = 罗马数字相似度；低于 .6 的配对不要
    m, k = len(cand), len(ns)
    D = [[0.0] * (k + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, k + 1):
            sc = simr(ns[j - 1], cand[i - 1][1])
            sc = sc + cb[id(cand[i - 1])] if sc >= .6 else -1
            D[i][j] = max(D[i - 1][j], D[i][j - 1], D[i - 1][j - 1] + sc)
    got, i, j = {}, m, k
    while i and j:
        sc = simr(ns[j - 1], cand[i - 1][1])
        sc = sc + cb[id(cand[i - 1])] if sc >= .6 else -1
        if sc > 0 and abs(D[i][j] - (D[i - 1][j - 1] + sc)) < 1e-9:
            got[ns[j - 1]] = cand[i - 1][0]
            i, j = i - 1, j - 1
        elif D[i][j] == D[i - 1][j]:
            i -= 1
        else:
            j -= 1
    # 篇题行整行丢了：上一篇「提纲」标题之后第一个 TITLE / SUBJECT 行或 EXPOSITION 标题
    for n in ns:
        if n in got or n - 1 not in got:
            continue
        hi = got.get(n + 1, len(L))
        h = next((i for i in range(got[n - 1] + 1, hi) if line_kind(L[i]) == 'sec:hint'), None)
        ex = [i for i in range(got[n - 1] + 1, h or hi) if line_kind(L[i]) == 'sec:expo']
        if h is None or len(ex) >= 2:                 # 提纲标题丢了：取第二个 EXPOSITION，往回找 TITLE / SUBJECT
            if len(ex) < 2:
                continue
            h = next((i for i in range(ex[1] - 1, ex[1] - 80, -1)
                      if not re.match(r'(TITLE|SUBJECT|DIVISION)\b', ''.join(c[0] for c in L[i]['chars']).strip())
                      and re.match(r'(TITLE|SUBJECT|DIVISION)\b', ''.join(c[0] for c in L[i + 1]['chars']).strip())), ex[1] - 1)
        for i in range(h + 1, hi):
            t = ''.join(c[0] for c in L[i]['chars']).strip()
            if re.match(r'(TIT[LI1]|SUBJ)', t) or line_kind(L[i]) == 'sec:expo' or L[i]['h'] >= 30:
                got[n] = i
                break
    _titles[tag] = got
    return got


def print_lines(tag):
    """→ [dict(page, top, x, x1, h, chars=[(字,斜,粗)], ind, short)]，页眉（书名/篇名/页码）已剔除。"""
    if tag in _lines:
        return _lines[tag]
    out = []
    for page in SOURCES.get(tag, pages_pdftohtml)(tag):
        for _ in range(2):                            # 页眉：页首一两行书名 / 篇名 / 页码（大写为主，不看坐标）
            if not page:
                break
            s = re.sub(r'\s+', '', ''.join(c[0] for c in page[0]['chars']))
            up = [c for c in s if c.isalpha()]
            if re.fullmatch(r'[\dIl!|.*,]{1,4}', s) or (
                    len(s) < 60 and up and sum(c.isupper() for c in up) / len(up) > .8
                    and re.search(r'EXPOSITIONSO|PSALMTHE|PSA[LI1]', s) and not re.fullmatch(r'PSALM[CXLVI1lOY]+\.?', s)
                    and 'EXPOSITION.' != s and not re.fullmatch(r'EXPOSITION\.?', s)):
                page.pop(0)
                continue
            break
        if page:
            xs = sorted(l['x'] for l in page if l['x1'] - l['x'] > 300)
            left = xs[len(xs) // 10] if xs else min(l['x'] for l in page)
            right = sorted(l['x1'] for l in page if l['x1'] - l['x'] > 300)
            right = right[len(right) * 9 // 10] if right else max(l['x1'] for l in page)
            for l in page:
                l['ind'] = l['x'] - left
                l['short'] = right - l['x1']
        out += page
    # 整页几乎全标粗体的页（OCR 误标）：粗体不作数
    from collections import defaultdict
    pg = defaultdict(list)
    for l in out:
        a = [c for c in l['chars'] if c[0].isalpha()]
        pg[l['page']].append(bool(a) and sum(c[2] for c in a) / len(a) > .7)
    for l in out:
        v = pg[l['page']]
        l['bold_ok'] = sum(v) / len(v) < .7
    # 尺度归一：正文行高中位数折成 14（pdftohtml 八开本的行高），各判据阈值按此
    hs = sorted(l['h'] for l in out if l['x1'] - l['x'] > 250)
    k = 14 / hs[len(hs) // 2] if hs else 1
    fss = sorted(l['fs'] for l in out if 'fs' in l and l['x1'] - l['x'] > 250)
    mfs = fss[len(fss) // 2] if fss else None
    for l in out:
        for key in ('top', 'x', 'x1', 'h', 'ind', 'short'):
            if key in l:
                l[key] *= k
        if mfs and 'fs' in l:
            l['fsr'] = l['fs'] / mfs
    _lines[tag] = out
    return out


SEC_RE = [('expo', r'EXPOSITION\.?$'), ('expo', r'E?XPOSITIONO[FPT]VER'), ('expl', r'(SPECIAL)?NOTESO[NX]'),
          ('expl', r'NOTESRELATING'), ('expl', r'EXPLANATORYNOTES'), ('hint', r'HINTSTO'), ('othe', r'WORKSUPON')]


def line_kind(l):
    s = re.sub(r'\s+', '', ''.join(c[0] for c in l['chars']))
    for k, pat in SEC_RE:
        if re.match(pat, s) and len(s) < 60:
            return 'sec:' + k
    if re.fullmatch(r'PSALM[CXLVI1l]+\.?', s) or (l['h'] >= 18 and re.fullmatch(r'PSALM[A-Z1l.]{1,9}', s) and 'THE' not in s):
        return 'title'
    letters = [c for c in l['chars'] if c[0].isalpha()]
    raw = ''.join(c[0] for c in l['chars'])
    spaced = len(re.findall(r'(?<![A-Za-z])[A-Za-z](?= [A-Za-z](?![A-Za-z]))', raw)) >= 6
    if letters and sum(c[2] for c in letters) / len(letters) > .7 and (l['h'] >= 15 or spaced or l.get('bold_ok')) \
            and not s.startswith(('Verse', 'TITLE', 'DIVISION', 'SUBJECT')):
        return 'vb'
    if l.get('fsr', 0) >= 1.1 and not s.startswith(('Verse', 'TITLE', 'DIVISION', 'SUBJECT')):
        return 'vb'                                   # 无粗体信息的来源（hOCR）：按字号
    if l['h'] >= 25:
        return 'vb'                                   # 首字下沉行
    if 'fs' not in l and l['h'] >= 15.5 and len(letters) >= 4 and not s.startswith(('Verse', 'TITLE', 'DIVISION', 'SUBJECT')) \
            and not re.match(r'\d+\.', s):
        return 'vb'                                   # 大一号字（经文块）；分区限制在 print_stream 里
    return 'body'


def print_stream(tag, leaves):
    """叶范围内的印本 → 文本流 + 每字属性；分段/诗行/经文块记在行级。"""
    text, attr, lines = [], [], []
    sec = 'head'
    for l in print_lines(tag):
        if not (leaves[0] <= l['page'] <= leaves[1]):
            continue
        kind = line_kind(l)
        if kind.startswith('sec:'):
            sec = kind[4:]
        elif kind == 'title':
            sec = 'head'
        if kind == 'vb' and sec not in ('expo', 'head'):
            kind = 'body'
        chars = list(l['chars'])
        if text and text[-1] == '-' and chars and chars[0][0].islower() and lines and lines[-1]['kind'] == kind:
            text.pop(), attr.pop()                    # 行尾连字符：接回
        elif text:
            text.append(' '), attr.append((0, 0, len(lines)))
        start = len(text)
        for c, it, bd in chars:
            text.append(c), attr.append((it, bd, len(lines)))
        lines.append(dict(l, kind=kind, start=start, end=len(text)))
    return ''.join(text), attr, lines


# ───────────────────────── 网站：已发布页 → 块与词片 ─────────────────────────

_base = None


def base_body(slug):
    """发布脚本套完两张改正表、未套版式的正文（对齐底本）。"""
    global _base
    if _base is None:
        import publish_spurgeon_psalms_en as PUB
        _base = {p['slug']: p['html'] for p in PUB.build_pages()}
    return _base[str(slug)]


def body_hash(body):
    return hashlib.sha1(body.encode('utf-8')).hexdigest()[:16]


def site_blocks(body):
    """→ [dict(tag, attrs, inner)]（按原顺序；块之间都是空行）"""
    out = []
    for m in re.finditer(r'<(p|h2|h3)([^>]*)>(.*?)</\1>', body, re.S):
        out.append(dict(tag=m.group(1), attrs=m.group(2), inner=m.group(3)))
    return out


def visible(inner):
    """inner HTML → (可见文本, 可见字→HTML 偏移)"""
    vis, off = [], []
    for m in re.finditer(r'<[^>]+>|&[a-z]+;|&#\d+;|.', inner, re.S):
        s = m.group(0)
        if s.startswith('<') and len(s) > 1:
            if s.startswith('<br'):
                vis.append(' '), off.append(m.start())
            continue
        c = H.unescape(s) if s.startswith('&') else s
        vis.append(c), off.append(m.start())
    return ''.join(vis), off


# ───────────────────────── KJV ─────────────────────────

_kjv = None


def kjv():
    """→ {(篇, 节): HTML}，\\add → <em>，\\nd → <span class="td-sc">。"""
    global _kjv
    if _kjv is None:
        _kjv, c = {}, 0
        for line in USFM.read_text(encoding='utf-8').splitlines():
            m = re.match(r'\\c (\d+)', line)
            if m:
                c = int(m.group(1))
                continue
            m = re.match(r'\\v (\d+) (.*)', line)
            if not m:
                continue
            s = re.sub(r'\\f .*?\\f\*', '', m.group(2))
            s = re.sub(r'\\\+?w ([^|\\]*)\|[^\\]*\\\+?w\*', r'\1', s)
            s = s.replace('\\add ', '\x01').replace('\\add*', '\x02')
            s = re.sub(r'\\nd (.*?)\\nd\*', lambda x: '\x03' + x.group(1).strip().title() + '\x04', s)
            s = re.sub(r'\\[a-z+]+\*?', '', s)
            s = H.escape(re.sub(r'\s+', ' ', s).strip(), quote=False)
            s = s.replace('\x01', '<em>').replace('\x02', '</em>')
            s = s.replace('\x03', '<span class="td-sc">').replace('\x04', '</span>')
            _kjv[(c, int(m.group(1)))] = s
    return _kjv


def kjv_plain(n, v):
    return re.sub(r'<[^>]+>', '', kjv()[(n, v)])


ROMAN = [(100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]


def roman(k):
    s = ''
    for v, r in ROMAN:
        while k >= v:
            s, k = s + r, k - v
    return s


# ───────────────────────── 对齐 ─────────────────────────

class Psalm:
    def __init__(self, n, body=None):
        self.slug = str(n)
        self.n = 119 if self.slug.startswith('119') else int(n)
        self.vrange = tuple(map(int, self.slug[4:].split('-'))) if '/' in self.slug else None
        self.body = base_body(self.slug) if body is None else body
        self.blocks = site_blocks(self.body)
        # 网站词片：(块, 可见起, 可见止)；块的可见文本与偏移
        self.vis = []
        self.ems = []
        self.sp = []
        for b, blk in enumerate(self.blocks):
            v, off = visible(blk['inner'])
            self.vis.append((v, off))
            ems, st = [], None
            for m in re.finditer(r'<(/?)em>', blk['inner']):
                vi = next((i for i, o in enumerate(off) if o >= m.end()), len(off)) if not m.group(1) else \
                    next((i for i, o in enumerate(off) if o >= m.start()), len(off))
                if not m.group(1):
                    st = vi
                elif st is not None:
                    ems.append((st, vi))
                    st = None
            self.ems.append(ems)
            for m in PIECE.finditer(v):
                self.sp.append((b, m.start(), m.end()))
        self.sec = []                              # 每块所在分区
        cur = 'head'
        for blk in self.blocks:
            m = re.search(r'id="(\w+)"', blk['attrs']) if blk['tag'] == 'h2' else None
            if m:
                cur = m.group(1)
            self.sec.append(cur)
        self.load_print()
        self.align()

    def content_vb(self):
        """无字体特征的经文块：诠释区里「节号 + 该节 KJV 开头」起头、续行文字落在该节 KJV 里的行。"""
        K = kjv()
        lt = lambda x: re.sub(r'[^a-z]', '', x.lower())
        allk = lt(' '.join(kjv_plain(self.n, v) for (c, v) in sorted(K) if c == self.n))

        def in_kjv(t):
            seg = lt(t)
            if len(seg) < 8:
                return bool(seg) and seg in allk
            m = SequenceMatcher(None, seg, allk, autojunk=False).find_longest_match(0, len(seg), 0, len(allk))
            return m.size >= .8 * len(seg)
        sec, cur = 'head', None
        for l in self.plines:
            if l['kind'].startswith('sec:'):
                sec = l['kind'][4:]
                cur = None
                continue
            if sec not in ('expo', 'head') or l['kind'] not in ('body', 'vb'):
                cur = None
                continue
            t = self.ptext[l['start']:l['end']]
            m = re.match(r'\s*(\d{1,3})\s+(?![.])', t)
            if m and (self.n, int(m.group(1))) in K:
                kv = lt(kjv_plain(self.n, int(m.group(1))))
                head = lt(t[m.end():])[:30]
                if head and SequenceMatcher(None, head, kv[:len(head)]).ratio() >= .8:
                    l['kind'] = 'vb'
                    cur = (kv, len(head))
                    continue
            if cur and l['kind'] == 'body' and not re.match(r'\s*\d+\s*\.', t):
                kv, pos = cur
                seg = lt(t)
                if seg and len(seg) <= len(kv) - pos + 6 and SequenceMatcher(None, seg, kv[pos:pos + len(seg)]).ratio() >= .8:
                    l['kind'] = 'vb'
                    cur = (kv, pos + len(seg))
                    continue
            if l['kind'] != 'vb':
                cur = None
        # （节号起头判完再跑）字号略大（≥1.05）、紧挨经文块、文字落在本篇 KJV 里的行 → 经文块续行
        for _ in range(2):
            for i, l in enumerate(self.plines):
                if l['kind'] != 'body' or l.get('fsr', 0) < 1.05:
                    continue
                near = (i and self.plines[i - 1]['kind'] == 'vb') or \
                    (i + 1 < len(self.plines) and self.plines[i + 1]['kind'] == 'vb')
                if near and in_kjv(self.ptext[l['start']:l['end']]):
                    l['kind'] = 'vb'

    def spw(self, k):
        b, s, e = self.sp[k]
        return self.vis[b][0][s:e]

    def load_print(self):
        tag = src_of(self.n)
        T = titles(tag)
        L = print_lines(tag)
        if self.n not in T:
            raise SystemExit(f'第 {self.n} 篇：{tag} 里找不到篇题')
        st = T[self.n]
        nxt = [i for i in T.values() if i > st]
        en = min(nxt) if nxt else len(L)
        if self.n == 119:                              # 第 119 篇按组分页：总论页 = 篇题 … 首组前；组页 = 本组标题 … 下组标题
            G = [i for i in range(st, en) if re.match(r'E?XPOSITIONO[FPT]VER', re.sub(r'\s+', '', ''.join(c[0] for c in L[i]['chars'])))]
            if len(G) != 22:
                raise SystemExit(f'第 119 篇：印本组标题找到 {len(G)} 个（应 22）')
            if self.vrange is None:
                en = G[0]
            else:
                g = (self.vrange[0] - 1) // 8
                st, en = G[g], (G[g + 1] if g + 1 < 22 else en)
        lo, hi = L[st]['page'], L[en - 1]['page'] if en < len(L) else L[-1]['page']
        self.ptext, self.pattr, self.plines = print_stream(tag, (lo, hi))
        top0 = (L[st]['page'], L[st]['top'])
        i0 = next(i for i, l in enumerate(self.plines) if (l['page'], l['top']) == top0)
        if en < len(L):
            top1 = (L[en]['page'], L[en]['top'])
            i1 = next((i for i, l in enumerate(self.plines) if (l['page'], l['top']) == top1), len(self.plines))
        else:
            i1 = len(self.plines)
        self.plines = self.plines[i0:i1]
        self.content_vb()
        self.p0, self.p1 = self.plines[0]['start'], self.plines[-1]['end']
        self.pp = [(m.start(), m.end()) for m in PIECE.finditer(self.ptext, self.p0, self.p1)
                   if self.plines_kind(m.start()) not in ('vb', 'title') and not self.plines_kind(m.start()).startswith('sec')]

    def pline(self, pos):
        return self.pattr[pos][2]

    def plines_kind(self, pos):
        li = self.pattr[pos][2]
        for l in self.plines:
            if l['start'] <= pos < l['end'] or (l['start'] == pos):
                return l['kind']
        return 'body'

    def align(self):
        a = [self.spw(k).lower() for k in range(len(self.sp))]
        b = [self.ptext[s:e].lower() for s, e in self.pp]
        sm = SequenceMatcher(None, a, b, autojunk=False)
        self.s2p = {}
        self.ops = sm.get_opcodes()
        for op, i1, i2, j1, j2 in self.ops:
            if op == 'equal':
                for d in range(i2 - i1):
                    self.s2p[i1 + d] = j1 + d
        # 二次对齐：首轮落空的大段（次序与印本不同、扫描页序乱）两两再对，收 8 词以上的块
        sa = [(i1, i2) for op, i1, i2, j1, j2 in self.ops if op in ('delete', 'replace') and i2 - i1 > 50]
        pb = [(j1, j2) for op, i1, i2, j1, j2 in self.ops if op in ('insert', 'replace') and j2 - j1 > 50]
        for i1, i2 in sa:
            for j1, j2 in pb:
                sm2 = SequenceMatcher(None, a[i1:i2], b[j1:j2], autojunk=False)
                for blk in sm2.get_matching_blocks():
                    if blk.size >= 8:
                        for d in range(blk.size):
                            ki, kj = i1 + blk.a + d, j1 + blk.b + d
                            if ki not in self.s2p and kj not in set():
                                self.s2p[ki] = kj
        self.p2s = {v: k for k, v in self.s2p.items()}
        starts = [l['start'] for l in self.plines]
        import bisect
        self.pline_of = [bisect.bisect_right(starts, s0) - 1 for s0, e0 in self.pp]
        self.pline_end = [bisect.bisect_right(starts, e0 - 1) - 1 for s0, e0 in self.pp]   # 行末连字符接回的词，止于下一行
        self.match = len(self.s2p) / max(1, len(a))

    # ───── 间隙 ─────
    def sgap(self, k):
        """网站词片 k 之前的间隙 → (块, 可见起, 可见止)"""
        b, s, _ = self.sp[k]
        if k == 0 or self.sp[k - 1][0] != b:
            return b, 0, s
        return b, self.sp[k - 1][2], s

    def pgap(self, j):
        if j == 0:
            return None
        s, e = self.pp[j - 1][1], self.pp[j][0]
        g = self.ptext[s:e]
        return g if len(g) <= 14 else None

    def hpos(self, b, vi):
        """可见字位置 → HTML 偏移（vi 处那个字之前；vi = 末尾则块末）"""
        v, off = self.vis[b]
        return off[vi] if vi < len(off) else len(self.blocks[b]['inner'])

    def hpos_after(self, b, vi):
        """可见字 vi 之后紧接处（不跨过后面的标签）"""
        v, off = self.vis[b]
        inner = self.blocks[b]['inner']
        m = re.match(r'&[a-z]+;|&#\d+;|.', inner[off[vi]:], re.S)
        return off[vi] + len(m.group(0))


QCH = str.maketrans({'“': '"', '”': '"', '„': '"', '″': '"'})
OKGAP = set(' .,;:!?"\'()[]—-')


def quotes(gap, prev_word=True):
    """间隙里的双引号 → (开引号数, 闭引号数)。左邻是空白/破折号/括号/开头无词 → 开，否则闭。"""
    g = gap.translate(QCH).replace("''", '"')
    o = c = 0
    for i, ch in enumerate(g):
        if ch != '"':
            continue
        left = g[i - 1] if i else ('w' if prev_word else ' ')
        if left in ' —-([' :
            o += 1
        else:
            c += 1
    return o, c


def core(gap):
    return re.sub(r'[\s"\'—\-]', '', gap.translate(QCH))


# ───────────────────────── 经文出处 ─────────────────────────
# 录入本书卷代号 → (印本惯用缩写, 全名及别名)
BOOKS = {
    'Ge': ('Gen.', 'genesis'), 'Ex': ('Exod.', 'exodus'), 'Le': ('Lev.', 'leviticus'), 'Nu': ('Num.', 'numbers'),
    'De': ('Deut.', 'deuteronomy'), 'Jos': ('Josh.', 'joshua'), 'Jud': ('Judg.', 'judges'), 'Ru': ('Ruth', 'ruth'),
    'Ruth': ('Ruth', 'ruth'), '1Sa': ('1 Sam.', 'samuel'), '2Sa': ('2 Sam.', 'samuel'), '1Ki': ('1 Kings', 'kings'),
    '2Ki': ('2 Kings', 'kings'), '1Ch': ('1 Chron.', 'chronicles'), '2Ch': ('2 Chron.', 'chronicles'),
    'Ezr': ('Ezra', 'ezra'), 'Ezra': ('Ezra', 'ezra'), 'Ne': ('Neh.', 'nehemiah'), 'Es': ('Esther', 'esther'),
    'Job': ('Job', 'job'), 'Ps': ('Ps.', 'psalms|psalm'), 'Psa': ('Ps.', 'psalms|psalm'), 'Pr': ('Prov.', 'proverbs'),
    'Ec': ('Eccles.', 'ecclesiastes'), 'So': ('Cant.', 'canticles|song|solomon'), 'Song': ('Cant.', 'canticles|song|solomon'),
    'Isa': ('Isa.', 'isaiah'), 'Is': ('Isa.', 'isaiah'), 'Jer': ('Jer.', 'jeremiah'), 'Je': ('Jer.', 'jeremiah'),
    'La': ('Lam.', 'lamentations'), 'Eze': ('Ezek.', 'ezekiel'), 'Da': ('Dan.', 'daniel'), 'Ho': ('Hosea', 'hosea'),
    'Joe': ('Joel', 'joel'), 'Am': ('Amos', 'amos'), 'Ob': ('Obad.', 'obadiah'), 'Jon': ('Jonah', 'jonah'),
    'Mic': ('Micah', 'micah'), 'Na': ('Nahum', 'nahum'), 'Hab': ('Hab.', 'habakkuk'), 'Zep': ('Zeph.', 'zephaniah'),
    'Hag': ('Hag.', 'haggai'), 'Zec': ('Zech.', 'zechariah'), 'Mal': ('Mal.', 'malachi'),
    'Mt': ('Matt.', 'matthew'), 'Mr': ('Mark', 'mark'), 'Mk': ('Mark', 'mark'), 'Mark': ('Mark', 'mark'),
    'Lu': ('Luke', 'luke'), 'Luke': ('Luke', 'luke'), 'Joh': ('John', 'john'), 'John': ('John', 'john'),
    'Ac': ('Acts', 'acts'), 'Acts': ('Acts', 'acts'), 'Ro': ('Rom.', 'romans'), '1Co': ('1 Cor.', 'corinthians'),
    '2Co': ('2 Cor.', 'corinthians'), 'Ga': ('Gal.', 'galatians'), 'Gal': ('Gal.', 'galatians'),
    'Eph': ('Eph.', 'ephesians'), 'Php': ('Phil.', 'philippians'), 'Col': ('Col.', 'colossians'),
    '1Th': ('1 Thess.', 'thessalonians'), '2Th': ('2 Thess.', 'thessalonians'), '1Ti': ('1 Tim.', 'timothy'),
    '2Ti': ('2 Tim.', 'timothy'), 'Tit': ('Titus', 'titus'), 'Phm': ('Philem.', 'philemon'), 'Heb': ('Heb.', 'hebrews'),
    'He': ('Heb.', 'hebrews'), 'Jas': ('James', 'james'), '1Pe': ('1 Pet.', 'peter'), '2Pe': ('2 Pet.', 'peter'),
    '1Jo': ('1 John', 'john'), '2Jo': ('2 John', 'john'), '3Jo': ('3 John', 'john'), 'Jude': ('Jude', 'jude'),
    'Re': ('Rev.', 'revelation'), 'Rev': ('Rev.', 'revelation'),
}
SREF = re.compile(r'\b(?:([1-3]?[A-Z][a-z]{0,3})\s)?(\d{1,3}):(\d{1,3}(?:\s?[-–]\s?\d{1,3})?(?:,\s?\d{1,3}(?:\s?[-–]\s?\d{1,3})?)*)')
PREF = re.compile(r'^(?:((?:[1-3I]\s?)?[A-Z][a-z]+\.?|chap\.|ch\.)\s*)?([ivxlcIVXLC1l]{1,8})[.,]\s*(\d(?:[\d\s,—–\-]|and)*)$|'
                  r'^(verses?|ver\.|vers\.)\s*(\d(?:[\d\s,—–\-]|and)*)$')


PSEARCH = re.compile(r'(?<=[:(]\s)\d{1,3}(?:\s*[,—–\-]\s*\d{1,3})*(?=[.,;)]|\s*$)|(?:(?:[1-3]\s?)?[A-Z][a-z]+\.?\s*|chap\.\s*|ch\.\s*)?\b[ivxlcIVXLC1l]{1,8}[.,]\s*\d(?:[\d\s,—–\-]|and)*|'
                     r'\b(?:[Vv]erses?|[Vv]er\.|vers\.)\s*\d(?:[\d\s,—–\-]|and)*|(?:Chap|Ch)\.\s*[ivxlc]{1,8}[.,]\s*\d(?:[\d\s,—–\-]|and)*')


def roman_ok(ocr, ch):
    o = ocr.lower().replace('1', 'i').replace('l', 'i')
    r = roman(ch).lower().replace('l', 'i')
    return o == r or (len(r) >= 3 and SequenceMatcher(None, o, r).ratio() >= .8)


def fmt_verses(vv):
    return re.sub(r'\s*,\s*', ', ', re.sub(r'\s*[-–]\s*', '—', vv))


def print_ref(pr, code, ch, vv, n, prev_code=None):
    """印本那一段（OCR）→ 还原写法；对不上返回 None。"""
    pr = re.sub(r'\s+', ' ', pr.translate(QCH)).strip(' .,;:()—"\'')
    bare = re.fullmatch(r'\d(?:[\d\s,—–\-]|and)*', pr)
    m = None if bare else PREF.match(re.sub(r'^(Verses?|Ver\.|Chap\.|Ch\.)', lambda x: x.group(1).lower(), pr))
    if not m:
        if re.fullmatch(r'\d(?:[\d\s,—–\-]|and)*', pr) and code in ('Ps', 'Psa') and ch == n \
                and nums(re.sub(r'\s*\band\b\s*', ',', pr)) == nums(vv):
            return re.sub(r'\s*,\s*', ', ', re.sub(r'\s*[—–-]\s*', '—', pr))   # 印本只写节号
        return None
    want = nums(vv)
    pv = (m.group(3) or m.group(5)).strip(' ,')
    got = nums(re.sub(r'\s*\band\b\s*', ',', pv))
    if got != want:
        return None
    vv = re.sub(r'\s*,\s*', ', ', re.sub(r'\s*[—–-]\s*', '—', pv.replace('-', '—')))
    vv = re.sub(r'\s+and\s+', ' and ', vv)
    if m.group(4):                                   # verses 2—5：印本指本篇（录入本篇号偶有录错，照印本）
        if code not in ('Ps', 'Psa', None):
            return None
        w = pr[:len(m.group(4))]
        return f'{w} {vv}'
    bk, rom = m.group(1), m.group(2)
    if not roman_ok(rom, ch):
        return None
    if bk is None:
        book = None
        if code is not None and code != prev_code:
            return None                              # 印本省了书名而网站有：只许连串出处里同卷省书名
    elif bk in ('chap.', 'ch.'):
        book = pr[:len(bk)]
    else:
        if code is None or code not in BOOKS:
            return None
        canon, names = BOOKS[code]
        num = re.match(r'([1-3]|I(?=\s|[A-Z]))\s?', bk)
        letters = re.sub(r'[^a-z]', '', bk[num.end():].lower() if num else bk.lower())
        cnum = re.match(r'\d', canon)
        if (num is None) != (cnum is None):
            return None
        if not any(nm.startswith(letters) for nm in names.split('|')) or len(letters) < 2:
            return None
        book = (canon[:2] if cnum else '') + bk[num.end():] if num else bk
        if not book.endswith('.') and letters not in names.split('|'):
            book += '.'
    head = f'{book} ' if book else ''
    return f'{head}{roman(ch).lower()}. {vv}'


# ───────────────────────── 拟改 ─────────────────────────

def nums(s):
    """'1-2, 4' → [1, 2, 4]"""
    out = []
    for a, b in re.findall(r'(\d+)\s*(?:[-–—]\s*(\d+))?', s):
        a = int(a)
        out += list(range(a, int(b) + 1)) if b and int(b) > a else [a]
    return out


def vb_html(n, verses):
    out = []
    for v in verses:
        t = kjv()[(n, v)]
        if v == 1:
            t = re.sub(r'^(<[^>]+>)?(\w)(\w*)', lambda m: (m.group(1) or '') + f'<span class="td-drop">{m.group(2)}</span>'
                       f'<span class="td-first">{m.group(3)}</span>', t, count=1)
            out.append(f'<span class="td-vv td-vv1">{t}</span>')
        else:
            out.append(f'<span class="td-vv"><span class="td-vn">{v}</span> {t}</span>')
    return '<p class="td-vb">' + ''.join(out) + '</p>'


def lbl(t):
    """'TITLE AND SUBJECT' → 'Title and Subject'（配 small-caps 即印本样）"""
    return ' '.join(w.lower() if w.lower() in ('and', 'of', 'the', 'to') and i else w.capitalize()
                    for i, w in enumerate(t.strip().split()))


class Plan:
    def __init__(self, p):
        self.p = p
        self.edits = {}        # 块 → [(起, 止, 新文, 缘由)]
        self.cuts = {}         # 块 → [(位置, 插入块 HTML 或 '')]  在该处断段并插块
        self.merge = set()     # 块 b 与 b+1 并段
        self.notes = []
        self.qadd = []
        self.attrs = {}        # 块 → 首段新 attrs
        self.order = {}        # 块 → 排序键（第 119 篇提纲按印本次序重排）

    def edit(self, b, s, e, t, why):
        for s2, e2, _, _ in self.edits.get(b, []):
            if s < e2 and s2 < e or (s == e == s2 == e2 and False):
                self.notes.append(('冲突', b, s, why))
                return False
        self.edits.setdefault(b, []).append((s, e, t, why))
        return True

    # 印本分段
    def para_starts(self):
        p = self.p
        P, poem = set(), set()
        first_piece = {}
        for j, (s, e) in enumerate(p.pp):
            first_piece.setdefault(p.pattr[s][2], j)
        prev = None
        for l in p.plines:
            li = p.pattr[l['start']][2] if l['start'] < len(p.pattr) else None
            j = first_piece.get(li)
            if l['kind'] != 'body':
                prev = l
                continue
            if j is not None:
                if prev is None or prev['kind'] != 'body':
                    P.add(j)
                elif l['ind'] > 40 or (prev['ind'] > 40 and l['ind'] > 20):
                    poem.add(j)
                elif 6 <= l['ind'] <= 40 and (prev['short'] > 12 or prev['page'] != l['page']):
                    P.add(j)
            prev = l
        return P, poem

    def run(self):
        p = self.p
        self.P, self.poem = self.para_starts()
        self.labels()
        self.vblocks()
        self.heads()
        self.refs()
        self.enums()
        self.poems()
        self.paragraphs()
        self.gaps()
        return self

    # 节号标签
    def labels(self):
        p = self.p
        self.label_end = {}            # 块 → 标签区 HTML 止
        for b, blk in enumerate(p.blocks):
            if blk['tag'] != 'p' or p.sec[b] not in ('expo', 'expl', 'hint'):
                continue
            m = re.match(r'(?:<b class="td-v">)?\s*(Verses?\b|Whole Psalm)\s*((?:\d[\d\s,\-–—]*\d|\d)?)\s*\.?\s*(?:</b>)?\s*—?\s*'
                         r'(?:\(?<em>\(?((?:first|last|second|third|middle|former|latter|whole|close)[^<]{0,20}?clause|'
                         r'first part|last part|second part)\)?</em>\)?\s*\.?\s*|\(((?:first|last|second)[^)]{0,20})\)\s*\.?\s*)?',
                         blk['inner'])
            if not m:
                continue
            word, ns, clause = m.group(1), m.group(2), m.group(3) or m.group(4)
            vs = nums(ns)
            if word != 'Whole Psalm' and not vs:
                continue
            pr = self.print_label(b, m)
            sep = pr or None
            if word == 'Whole Psalm':
                numtxt = ''
            elif sep:
                numtxt = sep
            else:
                numtxt = ns.strip().replace('-', '—').replace('–', '—')
            cl = f' <em>({clause})</em>' if clause else ''
            if p.sec[b] == 'expo' and pr is None and word != 'Whole Psalm' and self.print_no_label(b, m):
                self.edit(b, 0, m.end(), '', 'label-drop')      # 印本段首无节号（如第 1 卷诠释）
                self.label_end[b] = m.end()
                continue
            if p.sec[b] == 'expo':
                if word == 'Whole Psalm':
                    new = '<b class="td-v"><em>Whole Psalm</em>.</b>' + ('—' if self.print_dash_after(b, m) else ' ')
                else:
                    new = f'<b class="td-v">{numtxt}{cl}.</b> '
            else:
                w = 'Whole Psalm' if word == 'Whole Psalm' else ('Verses' if len(vs) > 1 or word == 'Verses' else 'Verse')
                new = f'<b class="td-v"><em>{w}</em>{" " + numtxt if numtxt else ""}{cl}.</b>—'
            rest = blk['inner'][m.end():]
            if not rest.strip():
                new = new.rstrip('— ')                # 标签独占一段：等并段后由间隙规则定
                new = new if new.endswith('.</b>') else new
            self.edit(b, 0, m.end(), new, 'label')
            self.label_end[b] = m.end()

    def print_label(self, b, m):
        """印本该段段首的节号写法（'1, 2' / '1—3'），须与网站节号同集。"""
        p = self.p
        ks = [k for k, sp in enumerate(p.sp) if sp[0] == b]
        jn = None
        for k in ks[:4]:
            if p.spw(k).isdigit() and k in p.s2p:
                jn = p.s2p[k]
                break
        if jn is None:
            return None
        s = p.pp[jn][0]
        li = p.pattr[s][2]
        line = next((l for l in p.plines if l['start'] <= s < l['end']), None)
        if line is None:
            return None
        t = p.ptext[line['start']:line['start'] + 40].translate(QCH)
        mm = re.match(r'\s*(?:Verses?\s*)?(\d+(?:\s*(?:,|—|–|-|and)\s*\d+)*)', t)
        if not mm:
            return None
        got = nums(mm.group(1).replace('and', ','))
        want = nums(m.group(2))
        if got != want:
            return None
        return re.sub(r'\s*,\s*', ', ', re.sub(r'\s*[—–-]\s*', '—', mm.group(1)))

    def print_no_label(self, b, m):
        """标签后第一个正文词在印本是段首（行首缩进）且前面没有数字 → 印本无节号。"""
        p = self.p
        ks = [k for k, sp in enumerate(p.sp) if sp[0] == b and p.hpos(b, sp[1]) >= m.end()]
        k = next((k for k in ks[:3] if k in p.s2p), None)
        if k is None:
            return False
        j = p.s2p[k] - (k - ks[0])
        if j <= 0 or j >= len(p.pp):
            return False
        line = p.plines[p.pline_of[j]]
        before = p.ptext[line['start']:p.pp[j][0]]
        return p.pline_of[j] != p.pline_end[j - 1] and not re.search(r'\d', before) and line['ind'] >= 6

    def print_dash_after(self, b, m):
        return False

    # 经文大字块
    def vblocks(self):
        p = self.p
        groups, cur, gap = [], [], []
        for l in p.plines:
            if l['kind'] == 'vb':
                cur += gap + [l]                       # 经文块中间夹一两行碎行（首字下沉拆出的字母）照并
                gap = []
            elif cur and len(gap) < 2 and len(re.sub(r'[^A-Za-z]', '', p.ptext[l['start']:l['end']])) < 12:
                gap.append(l)
            elif cur:
                groups.append(cur)
                cur, gap = [], []
        if cur:
            groups.append(cur)
        if p.n == 119 and p.vrange is None:
            return                                    # 第 119 篇总论页没有经文块
        last = p.vrange[0] - 1 if p.vrange else 0
        K = kjv()
        letters = lambda x: re.sub(r'[^a-z]', '', x.lower())
        for g in groups:
            # 组首的诗行（引诗也是大字）剔掉：从首字下沉行、节号行、字母间隔行或与下一节 KJV 开头相同的行起
            nxt = letters(kjv_plain(p.n, last + 1))[:14] if (p.n, last + 1) in K else None

            def head_ok(l):
                t = p.ptext[l['start']:l['end']]
                return (l['h'] >= 24 or re.match(r'\s*\d{1,3}\s', t)
                        or len(re.findall(r'(?<![A-Za-z])[A-Za-z](?= [A-Za-z](?![A-Za-z]))', t)) >= 6
                        or nxt and SequenceMatcher(None, letters(t)[:14], nxt).ratio() >= .75)
            i = next((i for i, l in enumerate(g) if head_ok(l)), None)
            if i is None:
                continue
            g = g[i:]
            txt = ' '.join(p.ptext[l['start']:l['end']] for l in g)
            starts = [int(m.group(1)) for l in g for m in [re.match(r'\s*(\d{1,3})\s', p.ptext[l['start']:l['end']])] if m]
            m0 = re.match(r'\s*(\d{1,3})\s', p.ptext[g[0]['start']:g[0]['end']])
            first = int(m0.group(1)) if m0 and int(m0.group(1)) > last else last + 1
            hi = max(starts + [first])
            vs = [v for v in range(first, hi + 1) if (p.n, v) in K]
            want = len(letters(txt))
            if want < 15:
                continue
            have = sum(len(letters(kjv_plain(p.n, v))) for v in vs)
            # 末节号可能 OCR 丢了：按字母数补到够长
            while (p.n, hi + 1) in K and have + 0.5 * len(letters(kjv_plain(p.n, hi + 1))) < want:
                hi += 1
                vs.append(hi)
                have += len(letters(kjv_plain(p.n, hi)))
            r = SequenceMatcher(None, letters(' '.join(kjv_plain(p.n, v) for v in vs)), letters(txt), autojunk=False).ratio()
            if r < .72:
                self.notes.append(('经文块对不上', vs, round(r, 2), txt[:60]))
                continue
            last = vs[-1]
            # 锚：块后第一个正文词片
            end = g[-1]['end']
            j = next((j for j, (s, e) in enumerate(p.pp) if s >= end), None)
            k = None
            while j is not None and j < len(p.pp) and k is None:
                k = p.p2s.get(j)
                j += 1
            if k is None:
                self.notes.append(('经文块无锚', vs))
                continue
            b = p.sp[k][0]
            pos = 0 if k == 0 or p.sp[k - 1][0] != b or b in self.label_end and p.sp[k][1] < 12 else None
            if p.vrange:
                # 第 119 篇：印本每组只有一块 8 节经文，紧接组标题、在诠释首段之前。按词片锚会落进首段的
                # 「Verses 17-24.」标签里或组标题里（12-04 查出 9 组：首段剩「In」「This」、标签残成「b>—」、组标题断成两个）
                b, pos = next(b for b, blk in enumerate(p.blocks) if p.sec[b] == 'expo' and blk['tag'] == 'p'), 0
            if pos is None:
                gb, gs, ge = p.sgap(k)
                pos = p.hpos(b, gs)
            prev = [c for c in self.cuts.get(b, []) if c[0] == pos and 'td-vb' in c[1]]
            if prev:                                  # 同一锚点的相邻经文块（首字下沉行被 OCR 拆开）合成一块
                pv = getattr(self, 'vb_at', {}).get((b, pos), [])
                self.cuts[b].remove(prev[-1])
                vs = sorted(set(pv) | set(vs))
            self.cuts.setdefault(b, []).append((pos, vb_html(p.n, vs)))
            self.vb_at = getattr(self, 'vb_at', {})
            self.vb_at[(b, pos)] = vs
            self.notes.append(('经文块', vs, round(r, 2)))
            self.vb_done = getattr(self, 'vb_done', set()) | set(vs)
        # 兜底：印本里没认出来的节，补在诠释中首个以该节起头的段前（组按网站段落的节号切）
        done = getattr(self, 'vb_done', set())
        N = [v for (c, v) in K if c == p.n and (not p.vrange or p.vrange[0] <= v <= p.vrange[1])]
        missing = [v for v in N if v not in done]
        if not missing:
            return
        if p.vrange:                                  # 第 119 篇：印本每组只有一块 8 节经文，排在组标题后
            b = next(b for b, blk in enumerate(p.blocks) if p.sec[b] == 'expo' and blk['tag'] == 'p')
            self.cuts.setdefault(b, []).append((0, vb_html(p.n, missing)))
            self.notes.append(('经文块补位', missing))
            return
        starts = []
        for b, blk in enumerate(p.blocks):
            if p.sec[b] != 'expo':
                continue
            m = re.match(r'(?:<b class="td-v">)?\s*Verses?\s*([\d\s,\-–—]+)', blk['inner'])
            if m and nums(m.group(1)):
                starts.append((nums(m.group(1))[0], b))
        for i, (v0, b) in enumerate(starts):
            v1 = starts[i + 1][0] - 1 if i + 1 < len(starts) else max(N)
            vs = [v for v in range(v0, v1 + 1) if v in missing]
            if not vs or vs[0] != v0:
                continue
            self.cuts.setdefault(b, []).append((0, vb_html(p.n, vs)))
            missing = [v for v in missing if v not in vs]
            self.notes.append(('经文块补位', vs))

    # 卷首说明：印本整段斜体、标签小型大写加破折号
    def heads(self):
        p = self.p
        for b, blk in enumerate(p.blocks):
            if p.sec[b] != 'head' or blk['tag'] != 'p':
                continue
            ks = [k for k, sp in enumerate(p.sp) if sp[0] == b and k in p.s2p]
            if len(ks) < 5:
                continue
            it = [p.pattr[p.pp[p.s2p[k]][0]][0] for k in ks]
            ratio = sum(it) / len(it)
            inner = blk['inner']
            m = re.match(r'<b>([A-Z][A-Z ,;&.]*?)[.,:]?\s*</b>\s*[—:.]?\s*', inner) or \
                re.match(r'(?:<em>)?((?:TITLE|SUBJECT|DIVISION|DIVISIONS)(?: AND [A-Z]+)*)[.,:]?(?:</em>)?\s*[—:.]?\s*(?=\S)', inner)
            site_it = len(re.findall(r'<em>.*?</em>', inner)) and \
                sum(len(x) for x in re.findall(r'<em>(.*?)</em>', inner)) / max(1, len(re.sub(r'<[^>]+>', '', inner)))
            if ratio < .6 or site_it > .5:
                if m:
                    self.edit(b, 0, m.end(), f'<span class="td-lbl">{lbl(m.group(1))}.</span>—', 'head-label')
                continue
            st = m.end() if m else 0
            if m:
                self.edit(b, 0, m.end(), f'<span class="td-lbl">{lbl(m.group(1))}.</span>—', 'head-label')
            # 整段斜体：段首插 <em>、段尾插 </em>，原有 em 标签逐个翻转（不与段内其他改动冲突）
            for t in re.finditer(r'<(/?)em>', inner):
                if t.start() < st:
                    continue
                self.edit(b, t.start(), t.end(), '<em>' if t.group(1) else '</em>', 'head-flip')
            self.edit(b, st, st, '\x03<em>', 'head-it')
            self.edit(b, len(inner), len(inner), '</em>\x04', 'head-it')
            self.head_done = getattr(self, 'head_done', set()) | {b}

    # 经文出处
    def refs(self):
        p = self.p
        for b, blk in enumerate(p.blocks):
            v = p.vis[b][0]
            last_code = prev_end = None
            for m in SREF.finditer(v):
                code, ch, vv = m.group(1), int(m.group(2)), m.group(3)
                if code and code not in BOOKS:
                    continue
                ks = [k for k, (bb, s, e) in enumerate(p.sp) if bb == b and m.start() <= s and e <= m.end()]
                if not ks:
                    continue
                kL, kR = ks[0] - 1, ks[-1] + 1
                while kL >= 0 and kL not in p.s2p and ks[0] - kL < 4:
                    kL -= 1
                while kR < len(p.sp) and kR not in p.s2p and kR - ks[-1] < 4:
                    kR += 1
                if kL < 0 or kR >= len(p.sp) or kL not in p.s2p or kR not in p.s2p or p.sp[kL][0] != b:
                    continue
                jL, jR = p.s2p[kL], p.s2p[kR]
                if not 0 < jR - jL <= 14:
                    continue
                ptxt = p.ptext[p.pp[jL][1]:p.pp[jR][0]]
                pt = ptxt.translate(QCH).strip(' .,;:()—"\'')
                if re.fullmatch(r'\d(?:[\d\s,—–\-]|and)*', pt):
                    core_p = pt
                else:
                    cands = [x.group(0) for x in PSEARCH.finditer(ptxt.translate(QCH))]
                    core_p = cands[0] if len(cands) == 1 else ''
                new = print_ref(core_p, code, ch, vv, p.n, last_code if prev_end is not None and
                                v[prev_end:m.start()].strip(' ;,') == '' else None)
                cur_code = code or last_code
                hs, he = p.hpos(b, m.start()), p.hpos(b, m.end() - 1) + 1
                if new is None:
                    self.notes.append(('出处未还原', v[m.start():m.end()], ptxt.strip()[:40]))
                    last_code, prev_end = cur_code, m.end()
                    continue
                # 连串出处：网站只隔空格、印本隔分号 → 补分号
                if prev_end is not None and v[prev_end:m.start()] == ' ' and ';' in ptxt[:ptxt.find(core_p[:4])] if core_p else False:
                    hs = p.hpos(b, prev_end)
                    new = '; ' + new
                last_code, prev_end = cur_code, m.end()
                if re.sub(r'<[^>]+>', '', blk['inner'][hs:he]) != blk['inner'][hs:he]:
                    continue
                if self.edit(b, hs, he, new, 'ref'):
                    self.notes.append(('出处', v[m.start():m.end()], new, ptxt.strip()[:30]))

    # 提纲序号：数值按网站的序位，体例（罗马 / 阿拉伯）按印本
    def enums(self):
        p = self.p
        cands = []
        for op, i1, i2, j1, j2 in p.ops:
            if op != 'replace':
                continue
            if i2 - i1 == 1 and 1 <= j2 - j1 <= 2:
                cands.append((i1, j1, j2))
            elif i2 - i1 == j2 - j1 <= 4:
                cands += [(i1 + d, j1 + d, j1 + d + 1) for d in range(i2 - i1)]
        for k, j1, j2 in cands:
            b, s, e = p.sp[k]
            v = p.vis[b][0]
            tok = v[s:e]
            paren = v[s - 1:s] == '(' and v[e:e + 1] == ')'
            dot = v[e:e + 1] == '.' and (s == 0 or v[s - 1] in ' —')
            if not (paren or dot) or not (tok.isdigit() and int(tok) <= 20 or re.fullmatch(r'[a-h]', tok)):
                continue
            if b in self.label_end and p.hpos(b, s) < self.label_end[b]:
                continue
            ordn = int(tok) if tok.isdigit() else ord(tok) - 96
            pt = p.ptext[p.pp[j1][0]:p.pp[j2 - 1][1]]
            after = p.ptext[p.pp[j2 - 1][1]:p.pp[j2 - 1][1] + 2]
            if not after.lstrip().startswith('.'):
                continue
            if re.fullmatch(r'\d{1,2}', pt):
                enum = str(ordn)
            elif re.fullmatch(r'[IVXHLivxlhn1 ]{1,6}', pt):
                enum = roman(ordn)
            else:
                continue
            if paren:
                # 换掉「前标点 + (a)」；前标点按印本（只许句读，引号数须相同）
                gs = p.sgap(k)[1]
                sgap = v[gs:s - 1]
                pg = p.ptext[p.pp[j1 - 1][1]:p.pp[j1][0]] if j1 else None
                lead = sgap.rstrip()
                if k == 0 or p.sp[k - 1][0] != b:
                    # 段首「(a)」：印本的前标点属上一块，不能放进本块（并段后成「. . 1.」）；上一块末尾没标点才补到那里
                    pb = p.sp[k - 1][0] if k else None
                    if pg is not None and pb is not None and p.blocks[pb]['tag'] == 'p':
                        pgc = re.sub(r'[^.,;:!?—]', '', pg.translate(QCH))
                        pv = p.vis[pb][0].rstrip()
                        if pgc and len(pgc) <= 2 and pv and not re.search(r'[.,;:!?"\'—)\]]$', pv):
                            self.edit(pb, len(p.blocks[pb]['inner']), len(p.blocks[pb]['inner']), pgc, 'enum-lead')
                    pg = None
                if pg is not None:
                    pgc = re.sub(r'[^.,;:!?"—]', '', pg.translate(QCH))
                    if pgc.count('"') == sgap.count('"') and len(pgc) <= 3:
                        lead = pgc
                hs, he = p.hpos(b, gs), p.hpos_after(b, e)
                sl = p.blocks[b]['inner'][hs:he]
                if re.sub(r'<[^>]+>', '', sl) != v[gs:e + 1]:
                    continue
                tags = ''.join(re.findall(r'<[^>]+>', sl))       # 标签照留，句读挪到标签外
                self.edit(b, hs, he, f'{tags}{lead} {enum}.', 'enum')
            else:
                hs, he = p.hpos(b, s), p.hpos(b, e)
                self.edit(b, hs, he, enum, 'enum')
            self.notes.append(('序号', v[max(0, s - 6):e + 2], pt, enum))


    # 诗行：印本缩进排的行 → td-poem 块；与散文同段的在交界处拆开；印本分行而网站并行的补 <br>
    def poem_line(self, j):
        p = self.p
        line = p.plines[p.pline_of[j]]
        return line['kind'] == 'body' and line['ind'] > 40

    def poems(self):
        p = self.p
        firsts = {}                                   # 印本每行首个词片
        for j in range(len(p.pp)):
            firsts.setdefault(p.pline_of[j], j)
        line_first = set(firsts.values())
        for b, blk in enumerate(p.blocks):
            if blk['tag'] != 'p' or '<br>' not in blk['inner'] or blk['attrs'] and 'td-head' not in blk['attrs']:
                continue
            if b in self.label_end and p.sec[b] != 'head':
                pass
            inner = blk['inner']
            brs = [m.start() for m in re.finditer(r'<br>', inner)]
            bounds = [0] + [x + 4 for x in brs]
            ends = brs + [len(inner)]
            kinds = []
            ks_b = [k for k, (bb, s0, e0) in enumerate(p.sp) if bb == b]
            for hs, he in zip(bounds, ends):
                ks = [k for k in ks_b if hs <= p.hpos(b, p.sp[k][1]) < he]
                j = next((p.s2p[k] for k in ks[:5] if k in p.s2p), None)
                kinds.append(None if j is None else self.poem_line(j))
            for i in range(len(kinds)):
                if kinds[i] is None:
                    kinds[i] = kinds[i - 1] if i else next((x for x in kinds if x is not None), None)
            # 散文里的 <br>：印本行中接排 → 空格；印本另起一段 → 断段
            for i in range(1, len(kinds)):
                if kinds[i] or kinds[i - 1]:
                    continue
                hs, he = bounds[i], ends[i]
                ks = [k for k in ks_b if hs <= p.hpos(b, p.sp[k][1]) < he]
                kk = next((k for k in ks[:3] if k in p.s2p), None)
                if kk is None or ks[0] - 1 not in p.s2p:
                    continue
                j = p.s2p[kk] - (kk - ks[0])
                if not 0 < j - p.s2p[ks[0] - 1] <= 2:
                    continue
                if j in self.P:
                    self.cuts.setdefault(b, []).append((brs[i - 1], ''))
                elif j not in line_first or not p.plines[p.pline_of[j]]['ind'] >= 6:
                    e2 = brs[i - 1] + 4
                    while e2 < len(inner) and inner[e2] == ' ':
                        e2 += 1
                    self.edit(b, brs[i - 1], e2, '' if inner[e2:e2 + 1] == '—' else ' ', 'br-join')
            if not any(kinds):
                continue
            cls = ' class="td-poem"'
            if kinds[0] and b not in self.label_end:
                self.attrs[b] = cls
            for i in range(1, len(kinds)):
                if kinds[i] != kinds[i - 1]:
                    self.cuts.setdefault(b, []).append((brs[i - 1], '', cls if kinds[i] else ''))
            # 诗段内：印本诗行之后另起散文段（缩进段首、非诗行）而网站接在同一行 → 在那里断开，后半为散文
            for k in ks_b:
                if k not in p.s2p or k - 1 not in p.s2p or k == ks_b[0]:
                    continue
                j = p.s2p[k]
                if p.s2p[k - 1] != j - 1 or j not in line_first or self.poem_line(j) or not self.poem_line(j - 1):
                    continue
                hp = p.hpos(b, p.sp[k][1])
                seg = max(i for i, x in enumerate(bounds) if x <= hp)
                if not kinds[seg]:
                    continue
                gs = p.sgap(k)[1]
                sp_ = p.vis[b][0][gs:p.sp[k][1]].rfind(' ')
                if sp_ >= 0:
                    self.cuts.setdefault(b, []).append((p.hpos(b, gs + sp_), '', ''))
                    self.notes.append(('诗后断散文', p.spw(k - 1), p.spw(k)))
            # 诗段内：印本另起一行而网站没断的 → 补 <br>
            for k in ks_b:
                if k not in p.s2p or k == ks_b[0]:
                    continue
                j = p.s2p[k]
                if j not in line_first or not self.poem_line(j) or k - 1 not in p.s2p or p.s2p[k - 1] != j - 1:
                    continue
                hp = p.hpos(b, p.sp[k][1])
                seg = max(i for i, x in enumerate(bounds) if x <= hp)
                if not kinds[seg]:
                    continue
                g = inner[p.hpos(b, p.sgap(k)[1]):hp]
                if '<br>' in g:
                    continue
                gs = p.sgap(k)[1]
                sp_ = p.vis[b][0][gs:p.sp[k][1]].rfind(' ')
                if sp_ < 0:
                    continue
                at = p.hpos(b, gs + sp_)
                if inner[at] == ' ':
                    self.edit(b, at, at + 1, '<br> ', 'poem-br')

    # 第 119 篇提纲：每条按印本位置重排，补印本两个小标题
    def hint_order(self):
        p = self.p
        lt = lambda x: re.sub(r'[^a-z]', '', x.lower())
        hb = [b for b in range(len(p.blocks)) if p.sec[b] == 'hint' and p.blocks[b]['tag'] == 'p']
        if not hb:
            return
        # 印本提纲区（HINTS … WORKS）字母串
        i0 = next(i for i, l in enumerate(p.plines) if l['kind'] == 'sec:hint')
        i1 = next((i for i in range(i0, len(p.plines)) if re.match(r'WORKSUPON', re.sub(r'\s+', '', ''.join(
            c[0] for c in p.plines[i]['chars'])))), len(p.plines))
        full, at = '', []
        for i in range(i0, i1):
            t = lt(p.ptext[p.plines[i]['start']:p.plines[i]['end']])
            at.append((len(full), i))
            full += t
        import bisect
        starts = [a for a, _ in at]

        def find(text):
            w = lt(text)
            for off in (8, 30, 60, 100, 0):
                seg = w[off:off + 24]
                if len(seg) >= 16:
                    j = full.find(seg)
                    if j >= 0:
                        return j
            return None
        # 条目：带标签或普通段起头，td-hint 子项跟随
        items, cur = [], None
        for b in hb:
            a = p.blocks[b]['attrs']
            if cur is None or ('td-hint' not in a and not p.blocks[b]['inner'].startswith(('(', '—'))):
                cur = [b]
                items.append(cur)
            else:
                cur.append(b)
        pos, last = {}, -1
        for it in items:
            j = find(' '.join(re.sub(r'<[^>]+>', ' ', p.blocks[b]['inner']) for b in it))
            last = j if j is not None else last + 0.001
            pos[it[0]] = last
        miss = sum(1 for it in items if find(' '.join(re.sub(r'<[^>]+>', ' ', p.blocks[b]['inner']) for b in it)) is None)
        ordered = sorted(items, key=lambda it: pos[it[0]])
        for r, it in enumerate(ordered):
            for b in it:
                self.order[b] = r
        # 小标题：印本「OUTLINES UPON KEY WORDS …」在提纲区首；「NOTES ON SEPARATE VERSES.」在逐节提纲前
        sep = next((i for i in range(i0, i1) if re.match(r'NOTESONSEPARATE', re.sub(r'\s+', '', ''.join(
            c[0] for c in p.plines[i]['chars'])))), None)
        first = ordered[0][0]
        self.cuts.setdefault(first, []).insert(0, (0, '<h3 class="td-sub">OUTLINES UPON KEY WORDS OF THE PSALM, BY C. A. DAVIS, OF BRADFORD.</h3>'))
        if sep is not None:
            sp_at = next(a for a, i in at if i >= sep)
            nxt = next((it for it in ordered if pos[it[0]] >= sp_at), None)
            if nxt:
                self.cuts.setdefault(nxt[0], []).insert(0, (0, '<h3 class="td-sub">NOTES ON SEPARATE VERSES.</h3>'))
        self.notes.append(('提纲重排', len(items), '条；印本未找到', miss))

    # 分段
    def paragraphs(self):
        p = self.p
        nb = len(p.blocks)
        first_k, last_k = {}, {}
        for k, (b, s, e) in enumerate(p.sp):
            first_k.setdefault(b, k)
            last_k[b] = k
        cut_blocks = {b for b, cs in self.cuts.items() for c in cs if c[0] == 0}
        for b in range(nb - 1):
            A, B = p.blocks[b], p.blocks[b + 1]
            okattr = lambda a: not a or 'td-hint' in a           # 第 119 篇 BLB 把印本连排的提纲拆成了 td-hint 列表
            if A['tag'] != 'p' or B['tag'] != 'p' or not okattr(A['attrs']) or not okattr(B['attrs']) \
                    or p.sec[b] != p.sec[b + 1] or p.sec[b] == 'othe':
                continue
            if b + 1 in cut_blocks or '<br>' in A['inner'][-40:] or B['inner'].startswith(('"', '<em>"')) and '<br>' in B['inner']:
                continue
            if B['inner'].startswith('<b') or '<br>' in B['inner'][:80] and not B['inner'].startswith('—'):
                continue
            kb = first_k.get(b + 1)
            ka = last_k.get(b)
            if kb is None or ka is None:
                continue
            # 跳过标签词（Verse / 节号）找第一个对上的
            k2 = next((k for k in range(kb, min(kb + 4, len(p.sp))) if k in p.s2p), None)
            if k2 is None or ka not in p.s2p:
                continue
            j2, ja = p.s2p[k2], p.s2p[ka]
            if not (0 < j2 - ja <= 3 + (k2 - kb)):
                continue
            jb = j2 - (k2 - kb) if k2 > kb and p.spw(kb).lower() != 'verse' else j2
            if any(j in self.P or j in self.poem for j in range(ja + 1, j2 + 1)):
                continue
            j0 = j2 - (k2 - kb)                            # B 首词在印本的位置须在行中（不是行首）
            if j0 <= 0 or p.pline_of[j0] != p.pline_end[j0 - 1]:
                continue
            self.merge.add(b)
        for k in range(1, len(p.sp)):
            b = p.sp[k][0]
            if p.sp[k - 1][0] != b or k not in p.s2p or k - 1 not in p.s2p:
                continue
            j = p.s2p[k]
            if j not in self.P or p.s2p[k - 1] != j - 1 or p.blocks[b]['tag'] != 'p' or p.sec[b] == 'othe':
                continue
            gb, gs, ge = p.sgap(k)
            g = p.vis[b][0][gs:ge]
            if not re.search(r'[.!?:"\'—)]', g) or p.pline_of[j] == p.pline_end[j - 1]:
                continue
            hp = p.hpos(b, gs + len(g) - len(g.lstrip(''.join(c for c in g if c != ' '))))
            sp_ = g.find(' ')
            if sp_ < 0:
                continue
            hp = p.hpos(b, gs + sp_)
            pre = p.blocks[b]['inner'][:hp]
            if pre.count('<em>') != pre.count('</em>') or pre.count('<b') != pre.count('</b>'):
                self.notes.append(('分段落在斜体内', p.spw(k - 1), p.spw(k)))
                continue
            if any(abs(c[0] - hp) < 3 for c in self.cuts.get(b, [])):
                continue
            self.cuts.setdefault(b, []).append((hp, ''))
            self.notes.append(('断段', b, p.spw(k - 1), p.spw(k)))

    # 引号、破折号
    def gaps(self):
        """只在印本与网站的句读核心（去掉引号、破折号、空白）一致处动：
        印本引号多于网站 → 按段内引号奇偶补开/闭引号；印本有破折号而网站没有 → 补（前后不留空格）；
        网站「, "he」而印本「," he」→ 挪引号。"""
        p = self.p
        added = {}                                    # 块 → 已补引号数
        for k in range(1, len(p.sp)):
            b, s, e = p.sp[k]
            if k not in p.s2p or k - 1 not in p.s2p or p.s2p[k - 1] != p.s2p[k] - 1:
                continue
            same = p.sp[k - 1][0] == b
            pg = p.pgap(p.s2p[k])
            if pg is None or not set(pg) <= OKGAP | set('“”„″'):
                continue
            pg = pg.translate(QCH).replace("''", '"')
            gb, gs, ge = p.sgap(k)
            sg = p.vis[b][0][gs:ge]
            if same and core(sg) != core(pg):
                continue
            if not same and core(pg):
                continue
            depth = p.vis[b][0][:gs].count('"') + added.get(b, 0)
            inlabel = b in self.label_end and p.hpos(b, s) <= self.label_end[b] + 2
            lab_gap = b in self.label_end and p.hpos(b, gs) < self.label_end[b]
            nq_p, nq_s = pg.count('"'), sg.count('"')
            po, pc = quotes(pg)
            so, sc = quotes(sg)
            # 「, "he」→「," he」：印本引号紧贴前面的句读
            if same and nq_p == nq_s == 1 and so == 1 and re.search(r'[,.;:!?]"', pg) and re.fullmatch(r'[,.;:!?]+ "', sg):
                qi = sg.index('"')
                lead = len(sg) - len(sg.lstrip(',.;:!?'))
                self.edit(b, p.hpos(b, gs + qi), p.hpos(b, gs + qi) + 1, '', 'q-move')
                at = p.hpos_after(b, gs + lead - 1)
                self.edit(b, at, at, '"', 'q-move')
                continue
            if inlabel:
                continue
            m = re.match(r'[,.;:!?)\]]*(?:"[,.;:!?)\]]*)*', sg)
            lead = len(m.group(0)) if (depth % 2 == 1 or '"' not in m.group(0)) else len(sg) - len(sg.lstrip(',.;:!?'))
            at = p.hpos(b, gs) if lead == 0 else p.hpos_after(b, gs + lead - 1)
            add_close = add_open = False
            if nq_p > nq_s:
                if nq_p - nq_s == 2 and same:
                    add_close = add_open = depth % 2 == 1
                elif depth % 2 == 1 and same and pc > sc:
                    add_close = True
                elif depth % 2 == 0 and po > so:
                    add_open = True
            pdash = '—' in pg or '--' in pg
            sdash = '—' in sg or '-' in sg
            if add_close and not lab_gap:
                if self.edit(b, at, at, '"', 'q-close'):
                    self.qadd.append((b, 'close', k - 1, (at, at, '"', 'q-close')))
                added[b] = added.get(b, 0) + 1
            if pdash and not sdash and same and not lab_gap:
                # 破折号：闭引号之后、收尾标签之外；吃掉间隙里的空格
                at2 = at
                inner = p.blocks[b]['inner']
                mm = re.match(r'(?:</(?:em|b)>)+', inner[at:])
                if mm:
                    at2 = at + mm.end()
                if at2 == at or not self.edit(b, at2, at2, '—', 'dash'):
                    if at2 == at:
                        self.edit(b, at, at, '\x02—', 'dash')
                for i in range(gs + lead, ge):
                    if p.vis[b][0][i] == ' ':
                        hp = p.hpos(b, i)
                        if inner[hp] == ' ':
                            self.edit(b, hp, hp + 1, '', 'dash-space')
            if add_open:
                hp = p.hpos(b, s)
                if self.edit(b, hp, hp, '"', 'q-open'):
                    self.qadd.append((b, 'open', k, (hp, hp, '"', 'q-open')))
                added[b] = added.get(b, 0) + 1
        self.pair_quotes()

    def close_at(self, b, k):
        """词片 k 之后、句末标点之后的 HTML 位置"""
        p = self.p
        v = p.vis[b][0]
        e = p.sp[k][2]
        lead = len(v[e:]) - len(v[e:].lstrip(',.;:!?'))
        return p.hpos(b, e) if lead == 0 else p.hpos_after(b, e + lead - 1)

    def lemma_like(self, b, vs, ve):
        words = [w.lower() for w in PIECE.findall(self.p.vis[b][0][vs:ve])]
        if len(words) < 2:
            return False
        if not hasattr(self, '_kw'):
            self._kw = {w.lower() for (c, v), t in kjv().items() if c == self.p.n
                        for w in PIECE.findall(re.sub(r'<[^>]+>', '', t))}
        return sum(w in self._kw for w in words) / len(words) >= .85

    def drop(self, b, e):
        self.edits[b] = [x for x in self.edits[b] if x != e]

    def pair_quotes(self):
        p = self.p
        byk = {}
        for b, kind, k, e in self.qadd:
            byk[(kind, k)] = (b, e)
        handled = set()
        first_k = {}
        for k, (b, s, e) in enumerate(p.sp):
            first_k.setdefault((b, s), k)
        for b, ems in enumerate(p.ems):
            v = p.vis[b][0]
            for vs, ve in ems:
                ks = [k for k, (bb, s, e) in enumerate(p.sp) if bb == b and vs <= s and e <= ve]
                if not ks:
                    continue
                k0, k1 = ks[0], ks[-1]
                o, c = byk.get(('open', k0)), byk.get(('close', k1))
                handled |= {('open', k0), ('close', k1)}
                pre = v[:p.sp[k0][1]].rstrip()
                has_o = pre.endswith('"') or v[vs:p.sp[k0][1]].count('"')
                post = v[p.sp[k1][2]:p.sp[k1][2] + 4]
                has_c = '"' in post
                if bool(o) == bool(c):
                    continue
                if o and has_c or c and has_o:
                    continue
                if self.lemma_like(b, vs, ve):
                    if o:
                        at = self.close_at(b, k1)
                        self.edit(b, at, at, '"', 'q-close-pair')
                    else:
                        hp = p.hpos(b, p.sp[k0][1])
                        self.edit(b, hp, hp, '"', 'q-open-pair')
                else:
                    self.drop(*(o or c))
        # 引句（本篇经文的斜体）两头都没补上、印本任一头有引号证据（含 OCR 把引号认成 11 / 44 / u 粘在词首）→ 两头都补
        QJUNK = re.compile(r'(?:["“”]|^(?:11|44|4i|ki|u|4|1)(?=[A-Z]))')
        for b, ems in enumerate(p.ems):
            if p.sec[b] not in ('expo', 'expl', 'hint') or p.blocks[b]['tag'] != 'p':
                continue
            v = p.vis[b][0]
            for vs, ve in ems:
                ks = [k for k, (bb, s0, e0) in enumerate(p.sp) if bb == b and vs <= s0 and e0 <= ve]
                if len(ks) < 2:
                    continue
                k0, k1 = ks[0], ks[-1]
                if ('open', k0) in byk or ('close', k1) in byk:
                    continue
                if v[:p.sp[k0][1]].rstrip().endswith('"') or '"' in v[vs:p.sp[k0][1]] or '"' in v[p.sp[k1][2]:p.sp[k1][2] + 3]:
                    continue
                if not self.lemma_like(b, vs, ve):
                    continue
                ev = False
                kk = next((k for k in ks[:3] if k in p.s2p), None)
                if kk is not None:
                    j0 = p.s2p[kk] - (kk - k0)
                    if 0 < j0 < len(p.pp):
                        before = p.ptext[p.pp[j0 - 1][1]:p.pp[j0][0]] if j0 else ''
                        tok = p.ptext[p.pp[j0][0]:p.pp[j0][1]]
                        ev = '"' in before.translate(QCH) or bool(QJUNK.search(tok))
                kl = next((k for k in reversed(ks[-3:]) if k in p.s2p), None)
                if not ev and kl is not None:
                    j1 = p.s2p[kl] + (k1 - kl)
                    if j1 + 1 < len(p.pp):
                        ev = '"' in p.ptext[p.pp[j1][1]:p.pp[j1 + 1][0]].translate(QCH)[:4]
                if not ev:
                    continue
                hp = p.hpos(b, p.sp[k0][1])
                at = self.close_at(b, k1)
                if self.edit(b, hp, hp, '"', 'q-open-lemma'):
                    if not self.edit(b, at, at, '"', 'q-close-lemma'):
                        self.drop(b, (hp, hp, '"', 'q-open-lemma'))
        # 斜体外补的：整段引号须成偶
        for b in {x[0] for x in self.qadd}:
            v = p.vis[b][0]
            n = v.count('"') + sum(1 for x in self.edits.get(b, []) if x[2] == '"') \
                - sum(1 for x in self.edits.get(b, []) if x[3] == 'q-move' and x[2] == '')
            if n % 2:
                for bb, kind, k, e in self.qadd:
                    if bb == b and (kind, k) not in handled:
                        self.drop(b, e)


# ───────────────────────── 套用 ─────────────────────────

def block_html(blk, inner):
    return f'<{blk["tag"]}{blk["attrs"]}>{inner}</{blk["tag"]}>'


def apply_plan(blocks, edits, cuts, merge, attrs=None, order=None):
    """→ 新块 HTML 列表。edits/cuts 的偏移都是原块 inner 内的。"""
    attrs = attrs or {}
    parts = []                   # [(html 或 None, 原块号, 段 inner, 是否原块首段, 新 attrs)]
    for b, blk in enumerate(blocks):
        inner = blk['inner']
        marks = [(s, e, t) for s, e, t, _ in edits.get(b, [])]
        for i, c in enumerate(cuts.get(b, [])):
            # 插入点落在某处改写（如节号标签）中间，改写会把标记吞掉：经文块整块丢失（第 7 篇 3–5 节），
            # 或标签被截成「b>—」（119/33-40）。挪到改写起点
            p = next((s for s, e, _ in marks if s < c[0] < e), c[0])
            marks.append((p, p, f'\x00{i}\x00'))
        # 同点插入按登记序；倒序套
        marks = sorted(enumerate(marks), key=lambda x: (x[1][0], x[1][1], x[0]))
        for _, (s, e, t) in reversed(marks):
            inner = inner[:s] + t.replace('\x02', '') + inner[e:]
        inner = re.sub(r'<em>(\s*)</em>', r'\1', inner.replace('\x03', '').replace('\x04', ''))
        segs = re.split(r'\x00(\d+)\x00', inner)
        out = [('seg', segs[0], None)]
        for i in range(1, len(segs), 2):
            c = cuts[b][int(segs[i])]
            out.append(('cut', c[1]))
            out.append(('seg', segs[i + 1], c[2] if len(c) > 2 else None))
        first = True
        for item in out:
            kind, x = item[0], item[1]
            if kind == 'cut':
                if x:
                    parts.append((x, b, None, False))
                first = False if not first else first
                continue
            x = x.strip()
            if not x or re.fullmatch(r'(<br>\s*)+', x):
                continue
            na = attrs.get(b) if first else (item[2] if len(item) > 2 else None)
            parts.append((None, b, re.sub(r'^(<br>\s*)+|(\s*<br>)+$', '', x), first, na))
            first = False
    # 并段：块 b 的末段 + 块 b+1 的首段（中间没有插块）
    res = []
    for item in parts:
        h, b, inner, isfirst = item[:4]
        na = item[4] if len(item) > 4 else None
        if h is None and isfirst and (b - 1) in merge and res and res[-1][0] is None and res[-1][1] == b - 1:
            prev = res[-1]
            res[-1] = (None, b, prev[2].rstrip() + ' ' + inner.lstrip(), prev[3], prev[4], prev[5])
            continue
        res.append((h, b, inner, isfirst, b, na))
    if order:                                          # 块重排（稳定排序；插在某块前的新块随该块走）
        rk = {}
        for i, item in enumerate(res):
            rk[i] = (order.get(item[1], -1), i) if order.get(item[1]) is not None else (None, i)
        base = [i for i in range(len(res)) if rk[i][0] is None]
        mv = sorted([i for i in range(len(res)) if rk[i][0] is not None], key=lambda i: rk[i])
        if mv:
            slot = min(i for i in range(len(res)) if rk[i][0] is not None)
            seq = [i for i in base if i < slot] + mv + [i for i in base if i > slot]
            res = [res[i] for i in seq]
    out = []
    for h, b, inner, isfirst, ob, na in res:
        if h is not None:
            out.append(h)
        else:
            src = blocks[ob]                          # 并段后用首段的 attrs
            a = src['attrs'] if isfirst or src['tag'] != 'p' else ''
            if na is not None:
                a = na if 'td-head' not in a else a
            out.append(block_html(dict(tag=src['tag'], attrs=a), inner))
    return out


PRE_ORDER = {'119/169-176'}       # 先按印本重排块次序、再对齐的页


def build(n):
    pre = None
    if str(n) in PRE_ORDER:
        p0 = Psalm(n)
        pl0 = Plan(p0)
        pl0.hint_order()
        pre = dict(cuts=pl0.cuts, order=pl0.order, notes=pl0.notes)
        body = '\n\n'.join(apply_plan(p0.blocks, {}, pl0.cuts, set(), {}, pl0.order))
        p = Psalm(n, body=body)
        p.base_orig = p0.body
    else:
        p = Psalm(n)
    pl = Plan(p).run()
    pl.pre = pre
    if pre:
        pl.notes = pre['notes'] + pl.notes
    new = apply_plan(p.blocks, pl.edits, pl.cuts, pl.merge, pl.attrs, pl.order)
    return p, pl, new


def show(n):
    p, pl, new = build(n)
    old = [block_html(b, b['inner']) for b in p.blocks]
    print(f'Ps {n}: 对齐 {p.match:.3f}  块 {len(old)} → {len(new)}')
    for x in pl.notes:
        if x[0] not in ('断段',):
            print('  ', x)
    for op, i1, i2, j1, j2 in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        A, B = '¶'.join(old[i1:i2]), '¶'.join(new[j1:j2])
        for op2, a1, a2, b1, b2 in SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
            if op2 == 'equal':
                continue
            db = B[b1:b2] if b2 - b1 <= 200 else B[b1:b1 + 120] + '…'
            print(f'  {op2[:3]} …{A[max(0, a1 - 35):a1]}【{A[a1:a2]}→{db}】{A[a2:a2 + 25]}…')


def write(n):
    p, pl, new = build(n)
    OUT.mkdir(parents=True, exist_ok=True)
    data = dict(n=str(n), base=body_hash(getattr(p, 'base_orig', p.body)), match=round(p.match, 4),
                pre=None if not pl.pre else dict(cuts={str(b): [list(x) for x in v] for b, v in pl.pre['cuts'].items()},
                                                 order={str(b): r for b, r in pl.pre['order'].items()}),
                edits={str(b): [list(x) for x in v] for b, v in sorted(pl.edits.items())},
                cuts={str(b): [list(x) for x in v] for b, v in sorted(pl.cuts.items())},
                merge=sorted(pl.merge), attrs={str(b): a for b, a in pl.attrs.items()},
                order={str(b): r for b, r in pl.order.items()},
                notes=[list(map(str, x)) for x in pl.notes if x[0] not in ('断段',)])
    (OUT / f'{str(n).replace("/", "_")}.json').write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding='utf-8')
    return p, pl, new


def apply_saved(slug, body):
    """发布脚本调用：有 print_fmt/<篇>.json 就套；底本变了即报错。"""
    f = OUT / f'{str(slug).replace("/", "_")}.json'
    if not f.exists():
        return body
    d = json.loads(f.read_text(encoding='utf-8'))
    if d['base'] != body_hash(body):
        raise SystemExit(f'print_fmt/{slug}.json 的底本已变（改正表改过？），先重跑 spurgeon_print_format.py write {slug}')
    if d.get('pre'):
        body = '\n\n'.join(apply_plan(site_blocks(body), {}, {int(b): [tuple(x) for x in v] for b, v in d['pre']['cuts'].items()},
                                       set(), {}, {int(b): r for b, r in d['pre']['order'].items()}))
    blocks = site_blocks(body)
    edits = {int(b): [tuple(x) for x in v] for b, v in d['edits'].items()}
    cuts = {int(b): [tuple(x) for x in v] for b, v in d['cuts'].items()}
    attrs = {int(b): a for b, a in d.get('attrs', {}).items()}
    order = {int(b): r for b, r in d.get('order', {}).items()}
    return '\n\n'.join(apply_plan(blocks, edits, cuts, set(d['merge']), attrs, order))


# ───────────────────────── 中文版：照英文版式 ─────────────────────────
# 中文原稿与英文底本（改版式前）逐块一一对应。英文编辑表里的结构操作照块号搬到中文：经文块（和合本）、并段、断段
# （段中断开的按相对位置找最近的中文句末，偏差大就不断）、诗行块与诗行 <br>、节号标签体例、卷首说明标签。
# 引号、破折号、经文出处、提纲序号属英文文字层，中文不动。

_cuv = None


def cuv(n, v):
    global _cuv
    if _cuv is None:
        _cuv = json.loads((ROOT / 'assets' / 'cuv.json').read_text(encoding='utf-8'))['19']
    return _cuv.get(str(n), {}).get(str(v))


def vb_html_zh(n, verses):
    out = []
    for v in verses:
        t = H.escape(cuv(n, v) or '', quote=False)
        if v == verses[0] and v == 1 or (v == verses[0] and not out and False):
            out.append(f'<span class="td-vv td-vv1"><span class="td-drop">{t[:1]}</span>{t[1:]}</span>')
        else:
            out.append(f'<span class="td-vv"><span class="td-vn">{v}</span>{t}</span>')
    return '<p class="td-vb">' + ''.join(out) + '</p>'


ZH_END = '。！？；」”』'


def zh_cut_pos(en_inner, en_pos, zh_inner):
    """英文段中断点 → 中文段里最近的句末（标签外、斜体外），相对位置偏差 > .12 返回 None。"""
    ev, _ = visible(en_inner)
    ef = len(visible(en_inner[:en_pos])[0]) / max(1, len(ev))
    zv, zoff = visible(zh_inner)
    best = None
    for i, c in enumerate(zv[:-1]):
        if c not in ZH_END or zv[i + 1] in ZH_END:
            continue
        hp = zoff[i + 1]
        pre = zh_inner[:hp]
        if pre.count('<em>') != pre.count('</em>'):
            continue
        d = abs((i + 1) / len(zv) - ef)
        if best is None or d < best[0]:
            best = (d, hp)
    return best[1] if best and best[0] <= .12 else None


def zh_label(new_en, sec):
    """英文新标签 → 中文标签。"""
    t = re.sub(r'<[^>]+>', '', new_en)
    if 'Whole Psalm' in t:
        return '<b class="td-v">全篇</b>——' if sec != 'expo' else '<b class="td-v">全篇。</b>'
    m = re.search(r'(\d[\d,\s—]*\d|\d)', t)
    if not m:
        return None
    ns = re.sub(r'\s*,\s*', '、', m.group(1)).replace('—', '—')
    if sec == 'expo':
        return f'<b class="td-v">{ns}.</b> '
    return f'<b class="td-v">第 {ns} 节</b>——'


ZH_LABEL = re.compile(r'(?:<b class="td-v">)?\s*(?:第\s*[\d、，,\-–—～~至和及\s]+\s*节|全篇|[\d、\-–—～~]+)[。．.:：]?\s*(?:</b>)?'
                      r'\s*(?:(?:<em>)?\s*(（[^）<]{1,12}）|\([^)<]{1,12}\))\s*(?:</em>)?)?\s*[。．.:：]?\s*(?:——|—)?\s*')
ENUM = re.compile(r'(?:(?<=[\s>—。；：，;:,])|^)(?:\(([a-h])\)|(\d{1,2})\.(?!\d))')


# 版式表里插入的英文小标题（目前只有 119/169-176 重排时补的两个）→ 中文
ZH_SUB = {
    '<h3 class="td-sub">OUTLINES UPON KEY WORDS OF THE PSALM, BY C. A. DAVIS, OF BRADFORD.</h3>':
        '<h3 class="td-sub">本篇关键词提纲（布拉德福德的戴维斯〔C. A. Davis〕）</h3>',
    '<h3 class="td-sub">NOTES ON SEPARATE VERSES.</h3>': '<h3 class="td-sub">逐节札记</h3>',
}


def apply_zh(slug, zh_body):
    f = OUT / f'{str(slug).replace("/", "_")}.json'
    if not f.exists():
        return zh_body
    d = json.loads(f.read_text(encoding='utf-8'))
    en_body = base_body(slug)
    if len(site_blocks(en_body)) != len(site_blocks(zh_body)):
        raise SystemExit(f'中文 {slug}：与英文底本块数不等（{len(site_blocks(zh_body))}/{len(site_blocks(en_body))}）')
    if d.get('pre'):                                   # 先重排块次序（119/169-176），中英同样排，再按排后的块号套编辑表
        pc = {int(b): [tuple(x) for x in v] for b, v in d['pre']['cuts'].items()}
        po = {int(b): r for b, r in d['pre']['order'].items()}
        en_body = '\n\n'.join(apply_plan(site_blocks(en_body), {}, pc, set(), {}, po))
        pc_zh = {b: [(c[0], ZH_SUB.get(c[1], c[1])) + tuple(c[2:]) for c in v] for b, v in pc.items()}
        miss = [c[1] for v in pc.values() for c in v if c[1] and c[1] not in ZH_SUB]
        if miss:
            raise SystemExit(f'中文 {slug}：版式表插入的英文小标题未译，先补 ZH_SUB：{miss}')
        zh_body = '\n\n'.join(apply_plan(site_blocks(zh_body), {}, pc_zh, set(), {}, po))
    en = site_blocks(en_body)
    zh = site_blocks(zh_body)
    if len(en) != len(zh):
        raise SystemExit(f'中文 {slug}：与英文底本块数不等（{len(zh)}/{len(en)}）')
    secs, cur = [], 'head'
    for blk in en:
        m = re.search(r'id="(\w+)"', blk['attrs']) if blk['tag'] == 'h2' else None
        if m:
            cur = m.group(1)
        secs.append(cur)
    n = 119 if str(slug).startswith('119') else int(slug)
    edits, cuts = {}, {}
    for b, es in d['edits'].items():
        b = int(b)
        e_in, z_in = en[b]['inner'], zh[b]['inner']
        for s0, e0, t, why in es:
            if why in ('label', 'label-drop') and s0 == 0:
                m = ZH_LABEL.match(z_in)
                if not m or not m.group(0).strip():
                    continue
                if why == 'label-drop':
                    edits.setdefault(b, []).append((0, m.end(), '', why))
                    continue
                new = zh_label(t, secs[b])
                if new is None:
                    continue
                clause = m.group(1) or ''
                if clause:
                    new = new.replace('</b>', clause.replace('(', '（').replace(')', '）') + '</b>', 1)
                edits.setdefault(b, []).append((0, m.end(), new, why))
            elif why == 'head-label' and s0 == 0:
                m = re.match(r'<b>([^<]{1,16}?)[。．.:：]?\s*</b>\s*[。．.:：—]*\s*', z_in) or \
                    re.match(r'(题解|分段|主题|标题与主题|标题|题旨等)(?:[　\s]+|[。．.:：—]+\s*)', z_in)   # 模型没加粗：「题解　」「分段：」
                if m:
                    edits.setdefault(b, []).append((0, m.end(), f'<span class="td-lbl">{m.group(1)}</span>——', why))
            elif why == 'enum':
                pass
            elif why == 'br-join':
                i = len(re.findall(r'<br>', e_in[:s0]))
                zb = [x.start() for x in re.finditer(r'<br>', z_in)]
                if len(zb) == e_in.count('<br>') and i < len(zb):
                    e2 = zb[i] + 4
                    while e2 < len(z_in) and z_in[e2] == ' ':
                        e2 += 1
                    edits.setdefault(b, []).append((zb[i], e2, '', why))
    # 提纲序号：英文段内序号与中文段内序号个数相同，就按次序逐个换成英文的新写法
    for b, es in d['edits'].items():
        b = int(b)
        en_e = sorted(x for x in es if x[3] == 'enum')
        if not en_e:
            continue
        e_in, z_in = en[b]['inner'], zh[b]['inner']
        eo = [m for m in ENUM.finditer(e_in)]
        zo = [m for m in ENUM.finditer(z_in)]
        if len(eo) != len(zo):
            continue
        for s0, e0, t, why in en_e:
            i = next((i for i, m in enumerate(eo) if s0 <= m.start() < e0 + 1 or m.start() <= s0 < m.end()), None)
            if i is None:
                continue
            new = re.search(r'([IVXLC]+|\d+)\.?$', t.strip())
            if new:
                zm = zo[i]
                if not any(a < zm.end() and zm.start() < b2 for a, b2, _, _ in edits.get(b, [])):
                    edits.setdefault(b, []).append((zm.start(), zm.end(), new.group(1) + '.', 'enum'))
    for b, cs in d['cuts'].items():
        b = int(b)
        e_in, z_in = en[b]['inner'], zh[b]['inner']
        for c in cs:
            pos, payload = c[0], c[1]
            extra = c[2] if len(c) > 2 else None
            if 'td-vb' in payload:
                vs = [int(x) for x in re.findall(r'td-vn">(\d+)<', payload)] + ([1] if 'td-vv1' in payload else [])
                payload = vb_html_zh(n, sorted(vs))
            elif payload:
                payload = payload                      # 小标题（第 119 篇）原样
            if pos == 0:
                zp = 0
            elif e_in[pos:pos + 4] == '<br>' or e_in[max(0, pos - 4):pos] == '<br>':
                i = len(re.findall(r'<br>', e_in[:pos]))
                zb = [x.start() for x in re.finditer(r'<br>', z_in)]
                zp = zb[i] if len(zb) == e_in.count('<br>') and i < len(zb) else None
            else:
                zp = zh_cut_pos(e_in, pos, z_in)
            if zp is None:
                if 'td-vb' in payload:                 # 经文块落不到句末：按前后半放块首 / 块尾
                    zp = 0 if len(visible(e_in[:pos])[0]) < len(visible(e_in)[0]) / 2 else len(z_in)
                else:
                    continue
            cuts.setdefault(b, []).append((zp, payload) if extra is None else (zp, payload, extra))
    attrs = {int(b): a for b, a in d.get('attrs', {}).items()}
    return '\n\n'.join(apply_plan(zh, edits, cuts, set(d['merge']), attrs))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'extract':
        extract(sys.argv[2])
    elif cmd == 'show':
        show(int(sys.argv[2]))
    elif cmd == 'write':
        for a in sys.argv[2:]:
            p, pl, new = write(a if a.startswith('119') else int(a))
            print(a, f'对齐 {p.match:.3f}', len(p.blocks), '→', len(new), '块；',
                  sum(len(v) for v in pl.edits.values()), '改', sum(len(v) for v in pl.cuts.values()), '断/插',
                  len(pl.merge), '并', flush=True)
