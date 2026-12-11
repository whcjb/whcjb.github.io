#!/usr/bin/env python3
"""达拉谟《启示录注释》英文页照 1658 初版 TCP 录入本补三样：讲首经文、斜体、致读者序开头。

    python3 scripts/durham_rev_tcp.py          # en_pages → durham/revelation/*.md
    python3 scripts/durham_rev_tcp.py --check  # 只报告，不写

底本
----
网站英文原取 Monergism 数字版（scripts/extract_durham_revelation.py），那一版
1. 没有讲首经文（初版每讲开头先印一段斜体经文）；
2. 把全书斜体抹平了；
3. 卷首 Carstairs 致读者序缺第一句（从「moderation, and other great abilities」半句起）。
EEBO-TCP A37035（Wing D2805，1658 爱丁堡初版，人工双录）三样都有：
`durham_raw/revelation/tcp/A37035.xml`（https://github.com/textcreationpartnership/A37035）。

做法
----
- 输入是 `durham_raw/revelation/en_pages/<页>.md`（补之前的英文页，也是 translate_durham.py 的翻译底本，
  缓存键不变），输出覆盖 `durham/revelation/<页>.md`——幂等，重跑结果相同。
- 讲首经文：TCP 94 讲按文中顺序对网站 94 个 `## LECTURE` 标题，节号区间两边核对不上就报错。
  经文写成 `> **Vers. 4.** John …`、`> **5.** And …`，每节一段；经文里 TCP <hi>（原书正体字）写成 *…*，
  layout 照雅歌之钥的经文段处理（底子斜体、*…* 回正体）。
- 斜体：TCP 正文按词标斜体（<hi>），逐章把网站词串与 TCP 词串对齐（difflib，按规范化后的词），
  对上的词抄斜体标记，连续斜体词合成一段 *…*；跨 <!-- PAGE --> 注释处断开。标题、锚点、注释不碰。
- 序言开头：Carstairs 序第一段 TCP 从句首到「moderation」前的部分，接到网站首段之前；加题
  `### To the Judicious and Christian READER.`。
- 中文页同时补（输入 durham_raw/revelation/zh/<页>.md，即翻译原样产物；输出 durham/revelation/zh/<页>.md）：
  讲首经文用和合本（assets/cuv.json，去掉小注与「　神」的空格），`> **第 4 节**　…`，节号照 TCP；
  序言开头那一句的译文见 ZH_PREFACE_HEAD（人工译，接在原译文「他的稳重持守……」之前）。
  中文斜体不在这里补——要照英文斜体另跑一遍对照标注。
- TCP 的 <gap>：经文与序言里的按 `durham_raw/revelation/tcp/gap_fills.tsv` 补（按 TCP 全文 gap 序号），
  正文里的只影响对齐，不补。
"""
import argparse
import difflib
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'durham_raw' / 'revelation'
TCP = RAW / 'tcp' / 'A37035.xml'
SRC = RAW / 'en_pages'
OUT = ROOT / 'durham' / 'revelation'
NS = '{http://www.tei-c.org/ns/1.0}'
# 补字落在 TCP 排版空白旁边，拼出来多一个空格
VERSE_FIX = [('nati ons', 'nations'), ('battell :', 'battell:')]
SECTIONS = ['preface'] + [str(i) for i in range(1, 23)]


def load_fills():
    f = {}
    p = RAW / 'tcp' / 'gap_fills.tsv'
    if p.exists():
        for line in p.read_text(encoding='utf-8').splitlines():
            if line.startswith('#') or not line.strip():
                continue
            k, fill, *_ = line.split('\t')
            f[int(k)] = fill
    return f


def prepare():
    """TCP 文本：gap 编号后换成占位元素，EOL 断字并回。"""
    x = TCP.read_text(encoding='utf-8')
    n = [0]

    def gap(m):
        i = n[0]; n[0] += 1
        return f'<gap n="{i}"/>'
    x = re.sub(r'<gap\b[^>]*>\s*<desc>[^<]*</desc>\s*</gap>', gap, x)
    x = re.sub(r'<g ref="char:EOLhyphen"/>\s*', '', x)
    x = re.sub(r'<g ref="char:punc">[^<]*</g>', '', x)
    return ET.fromstring(x)


def runs(el, ital, fills, out, gaps_seen):
    """el → [(text, italic)]；<hi> 翻转字体；note/pb/desc 不要。"""
    tag = el.tag.replace(NS, '')
    if tag in ('note', 'pb', 'desc'):
        if el.tail:
            out.append((el.tail, ital))
        return
    if tag == 'bibl' and el.get('_skip'):
        return
    if tag == 'gap':
        k = int(el.get('n')); gaps_seen.append(k)
        out.append((fills.get(k, ''), ital))
    else:
        it = (not ital) if tag == 'hi' else ital
        if el.text:
            out.append((el.text, it))
        for c in el:
            runs(c, it, fills, out, gaps_seen)
    if el.tail:
        out.append((el.tail, ital))


def inner(el, ital, fills, gaps):
    """元素自身内容（不含 tail）→ [(text, italic)]。"""
    out = [(el.text, ital)] if el.text else []
    for c in el:
        runs(c, ital, fills, out, gaps)
    return out


def md_of(rs):
    """[(text, italic)] → markdown，连续斜体合成 *…*，星号不包首尾空白与标点外的空格。"""
    s = ''.join(('\x01' + t + '\x02') if i and t.strip() else t for t, i in rs)
    s = re.sub(r'\s+', ' ', s)
    s = s.replace('\x02\x01', '').replace('\x02 \x01', ' ')
    s = re.sub('\x01(\\s*)', lambda m: m.group(1) + '\x01', s)
    s = re.sub('(\\s*)\x02', lambda m: '\x02' + m.group(1), s)
    s = s.replace('\x01', '*').replace('\x02', '*').replace('**', '')
    return s.strip()


def norm(w):
    w = w.replace('ſ', 's').lower().replace('v', 'u').replace('j', 'i')
    return re.sub(r'[^a-z0-9]', '', w)


def tcp_tokens(el, fills):
    """全文 → [(规范化词, italic)]，正文底子是正体。"""
    rs = []
    runs(el, False, fills, rs, [])
    toks = []
    for t, i in rs:
        for w in re.findall(r"[^\s—–-]+", t):
            nw = norm(w)
            if nw:
                toks.append((nw, i))
    return toks


def lectures(root, fills):
    """→ [[(label, md)]]：每讲讲首经文，按文中顺序。"""
    out, gaps = [], []
    for div in root.iter(NS + 'div'):
        if div.get('type') != 'lecture':
            continue
        ep = None
        for e in div.iter(NS + 'epigraph'):
            ep = e
            break
        verses = []
        if ep is not None:
            label = None
            for e in ep.iter():
                t = e.tag.replace(NS, '')
                if t == 'bibl':
                    label = re.sub(r'\s+', ' ', ''.join(e.itertext())).strip()
                elif t == 'p':
                    rs = inner(e, True, fills, gaps)        # 经文底子是斜体，<hi> 是正体
                    v = md_of([(x, not i) for x, i in rs])                    # 星号标正体处
                    for a, b in VERSE_FIX:
                        v = v.replace(a, b)
                    verses.append((label, v))
                    label = None
        if ep is None:
            # 7:III 这一讲 TCP 没套 epigraph，经文是讲题后面几段「Vers. 4. …」「5. …」的 <p>
            for e in div:
                if e.tag.replace(NS, '') in ('head', 'pb'):
                    continue
                if e.tag.replace(NS, '') != 'p':
                    break
                t = re.sub(r'\s+', ' ', ''.join(x for x, _ in inner(e, False, fills, gaps))).strip()
                m = re.match(r'^((?:Vers\.\s*)?\d+\.)\s*(.*)$', t)
                if not m:
                    break
                verses.append((m.group(1), m.group(2)))
        out.append(verses)
    return out, gaps


def preface_head(root, fills, stop_word='moderation'):
    for div in root.iter(NS + 'div'):
        if div.get('type') == 'to_the_Christian_reader':
            p = next(div.iter(NS + 'p'))
            s = md_of(inner(p, False, fills, []))
            i = s.index(stop_word)
            return s[:i].rstrip()
    raise SystemExit('TCP 里没有 to_the_Christian_reader')


# ── 斜体抄到网站页 ──────────────────────────────────────────────
SKIP_LINE = re.compile(r'^\s*(#|<div|<p |</?p>|<!--\s*PAGE[^>]*-->\s*$|>|$)')
TOK = re.compile(r"<!--.*?-->|<[^>]+>|\\\.|[^\s—–\-<]+", re.S)


def site_tokens(lines):
    """→ [(行号, start, end, 规范化词)]，只取正文行；HTML 标签、注释不算词。"""
    toks = []
    for li, line in enumerate(lines):
        if SKIP_LINE.match(line):
            continue
        for m in TOK.finditer(line):
            w = m.group(0)
            if w.startswith('<') or w == '\\.':
                continue
            nw = norm(w)
            if nw:
                toks.append((li, m.start(), m.end(), nw))
    return toks


def italicize(lines, toks, flags):
    """flags[i] 为真的词连成段，在原行上包 *…*（不跨注释、不跨行）。"""
    by_line = {}
    i = 0
    while i < len(toks):
        if not flags[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(toks) and flags[j + 1] and toks[j + 1][0] == toks[i][0]:
            gap = lines[toks[i][0]][toks[j][2]:toks[j + 1][1]]
            if '<!--' in gap or '<' in gap:
                break
            j += 1
        li, s, _, _ = toks[i]
        e = toks[j][2]
        seg = lines[li][s:e]
        # 词尾标点留在星号外（,;:.）；括号成对才包
        m = re.match(r'^(.*?)([,;:.!?)\]]*)$', seg, re.S)
        core = m.group(1)
        if core.count('(') != core.count(')'):
            core = core.lstrip('(').rstrip(')')
            s = lines[li].index(core, s)
        by_line.setdefault(li, []).append((s, s + len(core)))
        i = j + 1
    for li, spans in by_line.items():
        line = lines[li]
        for s, e in sorted(spans, reverse=True):
            if e > s and not line[s:e].startswith('*'):
                line = line[:s] + '*' + line[s:e] + '*' + line[e:]
        lines[li] = line
    return lines


ZH_PREFACE_HEAD = (
    '这位可敬的作者（如今已得胜、得荣耀）在本教会中名望极高，也理所当然地极受敬重：一则因为神呼召他出来'
    '担任福音职事的方式非同寻常、实属罕见——他离开大学（我当时与他同在那里求学）时，哲学课程尚未修完，'
    '也并无继续读书、以此为业的打算；此后他携妻带子，作为一位私人绅士在乡间住了好几年，享有一份不菲的产业；'
    '然而他终于从那里退出——这无疑大大违拂了他许多亲族的心意，于他外在的境况也颇有损失——并且（既蒙呼召）'
    '谦卑地远离家乡前来接受考核，以便领受传讲福音的执照；随即就在这*格拉斯哥*被立定于这职事之中，'
    '在他听众的良心和心里，这职事并非没有印证。二则也因为他卓越的敬虔、坚定、庄重、谨慎、')


def cuv_verse(cuv, ch, v):
    t = cuv['66'][str(ch)][str(v)]
    t = re.sub(r'\s+', '', re.sub(r'（[^）]*）', '', t))   # 去小注；诗体分行与「　神」的空格都去掉
    return t


def zh_pages(lect):
    import json
    cuv = json.load(open(ROOT / 'assets' / 'cuv.json', encoding='utf-8-sig'))
    raw = RAW / 'zh'
    k = 0
    for sec in SECTIONS:
        text = (raw / f'{sec}.md').read_text(encoding='utf-8')
        fm, body = text.split('\n---\n', 1)
        lines = body.split('\n')
        out = []
        for line in lines:
            out.append(line)
            if sec == 'preface' or not re.match(r'^## 第?.*讲（', line):
                continue
            vs = lect[k]; k += 1
            out.append('')
            for n, (lb, _) in enumerate(vs):
                v = int(re.findall(r'\d+', lb)[0])
                if n:
                    out.append('')
                out.append(f'> **第 {v} 节**　{cuv_verse(cuv, int(sec), v)}')
        if sec == 'preface':
            i = next(n for n, l in enumerate(out) if l.startswith('他的稳重持守'))
            out[i] = ZH_PREFACE_HEAD + out[i]
            out[i:i] = ['### 致明智的基督徒读者', '']
        yield sec, fm + '\n---\n' + '\n'.join(out)
    if k != len(lect):
        raise SystemExit(f'中文讲数对不上：{k} / {len(lect)}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    fills = load_fills()
    root = prepare()
    text_el = root.find(f'.//{NS}text')
    tt = tcp_tokens(text_el, fills)
    tidx = {}
    for k in range(len(tt) - 5):
        tidx.setdefault(tuple(w for w, _ in tt[k:k + 6]), []).append(k)
    lect, vgaps = lectures(root, fills)
    missing = [g for g in vgaps if g not in fills]
    if missing:
        print('经文里未补的 gap：', missing)
    print(f'TCP：{len(tt)} 词，讲 {len(lect)}，有经文的讲 {sum(1 for l in lect if l)}')

    pages = {}
    for sec in SECTIONS:
        fm, body = (SRC / f'{sec}.md').read_text(encoding='utf-8').split('\n---\n', 1)
        pages[sec] = (fm, body.split('\n'))

    # 1) 斜体：每页在 TCP 里定起点，逐页对齐
    pos = 0
    total = hit = ital = 0
    for sec in SECTIONS:
        fm, lines = pages[sec]
        st = site_tokens(lines)
        words = [w for *_, w in st]
        start = None
        for k in range(min(400, len(words) - 6)):
            g = tuple(words[k:k + 6])
            c = [q for q in tidx.get(g, []) if pos - 50 <= q <= pos + 20000]   # 只在上一页结尾之后不远处找
            if c:
                start = max(0, c[0] - k - 20)
                break
        if start is None:
            print(f'  {sec}: TCP 里定不到起点'); continue
        seg = tt[start:start + int(len(words) * 1.25) + 400]
        sm = difflib.SequenceMatcher(None, words, [w for w, _ in seg], autojunk=False)
        flags = [False] * len(words)
        for b in sm.get_matching_blocks():
            for d in range(b.size):
                flags[b.a + d] = seg[b.b + d][1]
            hit += b.size
        total += len(words)
        ital += sum(flags)
        big = [b for b in sm.get_matching_blocks() if b.size >= 8]
        if big:
            pos = start + big[-1].b + big[-1].size
        pages[sec] = (fm, italicize(list(lines), st, flags))
    print(f'斜体对齐：网站 {total} 词，对上 {hit}（{hit / max(1, total):.1%}），标斜体 {ital} 词')

    # 2) 讲首经文
    k = 0
    for sec in SECTIONS[1:]:
        fm, lines = pages[sec]
        out = []
        for line in lines:
            out.append(line)
            m = re.match(r'^## LECTURE[^(]*\((\d+):(\d+)(?:[–-](\d+))?\)', line)
            if not m:
                continue
            vs = lect[k]; k += 1
            if not vs:
                print(f'  {sec} {line}: TCP 这讲没有经文'); continue
            nums = [int(n) for lb, _ in vs for n in re.findall(r'\d+', lb or '')[:1]]
            lo, hi = int(m.group(2)), int(m.group(3) or m.group(2))
            if nums and not (nums[0] <= lo + 1 and nums[-1] >= hi - 1):
                print(f'  ⚠ {sec} {line} 对 TCP 节号 {nums[0]}–{nums[-1]}')
            out.append('')
            for n, (lb, txt) in enumerate(vs):
                if n:
                    out.append('')
                lab = (lb or '').strip()
                out.append(f'> **{lab}** {txt}' if lab else f'> {txt}')
        pages[sec] = (fm, out)
    if k != len(lect):
        raise SystemExit(f'讲数对不上：网站 {k}，TCP {len(lect)}')

    # 3) 序言开头
    fm, lines = pages['preface']
    head = preface_head(root, fills)
    i = next(n for n, l in enumerate(lines) if l.startswith('moderation') or l.startswith('*moderation'))
    lines[i] = head + ' ' + lines[i]
    lines[i:i] = ['### To the Judicious and Christian READER.', '']
    pages['preface'] = (fm, lines)

    if a.check:
        return
    en = {sec: pages[sec][0] + '\n---\n' + '\n'.join(pages[sec][1]) for sec in SECTIONS}
    zh = dict(zh_pages(lect))
    n = write_split(en, zh)
    print(f'写出：序言中英各一页，22 章目录页中英各一，讲论页中英各 {n}')


# ── 按讲拆页（2026-12-11 用户：每章按讲论拆开，每讲一个按钮）──────────────────
# durham/revelation/<章>.md 改成该章讲论按钮目录（网址不变），每讲一页 durham/revelation/<章>/lecture-<k>.md；
# 中文同构 zh/<章>.md、zh/<章>/lecture-<k>.md。目录页里留着各讲的 commentary-anchor（经文索引
# 「/<章>/#revelation-<章>-<节>」照旧能用：目录页 JS 按锚点所在的讲跳过去；build_hodge_verse_index.py 照旧扫得到）。
ROMAN_N = ['', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X']
HAN_N = ['', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十']
LDATA = {}   # 书卷首页浮框用：{章: [{v: 经文范围, d_en/d_zh: 离题题目}]} → _data/durham_revelation_lectures.json
ANCHOR = re.compile(r'^<div class="commentary-anchor" id="[^"]+"></div>$')


def split_lectures(body):
    """→ (章头行, [(h2 行, 讲内行)])；h2 前紧挨着的锚点归这一讲。"""
    lines = body.split('\n')
    heads = [i for i, l in enumerate(lines) if re.match(r'^## (LECTURE|第?.*讲（)', l)]
    starts = []
    for h in heads:
        j = h
        while j > 0 and ANCHOR.match(lines[j - 1]):
            j -= 1
        starts.append(j)
    pre = lines[:starts[0]]
    lec = [(lines[h], lines[st:(starts[k + 1] if k + 1 < len(starts) else len(lines))])
           for k, (h, st) in enumerate(zip(heads, starts))]
    return pre, lec


def fm_get(fm, k):
    m = re.search(rf'^{k}:\s*(.+)$', fm, re.M)
    return m.group(1).strip().strip('"') if m else ''


def digs(lines):
    """讲内离题题目（录入本拆成两行的并回）。"""
    out = []
    for l in lines:
        if l.startswith('### '):
            t = l[4:].strip()
            if out and re.match(r'^[a-z]', t):
                out[-1] += ' ' + t
            else:
                out.append(t)
    return out


def merge_h3(lines, flags=None):
    """录入本把长离题题目拆成两三个紧挨着的 ### 行（全书 11 处，都是半句断开），并回一行；中英同法。"""
    out = []
    for l in lines:
        if l.startswith('### '):
            prev = next((x for x in reversed(out) if x.strip()), '')
            if prev.startswith('### '):
                j = max(i for i, x in enumerate(out) if x.startswith('### '))
                sep = ' ' if re.search(r'[A-Za-z,]$', out[j]) else ''
                out[j] += sep + l[4:].strip()
                while out and out[-1] == '':
                    out.pop()
                continue
        out.append(l)
    return out


def h3_flags(lines):
    return None


def write_split(en, zh):
    seq = []                       # 全书讲序：(章, k)
    parsed = {}
    for c in range(1, 23):
        flags = h3_flags(en[str(c)].split('\n'))
        for lang, src in (('en', en), ('zh', zh)):
            fm, body = src[str(c)].split('\n---\n', 1)
            body = '\n'.join(merge_h3(body.split('\n'), flags))
            parsed[lang, c] = (fm, *split_lectures(body))
        assert len(parsed['en', c][2]) == len(parsed['zh', c][2]), c
        seq += [(c, k) for k in range(1, len(parsed['en', c][2]) + 1)]
    (OUT / 'preface.md').write_text(en['preface'], encoding='utf-8')
    (OUT / 'zh' / 'preface.md').write_text(zh['preface'], encoding='utf-8')
    for lang in ('en', 'zh'):
        zseg = 'zh/' if lang == 'zh' else ''
        for c in range(1, 23):
            fm, pre, lec = parsed[lang, c]
            ddir = OUT / zseg.rstrip('/') / str(c) if zseg else OUT / str(c)
            ddir.mkdir(parents=True, exist_ok=True)
            for old in ddir.glob('lecture-*.md'):
                old.unlink()
            cards = []
            for k, (h2, ls) in enumerate(lec, 1):
                rng = re.search(r'[（(]([^)）]*)[)）]', h2).group(1)
                anchors = [l for l in ls if ANCHOR.match(l)]
                ds = digs(ls)
                no = (f'第{HAN_N[k]}讲' if lang == 'zh' else f'LECTURE {ROMAN_N[k]}.')
                url = f'/durham/revelation/{zseg}{c}/lecture-{k}/'
                cards.append(
                    f'<a class="dp-lcard" href="{{{{ site.baseurl }}}}{url}" data-anchors="'
                    + ' '.join(re.search(r'id="([^"]+)"', a).group(1) for a in anchors) + '">'
                    f'<span class="dp-lno">{no}</span><span class="dp-lv">{rng}</span>'
                    + ''.join(f'<span class="dp-ldig">{d}</span>' for d in ds) + '</a>')
                # 讲论页
                i = seq.index((c, k))
                def lab(t):
                    cc, kk = t
                    return (f'第{cc}章 第{HAN_N[kk]}讲' if lang == 'zh' else f'Rev. {cc} · Lecture {ROMAN_N[kk]}')
                nav = ''
                if i > 0:
                    nav += f'prev_section: "{seq[i - 1][0]}/lecture-{seq[i - 1][1]}"\nprev_label: "{lab(seq[i - 1])}"\n'
                else:
                    nav += 'prev_section: preface\nprev_label: "' + ('致读者' if lang == 'zh' else 'To the Reader') + '"\n'
                if i + 1 < len(seq):
                    nav += f'next_section: "{seq[i + 1][0]}/lecture-{seq[i + 1][1]}"\nnext_label: "{lab(seq[i + 1])}"\n'
                other = (f'en_url: "/durham/revelation/{c}/lecture-{k}/"\nzh: true\n' if lang == 'zh'
                         else f'zh_url: "/durham/revelation/zh/{c}/lecture-{k}/"\n')
                lfm = ('---\nlayout: durham-chapter\nbook_id: revelation\n'
                       f'book_name: "{fm_get(fm, "book_name")}"\n'
                       f'title: "{lab((c, k))}"\nchapter: {c}\nlecture: {k}\n'
                       f'date: {fm_get(fm, "date")}\n' + nav + other)
                body = (pre if k == 1 else []) + ls
                (ddir / f'lecture-{k}.md').write_text(lfm + '---\n' + '\n'.join(body).strip('\n') + '\n', encoding='utf-8')
            # 章目录页（网址不变）
            tfm = re.sub(r'^(chapter|lecture_toc):.*\n', '', fm + '\n', flags=re.M).rstrip('\n')
            tfm += f'\nchapter: {c}\nlecture_toc: true'
            head = [l for l in pre if l.startswith('# ')]
            allanc = [l for _, ls in lec for l in ls if ANCHOR.match(l)]
            body = head + ['', '<div class="dp-ltoc">'] + cards + ['</div>', ''] + allanc + ['']
            for k, (h2, ls) in enumerate(lec, 1):
                ent = LDATA.setdefault(str(c), [{} for _ in lec])[k - 1]
                ent['v'] = re.search(r'[（(]([^)）]*)[)）]', h2).group(1)
                ent['d_' + lang] = digs(ls)
            (OUT / zseg / f'{c}.md' if zseg else OUT / f'{c}.md').write_text(tfm + '\n---\n' + '\n'.join(body), encoding='utf-8')
    import json
    (ROOT / '_data' / 'durham_revelation_lectures.json').write_text(
        json.dumps(LDATA, ensure_ascii=False, indent=1), encoding='utf-8')
    return len(seq)


if __name__ == '__main__':
    main()
