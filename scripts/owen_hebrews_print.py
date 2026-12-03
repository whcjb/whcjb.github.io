#!/usr/bin/env python3
"""欧文《希伯来书》英文页照 Goold 编《欧文全集》第 18–24 卷（Johnstone & Hunter 1854–55）印本版式重排。

    python3 scripts/owen_hebrews_print.py

用户 2026-12-03：「按照 pdf 原书的版式，严格遵循版式，字号，字体，缩进，标题等全部保持一致，先把英文页面改了」；
第 22、24 卷（第 6–7、11–13 章）无扫描，按规则推定并注明；去掉经节组折叠，照原书连排；章界一并照原书修正。

底本：owen_raw/hebrews/en_pages/<页>/index.md（owen_build.py 产物的原样副本，翻译脚本也读这里）。
首次运行若底本不存在，从 owen/hebrews/ 复制（此时发布页尚未套版式）。
版式依据：owen_raw/hebrews/print_map.json（owen_hebrews_print_map.py 据 hOCR 量各段行距、节题位置）；
看图结论记 owen_raw/hebrews/layout_pages.tsv。

印本体例（只作用于英文发布页）：
  · 章：每卷第一章前有书名三行 AN EXPOSITION／OF THE／EPISTLE TO THE HEBREWS. 加短线；章题 CHAPTER I. 居中；
    章首一词小型大写。第 21 卷从第 3 章第 7 节接印，卷首重出书名与 CHAPTER III.，照录在第 3 章页中。
  · 节题 VERSE 13. / VERSES 1, 2. 居中小型大写，位置照印本（录入本把节题前的开场白挂在上一经节组末）；
    节号取其后第一条「Ver. N.—」。
  · 「Ver. N.—」英文译文大一号、悬挂缩进、Ver. 斜体；希腊文经节行与正文同号；字义考证等小号（行距 ≤ 正文 .9）。
  · 绪论：系列书名（第 1、25 篇前；第 35 篇前为安息日专论系列书名）、EXERCITATION I. 居中、篇名大写小号居中、
    纲目一整段小号悬挂缩进（各节号连排，仍可点）、节号后首词小型大写。
  · 卷首：标题照印本；编者总序小一号、欧文序言与献词小两号；署名右排、日期斜体、称呼小型大写。
录入本的章界错（各章开头挂在上一章末，第 3–5 章跨卷切乱）在这里照印本改正；5 处 Monergism 版权页删去。文字不动。
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
PUB = ROOT / 'owen' / 'hebrews'
BASE = ROOT / 'owen_raw' / 'hebrews' / 'en_pages'
MAP = json.loads((ROOT / 'owen_raw' / 'hebrews' / 'print_map.json').read_text(encoding='utf-8'))

ROMAN = [(100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]
GREEK = re.compile(r'[Ͱ-Ͽἀ-῿]')
P = re.compile(r'<p( [^>]*)?>(.*?)</p>', re.S)
# 各章开篇段（录入本里章首一词全大写）；照印本章题之后的第一段
OPEN = {1: 'THE general scope and design', 2: 'IN this second chapter', 3: 'THE general nature of this whole epistle',
        4: 'THIS chapter is of the same nature', 5: 'THERE are three general parts', 6: 'THIS whole chapter is a continuation',
        7: 'THERE are almost as many different analyses', 8: 'THERE are two general parts of this chapter',
        9: 'THE general design of the apostle', 10: 'THERE are two parts of this chapter',
        11: 'THE general nature of this epistle, as unto', 12: 'THIS chapter contains an application',
        13: 'IN the close of the epistle'}
VOL_START = {1, 6, 8, 11}                 # 各卷首章：章题前有书名三行
VOL21 = 'CHAPTER 5 HAVING demonstrated'   # 第 21 卷卷首（第 3 章第 7 节接印）；录入本误带「CHAPTER 5」
NO_SCAN = {6, 7, 11, 12, 13}
ENG = re.compile(r'^(The|There|This|These|Those|In|It|We|Many|As|That|Some|Our|But|And|Now|For|What|Which|He|His|They|If|'
                 r'Having|Neither|Nor|So|All|Here|I|First|Secondly|Thirdly|Again|Wherefore|Whereas)\b')
HEAD_TITLE = ('<div class="ow-booktitle"><p class="bt-big">AN EXPOSITION</p><p class="bt-tiny">OF THE</p>'
              '<p class="bt-big bt-wide">EPISTLE TO THE HEBREWS.</p><p class="bt-rule"></p></div>')


ZBASE = ROOT / 'owen_raw' / 'hebrews' / 'zh_pages'   # 中文底本：translate_owen.py --publish 的原样产物
HEAD_TITLE_ZH = ('<div class="ow-booktitle"><p class="bt-big bt-wide">希伯来书注释</p><p class="bt-rule"></p></div>')
CN_DIG = '〇一二三四五六七八九'


def cn_num(n):
    if n < 10:
        return CN_DIG[n]
    if n < 20:
        return '十' + (CN_DIG[n % 10] if n % 10 else '')
    return CN_DIG[n // 10] + '十' + (CN_DIG[n % 10] if n % 10 else '')


def zh_label(lab):
    """'Verses 1, 2.' → '第1、2节'；'Verses 10–12.' → '第10–12节'（与中译经节行「第1、2节——」同写法）。"""
    if not lab:
        return lab
    nums = re.sub(r'^Verses?\s*', '', lab).rstrip('.').replace(', ', '、')
    return f'第{nums}节'


def roman(n):
    out = ''
    for v, r in ROMAN:
        while n >= v:
            out, n = out + r, n - v
    return out


def roman_value(r):
    vals = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100}
    tot = 0
    for a, b in zip(r, r[1:] + ' '):
        tot += -vals[a] if b in vals and vals[b] > vals[a] else vals[a]
    return tot


def text(p):
    return html.unescape(re.sub(r'<[^>]+>', '', p))


def split(md):
    _, fm, body = md.split('---\n', 2)
    return fm, body


def ensure_base():
    pages = [p for p in PUB.glob('*/index.md') if p.parent.name.isdigit()]
    pages += list(PUB.glob('exercitations/*/index.md')) + list(PUB.glob('prefaces/*/index.md'))
    for p in pages:
        b = BASE / p.relative_to(PUB)
        if not b.exists():
            if 'print: true' in p.read_text(encoding='utf-8'):
                raise SystemExit(f'{b} 缺失，而发布页已套版式：先从 git 取回 owen_build 产物')
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(p, b)


def lead_sc(h):
    """段首（或节号后）全大写的首词 → 首字母大写其余小写套小型大写。"""
    m = re.match(r'((?:\d+\.\s*)?)([A-Z])([A-Z’\']+)\b', h)
    if not m or len(m.group(2) + m.group(3)) < 2:
        return h
    return f'{m.group(1)}<span class="ow-lead">{m.group(2)}{m.group(3).lower()}</span>{h[m.end():]}'


def ver_label(t):
    m = re.match(r'Ver\.\s*([\d,\s–\-]+)', t)
    if not m:
        return None
    nums = m.group(1).strip().rstrip(',').strip().replace('-', '–')
    plural = bool(re.search(r'[,–]', nums))
    return f'{"Verses" if plural else "Verse"} {nums}.'           # CSS 小型大写 → 印本的 V + ERSES


# ── 章 ──────────────────────────────────────────────────────────────────────
def chapters():
    seq = []                                  # (章页, 段号, class, inner, 平文)
    for ch in range(1, 14):
        _, body = split((BASE / str(ch) / 'index.md').read_text(encoding='utf-8'))
        ps = [(c or '', inner) for c, inner in P.findall(body)]
        drop = set()
        for k, (c, inner) in enumerate(ps):
            if re.match(r'An Exposition of the Epistle to the Hebrews, Vol\. \d, by John Owen, Copyright', text(inner)):
                drop |= set(range(k - 1 if text(ps[k - 1][1]).strip() == '------' else k, len(ps)))
        for k, (c, inner) in enumerate(ps):
            if k not in drop:
                seq.append((ch, k, c, inner, text(inner)))
    cut = {}
    for n, pre in OPEN.items():
        hits = [i for i, s in enumerate(seq) if s[4].startswith(pre)]
        assert len(hits) == 1, (n, pre, len(hits))
        cut[n] = hits[0]
    assert sorted(cut.values()) == [cut[n] for n in range(1, 14)]
    out = {}
    for n in range(1, 14):
        a, b = cut[n], (cut[n + 1] if n < 13 else len(seq))
        out[n] = seq[a:b]
    return out


def chapter_html(n, rows, zh=None):
    """zh：{(章页, 段号): 中文段内 HTML}。判断一律用英文底本，输出换中文段、中文标题。"""
    # 小号判定：有扫描的照 hOCR 行距；无扫描或量不到的按规则（希腊经节行到英文译文之间，英文句起头的除外）
    zone, small = False, []
    for ch, k, c, inner, t in rows:
        isver = 'owen-ver' in c
        gv = isver and len(GREEK.findall(t[:80])) > 15
        if isver and not gv:
            zone = False
        rule = zone and not isver and not ENG.match(t)
        lt = re.sub(r'[^\w]', '', t[:150])
        if gv or (not isver and lt and len(GREEK.findall(lt)) / len(lt) > 0.7 and len(t) < 900):
            zone = True                       # 希腊经节行（第一组的经节行在录入本是普通段，不带 Ver.）
        m = MAP.get(str(ch))
        p, cnt = (m['pitch'][k], m['n'][k]) if m else (None, 0)
        if isver:
            small.append(False)
        elif p is None:
            small.append(rule)
        elif zone and not gv and not (lt and len(GREEK.findall(lt)) / len(lt) > 0.7 and len(t) < 900):
            # 区段（希腊经节行到英文译文）里一两行的短段量不准（量到的是到下一段的距离），默认小号
            small.append(not (cnt >= 3 and p >= m['body'] * 0.95))
        else:
            small.append((cnt >= 2 and p <= m['body'] * 0.9) or (cnt == 1 and p <= m['body'] * 0.86))
    # 节题：有扫描的照 print_map（hOCR 的节题行，节号能干净解析且递增就用它，否则往后找 Ver. 段）；
    # 再拿录入本的经节组补漏——组首附近 3 段内没有节题的，在组首补一个（前一段以「—」收尾的引出语则提前一段）。
    def greek_verse(r):
        return len(GREEK.findall(r[4][:120])) > 30 and len(r[4]) < 900
    heads = {}
    if n not in NO_SCAN:
        for i, (ch, k, c, inner, t) in enumerate(rows):
            m = MAP.get(str(ch))
            if m and str(k) in m['heads']:
                heads[i] = ocr_label(m['heads'][str(k)])
        heads = {(i - 1 if i > 0 and greek_verse(rows[i - 1]) and (i - 1) not in heads else i): v for i, v in heads.items()}
    # 录入本经节组补节题：无扫描的章全靠它；有扫描的章只补章内第一个印本节题之前、节号更小的组
    # （印本节题行 OCR 漏认，如第 3 章「VERSES 1, 2.」）。印本另有合讲、分讲的节题结构（VERSES 5–9. 不再分 6、8），
    # 有扫描处不拿录入本的组去补，免得加出印本没有的节题。
    first_print = min(heads) if heads else None
    first_lab = first_num(next((heads[i] for i in sorted(heads) if heads[i]), None))
    for i, lab in site_groups(rows).items():
        if i > 0 and re.search(r'[:;,]?—\s*$', rows[i - 1][4].strip()) and len(rows[i - 1][4]) < 600:
            i -= 1
        if n in NO_SCAN or (first_print is not None and i < first_print - 3 and lab and first_num(lab) < first_lab):
            if not any(abs(i - h) <= 3 for h in heads):
                heads[i] = lab
    order = sorted(heads)
    last_first = 0
    for j, i in enumerate(order):                     # 节号须夹在前后节题之间（OCR 会把 23 认成 28）；不合的往后找 Ver. 段
        lab = heads[i]
        nxt = next((first_num(heads[q]) for q in order[j + 1:] if heads[q]), 999)
        if lab is None or first_num(lab) < last_first or first_num(lab) > nxt:
            stop = order[j + 1] if j + 1 < len(order) else len(rows)
            lab = next((ver_label(r[4]) for r in rows[i:stop] if 'owen-ver' in r[2] and ver_label(r[4])), None)
        heads[i] = lab
        if lab:
            last_first = first_num(lab)
    # 逐段出 HTML；遇节题另起一页（第一个节题之前的章题、引言与第一段讲论同在章首页）
    parts, cur, labels = [], [], []
    head_title = HEAD_TITLE_ZH if zh else HEAD_TITLE
    ch_title = f'<h1 class="ow-ch">第{cn_num(n)}章</h1>' if zh else f'<h1 class="ow-ch">CHAPTER {roman(n)}.</h1>'
    if n in VOL_START:
        cur.append(head_title)
    cur.append(ch_title)
    last_label, vs_mark = None, None
    for i, (ch, k, c, inner, t) in enumerate(rows):
        if zh:
            inner = zh[(ch, k)]
        if t.startswith(VOL21):
            vs_mark = len(cur)
            cur += [head_title, ch_title]
            inner = re.sub(r'^第五章\s*', '', inner) if zh else re.sub(r'^CHAPTER 5\s+', '', inner)
            inner, t = lead_sc(inner), t[len('CHAPTER 5 '):]
        lab = heads.get(i)
        if lab and lab != last_label:
            if labels:                                 # 卷首重出的书名、章题、首段随新一页走
                carry = cur[vs_mark:] if vs_mark is not None else []
                parts.append(cur[:vs_mark] if vs_mark is not None else cur)
                cur = carry
            vs_mark = None
            labels.append(lab)
            cur.append(f'<h2 class="ow-vh">{zh_label(lab) if zh else lab}</h2>')
            last_label = lab
        if i == 0:
            inner = lead_sc(inner)
        isver = 'owen-ver' in c
        gv = isver and len(GREEK.findall(t[:80])) > 15
        if isver and not gv:
            inner = (re.sub(r'^(第[^—<]{1,16}?节)', r'<em>\1</em>', inner) if zh
                     else re.sub(r'^Ver\.', '<em>Ver.</em>', inner))
            cur.append(f'<p class="ow-ver">{inner}</p>')
        elif small[i]:
            cur.append(f'<p class="ow-sm">{inner}</p>')
        else:
            cur.append(f'<p>{inner}</p>')
    parts.append(cur)
    labels = labels or ['']
    out, seen = [], set()
    for j, (lab, els) in enumerate(zip(labels, parts)):
        slug = 'v' + (re.sub(r'[^\d]+', '-', lab).strip('-') or '1')
        while slug in seen:
            slug += 'b'
        seen.add(slug)
        out.append((lab, slug, '\n\n'.join(els)))
    return out


def ocr_label(s):
    """hOCR 节题行 → 'Verse 3.' / 'Verses 1, 2.' / 'Verses 10–12.'；认不干净返回 None。"""
    m = re.match(r'^(?:VERSES?|Verses?)\s*([\dIl]+)(?:\s*([,\-–—])\s*([\dIl]+))?\s*[.,]?$', s.strip())
    if not m:
        return None
    a = int(m.group(1).replace('I', '1').replace('l', '1'))
    if not m.group(3):
        return f'Verse {a}.'
    b = int(m.group(3).replace('I', '1').replace('l', '1'))
    if b <= a:
        return None
    return f'Verses {a}, {b}.' if m.group(2) == ',' else f'Verses {a}–{b}.'


def first_num(lab):
    m = re.search(r'\d+', lab or '')
    return int(m.group()) if m else 0


def site_groups(rows):
    """录入本经节组（<details class="owen-vg">）的组首 → 行号: 节题标签。"""
    res = {}
    for ch_ in sorted({r[0] for r in rows}):
        _, body = split((BASE / str(ch_) / 'index.md').read_text(encoding='utf-8'))
        k, pending = 0, None
        for tok in re.finditer(r'<span class="owen-vg-ref">([^<]*)</span>|<p( [^>]*)?>', body):
            if tok.group(0).startswith('<span'):
                pending = tok.group(1)
                continue
            if pending is not None:
                i = next((i for i, r in enumerate(rows) if r[0] == ch_ and r[1] == k), None)
                nums = re.sub(r'^Ver\.\s*', '', pending).strip()
                if i is not None:
                    res[i] = (f'Verses {nums}.' if re.search(r'[,–-]', nums) else f'Verse {nums}.') if nums else None
                pending = None
            k += 1
    return res


# ── 绪论 ─────────────────────────────────────────────────────────────────────
SERIES = {1: ('EXERCITATIONS', 'ON THE', 'EPISTLE TO THE HEBREWS.'), 25: ('EXERCITATIONS', 'ON THE', 'EPISTLE TO THE HEBREWS.'),
          35: ('EXERCITATIONS', 'CONCERNING', 'THE NAME, ORIGINAL, NATURE, USE, AND CONTINUANCE, OF A DAY OF SACRED REST.')}


def exer_html(n, body, zbody=None):
    """zbody：中文页正文（与英文逐段对应）。判断用英文，输出换中文段与中文标题。"""
    m = MAP.get(f'exercitations/{n}')
    eye = re.search(r'Exercitation ([IVXL]+)', body).group(1)
    title = re.search(r'^# (.+)$', zbody or body, re.M).group(1).strip()
    zps = [inner for _, inner in P.findall(zbody)] if zbody else None
    out = []
    if n in SERIES:
        if zbody:
            big = '希伯来书导论' if n != 35 else '论圣安息日之名称、起源、性质、用处与延续'
            out.append(f'<div class="ow-booktitle"><p class="bt-big {"bt-wide" if n != 35 else "bt-long"}">{big}</p>'
                       f'<p class="bt-rule"></p></div>')
        else:
            a, b, c = SERIES[n]
            out.append(f'<div class="ow-booktitle"><p class="bt-big">{a}</p><p class="bt-tiny">{b}</p>'
                       f'<p class="bt-big {"bt-wide" if n != 35 else "bt-long"}">{c}</p><p class="bt-rule"></p></div>')
    ex_no = roman_value(eye)
    out += [f'<h1 class="ow-ex">导论第{cn_num(ex_no)}篇</h1>' if zbody else f'<h1 class="ow-ex">EXERCITATION {eye}.</h1>',
            f'<h2 class="ow-ex-t">{title}</h2>']
    items = re.findall(r'<a class="owen-outline-item" href="(#sec-\d+)"><b>(\d+\.)</b> (.*?)</a>', body, re.S)
    anal = analysis_source(items)
    if zbody and items:
        zitems = re.findall(r'<a class="owen-outline-item" href="(#sec-\d+)"><b>(\d+\.)</b> (.*?)</a>', zbody, re.S)
        seps = ANAL_SEPS.get(id(items)) or [''] * len(zitems)
        anal = ' '.join(f'<a href="{h}">{num}</a> {t.rstrip("。；，")}{ZSEP.get(seps[i] if i < len(seps) else "", "。")}'
                        for i, (h, num, t) in enumerate(zitems))
    rest = re.sub(r'<details class="owen-outline".*?</details>', '\x00OUTLINE\x00', body, flags=re.S)
    # 站上没拆出纲目的篇（5、8、17、21、22）把纲目段当成第 1 节加了 id="sec-1"，真第 1 节反倒没 id：照印本改回
    if not items:
        ps_ = list(re.finditer(r'<p( [^>]*)?>(.*?)</p>', rest, re.S))
        if len(ps_) > 1 and (ps_[0].group(1) or '') == ' id="sec-1"' and not ps_[1].group(1) \
                and re.match(r'1\.\s', text(ps_[0].group(2))) and re.match(r'1\.\s', text(ps_[1].group(2))):
            a, b = ps_[0], ps_[1]
            rest = (rest[:a.start()] + f'<p>{a.group(2)}</p>' + rest[a.end():b.start()]
                    + f'<p id="sec-1">{b.group(2)}</p>' + rest[b.end():])
    k, first, seen_sec = -1, True, False
    for tok in re.finditer(r'\x00OUTLINE\x00|<p( [^>]*)?>(.*?)</p>', rest, re.S):
        if tok.group(0) == '\x00OUTLINE\x00':
            if anal:
                out.append(f'<p class="ow-anal">{anal}</p>')
            elif items:
                out.append('<p class="ow-anal">' + ' '.join(f'<a href="{h}">{num} {t}</a>' for h, num, t in items) + '</p>')
            continue
        k += 1
        attrs, inner = tok.group(1) or '', tok.group(2)
        t = text(inner)
        if zps is not None:
            inner = zps[k]
        if k == 0 and re.search(r'—Heb\. \d+:\d+\.?$', t) and len(t) < 160:     # 篇名下的经文题辞（第 35 篇）
            out.append(f'<p class="ow-epi">{inner}</p>')
            continue
        if not items and not seen_sec and 'id="sec-' not in attrs and re.match(r'1(–\d+)?\.\s', t):
            out.append(f'<p class="ow-anal">{inner}</p>')                # 站上没拆出纲目的篇（5、7、8、17、21、22）
            continue
        seen_sec = seen_sec or 'id="sec-' in attrs
        if first:
            inner, first = lead_sc(inner), False
        p = m['pitch'][k] if m and k < len(m['pitch']) else None
        cls = ' class="ow-sm"' if p and p <= m['body'] * 0.9 else ''
        out.append(f'<p{attrs}{cls}>{inner}</p>')
    return '\n\n'.join(out)


_STRUCT = None


def analysis_source(items):
    """纲目原段：在 vol*_structured.txt 里找拆出来与站上条目一致的那段，原样返回（只把节号包成锚点）。
    站上的条目经 owen_outline 拆分时去了句末标点与「and」，印本是连排的一整段。"""
    global _STRUCT
    if not items:
        return None
    if _STRUCT is None:
        _STRUCT = [l.strip() for f in sorted((ROOT / 'owen_raw' / 'hebrews').glob('vol*_structured.txt'))
                   for l in f.read_text(encoding='utf-8', errors='replace').split('\n') if l.strip().startswith('1. ')]
    from owen_outline import _split_outline
    want = [text(t).strip() for _, _, t in items]
    for line in _STRUCT:
        got = _split_outline(line)
        if got and [t for _, t in got] == want:
            kept, expect, out, last, segs = [], 1, [], 0, []
            for mm in re.finditer(r'(\d{1,3})\.', line):
                if int(mm.group(1)) == expect:
                    out.append(html.escape(line[last:mm.start()], quote=False))
                    if expect > 1:
                        segs.append(line[last:mm.start()])
                    out.append(f'<a href="#sec-{expect}">{expect}.</a>')
                    last, expect = mm.end(), expect + 1
            out.append(html.escape(line[last:], quote=False))
            segs.append(line[last:])
            # 各条末尾标点（中文纲目照此对应：. → 。 ; → ； , → ， — → ——）
            ANAL_SEPS[id(items)] = [re.search(r'([.;,—]?)\s*(and)?\s*$', g.rstrip()).group(1) for g in segs]
            return ''.join(out)
    return None


ANAL_SEPS = {}
ZSEP = {'.': '。', ';': '；', ',': '，', '—': '——', '': '。'}


# ── 卷首 ─────────────────────────────────────────────────────────────────────
FM_HEAD = {
    1: '<h1 class="ow-pt">GENERAL PREFACE.</h1>',
    2: '<h1 class="ow-pt ow-pt-s">NOTE IN REGARD TO THE PREFACES.</h1>',
    3: '<p class="ow-ded1">TO THE RIGHT HONOURABLE</p>',
    4: '<h1 class="ow-pt">PREFATORY NOTICES.</h1>\n\n<h2 class="ow-pn">I.—TO THE CHRISTIAN READER.</h2>',
    5: '<h2 class="ow-pn">II.—THE PREFACE.</h2>',
    6: '<h2 class="ow-pn">III.—TO THE CHRISTIAN READER.</h2>',
    7: '<h2 class="ow-pn">IV.—THE PREFACE TO THE READER.</h2>',
    8: '<h2 class="ow-pn">V.—THE PREFACE TO THE READER.</h2>',
}
FM_HEAD_ZH = {
    1: '<h1 class="ow-pt">编者总序</h1>',
    2: '<h1 class="ow-pt ow-pt-s">序言说明</h1>',
    3: '',
    4: '<h1 class="ow-pt">原序</h1>\n\n<h2 class="ow-pn">一、致基督徒读者</h2>',
    5: '<h2 class="ow-pn">二、序言</h2>',
    6: '<h2 class="ow-pn">三、致基督徒读者</h2>',
    7: '<h2 class="ow-pn">四、致读者的序言</h2>',
    8: '<h2 class="ow-pn">五、致读者的序言</h2>',
}
SIG = re.compile(r'^(J(OHN)?\. OWEN|JOHN OWEN|W\. H\. G|H\. G)\.?$')
DATE = re.compile(r'^([A-Z]+, )?(January|February|March|April|May|June|July|August|September|October|November|December) \d')


def fm_html(n, body, zbody=None):
    """zbody：中文页正文（与英文逐段对应）。判断用英文，输出换中文段与中文标题。"""
    m = MAP.get(f'prefaces/{n}')
    zps = [inner for _, inner in P.findall(zbody)] if zbody else None
    out = [FM_HEAD_ZH[n] if zbody else FM_HEAD[n]]
    out = [x for x in out if x]
    k, first = -1, True
    for attrs, inner in P.findall(body):
        k += 1
        t = text(inner).strip()
        if zps is not None:
            inner = zps[k]
        if n == 3 and t.startswith('SIR WILLIAM MORRICE'):
            out.append(f'<p class="ow-ded2">{inner}</p>' if zbody else
                       '<p class="ow-ded2"><span class="ow-sc">Sir</span> WILLIAM MORRICE, <span class="ow-sc">Knight</span>,</p>')
            continue
        if n == 3 and t.startswith("ONE OF HIS MAJESTY"):
            out.append(f'<p class="ow-ded3">{inner}</p>\n\n<p class="bt-rule"></p>')
            continue
        if t in ('SIR,', 'CHRISTIAN READER,'):
            out.append(f'<p class="ow-salute">{inner}</p>' if zbody else f'<p class="ow-salute"><span class="ow-sc">{t.title()}</span></p>')
            continue
        if n == 3 and t == 'Sir,':
            out.append(f'<p class="ow-close">{inner}</p>')
            continue
        if t.startswith('Your most humble'):
            out.append(f'<p class="ow-yours">{inner}</p>')
            continue
        if SIG.match(t):
            out.append(f'<p class="ow-sig">{inner}</p>')
            continue
        if DATE.match(t) and len(t) < 40:
            out.append(f'<p class="ow-date">{inner}</p>')
            continue
        if re.match(r'^"[^"]{5,80}"$', t):                          # 献词、序四里居中的拉丁短引
            out.append(f'<p class="ow-motto">{inner}</p>')
            continue
        if first:
            inner, first = lead_sc(inner), False
        out.append(f'<p>{inner}</p>')
    return '\n\n'.join(out)


def size_cls(key):
    m = MAP.get(key)
    if not m or not m['body']:
        return ''
    return 'ow-s2' if m['body'] <= 46.5 else 'ow-s1' if m['body'] <= 51 else ''


def write(path, fm, body, cls=''):
    fm = re.sub(r'\nprint: true\n|\nprint_cls: .*\n', '\n', '\n' + fm).lstrip('\n')
    fm = fm.rstrip('\n') + '\nprint: true\n' + (f'print_cls: {cls}\n' if cls else '')
    path.write_text('---\n' + fm + '---\n\n' + body + '\n', encoding='utf-8')


def ensure_zbase():
    """中文底本：发布页未套版式（首次运行，或 translate_owen.py --publish 刚重出）就收为底本；已套版式而底本缺失则报错。"""
    for p in list(PUB.glob('*/zh/index.md')) + list(PUB.glob('exercitations/*/zh/index.md')) + list(PUB.glob('prefaces/*/zh/index.md')):
        rel = p.parent.parent.relative_to(PUB)
        if rel.parts[-1].startswith('v'):                # 讲论页的中文页是本脚本产物
            continue
        b = ZBASE / rel / 'index.md'
        if 'print: true' not in p.read_text(encoding='utf-8'):
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(p, b)
        elif not b.exists():
            raise SystemExit(f'{b} 缺失，而中文发布页已套版式：先从 git 取回 translate_owen 产物')


def main():
    ensure_base()
    ensure_zbase()
    chs = chapters()
    # 按讲论分页（用户 2026-12-03）：首页照旧点章号；章页 /owen/hebrews/N/ 是分拆页，只放本章各段讲论的经节号按钮
    # （欧文目录的方块样式），章页之间按章串上下页；每段讲论一页 /owen/hebrews/N/v1-2/ 等（章题、本章引言照印本在第一段），
    # 讲论页全书按序串上下页。中文同构（用户 2026-12-03「把中文要改了」）：/owen/hebrews/N/zh/ 是中文分拆页，
    # 讲论中文页在 /owen/hebrews/N/v1-2/zh/；结构全由英文底本定，逐段换中文（中英逐段对应，已核）。
    def zmap(n):
        """第 n 章各行用到的中文段：{(章页, 段号): 中文段内 HTML}。"""
        out = {}
        for ch in {r[0] for r in chs[n]}:
            _, zb = split((ZBASE / str(ch) / 'index.md').read_text(encoding='utf-8'))
            for k, (_, inner) in enumerate(P.findall(zb)):
                out[(ch, k)] = inner
        return out

    pages = []                                         # (章, 标签, slug, 英文 html, 章名, 中文 html, 中文章名)
    for n, rows in chs.items():
        fm, _ = split((BASE / str(n) / 'index.md').read_text(encoding='utf-8'))
        zfm, _ = split((ZBASE / str(n) / 'index.md').read_text(encoding='utf-8'))
        cn = re.search(r'^title: "?([^"\n]*)"?$', fm, re.M).group(1)
        zcn = re.search(r'^title: "?([^"\n]*)"?$', zfm, re.M).group(1)
        for d in (PUB / str(n)).iterdir():             # 清掉上次的分页（连同其下 zh/）
            if d.is_dir() and re.match(r'v\d', d.name):
                shutil.rmtree(d)
        en_parts = chapter_html(n, rows)
        zh_parts = chapter_html(n, rows, zh=zmap(n))
        assert [x[1] for x in en_parts] == [x[1] for x in zh_parts]
        for (lab, slug, h), (_, _, zh_h) in zip(en_parts, zh_parts):
            pages.append((n, lab, slug, h, cn, zh_h, zcn))

    def url(pg, zh=False):
        return f'/owen/hebrews/{pg[0]}/{pg[2]}/' + ('zh/' if zh else '')

    def label(pg, zh=False):
        if zh:
            return pg[6] + (f' · {zh_label(pg[1])}' if pg[1] else '')
        return pg[4] + (f' · {pg[1].rstrip(".")}' if pg[1] else '')

    def nums(lab):
        return re.sub(r'^Verses?\s*', '', lab).rstrip('.')

    def chain(fm, j, zh):
        fm = re.sub(r'^(prev_url|prev_label|next_url|next_label|zh_url|en_url): .*\n', '', fm, flags=re.M)
        fm = re.sub(r'^title: .*$', f'title: "{label(pages[j], zh)}"', fm, flags=re.M)
        if j:
            fm += f'prev_url: "{url(pages[j - 1], zh)}"\nprev_label: "{label(pages[j - 1], zh)}"\n'
        if j + 1 < len(pages):
            fm += f'next_url: "{url(pages[j + 1], zh)}"\nnext_label: "{label(pages[j + 1], zh)}"\n'
        fm += f'en_url: "{url(pages[j])}"\n' if zh else f'zh_url: "{url(pages[j], True)}"\n'
        if pages[j][0] in NO_SCAN:
            fm += 'print_presumed: true\n'
        return fm
    for j, pg in enumerate(pages):
        n, lab, slug = pg[:3]
        fm, _ = split((BASE / str(n) / 'index.md').read_text(encoding='utf-8'))
        zfm, _ = split((ZBASE / str(n) / 'index.md').read_text(encoding='utf-8'))
        dst = PUB / str(n) / slug / 'index.md'
        dst.parent.mkdir(parents=True, exist_ok=True)
        write(dst, chain(fm, j, False), pg[3])
        (dst.parent / 'zh').mkdir(exist_ok=True)
        write(dst.parent / 'zh' / 'index.md', chain(zfm, j, True), pg[5])
    for n in chs:                                      # 章分拆页：经节号按钮（中英各一）
        fm, _ = split((BASE / str(n) / 'index.md').read_text(encoding='utf-8'))
        zfm, _ = split((ZBASE / str(n) / 'index.md').read_text(encoding='utf-8'))
        sib = [q for q in pages if q[0] == n]
        tiles = ''.join(f'<a class="ow-vtile" href="{{{{ site.baseurl }}}}{url(q)}" title="Hebrews {n}:{nums(q[1])}">'
                        f'<span>Ver</span>{nums(q[1]) or "1"}</a>\n' for q in sib)
        write(PUB / str(n) / 'index.md', fm, f'<h1 class="ow-ch">CHAPTER {roman(n)}.</h1>\n\n<div class="ow-vgrid">\n{tiles}</div>')
        ztiles = ''.join(f'<a class="ow-vtile" href="{{{{ site.baseurl }}}}{url(q, True)}" title="希伯来书 {n}:{nums(q[1])}">'
                         f'<span>节</span>{nums(q[1]).replace(", ", "、") or "1"}</a>\n' for q in sib)
        write(PUB / str(n) / 'zh' / 'index.md', zfm, f'<h1 class="ow-ch">第{cn_num(n)}章</h1>\n\n<div class="ow-vgrid">\n{ztiles}</div>')
    for kind in ('exercitations', 'prefaces'):
        for f in sorted(BASE.glob(f'{kind}/*/index.md'), key=lambda f: int(f.parent.name)):
            n = int(f.parent.name)
            fm, body = split(f.read_text(encoding='utf-8'))
            cls = size_cls(f'prefaces/{n}') if kind == 'prefaces' else ''
            gen = exer_html if kind == 'exercitations' else fm_html
            write(PUB / kind / str(n) / 'index.md', fm, gen(n, body), cls)
            zf = ZBASE / kind / str(n) / 'index.md'
            if zf.exists():
                zfm, zbody = split(zf.read_text(encoding='utf-8'))
                write(PUB / kind / str(n) / 'zh' / 'index.md', zfm, gen(n, body, zbody), cls)
    print(len(pages), '段讲论（中英各一页）、', len(list(BASE.glob('exercitations/*/index.md'))), '篇绪论、',
          len(list(BASE.glob('prefaces/*/index.md'))), '篇卷首已照印本排（中英）')


if __name__ == '__main__':
    main()
