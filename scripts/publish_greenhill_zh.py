#!/usr/bin/env python3
"""greenhill_raw/ezekiel/zh_chapters/*.md → greenhill/ezekiel/zh/*.md（中文版）。

    python3 scripts/publish_greenhill_zh.py

骨架照搬 publish_burroughs_zh.py（同为 tcp_publish 出页的 EEBO-TCP 书）。英文版一段经文一页，中文版同样：zh/<slug>.md；
另出各章目录页 zh/<章>.md（已译的段链中文，未译的链英文并标「英文」）。
与英文版共用 greenhill-chapter / greenhill-book 两个 layout，靠 `zh: true` 切换（中文页才挂经文引用弹层）。

- 上下篇导航**只在已译的篇之间串**（指向未译的篇等于送读者去 404）。
- date 取 zh_meta.json 里该篇**实际译完的时刻**（翻译脚本逐篇落表）；取不到才沿用已发布文件原值，再取不到才用当前时间。
- 书首页 /greenhill/ezekiel/ 换成中文目录；英文目录（含缺字判读与编者推补逐条说明）在 /en/
  （tcp_publish 见到 zh/ 就不再覆盖首页）。中文章节页不放「English →」，英文版只从书首页进（layout 已按此写）。
- 跑完回调 publish_greenhill_en.py --apply，让英文页补上「中文版 →」；再重建「历代解经」数据（入口、对比抽屉的中文条目）。
- 中文块数必须与英文底本（translate_greenhill.units_of）相等，不等即报错退出（翻译脚本的自动发布见非 0 即整批停）。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import sect_names  # noqa: E402  教派名补原名
import publish_greenhill_en as P  # noqa: E402
import greenhill_front as GF  # noqa: E402  卷首 8 篇照原书分行

RAW = ROOT / 'greenhill_raw' / 'ezekiel'
ZH_RAW = RAW / 'zh_chapters'
META = RAW / 'zh_meta.json'
EN = ROOT / 'greenhill' / 'ezekiel'
OUT = EN / 'zh'
BOOK_NAME_ZH = '格林希尔《以西结书释义》'
AUTHOR_ZH = '威廉·格林希尔'
AUTHOR_EN = 'William Greenhill'   # 页面副标题一律写英文原名（用户 2026-10-16 定）
FM_DATE = re.compile(r'^date:\s*(.+)$', re.M)
CN = '零一二三四五六七八九'
VOL_ZH = {'I': '一', 'II': '二', 'III': '三', 'IV': '四', 'V': '五'}
FRONT_ZH = {'Title Page': '书名页', 'The Epistle Dedicatory': '献辞', 'To All Well-willers of Truth': '致一切爱慕真理的人',
            'The Introduction to the Work': '全书引言', 'To the Christian Reader': '致基督徒读者'}
TITLE_ZH = {'prolegomena': '本书的年代、宗旨与段落（总论）'}


def cn(n):
    if n < 10:
        return CN[n]
    t, u = divmod(n, 10)
    return ('' if t == 1 else CN[t]) + '十' + (CN[u] if u else '')


def label(pg):
    if pg['group'] in ('front', 'back'):
        if pg['slug'] in TITLE_ZH:
            return TITLE_ZH[pg['slug']]
        m = re.match(r'Vol\. (I{1,3}|IV|V) · (.+)$', pg['title'])
        return f'第{VOL_ZH[m.group(1)]}卷 · {FRONT_ZH.get(m.group(2), m.group(2))}' if m else pg['title']
    return f'以西结书 {pg["short"]}'


def subtitle(pg):
    if pg['group'] in ('front', 'back'):
        m = re.match(r'Chapters (\d+)–(\d+) · (\d{4})', pg.get('subtitle', ''))
        if m:
            return f'第 {m.group(1)}–{m.group(2)} 章 · {m.group(3)}'
        return '全书总论（第一卷，1645）' if pg['slug'] == 'prolegomena' else ''
    return AUTHOR_EN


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


def orig_once(body: str) -> str:
    """译文专名后的（原名）→ 灰色小字 [原名]，每页每个原名只在第一次出现处标，后面的删去（同一原名大小写、标点不计）。"""
    seen = set()

    def one(m):
        k = re.sub(r"[^a-zà-ÿæœ]", '', m.group(1).lower())
        if k in seen:
            return ''
        seen.add(k)
        return f'<span class="gh-orig">[{m.group(1)}]</span>'
    return ORIG_NAME.sub(one, body)


def orig_dedupe(body: str) -> str:
    """教派名补原名（sect_names.annotate 补在第一次出现处）之后再按页去一次重：同一原名只留最前面那个。"""
    seen = set()

    def one(m):
        k = re.sub(r"[^a-zà-ÿæœ]", '', m.group(1).lower())
        if k in seen:
            return ''
        seen.add(k)
        return m.group(0)
    return re.sub(r'<span class="gh-orig">\[([^\]]*)\]</span>', one, body)


def clean(body: str) -> str:
    body = re.sub(r'(?<!\*)\*\*(?!\*)', '', body)
    body = re.sub(r'<<<[^>]*>>>', '', body)
    body = REF_BOOK_ITALIC.sub(_unitalic_ref, body)          # 书卷名斜体去掉，好让经文弹层认出「以赛亚书 1:2」
    body = RE_OL.sub(r'\1\\. ', body)                         # 行首分条序号转义回去（翻译前去了转义）
    body = re.sub(r'^(#+ ?.*)$', lambda m: m.group(1).replace('*', ''), body, flags=re.M)   # 小标题样式已由 IAL 给斜体
    # 翻译引擎把每段译文里的换行全部并掉（run_section），小标题后另起一行的 kramdown 样式行 {: .gh-h-c} 被并到标题尾，拆回去
    body = re.sub(r'^(#.*?)[ \t]*(\{:[^}\n]*\})[ \t]*$', r'\1\n\2', body, flags=re.M)
    # 段首经文框照抄和合本：英文 KJV 的斜体（人名、译者补字）搬进和合本只会乱排斜体
    body = re.sub(r'(<div class="gh-text" markdown="1">)(.*?)(</div>)',
                  lambda m: m.group(1) + re.sub(r'(?<![\\<])\*', '', m.group(2)) + m.group(3), body, flags=re.S)
    body = orig_once(body)
    # 花饰首字：中文首字装回空框（中间隔着分页标记等空标签也认）
    body = re.sub(r'<span class="gh-dropcap"></span>((?:<[^<>]+></[a-z]+>)*)(\*?)([^\s<*])',
                  r'\1\2<span class="gh-dropcap">\3</span>', body)
    return body.strip()


def existing_date(path: Path):
    if not path.exists():
        return None
    m = FM_DATE.search(path.read_text(encoding='utf-8')[:800])
    return m.group(1).strip() if m else None


def check_blocks(slug: str, zh: str) -> None:
    """中文块数须等于翻译底本块数：不等说明英文页结构变了或译稿残缺，发布出去就错位。"""
    import translate_greenhill as G
    z = sum(1 for b in zh.split('\n\n') if b.strip())
    u = len(G.units_of(slug))
    if z != u:
        sys.exit(f'{slug}：中文 {z} 块，与英文底本 {u} 块不等，未发布')



# 照初版印本的版式落进中文 md（版式在 _layouts/greenhill-chapter.html 的 .gh-print.gh-zh；同英文页 publish_greenhill_en.print_md）。
# 中文 md 不是翻译底本，改它不碰缓存，全书都套。
RE_GH_TEXT = re.compile(r'(<div class="gh-text" markdown="1">\n)(.*?)(\n</div>)', re.S)
RE_VNO = re.compile(r'^((?:<span class="gh-pb"[^>]*></span>)?)\*?(\d{1,2})\*?(?= )', re.M)
V4_TITLE = (re.compile(r'(<span class="gh-pb" id="p1"[^>]*></span>)先知以西结书释义（续）\n\{: \.gh-h-c \.gh-h-it\}'),
            r'\1<span class="gh-tl gh-tl-l">先知</span> <span class="gh-tl gh-tl-xl">以西结书</span> '
            r'<span class="gh-tl gh-tl-m">释义（续）</span>\n{: .gh-h-c .gh-h-book}')


def tp_lines(body):
    """书名页：块首页码标记后、每个 .gh-tp 子行 / 横线 / 编者注之前、末尾闭合 </div> 之前换行（同 manual_pages/*.html）。幂等。"""
    body = re.sub(r'(<span class="gh-pb"[^>]*></span>)\s*(?=<div class="gh-tp">)', r'\1\n', body)
    body = re.sub(r'(?<=>)\s*(?=<div class="gh-tp|<hr class="gh-tp|<p class="gh-tp-note")', '\n', body)
    body = re.sub(r'\*([^*\n]+?)\*', r'<i>\1</i>', body)   # HTML 块里 markdown 星号不生效，英文页这里本来就是 <i>
    return re.sub(r'(</div>|</p>)\s*</div>\s*$', r'\1\n</div>', body.rstrip()) + '\n'


def print_md(body, ch):
    """第四卷（20–29 章）段前经文的节号挂出 → `.gh-vno`；第四卷卷首书题分行定字号。幂等。"""
    if 20 <= ch <= 29:
        body = RE_GH_TEXT.sub(lambda g: g[1] + RE_VNO.sub(r'\1<span class="gh-vno">\2</span>', g[2]) + g[3], body)
    return V4_TITLE[0].sub(V4_TITLE[1], body)


# 第五卷「First, Observe;」小标题：中译措辞千变（第二，当观察：／第一，可以看出：），按英文同位块认，
# 给中文块挂 .gh-obs（layout JS 据此再给下一段教义挂 .gh-doct）。英文判据与 layout 里 obsRe 的英文支一致。
RE_OBS_EN = re.compile(r'^(?:(?:[A-Z][a-z]+[,;]?|We may also here)\s+)?[Oo]bserv[a-z.]*'
                       r'(?:[,;]?\s*(?:[A-Z][a-z]+|hence))?\s*[;:,.]?$')


def mark_obs(raw: str, slug: str) -> str:
    import translate_greenhill as G
    zh = [b for b in raw.split('\n\n') if b.strip()]
    en = G.units_of(slug)
    for i, (_, e) in enumerate(en):
        t = re.sub(r'<[^>]+>|\*', '', e).strip()
        if len(t) < 40 and RE_OBS_EN.match(t) and '{: .gh-obs}' not in zh[i]:
            zh[i] = zh[i].rstrip() + '\n{: .gh-obs}'
    return '\n\n'.join(zh)


def main():
    pages = P.BOOK.build_pages()
    done = {p.stem for p in ZH_RAW.glob('*.md')} if ZH_RAW.exists() else set()
    names = [pg for pg in pages if pg['slug'] in done]
    if not names:
        sys.exit('zh_chapters 里没有任何已译的篇')
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    now = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    for k, pg in enumerate(names):
        slug = pg['slug']
        path = OUT / f'{slug}.md'
        date = meta.get(slug) or existing_date(path) or now
        fm = ['---', 'layout: greenhill-chapter', 'book_id: ezekiel', f'book_name: "{BOOK_NAME_ZH}"',
              f'title: "{label(pg)}"', f'subtitle: "{subtitle(pg)}"', f'date: {date}']
        if 'ch' in pg:
            fm += [f'chapter: {pg["ch"]}', f'verse_from: {pg["v1"]}', f'verse_to: {pg["v2"]}']
        if k > 0:
            q = names[k - 1]
            fm += [f'prev_url: "/greenhill/ezekiel/zh/{q["slug"]}/"', f'prev_label: "{label(q)}"']
        if k + 1 < len(names):
            q = names[k + 1]
            fm += [f'next_url: "/greenhill/ezekiel/zh/{q["slug"]}/"', f'next_label: "{label(q)}"']
        fm += [f'en_url: "/greenhill/ezekiel/{slug}/"', 'zh: true', '---']
        raw = (ZH_RAW / f'{slug}.md').read_text(encoding='utf-8')
        check_blocks(slug, raw)
        body = clean(mark_obs(raw, slug))
        body = sect_names.annotate(body, (EN / f'{slug}.md').read_text(encoding='utf-8'), 'gh-orig')
        body = orig_dedupe(body)
        body = print_md(body, pg.get('ch', 0))
        if slug.endswith('-title'):               # 书名页整块是手排 HTML，翻译引擎把块内换行并掉了，kramdown 就当行内文字转义
            body = tp_lines(body)                 # （2026-12-05 发布起五卷中文书名页都显示成源码）；照英文页一标签一行还原
        if slug in GF.SLUGS:                      # 卷首 8 篇标题、落款照原书分行（scripts/greenhill_front.py）
            body = GF.apply(slug, body, zh=True)
        path.write_text('\n'.join(fm) + '\n\n' + body + '\n', encoding='utf-8')

    # 各章目录页：至少有一篇已译的章才出
    chs = sorted({pg['ch'] for pg in names if 'ch' in pg})
    for ch in chs:
        secs = [pg for pg in pages if pg.get('ch') == ch]
        path = OUT / f'{ch}.md'
        date = max((meta.get(pg['slug'], '') for pg in secs), default='') or existing_date(path) or now
        fm = ['---', 'layout: greenhill-chapter', 'book_id: ezekiel', f'book_name: "{BOOK_NAME_ZH}"',
              f'title: "以西结书 第{cn(ch)}章"', f'subtitle: "{AUTHOR_EN}"', f'date: {date}', f'chapter: {ch}',
              'verse_from: 1', f'verse_to: {P.BOOK.NV[ch]}', f'en_url: "/greenhill/ezekiel/{ch}/"', 'zh: true', '---']
        lst = []
        for pg in secs:
            v = f'第 {pg["v1"]}' + (f'–{pg["v2"]}' if pg['v2'] != pg['v1'] else '') + ' 节'
            if pg['slug'] in done:
                lst.append(f'<li><a href="{{{{ site.baseurl }}}}/greenhill/ezekiel/zh/{pg["slug"]}/">{v}'
                           f'<small>以西结书 {pg["short"]}</small></a></li>')
            else:
                lst.append(f'<li><a class="gh-other" href="{{{{ site.baseurl }}}}/greenhill/ezekiel/{pg["slug"]}/">'
                           f'{v}<small>英文</small></a></li>')
        path.write_text('\n'.join(fm) + '\n\n<ul class="gh-chtoc">\n' + '\n'.join(lst) + '\n</ul>\n', encoding='utf-8')

    (EN / 'index.html').write_text(build_index(pages, done, chs), encoding='utf-8')
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'publish_greenhill_en.py'), '--apply'],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 英文页回调失败：' + r.stderr[-300:], file=sys.stderr)
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build_commentaries_index.py')],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 历代解经数据重建失败：' + r.stderr[-300:], file=sys.stderr)
    n = sum(1 for pg in names if pg['group'] == 'section')
    nl = sum(1 for pg in pages if pg['group'] == 'section')
    print(f'发布中文 {n}/{nl} 篇（另卷首 {len(names) - n} 篇）→ {OUT}')


# 中文首页卷首格子：短名在上、卷次在下（书名页只有英文影像，中文首页不列）
FRONT_SHORT = {'vol1-dedication': '献辞', 'vol1-well-willers': '致读者', 'vol1-introduction': '引言',
               'prolegomena': '总论', 'vol2-dedication': '献辞', 'vol3-dedication': '献辞',
               'vol4-dedication': '献辞', 'vol5-to-the-reader': '致读者'}


def cell(pg, done, top, sub, tip):
    """格子一律等宽：上大字、下小字（用户 2026-12-07）。未译的虚线框，链英文页。"""
    if pg['slug'] in done:
        return (f'  <li><a href="{{{{ site.baseurl }}}}/greenhill/ezekiel/zh/{pg["slug"]}/" title="{tip}">'
                f'<b>{top}</b><small>{sub}</small></a></li>')
    return (f'  <li><a class="gh-other" href="{{{{ site.baseurl }}}}/greenhill/ezekiel/{pg["slug"]}/" title="{tip}（英文）">'
            f'<b>{top}</b><small>{sub}</small></a></li>')


def row(rid, head, lis):
    return [f'<div class="gh-chrow" id="{rid}"><span class="gh-chno">{head}</span>', '<ul class="gh-chap">', *lis, '</ul>', '</div>']


def build_index(pages, done, chs):
    """中文首页照福特路加中文首页（用户 2026-12-07）：不分卷，一章一行、行首章号，
    格子上本章第几讲、下「章:节」（照巴罗夫何西阿书），一律等宽（全称在 title 提示里）；底本说明只留在英文首页。"""
    out = ['---', 'layout: greenhill-book', 'book_id: ezekiel', f'book_name: "{BOOK_NAME_ZH}"',
           f'title: "{BOOK_NAME_ZH}"', f'author: "{AUTHOR_ZH}（William Greenhill，1591–1671）"',
           'edition: "An Exposition of the Prophet Ezekiel · 伦敦，五卷，1645–1662"',
           'en_url: "/greenhill/ezekiel/en/"', 'zh: true', '---', '', '<div class="gh-bych">']
    front = []
    for pg in pages:
        if pg['group'] == 'front' and pg['slug'] in FRONT_SHORT:
            m = re.match(r'(vol\d)', pg['slug'])
            vol = f'第{cn(int(m.group(1)[3:]))}卷' if m else '第一卷'
            front.append(cell(pg, done, FRONT_SHORT[pg['slug']], vol, label(pg)))
    out += row('front', '卷首', front)
    for c in sorted(P.BOOK.NV):
        lis = []
        for pg in pages:
            if pg.get('ch') != c:
                continue
            # 格子照巴罗夫何西阿书中文首页（用户 2026-12-09）：上本章第几讲、下「章:节」
            n = len(lis) + 1
            v = f'{c}:{pg["v1"]}' + (f'–{pg["v2"]}' if pg['v2'] != pg['v1'] else '')
            lis.append(cell(pg, done, n, v, f'以西结书 {pg["short"]} · 第{cn(n)}讲'))
        out += row(f'ch{c}', f'第 {c} 章', lis)
    out.append('</div>')
    n = sum(1 for pg in pages if pg['group'] == 'section' and pg['slug'] in done)
    nl = sum(1 for pg in pages if pg['group'] == 'section')
    out += ['', f'<p class="gh-note-zh">中译已上线 {n} / {nl} 段；虚线框的段暂只有英文。'
            '原书录入本里读不出的字，中文里同样<span class="gh-gap">标红</span>；'
            '编者推补的字以另色方括号标出，如 <span class="gh-conj">[如此]</span>。'
            '底本说明（所据版本、残缺处怎样补、逐条依据）见'
            '<a href="{{ site.baseurl }}/greenhill/ezekiel/en/">英文版首页</a>。</p>']
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    main()
