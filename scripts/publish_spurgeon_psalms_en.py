#!/usr/bin/env python3
"""司布真《大卫的宝库》（The Treasury of David）英文版：Spurgeon Archive 录入本 → spurgeon/psalms/

    python3 scripts/publish_spurgeon_psalms_en.py

底本 spurgeon_raw/psalms/src/archive/<pref|psNNN>.html：The Spurgeon Archive（archive.spurgeon.org/treasury/，
Phil Johnson 建，现由 Midwestern Baptist Theological Seminary 维护）的人工录入本，每篇一页。
第 119 篇该站没有（目录链到 StudyLight），取 Blue Letter Bible 的同一录入本（spurgeon_raw/psalms/src/blb/，
逐字比对过诗 40 篇：两站正文字句相同，只差标点空格与 BLB 给经文引句加的引号）：全篇总论一页 + 每 8 节一页，共 23 页，
页址 /spurgeon/psalms/119/ 与 /spurgeon/psalms/119/1-8/ …

每篇页面的固定分块：TITLE / SUBJECT / DIVISION 等卷首说明（.td-head）→ EXPOSITION → EXPLANATORY NOTES AND
QUAINT SAYINGS → HINTS TO THE VILLAGE PREACHER → WORKS UPON THE … PSALM，各块一个 <h2 class="td-sec">。
已知缺陷：原书希伯来文在录入本里是按字体编码的拉丁字母（如 `(hwq)` = קוה），照录未改。
manual_fixes.tsv：Spurgeon Archive 页面编码丢字（U+FFFD）的补字表，逐条注明依据；原样须在该页恰好出现一次。
gap_fills.tsv：Archive 录入本整段缺文，据 BLB 同书录入本补、印本扫描件核对（同上格式）。
scan_fixes_119.tsv：第 119 篇（底本 BLB）的两证人逐词改正，在重排与补缺之后套（同上格式）。
各卷书名页与序（/preface/ = 第 1 卷，/vol2/…/vol7/，各排在该卷首篇之前）：src/frontmatter/。第 1 卷序言仍取 Archive；
第 2–7 卷序言 = archive.org 扫描件（scans.txt，伦敦 Passmore & Alabaster 版，第 1–2 卷只有 Marshall Bros 版）的 tesseract
底稿 ocr/base_vN.txt + 逐页读图核过的改正表 fixes.tsv（读图账 ledger.tsv）；书名页下半见 titles.tsv。原书七卷均无献词。
半书名页、书名页（及背面）连同「Preface」小标题包成一块 <div class="td-fm">；序言后的作者索引另成一块 td-fm。
中文翻译 / 发布脚本按此剔除（英文独有）。
"""
import html
import re
import sys
from html.parser import HTMLParser
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
SRC = ROOT / 'spurgeon_raw' / 'psalms' / 'src' / 'archive'
BLB = ROOT / 'spurgeon_raw' / 'psalms' / 'src' / 'blb'
PS119 = ['119'] + [f'119/{a}-{a + 7}' for a in range(1, 177, 8)]
OUT = ROOT / 'spurgeon' / 'psalms'
BASE = '/spurgeon/psalms'
BOOK = 'The Treasury of David'
SECTIONS = {'expo': 'Exposition', 'expl': 'Explanatory Notes and Quaint Sayings',
            'hint': 'Hints to the Village Preacher', 'othe': 'Other Works'}


def clean(x):
    """录入本段内 HTML → 页面 HTML：只留 b / i / br，大写标签转小写，去 FONT/CENTER/锚点。"""
    x = re.sub(r'<img src="images/([a-z])\.gif"[^>]*>', lambda m: m.group(1).upper(), x, flags=re.I)   # 首字下沉图
    x = re.sub(r'<(/?)(b|strong)\b[^>]*>', r'<\1b>', x, flags=re.I)
    x = re.sub(r'<(/?)(i|em)\b[^>]*>', lambda m: '<' + m.group(1) + 'em>', x, flags=re.I)
    x = re.sub(r'<br\s*/?>', '<br>', x, flags=re.I)
    x = re.sub(r'<(?!/?(b|em|br)\b)[^>]+>', '', x)
    x = html.unescape(x).replace('&', '&amp;').replace('<b>', '\x01').replace('</b>', '\x02')
    x = x.replace('<em>', '\x03').replace('</em>', '\x04').replace('<br>', '\x05')
    x = x.replace('<', '&lt;').replace('>', '&gt;')
    x = x.replace('\x01', '<b>').replace('\x02', '</b>').replace('\x03', '<em>').replace('\x04', '</em>').replace('\x05', '<br>')
    x = re.sub(r'<em>(\s*)</em>|<b>(\s*)</b>', r'\1\2', x)
    x = re.sub(r'\s+', ' ', x).strip()
    return re.sub(r'(<br>\s*)+$', '', x).strip()


def paras(chunk):
    out = []
    for p in re.split(r'<p\b[^>]*>|</p>|<hr\b[^>]*>', chunk, flags=re.I):
        c = clean(p)
        if c:
            out.append(c)
    return out


def page_body(t):
    """→ (标题, [(区块 id 或 None, [段落])])"""
    t = re.sub(r'(?is)<(script|style)\b.*?</\1>', '', t)
    h1 = re.search(r'<h1>(.*?)</h1>', t, re.I | re.S)
    title = clean(h1.group(1))
    body = t[h1.end():]
    end = re.search(r'Collection administered by', body)
    body = body[:end.start()] if end else body
    # 去掉目录链接块（Exposition / Explanatory … 的页内跳转）
    body = re.sub(r'<A HREF="[^"]*#(expo|expl|hint|othe)">[^<]*</a>\s*(<BR>|<P>)?', '', body, flags=re.I)
    parts = re.split(r'<A NAME="(expo|expl|hint|othe)">(.*?)</A>', body, flags=re.I | re.S)
    blocks = [(None, paras(parts[0]))]
    for k in range(1, len(parts), 3):
        blocks.append((parts[k].lower(), [clean(parts[k + 1])], paras(parts[k + 2])))
    return title, blocks


def render(blocks):
    out = []
    plain = len(blocks) == 1            # 序言：没有分块，不套卷首说明样式
    for b in blocks:
        if b[0] is None:
            out += [f'<p>{p}</p>' if plain else f'<p class="td-head">{p}</p>' for p in b[1]]
            continue
        sid, head, ps = b
        out.append(f'<h2 class="td-sec" id="{sid}">{head[0]}</h2>')
        for p in ps:
            p = re.sub(r'^<b>((?:Verses?|Whole Psalm)[^<]*)</b>', r'<b class="td-v">\1</b>', p)
            out.append(f'<p>{p}</p>')
    return '\n\n'.join(out)


class BLBParser(HTMLParser):
    """BLB 第 119 篇页面正文 → [(kind, html)]，kind: sec / sub / p / hint{n} / quote / auth。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.buf, self.kind = [], None, None
        self.depth = 0          # hint-list 嵌套层数
        self.divs = []          # 每个打开的 div 是什么
        self.quote = False

    def flush(self):
        if self.buf is not None:
            x = clean(''.join(self.buf))
            if x:
                self.out.append((self.kind, x))
        self.buf = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'div':
            cls = a.get('class', '')
            self.divs.append(cls)
            if 'hint-list' in cls:
                self.depth += 1
            elif 'tod_authorRepos' in cls:
                self.flush(); self.buf, self.kind = [], 'auth'
        elif tag == 'h3':
            self.flush()
            hid = a.get('id', '')
            self.buf, self.kind = [], 'sec' if hid.startswith(('exposition', 'notes')) else 'sub'
        elif tag == 'blockquote':
            self.quote = True
        elif tag == 'p':
            if self.kind == 'auth' and self.buf is not None:
                return
            self.flush()
            self.buf, self.kind = [], 'quote' if self.quote else (f'hint{self.depth}' if self.depth else 'p')
        elif self.buf is not None:
            if tag in ('b', 'strong', 'i', 'em', 'br', 'small'):
                self.buf.append(f'<{tag}>' if tag != 'small' else '\x06')
            elif tag == 'a' and (a.get('href') or '').startswith('#fn'):
                self.buf.append('\x07')

    def handle_endtag(self, tag):
        if tag == 'div':
            cls = self.divs.pop() if self.divs else ''
            if 'hint-list' in cls:
                self.depth -= 1
            elif 'tod_authorRepos' in cls:
                self.flush()
        elif tag in ('h3', 'p'):
            if not (tag == 'p' and self.kind == 'auth'):
                self.flush()
        elif tag == 'blockquote':
            self.quote = False
        elif self.buf is not None:
            if tag in ('b', 'strong', 'i', 'em'):
                self.buf.append(f'</{tag}>')
            elif tag == 'small':
                self.buf.append('\x08')
            elif tag == 'a' and self.buf and self.buf[-1] == '\x07':
                self.buf.pop()

    def handle_data(self, d):
        if self.buf is not None:
            self.buf.append(html.escape(d, quote=False))


def blb_page(slug):
    f = BLB / ('ps119_00.html' if slug == '119' else 'ps119_{:03d}-{:03d}.html'.format(*map(int, slug[4:].split('-'))))
    t = re.sub(r'(?is)<(script|style)\b.*?</\1>', '', f.read_text(encoding='utf-8', errors='replace'))
    i = t.find('class="spurgeon_charles tod"')
    i = t.find('<hr', t.find('id="tod_nav"', i))
    j = t.find('<div id="bodyCol2"', i)
    ps = BLBParser()
    ps.feed(t[t.find('>', i) + 1:j])
    ps.flush()
    title = 'Psalm 119' if slug == '119' else 'Psalm 119:' + slug[4:].replace('-', '–')
    out, seen_sec = [], False
    for kind, x in ps.out:
        x = x.replace('\x07', '').replace('\x06', '<small>').replace('\x08', '</small>')
        x = re.sub(r'\{\s*(\d+)\s*\}', r'<sup>\1</sup>', x)
        if kind == 'sec':
            seen_sec = True
            out.append(f'<h2 class="td-sec">{x}</h2>')
        elif kind == 'sub':
            out.append(f'<h3 class="td-sub">{x}</h3>')
        elif kind == 'auth':
            out.append(f'<p class="td-auth">{x}</p>')
        elif kind == 'quote':
            out.append(f'<p class="td-quote">{x}</p>')
        elif kind.startswith('hint'):
            out.append(f'<p class="td-hint td-hint-{min(int(kind[4:]), 3)}">{x}</p>')
        else:
            if re.fullmatch(r'Psalm 119:[\d-]+', x):     # BLB 自加的经文链接行，原书没有
                continue
            x = re.sub(r'^<b>((?:Verses?|Whole)[^<]*)</b>', r'<b class="td-v">\1</b>', x)
            out.append(f'<p class="td-head">{x}</p>' if not seen_sec else f'<p>{x}</p>')
    return title, '\n\n'.join(out)


def restructure_119(pages):
    """BLB 的第 119 篇按节穿插（诠释 → 注释 → 提纲，逐节一轮），印本不是：每 8 节一组，先「EXPOSITION OF VERSES a TO b」
    （经文块 + 8 节诠释连排，不另起逐节小标题），再「NOTES ON VERSES a TO b」（8 节注释）；提纲全篇只一处，排在第 176 节
    注释之后，再接参考书目。照印本重排；署名段（td-auth）并回上一段段尾。套完改正表之后做（改正表按 BLB 原页定位）。"""
    def merge_auth(lst, blk):
        tag, attrs, inner = blk
        if 'td-auth' in attrs and lst and lst[-1][0] == 'p':
            t, a, i = lst[-1]
            lst[-1] = (t, a, i.rstrip() + ' ' + inner.strip())
        else:
            lst.append(blk)

    def html(lst):
        return '\n\n'.join(f'<{t}{a}>{i}</{t}>' for t, a, i in lst)

    hints, works = [], []
    for pg in pages:
        if not pg['slug'].startswith('119'):
            continue
        blocks = re.findall(r'<(p|h2|h3)([^>]*)>(.*?)</\1>', pg['html'], re.S)
        if pg['slug'] == '119':
            out = []
            for t, a, i in blocks:
                if t == 'h2' and i.startswith('NOTES RELATING'):
                    out.append(('h2', ' class="td-sec" id="expl"', i))
                else:
                    merge_auth(out, (t, a, i))
            pg['html'] = html(out)
            continue
        a0, b0 = pg['slug'][4:].split('-')
        expo, notes, cur = [], [], None
        for t, a, i in blocks:
            if t in ('h2', 'h3'):
                if i.startswith('EXPOSITION'):
                    cur = expo
                elif i.startswith(('EXPLANATORY NOTES', 'SPECIAL NOTES')):
                    cur = notes
                    if i.startswith('SPECIAL'):
                        notes.append(('h3', ' class="td-sub"', i.replace(' to ', ' TO ')))
                elif i.startswith('HINTS'):
                    cur = hints
                elif i.startswith('WORKS'):
                    cur = works
                else:
                    raise SystemExit(f'第 119 篇 {pg["slug"]}：未知小标题「{i}」')
                continue
            merge_auth(cur, (t, a, i))
        pg['html'] = html([('h2', ' class="td-sec" id="expo"', f'EXPOSITION OF VERSES {a0} TO {b0}')] + expo
                          + [('h2', ' class="td-sec" id="expl"', f'NOTES ON VERSES {a0} TO {b0}')] + notes)
    last = [pg for pg in pages if pg['slug'].startswith('119/')][-1]
    last['html'] += '\n\n' + html([('h2', ' class="td-sec" id="hint"', 'HINTS TO THE VILLAGE PREACHER')] + hints
                                   + [('h2', ' class="td-sec" id="othe"', 'WORKS UPON THE HUNDRED AND NINETEENTH PSALM')] + works)


FM = ROOT / 'spurgeon_raw' / 'psalms' / 'src' / 'frontmatter'
VOLS = {1: 1, 2: 27, 3: 53, 4: 79, 5: 104, 6: 119, 7: 125}       # 卷 → 首篇
VOL_SLUG = {v: 'preface' if v == 1 else f'vol{v}' for v in VOLS}
VOL_YEAR = {1: 1869, 2: 1870, 3: 1872, 4: 1874, 5: 1878, 6: 1882, 7: 1885}   # 各卷序言落款年（书名页年份是后印本的）
HE119 = 'אבגדהוזחטיכלמנסעפצקרשת'                                   # 119 篇二十二段的段首字母
ROMAN = {1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII'}


def title_page(v):
    """书名页：照原书版式逐行排（字号、分行据第 6 卷书名页影像，各卷相同）；下半各卷不同处据 frontmatter/titles.tsv。
    整页一块（td-fm），中文侧剔除。"""
    row = next(r for r in (l.split('\t') for l in (FM / 'titles.tsv').read_text(encoding='utf-8').splitlines()
                           if l and not l.startswith('#')) if r[0] == str(v))
    _, vol, rng, thousand, pub, year, rights = row
    ln = ['<p class="tp-the">THE</p>', '<p class="tp-title">TREASURY OF DAVID:</p>',
          '<p class="tp-tiny">CONTAINING</p>',
          '<p class="tp-sub">AN ORIGINAL EXPOSITION OF THE BOOK OF PSALMS;<br>'
          'A COLLECTION OF ILLUSTRATIVE EXTRACTS FROM THE WHOLE<br>RANGE OF LITERATURE;<br>'
          'A SERIES OF HOMILETICAL HINTS UPON ALMOST EVERY<br>VERSE;<br>'
          'AND LISTS OF WRITERS UPON EACH PSALM.</p>',
          '<p class="tp-tiny tp-by">BY</p>', '<p class="tp-author">C. H. SPURGEON.</p>',
          f'<p class="tp-vol">{vol}</p>', f'<p class="tp-range">{rng}</p>']
    if thousand:
        ln.append(f'<p class="tp-ital">{thousand}</p>')
    pub = pub.split('|')
    if pub[0] == 'London:':                     # Passmore & Alabaster：黑体字 London: + 小型大写社名 + 短线 + 年份
        ln += ['<p class="tp-black">London:</p>', f'<p class="tp-pub">{pub[1]}</p>', '<p class="tp-rule"></p>',
               f'<p class="tp-year">{year}</p>']
    else:                                       # Marshall Bros：社名疏排 + PUBLISHERS + 城市 + 短线
        ln += [f'<p class="tp-house">{pub[0].upper().replace("LIMITED", "<span>Limited</span>")}</p>',
               f'<p class="tp-tiny">{pub[1].upper()}</p>', f'<p class="tp-city">{pub[2].upper()}</p>',
               '<p class="tp-rule"></p>']
    if rights:
        ln.append(f'<p class="tp-ital">{rights}</p>')
    return ''.join(ln)


def fm_preface(v):
    """第 2–7 卷序言：OCR 底稿 ocr/base_vN.txt + 改正表 fixes.tsv（逐页读图核过，见 ledger.tsv）→ HTML 段落。"""
    t = (FM / 'ocr' / f'base_v{v}.txt').read_text(encoding='utf-8')
    for r in (l.split('\t') for l in (FM / 'fixes.tsv').read_text(encoding='utf-8').splitlines()
              if l and not l.startswith('#')):
        if r[0] != str(v):
            continue
        a, b = r[1].replace('\\n', '\n'), r[2].replace('\\n', '\n')
        if t.count(a) != 1:
            raise SystemExit(f'序言改正表：第 {v} 卷「{r[1][:40]}」命中 {t.count(a)} 次')
        t = t.replace(a, b)
    t = re.sub(r'\n*@@ v\d leaf \d+ ¶\n+', '\n\n', t)        # 页界另起新段
    t = re.sub(r'\n*@@ v\d leaf \d+\n+', '\n', t)            # 页界接段
    out = []
    for p in re.split(r'\n\s*\n', t.strip()):
        if p.startswith('<verse>') or p.startswith('<close>'):
            cls = 'td-poem' if p.startswith('<verse>') else 'td-close'
            x = '<br>'.join(s.strip() for s in p[7:].split('\n'))
        else:
            x = re.sub(r'(\w)-\n(\w)', r'\1\2', p).replace('\n', ' ')
            cls = None
        x = x.replace("'", '’').replace('“ ', '“').replace(' ”', '”')
        x = re.sub(r' +([;:?!])', r'\1', x)
        x = re.sub(r'<sc>(.*?)</sc>', r'<span class="td-sc">\1</span>', x)
        x = re.sub(r' {2,}', ' ', x).strip()
        if x == '<sig>':
            out.append('<p class="td-right td-sig">C. H. Spurgeon</p>')
        else:
            out.append(f'<p class="{cls}">{x}</p>' if cls else f'<p>{x}</p>')
    return '\n\n'.join(out)


# 书名页背面印刷所行：只第 1–2 卷（Marshall Brothers 印本）有；第 3 卷起所据印本书名页背面空白
VERSO = {1: 'Alabaster, Passmore &amp; Sons,<br>Printers,<br>London and Maidstone.',
         2: 'Alabaster, Passmore &amp; Sons,<br>Printers,<br>London and Maidstone.'}


def author_index(v):
    """卷首「INDEX OF AUTHORS QUOTED OR REFERRED TO.」：spurgeon_author_index.build(v)（OCR 底稿 + 逐叶读图改正表）。
    照印本双栏、悬挂缩进，字母组之间空一行；整块一段（td-fm），中文侧剔除。"""
    import spurgeon_author_index as AI
    out, prev = [], None
    for _, t in AI.build(v, check=False):
        g = re.sub(r'^[^A-Za-zÆæ]+', '', t)[:1].upper().replace('Æ', 'A')
        cls = ' class="ix-g"' if prev and g != prev else ''
        prev = g
        out.append(f'<p{cls}>{re.sub(r"&(?![a-z]+;)", "&amp;", t)}</p>')
    return ('<div class="td-fm"><h2 class="td-sec" id="index">Index of Authors</h2><div class="td-ix">'
            '<p class="ix-h">INDEX</p><p class="ix-sub">OF AUTHORS QUOTED OR REFERRED TO.</p><p class="tp-rule"></p>'
            f'<div class="ix-cols">{"".join(out)}</div></div></div>')


def vol_page(v, pref_html=None):
    verso = f'<div class="td-tp td-verso"><p class="tp-ital">{VERSO[v]}</p></div>' if v in VERSO else ''
    head = ('<div class="td-fm"><h2 class="td-sec" id="half">Half-title</h2>'
            '<div class="td-tp td-half"><p class="tp-half">THE TREASURY OF DAVID.</p></div>'
            f'<h2 class="td-sec" id="title">Title Page</h2><div class="td-tp">{title_page(v)}</div>{verso}'
            f'<h2 class="td-sec" id="pref">Preface</h2></div>')
    return dict(slug=VOL_SLUG[v], title=f'Preface to Volume {ROMAN[v]}',
                html=head + '\n\n' + (pref_html if pref_html is not None else fm_preface(v)) + '\n\n' + author_index(v))


def build_pages():
    """→ 各页（套完 manual_fixes / scan_fixes、未套印本版式）。spurgeon_print_format.py 以此为对齐底本。"""
    order = ['preface']
    for n in range(1, 151):
        v = next((v for v, s in VOLS.items() if s == n), None)
        if v and v != 1:
            order.append(VOL_SLUG[v])
        if n == 119:
            order += [s for s in PS119 if (BLB / ('ps119_00.html' if s == '119' else
                      'ps119_{:03d}-{:03d}.html'.format(*map(int, s[4:].split('-'))))).exists()]
        elif (SRC / f'ps{n:03d}.html').exists():
            order.append(str(n))
    pages = []
    for slug in order:
        if slug.startswith('119'):
            title, body = blb_page(slug)
            pages.append(dict(slug=slug, title=title, html=body))
            continue
        if slug.startswith('vol'):
            pages.append(vol_page(int(slug[3:])))
            continue
        f = SRC / ('pref.html' if slug == 'preface' else f'ps{int(slug):03d}.html')
        title, blocks = page_body(f.read_text(encoding='utf-8', errors='replace'))
        pages.append(vol_page(1, render(blocks)) if slug == 'preface' else dict(slug=slug, title=title, html=render(blocks)))
    def apply_tsv(tsv, keep):
        f = ROOT / 'spurgeon_raw' / 'psalms' / tsv
        fixes = [l.split('\t') for l in f.read_text(encoding='utf-8').splitlines()
                 if l and not l.startswith('#')] if f.exists() else []
        for r in fixes:
            if not keep(r[0]):
                continue
            old, new = (x.replace('\\n', '\n') for x in r[1:3])   # 跨段的条目用字面 \n 表示换行
            pg = next(p for p in pages if p['slug'] == r[0])
            if pg['html'].count(old) != 1:
                raise SystemExit(f'{tsv}：第 {r[0]} 篇「{old}」命中 {pg["html"].count(old)} 次')
            pg['html'] = pg['html'].replace(old, new)

    for tsv in ('manual_fixes.tsv', 'scan_fixes.tsv'):     # 补字表在前；两证人比对改正表（spurgeon_scan_fix.py write）在后
        apply_tsv(tsv, lambda s: True)
    # 缺文补入表最后：Archive 录入本整段缺、BLB 与印本都有的段（12-10 查出 43 篇 457 段），锚在前一段之后；
    # 第 119 篇的条目按重排后的页面定位（印本分组、提纲集中在末组），所以放在 restructure_119 之后套
    apply_tsv('gap_fills.tsv', lambda s: not s.startswith('119'))
    restructure_119(pages)
    apply_tsv('gap_fills.tsv', lambda s: s.startswith('119'))
    # 第 119 篇的两证人逐词改正（scan_fixes.tsv 不含 119），按重排、补缺之后的页面定位
    apply_tsv('scan_fixes_119.tsv', lambda s: s.startswith('119'))
    return pages


def print_fixes(pages):
    """en_print_fixes.tsv：套完印本版式表后，版式表没对上印本的地方（经文块分组、经文块切进句中、诗行）手工照印本改。
    <篇>\\t<原文>\\t<改作>\\t<依据>（\\n 表换行）；原文须恰出现一次，否则停（版式表重生成过，要重核）。"""
    f = ROOT / 'spurgeon_raw' / 'psalms' / 'en_print_fixes.tsv'
    if not f.exists():
        return
    for ln in f.read_text(encoding='utf-8').splitlines():
        if not ln.strip() or ln.startswith('#'):
            continue
        s, old, new = (x.replace('\\n', '\n') for x in ln.split('\t')[:3])
        pg = next(p for p in pages if p['slug'] == s)
        if pg['html'].count(old) != 1:
            raise SystemExit(f'en_print_fixes.tsv：第 {s} 篇「{old[:40]}」命中 {pg["html"].count(old)} 次')
        pg['html'] = pg['html'].replace(old, new)


def main():
    import spurgeon_print_format as PF
    stamp = datetime.now().strftime('%Y-%m-%d %H:%M')
    OUT.mkdir(parents=True, exist_ok=True)
    pages = build_pages()
    for p in pages:                                        # 印本版式（print_fmt/<篇>.json）最后套
        p['print_title'] = None
        if p['slug'].isdigit() or p['slug'].startswith('119'):
            p['print_title'] = f'PSALM {PF.roman(int(p["slug"][:3] if p["slug"].startswith("119") else p["slug"]))}.'
            p['html'] = PF.apply_saved(p['slug'], p['html'])
    print_fixes(pages)
    for i, p in enumerate(pages):
        dst = OUT / f'{p["slug"]}.md'
        dst.parent.mkdir(parents=True, exist_ok=True)
        old = dst.read_text(encoding='utf-8') if dst.exists() else ''
        m = re.search(r'^date: (.+)$', old, re.M)
        zh = re.search(r'^zh_url: .+$', old, re.M)      # 中文发布脚本补的，重跑英文时留着
        fm = ['---', 'layout: spurgeon-psalms-chapter', 'book_id: psalms', f'book_name: "{BOOK}"',
              f'title: "{p["title"]}"', f'date: {m.group(1) if m else stamp}']
        if p.get('print_title'):
            fm.append(f'print_title: "{p["print_title"]}"')
        if i:
            fm += [f'prev_url: "{BASE}/{pages[i-1]["slug"]}/"', f'prev_label: "{pages[i-1]["title"]}"']
        if i + 1 < len(pages):
            fm += [f'next_url: "{BASE}/{pages[i+1]["slug"]}/"', f'next_label: "{pages[i+1]["title"]}"']
        if zh:
            fm.append(zh.group(0))
        fm.append('---')
        dst.write_text('\n'.join(fm) + '\n\n' + p['html'] + '\n', encoding='utf-8')
    have = {p['slug'] for p in pages}
    ends = {v: (VOLS[v + 1] - 1 if v < 7 else 150) for v in VOLS}
    vols = ''
    for v in VOLS:                                        # 目录照原书分卷：卷首（书名页、序、作者索引）+ 本卷各篇
        nums = ''.join(f'  <li><a href="{{{{ site.baseurl }}}}{BASE}/{n}/">{n}</a></li>\n'
                       for n in range(VOLS[v], ends[v] + 1) if str(n) in have)
        cnt = sum(1 for n in range(VOLS[v], ends[v] + 1) if str(n) in have)
        cols = cnt if v == 6 else -(-cnt // 2)            # 每卷排两行、两行格数齐（第 6 卷篇少，一行）
        vols += (f'<section class="td-vol">\n<div class="td-vol-head">\n'
                 f'<h2 class="td-vol-no">Vol. {ROMAN[v]}</h2>\n'
                 f'<span class="td-vol-range">Psalms {VOLS[v]}–{ends[v]} · {VOL_YEAR[v]}</span>\n'
                 f'<span class="td-vol-front"><a href="{{{{ site.baseurl }}}}{BASE}/{VOL_SLUG[v]}/" title="Title page, Preface, Index of Authors">Front Matter</a></span>\n'
                 f'</div>\n<ul class="td-toc td-nums" style="--cols: {cols}">\n{nums}</ul>\n')
        if v == 6:                                        # 119 篇每八节一页，段首希伯来字母
            secs = [p['slug'] for p in pages if p['slug'].startswith('119/')]
            vols += ('<h3 class="td-sub">Psalm 119, by sections of eight verses</h3>\n<ul class="td-toc td-secs" style="--cols: 11">\n'
                     + ''.join(f'  <li><a href="{{{{ site.baseurl }}}}{BASE}/{s}/"><span class="td-he">{HE119[i]}</span>{s[4:]}</a></li>\n'
                               for i, s in enumerate(secs)) + '</ul>\n')
        vols += '</section>\n'
    missing = [n for n in range(1, 151) if str(n) not in have]
    zh = re.search(r'^zh_url: .+\n', (OUT / 'index.html').read_text(encoding='utf-8'), re.M) if (OUT / 'index.html').exists() else None
    (OUT / 'index.html').write_text(f'''---
layout: spurgeon-psalms-book
book_id: psalms
book_name: "{BOOK}"
author: "Charles Haddon Spurgeon (1834–1892)"
edition: "Seven volumes, London, 1869–1885"
subtitle: "An Original Exposition of the Book of Psalms; a Collection of Illustrative Extracts from the Whole Range of Literature; a Series of Homiletical Hints upon Almost Every Verse; and Lists of Writers upon Each Psalm"
title: "Spurgeon, {BOOK}"
{zh.group(0) if zh else ""}---

<div class="td-vols">
{vols}</div>

<div class="td-note">
<p><b>About this text.</b> The text is the transcription of <i>The Treasury of David</i> made for The Spurgeon Archive
(archive.spurgeon.org, now administered by Midwestern Baptist Theological Seminary).
Each psalm has Spurgeon’s own Exposition, the Explanatory Notes and Quaint Sayings he collected from earlier writers,
and his Hints to the Village Preacher.{" Not yet added: Psalm " + ", ".join(map(str, missing)) + "." if missing else ""}
Hebrew words in that transcription are encoded in a Latin-letter font (e.g. “hwq” for קוה) and are reproduced as found.</p>
<p class="td-note-zh"><b>文本说明。</b>正文据 Spurgeon Archive（司布真文献库，现由中西部浸信会神学院维护）的人工录入本。
每篇含司布真本人的讲解、他汇集的历代注释与古人语录、给乡村传道人的讲章提示。{"尚未收入：第 " + "、".join(map(str, missing)) + " 篇。" if missing else ""}
录入本里的希伯来文是按字体编码的拉丁字母（如 “hwq” 即 קוה），暂照录未改。</p>
<p><b>Supplied from the printed edition.</b> The transcription has been collated with scans of the nineteenth-century
printed volumes and set out after their layout. Matter missing from the transcription has been supplied from the print:
the half-title of each volume, the printer’s imprint on the back of the title page (Vols. I–II),
the “Index of Authors Quoted or Referred To” that follows each Preface (each entry checked against the page image, the
printed punctuation kept as it stands), and the Exposition of
<a href="{{{{ site.baseurl }}}}/spurgeon/psalms/110/">Psalm 110, verse 1</a> (three paragraphs, Vol. V, pp. 185–186),
which the transcription omits. None of the seven volumes has a dedication.</p>
<p class="td-note-zh"><b>据印本补入。</b>录入本已对照十九世纪原印本扫描件校过，版式也照印本排。录入本缺漏、据印本补上的有：
各卷半书名页；第 1–2 卷书名页背面的印刷所行；各卷序言后的「作者索引」（Index of Authors Quoted or Referred To，逐条对页图核过，
印本标点照录）；<a href="{{{{ site.baseurl }}}}/spurgeon/psalms/110/">第 110 篇第 1 节的讲解</a>（三段，第 5 卷第 185–186 页，录入本整段漏掉）。
原书七卷均无献词。</p>
</div>
''', encoding='utf-8')
    print(len(pages), 'pages; missing', missing)


if __name__ == '__main__':
    main()
