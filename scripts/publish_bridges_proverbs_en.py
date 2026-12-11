#!/usr/bin/env python3
"""布里奇斯《箴言释义》英文版：bridges_raw/proverbs/en_src/*.htm → bridges/proverbs/en/

    bridges_raw/proverbs/en_src/fetch.sh            # 先抓录入本（每页间隔 1 秒）
    python3 scripts/publish_bridges_proverbs_en.py

底本：sg-audiotreasures.org/e-proverbs 的网页录入本——据 Banner of Truth 1987 年印本（ISBN 0 85151 088 4）
从头录入，逐单元一页（571 页），保留原书脚注（站方一律用 † 标）。选它而不用 Monergism 2021 电子版：
  - 本站中文（RTF 2023 中译）所据的就是这个较长的版本——22:1 Sir M. Hale 的引语、「But though it be true,
    that reputation…」一段、22:2「手和脚……头」等，Monergism 本与 archive.org 上美国 Carter 1847/1850/1865
    三版都没有；
  - Monergism 本删了脚注、文末声明版权禁止转载。
站方在录入本上加的东西，这里去掉：
  - 经文段里 e-Sword 带进来的 KJV 旁注「{loving...: or, favour is better than, etc}」与分段号「¶」；
  - 红色 †（链到「新约引用此节」页）；
  - 脚注弹层里横线以下补的经文全文、方括号编者说明——只留「Footnote:」下面的原书注文；
  - 原书只给出处的脚注，站方已改成正文里的括注「(Genesis 11:4.)」，照录。
版式沿用《传道书释义》英文页（bridges-psalm119-chapter 的 .ec-print，照 Carter 版印本）：经文段斜体连排、
节号正体带句点；正文首词小型大写；脚注编号每章从 1 起，排在章末。一章一页，前言、结语各一页；主题索引不收。
"""
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'bridges_raw' / 'proverbs' / 'en_src'
OUT = ROOT / 'bridges' / 'proverbs' / 'en'
BASE = '/bridges/proverbs/en'
ZH = '/bridges/proverbs'
BOOK = 'Bridges on Proverbs'
IMG_BASE = '/img/bridges/proverbs'   # 录入本里的希腊文、希伯来文图片（en_src/footnotes/ → img/bridges/proverbs/）
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI',
         'XVII', 'XVIII', 'XIX', 'XX', 'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII', 'XXVIII', 'XXIX', 'XXX', 'XXXI']
LAST_VERSE = {}   # 章 → 末节，由页面文件名推出

# 录入站在正文里给古词加的方括号释义（want [lack]、let [obstacle] 等）与给拉丁诗句补的英译，原书没有
GLOSSES = [r'\s*\[(?:lack|lack of fear|obstacle|displeasing|it is|previous verse|would have)\]',
           r'^\s*\[“Nor does the evening bear <em>moan around</em> the flock\.”\]\s*$']
# 录入站自加的脚注（原书此处无注）——按注文里的这些字样认出，整条不出
EDITORIAL_DROP = ['No reference or footnote is given here in the book',            # 11 章，疑暗引王上 13 章
                  'It is not known if this quote is from a hymn']                    # 29 章，疑暗引彼后 2:3
# 原书注文后面附的录入站说明，剥掉；10 章那条原书是「见某页某注」的互见，录入站改写成了操作说明
EDITORIAL_STRIP = [(r'\s*<em>\(E-compiler\'s note:.*?\)</em>', ''),                    # 28 章
                   (r'<br>\(note; In this footnote Mr\. Bridges.*$', ''),                # 8 章
                   (r'^\[At this place in the book, the reader is referred to another footnote found on page 11\..*?\]\s*',
                    'See p. 11, note. ')]                                             # 10 章，格式照 Carter 版「See n. 9, p. 9.」
FIXES = ROOT / 'bridges_raw' / 'proverbs' / 'en_fixes.tsv'   # 勘误表逐条处理记录；「退回」行在这里执行


def load_fixes():
    import csv
    return list(csv.DictReader(open(FIXES, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))


DIV = re.compile(r'<div style="text-align:(\w+)"(?: class="(\w)")?>(.*?)</div>', re.S)


def inline(frag, fn=None):
    """录入本的行内标记 → 本站 HTML。fn(N) 返回脚注角标 HTML（N 是页内锚点号）。"""
    s = re.sub(r'<a name="[^"]*">\s*</a>', '', frag, flags=re.I)
    s = re.sub(r'<a href="other_comm/[^"]*">.*?</a>', '', s, flags=re.S)                  # 红 †：新约引用
    s = re.sub(r'<redtext1>.*?</redtext1>', '', s, flags=re.S)
    s = re.sub(r'<a href="(?:\w+refs\.htm)?#(\w+)">\s*<daggertext>&dagger;</daggertext>\s*</a>',
               lambda m: f'\x00FN{m.group(1)}\x00', s)
    s = re.sub(r'<daggertext>.*?</daggertext>', '', s, flags=re.S)
    s = re.sub(r'<a href="[^"]*">(.*?)</a>', r'\1', s, flags=re.S)                         # 行内出处、跨页链接
    s = re.sub(r'<(expositioni|provtexti)>(.*?)</\1>', lambda m: f'\x00I\x00{m.group(2)}\x00/I\x00', s, flags=re.S)
    s = re.sub(r'<exposition1>(.*?)</exposition1>', lambda m: f'\x00SC\x00{m.group(1)}\x00/SC\x00', s, flags=re.S)
    # 希腊文、希伯来文录入本做成了图片（footnotes/*.png），图片拷到本站，原位引用
    s = re.sub(r'<img[^>]*?src="([^"]+)"[^>]*>', lambda m: f'\x00IMG{m.group(1)}\x00', s, flags=re.I)
    s = re.sub(r'<[^>]+>', '', s)
    s = html.unescape(s).replace('\xa0', ' ')
    s = html.escape(s, quote=False)
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'\s*—\s*', '—', s)
    # 小型大写：「B」+「UT」→ <span class="ec-sc">But</span>
    s = re.sub(r'([A-Z]?)\x00SC\x00\s*([^\x00]*?)\s*\x00/SC\x00',
               lambda m: f'<span class="ec-sc">{m.group(1)}{m.group(2).lower()}</span>', s)
    s = re.sub(r'\x00I\x00\s*\x00/I\x00', '', s)
    s = s.replace('\x00I\x00', '<em>').replace('\x00/I\x00', '</em>')
    s = re.sub(r'\s+(</em>)', r'\1 ', s)
    s = re.sub(r'(<em>)\s+', r' \1', s)
    s = re.sub(r'\x00IMG([^\x00]+)\x00', lambda m: f'<img class="bg-glyph" src="{{{{ site.baseurl }}}}{IMG_BASE}/{Path(m.group(1)).name}" alt="">', s)
    if fn:
        s = re.sub(r'\s*\x00FN(\w+)\x00', lambda m: fn(m.group(1)), s)
    s = re.sub(r'\x00FN\w+\x00', '', s)
    s = re.sub(r'(?<=[^\s.]) +([,.;:?!)])', r'\1', s)   # 标点前的空格；「. . . .」这种省略点之间的空格不动
    for pat in GLOSSES:
        s = re.sub(pat, '', s)
    return re.sub(r'\s+', ' ', s).strip()


def footnotes(page):
    """页内锚点号 → 原书注文（只取「Footnote:」到 80% 横线之间）。"""
    out = {}
    for m in re.finditer(r'<a NAME="(\w+)"></a>(.*?)(?=<a NAME="\w+"></a>|\Z)', page, re.S):
        blk = m.group(2)
        if 'Footnote:' not in blk:
            # 原书只给出处的脚注，录入站做成弹层时只列各条经文（<expositionbu> 标题 + 全文），没有「Footnote:」字样：
            # 取各条标题作注文。录入站自己的「E-compiler's footnote」不收。
            if 'E-compiler' in blk:
                continue
            heads = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', h))).strip().rstrip('.')
                     for h in re.findall(r'<(expositionbu|expositionb)>(.*?)</\1>', blk, re.S) for h in [h[1]]]
            heads = [h for h in heads if h]
            if heads:                      # 10:25「Rock of Ages, Isaiah 26:4.」标题用的是 <expositionb>
                out[m.group(1)] = '. '.join(heads) + '.'
            else:                          # 18:24 整条注是 Young 的四行诗，没有标题：逐行照录
                lines = [inline(d.group(3)) for d in DIV.finditer(blk)]
                lines = [x for x in lines if x and x != '&nbsp;']
                if lines:
                    out[m.group(1)] = '<br>'.join(lines)
            continue
        body = blk.split('Footnote:', 1)[1]
        body = re.split(r'<hr style="width:80%">|</td>', body, maxsplit=1)[0]
        paras = [inline(d.group(3)) for d in DIV.finditer(body)]
        paras = [p for p in paras if p and not re.fullmatch(r'</?\w+>|', p)]
        txt = '<br>'.join(paras)
        if any(k in txt for k in EDITORIAL_DROP):
            continue                       # 整条是录入站的说明，原书此处无注：注文与角标都不出
        for pat, rep in EDITORIAL_STRIP:
            txt = re.sub(pat, rep, txt, flags=re.S)
        out[m.group(1)] = txt.strip()
    return out


def load_marg():
    """布里奇斯插在经文标题里的旁注异读（原书「(bowels, Marg.)」），据 Carter 1850 版逐条录（en_marg.tsv）。"""
    rows = {}
    for line in open(MARG, encoding='utf-8').read().split('\n')[1:]:
        if line.strip():
            c, v, anchor, note = line.split('\t')
            rows.setdefault((int(c), int(v)), []).append((anchor, note))
    return rows


MARG = ROOT / 'bridges_raw' / 'proverbs' / 'en_marg.tsv'
MARG_ROWS = None


def scripture(div, fn=None, chapter=None):
    """经文段：按 <provtextb>N.</provtextb> 拆节；去 e-Sword 旁注 {…} 与 ¶；按 en_marg.tsv 插回布里奇斯的旁注异读。
    录入站把大部分布里奇斯旁注改成了 e-Sword 的花括号挪到句末（与 e-Sword 自带的钦定本旁注混在一起），
    花括号一律去掉，但里面原书脚注的 † 留下，挂到该节旁注上（11:1「a perfect stone,¹² Marg.」等）。"""
    global MARG_ROWS
    if MARG_ROWS is None:
        MARG_ROWS = load_marg()
    s = div.replace('&para;', '').replace('†', '')   # 原书脚注的 †（daggertext 里的 &dagger;）留给 inline 转角标
    s = re.sub(r'<a name="[^"]*">\s*</a>', '', s, flags=re.I)   # 19:27 节号标签里夹着索引锚点
    parts = re.split(r'<provtextb>(?:\s|&nbsp;)*(\d+)\.(?:\s|&nbsp;)*</provtextb>', s)   # 11:25 节号前是 &nbsp;
    out = []
    for n, body in zip(parts[1::2], parts[2::2]):
        daggers = []

        def brace(m):
            if re.search(r'margin', m.group(0)):          # 25:23 录入站已写明是布里奇斯的 margin 异读：改回圆括号照录（脚注随之）
                return '(' + m.group(0).strip('{}') + ')'
            daggers.extend(re.findall(r'<a href="#\w+">\s*<daggertext>&dagger;</daggertext>\s*</a>', m.group(0)))
            return ''
        body = re.sub(r'\{[^{}]*?(?:\}\.?|$)', brace, body, flags=re.S)   # 24:13 有一条缺收尾括号
        txt = inline(body, fn)
        txt = txt.replace('(Diviniation,', '(Divination,')   # 16:10 录入错，原书 Divination
        # 录入站保留下来的布里奇斯旁注写作「, margin)」「marg.)」，统一成原书的「, Marg.)」（注号挪到逗号后，同原书 11:1 等）
        txt = re.sub(r',?\s*(<sup class="bg-fn">.*?</sup>)?\s*,?\s*marg(?:in)?\.?\s*(<sup class="bg-fn">.*?</sup>)?\s*\)',
                     lambda m: ',' + (m.group(1) or '') + (m.group(2) or '') + ' Marg.)', txt, flags=re.I)
        rows = MARG_ROWS.get((chapter, int(n)), []) if chapter else []
        for k, (anchor, note) in enumerate(rows):
            plain = re.sub(r'<[^>]+>', '', txt).lower()
            if f'({note.lower()}' in plain:
                continue                                  # 录入站已保留（22:4、22:8、16:10）
            pat = r'(?:\s|<[^>]+>)+'.join(re.escape(w) for w in anchor.split())
            m = list(re.finditer(pat + r'(?:</em>)?', txt))
            assert len(m) >= 1, f'旁注定位不到：{chapter}:{n}「{anchor}」'
            sup = ''
            if daggers and fn:
                d = re.search(r'#(\w+)', daggers.pop(0)).group(1)
                sup = fn(d)
            ins = f' ({note},{sup} Marg.)'
            txt = txt[:m[0].end()] + ins + txt[m[0].end():]
        if daggers and fn:                                # 有脚注却没有对应旁注：角标挂在节末，注文不丢
            txt += ''.join(fn(re.search(r'#(\w+)', d).group(1)) for d in daggers)
        out.append(f'<span class="ec-vn" id="v{n}">{n}.</span> {txt}')
    return out


def parse(path, fn, chapter=None):
    page = open(path, encoding='utf-8', errors='ignore').read()
    a = page.find('the 4th row (below)')
    if a < 0:
        a = page.find('end 2nd Row')   # 结语页没有第 4 行的起始注释
    b = page.find('ends the 4th row')
    main = page[a:b]
    verses, paras = [], []
    poem = []

    def flush():
        if poem:
            paras.append('<p class="ec-poem">' + '<br>'.join(poem) + '</p>')
            poem.clear()
    for d in DIV.finditer(main):
        align, cls, inner = d.groups()
        if '<provtextb>' in inner:
            flush()
            verses += scripture(inner, fn, chapter)
            continue
        if '<chaptertitle' in inner or '<hr' in inner:
            continue
        t = inline(inner, fn)
        if not t:
            flush()
            continue
        if align == 'center':
            poem.append(t)
        else:
            flush()
            paras.append(f'<p>{t}</p>')
    flush()
    return verses, paras, footnotes(page)


def unit_files():
    files = {}
    for p in SRC.glob('chapter_*.htm'):
        m = re.fullmatch(r'chapter_(\d+)_(\d+)(?:-(\d+))?\.htm', p.name)
        if not m:
            continue
        c, v1, v2 = int(m.group(1)), int(m.group(2)), int(m.group(3) or m.group(2))
        files.setdefault(c, []).append((v1, v2, p))
        LAST_VERSE[c] = max(LAST_VERSE.get(c, 0), v2)
    out = {}
    for c, v in files.items():
        # 录入站目录里留着个别废弃页（chapter_19_28.htm 与正式的 19_28-29 重复，没有页面链接它）：同一起始节只取节号范围最大的
        best = {}
        for v1, v2, p in v:
            if v1 not in best or v2 > best[v1][1]:
                best[v1] = (v1, v2, p)
        out[c] = sorted(best.values())
    return out


def front(fm):
    return '---\n' + '\n'.join(fm) + '\n---\n\n'


def main():
    stamp = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    img_dir = ROOT / IMG_BASE.lstrip('/')
    img_dir.mkdir(parents=True, exist_ok=True)
    # 录入本图片是青底（#99FFFF / #00FFFF），贴在毛玻璃卡片上一块亮青；转成透明底、字色同正文（#1b1a18）。
    # 卡片有 backdrop-filter，CSS 的 mix-blend-mode 叠不到背景上，只能改图。
    for png in (SRC / 'footnotes').glob('*.png'):
        subprocess.run(['magick', str(png), '-alpha', 'off', '-colorspace', 'Gray', '-level', '0%,72%',
                        '(', '+clone', '-negate', ')', '-compose', 'CopyOpacity', '-composite',
                        '-fill', '#1b1a18', '-colorize', '100', str(img_dir / png.name)], check=True)
    chapters = unit_files()
    fixes = load_fixes()
    order = ['preface'] + list(range(1, 32)) + ['conclusion']
    label = lambda k: 'Preface' if k == 'preface' else 'Conclusion' if k == 'conclusion' else f'Chapter {ROMAN[k]}'
    for i, k in enumerate(order):
        notes = []

        def fn(local, notes=notes, store={}):
            key = (cur_page[0], local)
            if key not in store:
                txt = cur_notes[0].get(local)
                if txt is None:
                    return ''
                notes.append(txt)
                store[key] = len(notes)
            n = store[key]
            return f'<sup class="bg-fn"><a href="#fn-{n}" id="fnref-{n}">{n}</a></sup>'
        cur_page, cur_notes = [None], [{}]
        body = []
        if isinstance(k, int):
            for v1, v2, p in chapters[k]:
                page = open(p, encoding='utf-8', errors='ignore').read()
                cur_page[0], cur_notes[0] = p.name, footnotes(page)
                verses, paras, _ = parse(p, fn, k)
                body.append(f'<p class="ec-verse">{" ".join(verses)}</p>')
                body += paras
        else:
            src = SRC / f'{k}.htm'
            if not src.exists():
                continue
            refs = SRC / f'{k}refs.htm'
            page = open(src, encoding='utf-8', errors='ignore').read()
            cur_page[0] = src.name
            cur_notes[0] = footnotes(page + (open(refs, encoding='utf-8', errors='ignore').read() if refs.exists() else ''))
            _, paras, _ = parse(src, fn)
            body += paras
        if notes:
            body.append('<div class="bg-notes">\n' + '\n'.join(
                f'<p id="fn-{n}"><a class="bg-back" href="#fnref-{n}">{n}</a>{t}</p>' for n, t in enumerate(notes, 1)) + '\n</div>')
        slug = str(k)
        fm = ['layout: bridges-psalm119-chapter', 'book_id: proverbs', f'book_name: "{BOOK}"', f'book_url: "{BASE}/"',
              f'title: "{label(k)}"']
        if isinstance(k, int):
            fm += [f'subtitle: "Proverbs {k}:1–{LAST_VERSE[k]}"', f'chapter: {k}']
        fm += [f'date: {stamp}', f'zh_url: "{ZH}/{"summary" if k == "conclusion" else k}/"']
        if i > 0:
            fm += [f'prev_url: "{BASE}/{order[i-1]}/"', f'prev_label: "{label(order[i-1])}"']
        if i < len(order) - 1:
            fm += [f'next_url: "{BASE}/{order[i+1]}/"', f'next_label: "{label(order[i+1])}"']
        text = '\n\n'.join(body)
        for r in fixes:
            if r['处理'] == '退回' and r['文件'] == slug:
                if r['录入本'].startswith('re:'):          # 含注号的条目按正则匹配，注号随全章编号变动
                    text, n = re.subn(r['录入本'][3:], r['原书'], text)
                else:
                    n = text.count(r['录入本'])
                    text = text.replace(r['录入本'], r['原书'])
                assert n == 1, f"{r['编号']}: 命中 {n} 次"
        old = OUT / f'{slug}.md'
        if old.exists():   # 已有文件的时间不改
            m = re.search(r'^date: (.+)$', old.read_text(encoding='utf-8'), re.M)
            if m:
                fm = [x if not x.startswith('date: ') else f'date: {m.group(1)}' for x in fm]
        old.write_text(front(fm) + text + '\n', encoding='utf-8')
    toc = ''.join(
        f'  <li><a href="{{{{ site.baseurl }}}}{BASE}/{k}/">'
        + (f'<span class="bg-no">Chapter {ROMAN[k]}</span>Verses 1–{LAST_VERSE[k]}' if isinstance(k, int) else label(k))
        + '</a></li>\n' for k in order if isinstance(k, int) or (SRC / f'{k}.htm').exists())
    (OUT / 'index.html').write_text(front([
        'layout: bridges-psalm119-book', 'book_id: proverbs', 'book_name: "An Exposition of the Book of Proverbs"',
        'author: "Charles Bridges (1794–1869)"', 'edition: "London: Seeley; revised text, as reprinted in facsimile by the Banner of Truth Trust (1987)"',
        'title: "Bridges on Proverbs"', f'zh_url: "{ZH}/"']) + f'<ul class="bg-toc">\n{toc}</ul>\n' + notes_html(fixes), encoding='utf-8')


def notes_html(fixes):
    """英文版首页的文本说明与校勘记录（据 en_fixes.tsv 生成）。"""
    def cell(t):
        if t.startswith('re:'):
            t = re.sub(r'<sup.*', '', t[3:]).replace('\\', '') + ' + 注号'
        t = re.sub(r'<[^>]+>', '', t).strip()
        return html.escape(t.lstrip('>').strip()) or '—'

    def where(f):
        if f in ('', '—'):
            return '—'
        lab = 'Preface' if f == 'preface' else 'Conclusion' if f == 'conclusion' else f'Ch. {f}'
        return f'<a href="{{{{ site.baseurl }}}}{BASE}/{f}/">{lab}</a>'
    groups = [('退回', '退回原书', '录入站改动、本站照原书恢复的'),
              ('保留', '保留录入站的改正', '原书排印错，录入站改得对的'),
              ('未改', '勘误表列出、录入本其实未改的', '照录入本，即原书原样'),
              ('未定位', '未能定位的', '勘误表只给页码行数，录入本中无从确定是哪一处，照录入本')]
    out = []
    for key, title, sub in groups:
        rs = [r for r in fixes if r['处理'] == key]
        rows = ''.join(f'<tr><td style="white-space:nowrap">{r["编号"]}</td><td>{where(r["文件"])}</td><td>{cell(r["录入本"])}</td>'
                       f'<td>{cell(r["原书"])}</td><td>{html.escape(r["说明"])}</td></tr>\n' for r in rs)
        out.append(f'<details class="bg-ed"><summary>{title}（{len(rs)} 条）——{sub}</summary>\n'
                   f'<table><tr><th>编号</th><th>位置</th><th>录入本</th><th>原书</th><th>说明</th></tr>\n{rows}</table></details>\n')
    n_back = sum(r['处理'] == '退回' for r in fixes)
    return f'''<div class="bg-note">
<p><b>About this text.</b> The text is that of Bridges’ revised edition (London), as reprinted in facsimile by the Banner of Truth Trust
(1987, ISBN 0 85151 088 4), following the web transcription at sg-audiotreasures.org. The editorial changes that transcription made —
added glosses and notes, “corrected” references, punctuation brought into line with modern usage — have been checked one by one against
its own list of corrections and undone where the printed book is not plainly in error ({n_back} places). The record is given below, in Chinese.</p>

<p><b>底本。</b>正文据 sg-audiotreasures.org 的网页录入本（“Bridges on Proverbs”），该录入本据 Banner of Truth Trust 1987 年印本
（ISBN 0 85151 088 4）从头录入，逐单元一页，保留原书脚注。Banner 本是照 19 世纪伦敦版照相影印的——录入站勘误表引用的页码
前言用罗马数字（Preface page iii、vii）、书末主题索引在第 635 页，都是原版的版面。</p>

<p><b>为什么说它忠实于古书。</b>布里奇斯此书 1846 年初版于伦敦，作者后来修订增补。本站中文（改革宗翻译社 2023 年中译）所据
就是修订本，比较早的文本多出不少段落（如 22:1 所引 Sir M. Hale 的话与「But though it be true, that reputation…」一段、22:2 论手足与头的一段）。
这些段落：① Google Books 所藏 1850 年本（id hrA-AAAAcAAJ）里已经有；② archive.org 上纽约 Robert Carter 1847、1850、1865 三版
都没有——Carter 版是照早期文本翻印、此后没有跟进作者的修订；Monergism 2021 年电子版录的是 Carter 这一系，且删了脚注、声明版权禁止转载，不用。
所以较长的文本是作者本人的修订本，不是后人增补。</p>

<p><b>录入站加入、本站去掉的内容。</b></p>
<ul>
<li>经文标题里 e-Sword 带进来的钦定本旁注「{{…: Heb. …}}」、分段号「¶」，红色 †（链到「新约引用此节」页）；布里奇斯自己写在经文里的旁注异读（如 22:4「(the reward of, margin)」）照录。</li>
<li>脚注弹层里横线以下补的经文全文。</li>
<li>录入站自加的两条脚注（原书此处无注）：11 章疑暗引王上 13 章的一条，29 章疑暗引彼后 2:3 的一条——注文与角标都不出。</li>
<li>附在原书注文后的录入站说明两处：8 章「(note; In this footnote Mr. Bridges is referring…)」，28 章「(E-compiler’s note: …)」。</li>
<li>10 章一条注，原书是「见第 11 页某注」的互见，录入站改写成了网页操作说明；本站换回互见写法「See p. 11, note.」（格式照 Carter 版同一条注「See n. 9, p. 9.」）。</li>
<li>正文里给古词加的方括号释义：want [lack]、let [obstacle]、displeasure [displeasing]、fearlessness [lack of fear]、because [it is]、[previous verse]、should have [would have]；28 章给贺拉斯诗句补的英译。</li>
<li>录入站目录里一个与正式页重复的废弃页（chapter_19_28.htm）。</li>
</ul>

<p><b>布里奇斯的旁注异读。</b>原书经文标题里，布里奇斯在一些字词后面插注钦定本的旁注异读，如 12:10「the tender mercies (bowels, Marg.) of the wicked」。
录入站把其中绝大多数改成了 e-Sword 的花括号挪到句末，与 e-Sword 自带的钦定本旁注（全书约 260 条，布里奇斯并未全引）混在一起，无法从录入本区分。
本站把花括号一律去掉，再据纽约 Carter 1850 年版逐条恢复布里奇斯的 81 条旁注，插回原位（表见 bridges_raw/proverbs/en_marg.tsv）；
旁注带的原书脚注（11:1、16:10、25:23）照挂。录入站保留下来写作「margin」的几条统一为原书的「Marg.」。</p>

<p><b>录入站的勘误表。</b>录入站据 Banner 本录入时改正了一些「原书错误」，并列了一张勘误表（mistakes.htm，约 190 条），其中有不少是推测。本站逐条在录入本里核对，处理原则：</p>
<ul>
<li>原书出处若是存在的经文，一律照原书——包括录入站把出处扩大范围（Ps. xci. 5 → 5–7）、换成别处（Isa. lviii. 8 → 7）的改动；
原书出处根本不存在（无此章、无此节，或「Ezra xvi」这种以斯拉记没有的章号），才保留录入站的改正。原书出处不存在、录入站只是猜一处替换的（Chap. v. 37 → Rom. 1:28），也照原书。</li>
<li>原书用小写罗马数字 l 表示 50（Jer. l. 5），录入站读作 50，不误，保留。</li>
<li>经文标题里明显的钦定本排印错（raging bear → ranging bear、travaileth → travelleth）保留改正；作者在正文里引用、录入站照钦定本改动的字句照原书
（11:14 删去的「must」前后两处，「science so falsely called」）。</li>
<li>拼写错、漏字母、重复词（bind → blind、againt、the the）保留改正。</li>
<li>录入站按现代语法挪动问号、叹号与引号的位置，补加原书没有的引号、逗号、句点、人名，一律照原书恢复。</li>
<li>勘误表里注号符号（* † ‡）的错配与遗漏：本站注号全书重新编为数字，照录入站补正。</li>
</ul>
<p>退回的 {n_back} 处在发布时按下表逐条执行，每条必须在录入本里恰好命中一处。表中「录入本」「原书」两栏只显示文字，略去斜体等标记。</p>
{"".join(out)}
<p><b>其他。</b>录入本把全书经文出处统一改成了现代写法（Ps. xci. 5 → Psalm 91:5，Ib. 照旧），本站照录，不逐条恢复罗马数字；原书只给出处的脚注，录入本已改作正文括注，照录。
脚注每章重新编号，排在章末。原书引用的希腊文、希伯来文，录入本做成了图片，本站照用。主题索引不收。</p>
</div>
'''


if __name__ == '__main__':
    main()
