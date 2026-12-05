#!/usr/bin/env python3
"""petter_raw/mark/zh_chapters/*.md → petter/mark/zh/*.md（中文版）。

    python3 scripts/publish_petter_zh.py

骨架照搬 publish_rollock_zh.py。翻译按讲（zh_chapters/<讲>.md），发布页与英文版同：同一首节紧挨着的几讲并成一页
（publish_petter_en.Petter.build_pages，页内每讲前一行 .pt-lecture 讲题），zh/<页 slug>.md、卷首 zh/<篇名>.md，
被并掉的旧网址出跳转页；
另出各章目录页 zh/<章>.md（已译的讲链中文，未译的链英文并标「英文」）。
与英文版共用 petter-chapter / petter-book 两个 layout，靠 `zh: true` 切换（中文页才挂经文引用弹层）。

- 上下篇导航**只在已译的篇之间串**（指向未译的篇等于送读者去 404）。
- date 取 zh_meta.json 里该篇**实际译完的时刻**；取不到才沿用已发布文件原值，再取不到才用当前时间。
- 书首页 /petter/mark/ 换成中文目录；英文目录（含缺字判读与编者推补逐条说明）在 /en/
  （tcp_publish 见到 zh/ 就不再覆盖首页）。
- 跑完回调 publish_petter_en.py --apply，让英文页补上「中文版 →」；再重建「历代解经」数据。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import sect_names  # noqa: E402  教派名补原名
import publish_petter_en as P  # noqa: E402

RAW = ROOT / 'petter_raw' / 'mark'
ZH_RAW = RAW / 'zh_chapters'
META = RAW / 'zh_meta.json'
EN = ROOT / 'petter' / 'mark'
OUT = EN / 'zh'
BOOK_NAME_ZH = '佩特《马可福音注释》'
AUTHOR_ZH = '乔治·佩特'
AUTHOR_EN = 'George Petter'   # 页面副标题一律写英文原名（用户 2026-10-16 定）
FM_DATE = re.compile(r'^date:\s*(.+)$', re.M)
CN = '零一二三四五六七八九'
MONTH = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9,
         'oct': 10, 'nov': 11, 'dec': 12}
FRONT = {'title': ('书名页', '伦敦，1661'), 'preface': ('致敬虔读者的序', '作者之弟约翰·佩特（John Petter），1661'),
         'alphabetical-table': ('主题索引', '本注释的主要内容')}


def cn(n):
    if n < 10:
        return CN[n]
    t, u = divmod(n, 10)
    return ('' if t == 1 else CN[t]) + '十' + (CN[u] if u else '')


def preached(pg):
    """rng 里的讲道日期 'preached June 7. 1618.' → '1618 年 6 月 7 日讲'；日期残缺的不写。"""
    m = re.search(r'preached\s+([A-Za-z]+)\W+(\d{1,2})\W+(\d{4})', pg.get('rng', ''))
    if not m or m.group(1)[:3].lower() not in MONTH:
        return ''
    return f'{m.group(3)} 年 {MONTH[m.group(1)[:3].lower()]} 月 {m.group(2)} 日讲'


def date_zh(d):
    """'June 7. 1618.' → '1618 年 6 月 7 日'；残缺的给空。"""
    m = re.search(r'([A-Za-z]+)\W+(\d{1,2})\W+(\d{4})', d or '')
    if not m or m.group(1)[:3].lower() not in MONTH:
        return ''
    return f'{m.group(3)} 年 {MONTH[m.group(1)[:3].lower()]} 月 {m.group(2)} 日'


def toc_note(pg):
    """章目录卡片小字：单讲写讲道日期，合并页写「N 讲 · 首讲日期起」。"""
    ls = pg.get('lects') or []
    if len(ls) > 1:
        d = date_zh(ls[0]['preached'])
        return f'{len(ls)} 讲' + (f' · {d}起' if d else '')
    return preached(pg)


def lecture_head(x, single=False):
    d = date_zh(x['preached'])
    if single:
        return f'<p class="pt-lecture" id="lecture-{x["nth"]}"><span class="pt-lecdate">{d}讲</span></p>' if d else ''
    d = f' · <span class="pt-lecdate">{d}讲</span>' if d else ''
    return f'<p class="pt-lecture" id="lecture-{x["nth"]}">第{cn(x["nth"])}讲{d}</p>'


def short_zh(pg):
    s = pg['short'].replace(' (2nd)', '（第二讲）').replace(' (3rd)', '（第三讲）').replace(' (4th)', '（第四讲）')
    return re.sub(r' \((\d+)th\)', r'（第\1讲）', s)


def label(pg):
    if pg['group'] == 'front':
        return FRONT[pg['slug']][0]
    return f'马可福音 {short_zh(pg)}'


def subtitle(pg):
    return FRONT[pg['slug']][1] if pg['group'] == 'front' else AUTHOR_EN


RE_OL = re.compile(r'^(\d+)\. ', re.M)
ORIG_NAME = re.compile(r"（([A-Za-zÀ-ÿÆæŒœ][A-Za-zÀ-ÿÆæŒœ .,'’&-]*)）")


def _ref_books_re():
    src = (ROOT / '_includes' / 'scripture-popup.html').read_text(encoding='utf-8')
    a = src.index('var BOOKS = ['); b = src.index('];', a)
    names = sorted(re.findall(r"\['([^']+)',\d+\]", src[a:b]), key=len, reverse=True)
    return re.compile(r'\*([^*\n]*?)(' + '|'.join(map(re.escape, names)) + r')\*(?=\s*\d{1,3}\s*[:：]\s*\d)')


REF_BOOK_ITALIC = _ref_books_re()


def _unitalic_ref(m):
    pre = m.group(1)
    if not pre.strip():
        return m.group(2)
    core = pre.rstrip()
    return f'*{core}*{pre[len(core):]}{m.group(2)}'


# 页边纲目标签：translate_petter.MARK_ZH 没收到的少数写法（改译前的匹配会动缓存键，这里在发布时补译）
MARK_FIX = {'Instr.': '教导', 'Instruct.': '教导', '[Answ.': '答', 'Ʋs.': '应用', 'Obj': '异议', 'Resp.': '答',
            'Vers.': '第'}


def mark_fix(m):
    s = m.group(1)
    for k, v in MARK_FIX.items():
        if s.startswith(k):
            num = s[len(k):].strip()
            if k == 'Vers.':
                return f'<span class="pt-mark">第 {num} 节</span>'
            return f'<span class="pt-mark">{v}{(" " + num) if num else ""}</span>'
    return m.group(0)


def clean(body: str) -> str:
    body = re.sub(r'<span class="pt-mark">([^<]*[A-Za-zƲ][^<]*)</span>', mark_fix, body)
    body = re.sub(r'(?<!\*)\*\*(?!\*)', '', body)
    body = re.sub(r'<<<[^>]*>>>', '', body)
    body = REF_BOOK_ITALIC.sub(_unitalic_ref, body)
    body = RE_OL.sub(r'\1\\. ', body)
    body = re.sub(r'^(#+ .*)$', lambda m: m.group(1).replace('*', ''), body, flags=re.M)
    # 模型给页边旁注外加的括号（原书本无）
    body = re.sub(r'[（(]\s*(<span class="pt-margin[^>]*>.*?</span>)\s*[）)]', r'\1', body)
    # 段首经文框照抄和合本：英文 KJV 的斜体是「译者补字」，搬进和合本只会乱排斜体
    body = re.sub(r'(<div class="pt-text" markdown="1">)(.*?)(</div>)',
                  lambda m: m.group(1) + re.sub(r'(?<![\\<])\*', '', m.group(2)) + m.group(3), body, flags=re.S)
    body = ORIG_NAME.sub(r'<span class="pt-orig">[\1]</span>', body)
    body = re.sub(r'<span class="pt-dropcap"></span>([^\s<*])', r'<span class="pt-dropcap">\1</span>', body)
    return body.strip()


def existing_date(path: Path):
    if not path.exists():
        return None
    m = FM_DATE.search(path.read_text(encoding='utf-8')[:800])
    return m.group(1).strip() if m else None


def main():
    pages = P.BOOK.build_pages()
    lect_done = {p.stem for p in ZH_RAW.glob('*.md')} if ZH_RAW.exists() else set()
    # 合并页要本页各讲都译完才算已译
    done = {pg['slug'] for pg in pages
            if all(x['slug'] in lect_done for x in pg.get('lects', [pg]))}
    names = [pg for pg in pages if pg['slug'] in done]
    mm = P.BOOK.merged_map(pages)

    def relink(body):
        """正文里指向被并掉的讲的链接（主题索引的页码链接等）改指合并页。"""
        def one(m):
            to, h = mm[m.group(2)]
            return f'/petter/mark/{m.group(1) or ""}{to}/' + (m.group(3) or h)
        return re.sub(r'/petter/mark/(zh/)?(\d+-\d+[a-z]?)/(#[\w-]+)?',
                      lambda m: one(m) if m.group(2) in mm else m.group(0), body)
    if not names:
        sys.exit('zh_chapters 里没有任何已译的篇')
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    now = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    for k, pg in enumerate(names):
        slug = pg['slug']
        path = OUT / f'{slug}.md'
        ls = pg.get('lects') or [pg]
        # 合并页：取本页最后译完的一讲
        date = max((meta[x['slug']] for x in ls if x['slug'] in meta), default=None) or existing_date(path) or now
        fm = ['---', 'layout: petter-chapter', 'book_id: mark', f'book_name: "{BOOK_NAME_ZH}"',
              f'title: "{label(pg)}"', f'subtitle: "{subtitle(pg)}"', f'date: {date}']
        if 'ch' in pg:
            fm += [f'chapter: {pg["ch"]}', f'verse_from: {pg["v1"]}', f'verse_to: {pg["v2"]}']
        if k > 0:
            q = names[k - 1]
            fm += [f'prev_url: "/petter/mark/zh/{q["slug"]}/"', f'prev_label: "{label(q)}"']
        if k + 1 < len(names):
            q = names[k + 1]
            fm += [f'next_url: "/petter/mark/zh/{q["slug"]}/"', f'next_label: "{label(q)}"']
        fm += [f'en_url: "/petter/mark/{slug}/"', 'zh: true', '---']
        parts = []
        for x in ls:
            b = clean((ZH_RAW / f'{x["slug"]}.md').read_text(encoding='utf-8'))
            src = P.EN_PAGES / f'{x["slug"]}.md'
            b = sect_names.annotate(b, (src if src.exists() else EN / f'{x["slug"]}.md').read_text(encoding='utf-8'),
                                    'pt-orig')
            if 'nth' in x:
                h = lecture_head(x, single=len(ls) == 1)
                b = P.with_head(h, b) if h else b
            parts.append(b)
        body = relink('\n\n'.join(parts))
        path.write_text('\n'.join(fm) + '\n\n' + body + '\n', encoding='utf-8')

    # 各章目录页：至少有一讲已译的章才出
    chs = sorted({pg['ch'] for pg in names if 'ch' in pg})
    for ch in chs:
        secs = [pg for pg in pages if pg.get('ch') == ch]
        path = OUT / f'{ch}.md'
        date = existing_date(path) or max((meta.get(pg['slug'], '') for pg in secs), default='') or now
        fm = ['---', 'layout: petter-chapter', 'book_id: mark', f'book_name: "{BOOK_NAME_ZH}"',
              f'title: "马可福音 第{cn(ch)}章"', f'subtitle: "{AUTHOR_EN}"', f'date: {date}', f'chapter: {ch}',
              'verse_from: 1', f'verse_to: {P.BOOK.NV[ch]}', f'en_url: "/petter/mark/{ch}/"', 'zh: true', '---']
        lst = []
        for pg in secs:
            d = toc_note(pg)
            sub = f'<small>{d}</small>' if d else ''
            if pg['slug'] in done:
                lst.append(f'<li><a href="{{{{ site.baseurl }}}}/petter/mark/zh/{pg["slug"]}/">{short_zh(pg)}{sub}</a></li>')
            else:
                lst.append(f'<li><a class="pt-other" href="{{{{ site.baseurl }}}}/petter/mark/{pg["slug"]}/">'
                           f'{short_zh(pg)}<small>英文</small></a></li>')
        path.write_text('\n'.join(fm) + '\n\n<ul class="pt-chtoc">\n' + '\n'.join(lst) + '\n</ul>\n', encoding='utf-8')

    # 被并掉的讲：旧网址出跳转页，旧 .md 删掉
    for lect, (to, h) in mm.items():
        if to != lect:
            (OUT / f'{lect}.md').unlink(missing_ok=True)
            (OUT / f'{lect}.html').write_text(P.REDIRECT.format(url=f'/petter/mark/zh/{to}/', hash=h), encoding='utf-8')

    (EN / 'index.html').write_text(build_index(pages, done, chs), encoding='utf-8')
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'publish_petter_en.py'), '--apply'],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 英文页回调失败：' + r.stderr[-300:], file=sys.stderr)
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build_commentaries_index.py')],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 历代解经数据重建失败：' + r.stderr[-300:], file=sys.stderr)
    n = sum(len(pg['lects']) for pg in names if pg['group'] == 'section')
    nl = sum(len(pg['lects']) for pg in pages if pg['group'] == 'section')
    npg = sum(1 for pg in names if pg['group'] == 'section')
    print(f'发布中文 {n}/{nl} 讲，合成 {npg} 页（另卷首 {len(names) - npg} 篇）→ {OUT}')


def build_index(pages, done, chs):
    out = ['---', 'layout: petter-book', 'book_id: mark', f'book_name: "{BOOK_NAME_ZH}"',
           f'title: "{BOOK_NAME_ZH}"', f'author: "{AUTHOR_ZH}（George Petter，?–1654）"',
           'edition: "A Learned, Pious, and Practical Commentary upon the Gospel according to St. Mark · 伦敦，1661"',
           'en_url: "/petter/mark/en/"', 'zh: true', '---', '']
    front = [pg for pg in pages if pg['group'] == 'front']
    out.append('<h2 class="pt-group">卷首</h2>')
    out.append('<ul class="pt-toc">')
    for pg in front:
        if pg['slug'] in done:
            out.append(f'  <li><a href="{{{{ site.baseurl }}}}/petter/mark/zh/{pg["slug"]}/">{label(pg)}'
                       f'<small>{subtitle(pg)}</small></a></li>')
        else:
            out.append(f'  <li><a href="{{{{ site.baseurl }}}}/petter/mark/{pg["slug"]}/">{label(pg)}'
                       f'<small>英文</small></a></li>')
    out.append('</ul>')
    out.append('<h2 class="pt-group">各章</h2>')
    cells = []
    for c in range(1, 17):
        if c in chs:
            cells.append(f'<li><a href="{{{{ site.baseurl }}}}/petter/mark/zh/{c}/">第{cn(c)}章</a></li>')
        elif c in P.BOOK.NV:
            cells.append(f'<li><a class="pt-other" href="{{{{ site.baseurl }}}}/petter/mark/{c}/">'
                         f'第{cn(c)}章<small>英文</small></a></li>')
        else:
            cells.append(f'<li><span class="pt-none">第{cn(c)}章<small>原书藏本缺</small></span></li>')
    out.append('<ul class="pt-chgrid">' + ''.join(cells) + '</ul>')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    main()
