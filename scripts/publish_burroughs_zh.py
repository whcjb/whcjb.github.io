#!/usr/bin/env python3
"""burroughs_raw/hosea/zh_chapters/*.md → burroughs/hosea/zh/*.md（中文版）。

    python3 scripts/publish_burroughs_zh.py

骨架照搬 publish_petter_zh.py。英文版第 1–3 章一讲一页、第 4–13 章一段经文一页，中文版同样：zh/<slug>.md；
另出各章目录页 zh/<章>.md（已译的篇链中文，未译的链英文并标「英文」）。
与英文版共用 burroughs-chapter / burroughs-book 两个 layout，靠 `zh: true` 切换（中文页才挂经文引用弹层）。

- 上下篇导航**只在已译的篇之间串**（指向未译的篇等于送读者去 404）。
- date 取 zh_meta.json 里该篇**实际译完的时刻**；取不到才沿用已发布文件原值，再取不到才用当前时间。
- 书首页 /burroughs/hosea/ 换成中文目录；英文目录（含缺字判读与编者推补逐条说明）在 /en/
  （tcp_publish 见到 zh/ 就不再覆盖首页）。
- 跑完回调 publish_burroughs_en.py --apply，让英文页补上「中文版 →」；再重建「历代解经」数据。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import sect_names  # noqa: E402  教派名补原名
import publish_burroughs_en as P  # noqa: E402

RAW = ROOT / 'burroughs_raw' / 'hosea'
ZH_RAW = RAW / 'zh_chapters'
META = RAW / 'zh_meta.json'
EN = ROOT / 'burroughs' / 'hosea'
OUT = EN / 'zh'
BOOK_NAME_ZH = '巴罗夫《何西阿书讲解》'
AUTHOR_ZH = '耶利米·巴罗夫'
AUTHOR_EN = 'Jeremiah Burroughs'   # 页面副标题一律写英文原名（用户 2026-10-16 定）
FM_DATE = re.compile(r'^date:\s*(.+)$', re.M)
CN = '零一二三四五六七八九'
VOL_ZH = {'I': '一', 'II': '二', 'III': '三', 'IV': '四'}
FRONT_ZH = {'Title Page': '书名页', 'To the Reader': '致读者', 'The Supervisor to the Reader': '校订者致读者'}


def cn(n):
    if n < 10:
        return CN[n]
    t, u = divmod(n, 10)
    return ('' if t == 1 else CN[t]) + '十' + (CN[u] if u else '')


def lecture(pg):
    m = re.match(r'Lecture (\d+) · ', pg.get('short', ''))
    return int(m.group(1)) if m else None


def short_zh(pg):
    """'Lecture 2 · 1:2–5' → '第二讲 · 1:2–5'；第 4 章起只有经节。"""
    s = re.sub(r'^Lecture \d+ · ', '', pg['short'])
    n = lecture(pg)
    return f'第{cn(n)}讲 · {s}' if n else s


def label(pg):
    if pg['group'] in ('front', 'back'):
        m = re.match(r'Vol\. (I{1,3}|IV) · (.+)$', pg['title'])
        return f'第{VOL_ZH[m.group(1)]}卷 · {FRONT_ZH.get(m.group(2), m.group(2))}' if m else pg['title']
    n = lecture(pg)
    rng = re.sub(r'^Lecture \d+ · ', '', pg['short'])
    return f'何西阿书 {rng}' + (f' · 第{cn(n)}讲' if n else '')


def subtitle(pg):
    if pg['group'] in ('front', 'back'):
        m = re.match(r'Chapters (\d+)–(\d+) · (\d{4})', pg.get('subtitle', ''))
        return f'第 {m.group(1)}–{m.group(2)} 章 · {m.group(3)}' if m else ''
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


def clean(body: str) -> str:
    body = re.sub(r'(?<!\*)\*\*(?!\*)', '', body)
    body = re.sub(r'<<<[^>]*>>>', '', body)
    body = REF_BOOK_ITALIC.sub(_unitalic_ref, body)
    body = RE_OL.sub(r'\1\\. ', body)
    body = re.sub(r'^(#+ .*)$', lambda m: m.group(1).replace('*', ''), body, flags=re.M)
    # 段首经文框照抄和合本：英文 KJV 的斜体（人名、译者补字）搬进和合本只会乱排斜体
    body = re.sub(r'(<div class="jb-text" markdown="1">)(.*?)(</div>)',
                  lambda m: m.group(1) + re.sub(r'(?<![\\<])\*', '', m.group(2)) + m.group(3), body, flags=re.S)
    body = ORIG_NAME.sub(r'<span class="jb-orig">[\1]</span>', body)
    # 首字下沉：中文首字装回空框（跳过前面的分页标记）
    body = re.sub(r'<span class="jb-dropcap"></span>(\*?)([^\s<*])', r'\1<span class="jb-dropcap">\2</span>', body)
    return body.strip()


def existing_date(path: Path):
    if not path.exists():
        return None
    m = FM_DATE.search(path.read_text(encoding='utf-8')[:800])
    return m.group(1).strip() if m else None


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
        fm = ['---', 'layout: burroughs-chapter', 'book_id: hosea', f'book_name: "{BOOK_NAME_ZH}"',
              f'title: "{label(pg)}"', f'subtitle: "{subtitle(pg)}"', f'date: {date}']
        if 'ch' in pg:
            fm += [f'chapter: {pg["ch"]}', f'verse_from: {pg["v1"]}', f'verse_to: {pg["v2"]}']
        if k > 0:
            q = names[k - 1]
            fm += [f'prev_url: "/burroughs/hosea/zh/{q["slug"]}/"', f'prev_label: "{label(q)}"']
        if k + 1 < len(names):
            q = names[k + 1]
            fm += [f'next_url: "/burroughs/hosea/zh/{q["slug"]}/"', f'next_label: "{label(q)}"']
        fm += [f'en_url: "/burroughs/hosea/{slug}/"', 'zh: true', '---']
        body = clean((ZH_RAW / f'{slug}.md').read_text(encoding='utf-8'))
        body = sect_names.annotate(body, (EN / f'{slug}.md').read_text(encoding='utf-8'), 'jb-orig')
        path.write_text('\n'.join(fm) + '\n\n' + body + '\n', encoding='utf-8')

    # 各章目录页：至少有一篇已译的章才出
    chs = sorted({pg['ch'] for pg in names if 'ch' in pg})
    for ch in chs:
        secs = [pg for pg in pages if pg.get('ch') == ch]
        path = OUT / f'{ch}.md'
        date = existing_date(path) or max((meta.get(pg['slug'], '') for pg in secs), default='') or now
        fm = ['---', 'layout: burroughs-chapter', 'book_id: hosea', f'book_name: "{BOOK_NAME_ZH}"',
              f'title: "何西阿书 第{cn(ch)}章"', f'subtitle: "{AUTHOR_EN}"', f'date: {date}', f'chapter: {ch}',
              'verse_from: 1', f'verse_to: {P.BOOK.NV[ch]}', f'en_url: "/burroughs/hosea/{ch}/"', 'zh: true', '---']
        lst = []
        for pg in secs:
            rng = re.sub(r'^Lecture \d+ · ', '', pg['short'])
            if pg['slug'] in done:
                lst.append(f'<li><a href="{{{{ site.baseurl }}}}/burroughs/hosea/zh/{pg["slug"]}/">{short_zh(pg)}'
                           f'<small>何西阿书 {rng}</small></a></li>')
            else:
                lst.append(f'<li><a class="jb-other" href="{{{{ site.baseurl }}}}/burroughs/hosea/{pg["slug"]}/">'
                           f'{short_zh(pg)}<small>英文</small></a></li>')
        path.write_text('\n'.join(fm) + '\n\n<ul class="jb-chtoc">\n' + '\n'.join(lst) + '\n</ul>\n', encoding='utf-8')

    (EN / 'index.html').write_text(build_index(pages, done, chs), encoding='utf-8')
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'publish_burroughs_en.py'), '--apply'],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 英文页回调失败：' + r.stderr[-300:], file=sys.stderr)
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build_commentaries_index.py')],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 历代解经数据重建失败：' + r.stderr[-300:], file=sys.stderr)
    n = sum(1 for pg in names if pg['group'] == 'section')
    nl = sum(1 for pg in pages if pg['group'] == 'section')
    print(f'发布中文 {n}/{nl} 篇（另卷首卷末 {len(names) - n} 篇）→ {OUT}')


def toc_group(title, items, done):
    out = [f'<h2 class="jb-group">{title}</h2>', '<ul class="jb-toc">']
    for pg in items:
        if pg['slug'] in done:
            out.append(f'  <li><a href="{{{{ site.baseurl }}}}/burroughs/hosea/zh/{pg["slug"]}/">{label(pg)}'
                       f'<small>{subtitle(pg)}</small></a></li>')
        else:
            out.append(f'  <li><a href="{{{{ site.baseurl }}}}/burroughs/hosea/{pg["slug"]}/">{label(pg)}'
                       f'<small>英文</small></a></li>')
    out.append('</ul>')
    return out


def build_index(pages, done, chs):
    out = ['---', 'layout: burroughs-book', 'book_id: hosea', f'book_name: "{BOOK_NAME_ZH}"',
           f'title: "{BOOK_NAME_ZH}"', f'author: "{AUTHOR_ZH}（Jeremiah Burroughs，1599–1646）"',
           'edition: "An Exposition of the Prophesie of Hosea · 伦敦，四卷，1650–1652"',
           'en_url: "/burroughs/hosea/en/"', 'zh: true', '---', '']
    # 各章：照福特路加中文首页（用户 2026-12-07）——一章一行，行首章号（链章目录页），后排等宽小方块：
    # 上大号序号、下经文出处（用户：按钮大小相同，上讲的序号、下经文序号）。序号各章自 1 起：
    # 第 1–3 章即原书讲次（各章自起），第 4 章起原书不分讲，按本章篇次。未译的虚线框链英文页。
    out.append('<div class="jb-bych">')
    for c in range(1, 15):
        secs = [pg for pg in pages if pg['group'] == 'section' and pg.get('ch') == c]
        if c in chs:
            head = f'<a class="jb-chno" href="{{{{ site.baseurl }}}}/burroughs/hosea/zh/{c}/">第 {c} 章</a>'
        elif secs:
            head = f'<a class="jb-chno" href="{{{{ site.baseurl }}}}/burroughs/hosea/{c}/">第 {c} 章</a>'
        else:
            head = f'<span class="jb-chno">第 {c} 章</span>'
        out += [f'<div class="jb-chrow" id="ch{c}">{head}', '<ul class="jb-chap">']
        if not secs:
            out.append('  <li class="jb-chap-none">巴罗夫讲到 13:11 为止，本章未讲</li>')
        for k, pg in enumerate(secs, 1):
            rng = re.sub(r'^Lecture \d+ · ', '', pg['short'])
            num = lecture(pg) or k
            cell = f'<b>{num}</b><small>{rng}</small>'
            if pg['slug'] in done:
                out.append(f'  <li><a href="{{{{ site.baseurl }}}}/burroughs/hosea/zh/{pg["slug"]}/" '
                           f'title="{label(pg)}">{cell}</a></li>')
            else:
                out.append(f'  <li><a class="jb-other" href="{{{{ site.baseurl }}}}/burroughs/hosea/{pg["slug"]}/" '
                           f'title="{label(pg)}（暂只有英文）">{cell}</a></li>')
        out += ['</ul>', '</div>']
    out.append('</div>')
    out += toc_group('卷首', [pg for pg in pages if pg['group'] == 'front'], done)
    out += toc_group('卷末', [pg for pg in pages if pg['group'] == 'back'], done)
    n = sum(1 for pg in pages if pg['group'] == 'section' and pg['slug'] in done)
    nl = sum(1 for pg in pages if pg['group'] == 'section')
    out.append('<div class="jb-note">')
    out.append(f'<p class="jb-note-zh">中译已上线 {n} / {nl} 篇；虚线框的篇暂只有英文，点进去是英文页。巴罗夫讲到 13:11 为止，第 14 章本站未收。'
               '原书录入本里读不出的字，中文里同样标红留在明面；英文版中据 1643 年初版补出的字，'
               '中文里以另色方括号标出，如 <span class="jb-conj">[如此]</span>。'
               '底本、缺字判读与推补逐条说明见<a href="{{ site.baseurl }}/burroughs/hosea/en/">英文版首页</a>。</p>')
    out.append('</div>')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    main()
