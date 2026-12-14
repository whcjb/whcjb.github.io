#!/usr/bin/env python3
"""caryl_raw/job/zh_chapters/*.md → caryl/job/zh/*.md（中文版）。

    python3 scripts/publish_caryl_job_zh.py

骨架照 publish_greenhill_zh.py（同为 tcp_publish 出页的 EEBO-TCP 书）。英文版一段经文一页，中文版同样：zh/<slug>.md；
另出各章目录页 zh/<章>.md（已译的段链中文，未译的链英文并标「英文」）。
与英文版共用 caryl-job-chapter / caryl-job-book 两个 layout，靠 `zh: true` 切换（中文页才挂经文引用弹层）。

- 只译了 EEBO-TCP 人工录入的 8 部（translate_caryl_job.py），OCR 的 4 部在中文首页链英文页、虚线框标出。
- 上下篇导航**只在已译的篇之间串**（指向未译的篇等于送读者去 404）。
- date 取 zh_meta.json 里该篇**实际译完的时刻**（翻译脚本逐篇落表）；取不到才沿用已发布文件原值，再取不到才用当前时间。
- 书首页 /caryl/job/ 换成中文目录；英文目录在 /en/（tcp_publish 见到 zh/ 就不再覆盖首页）。
  中文章节页不放「English →」，英文版只从书首页进（layout 已按此写）。
- 跑完回调 publish_caryl_job_en.py --apply，让英文页补上「中文版 →」；再重建「历代解经」数据（入口、对比抽屉的中文条目）。
- 中文块数必须与英文底本（translate_caryl_job.units_of）相等，不等即报错退出（翻译脚本的自动发布见非 0 即整批停）。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import sect_names  # noqa: E402  教派名补原名
import publish_caryl_job_en as P  # noqa: E402
from extract_caryl import PARTS, NV as NV_ALL  # noqa: E402

RAW = ROOT / 'caryl_raw' / 'job'
ZH_RAW = RAW / 'zh_chapters'
META = RAW / 'zh_meta.json'
EN = ROOT / 'caryl' / 'job'
OUT = EN / 'zh'
BOOK_NAME_ZH = '卡里尔《约伯记释义》'
AUTHOR_ZH = '约瑟·卡里尔'
AUTHOR_EN = 'Joseph Caryl'   # 页面副标题一律写英文原名（用户 2026-10-16 定）
FM_DATE = re.compile(r'^date:\s*(.+)$', re.M)
CN = P.CN


def cn(n):
    d = '零一二三四五六七八九'
    if n < 10:
        return d[n]
    t, u = divmod(n, 10)
    return ('' if t == 1 else d[t]) + '十' + (d[u] if u else '')


def label(pg):
    if pg['group'] == 'front':
        return f'第{CN[pg["part"]]}部 · {pg["cn"]}'
    return f'约伯记 {pg["short"]}'


def subtitle(pg):
    if pg['group'] == 'front':
        lo, hi = next((a, b) for p, _, (a, b), _ in PARTS if p == pg['part'])
        return f'第 {lo}–{hi} 章'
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
        return f'<span class="cy-orig">[{m.group(1)}]</span>'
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
    return re.sub(r'<span class="cy-orig">\[([^\]]*)\]</span>', one, body)


def clean(body: str) -> str:
    body = re.sub(r'(?<!\*)\*\*(?!\*)', '', body)
    body = re.sub(r'<<<[^>]*>>>', '', body)
    body = REF_BOOK_ITALIC.sub(_unitalic_ref, body)          # 书卷名斜体去掉，好让经文弹层认出「以赛亚书 1:2」
    body = RE_OL.sub(r'\1\\. ', body)                         # 行首分条序号转义回去（翻译前去了转义）
    body = re.sub(r'^(#+ ?.*)$', lambda m: m.group(1).replace('*', ''), body, flags=re.M)
    # 翻译引擎把每段译文里的换行全部并掉，小标题 / 经文框标签后另起一行的 kramdown 样式行被并到行尾，拆回去
    body = re.sub(r'^(.*?\S)[ \t]*(\{:[^}\n]*\})[ \t]*$', r'\1\n\2', body, flags=re.M)
    # 段首经文框照抄和合本：英文 KJV 的斜体（人名、译者补字）搬进和合本只会乱排斜体
    body = re.sub(r'(<div class="cy-text" markdown="1">)(.*?)(</div>)',
                  lambda m: m.group(1) + re.sub(r'(?<![\\<])\*', '', m.group(2)) + m.group(3), body, flags=re.S)
    body = orig_once(body)
    # 花饰首字：中文首字装回空框（中间隔着分页标记等空标签也认）
    body = re.sub(r'<span class="cy-dropcap"></span>((?:<[^<>]+></[a-z]+>)*)(\*?)([^\s<*])',
                  r'\1\2<span class="cy-dropcap">\3</span>', body)
    return body.strip()


def existing_date(path: Path):
    if not path.exists():
        return None
    m = FM_DATE.search(path.read_text(encoding='utf-8')[:800])
    return m.group(1).strip() if m else None


def check_blocks(slug: str, zh: str) -> None:
    """中文块数须等于翻译底本块数：不等说明英文页结构变了或译稿残缺，发布出去就错位。"""
    import translate_caryl_job as G
    z = sum(1 for b in zh.split('\n\n') if b.strip())
    u = len(G.units_of(slug))
    if z != u:
        sys.exit(f'{slug}：中文 {z} 块，与英文底本 {u} 块不等，未发布')


def main():
    pages = P.make_book().build_pages()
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
        fm = ['---', 'layout: caryl-job-chapter', 'book_id: job', f'book_name: "{BOOK_NAME_ZH}"',
              f'title: "{label(pg)}"', f'subtitle: "{subtitle(pg)}"', f'date: {date}']
        if 'ch' in pg:
            fm += [f'chapter: {pg["ch"]}', f'verse_from: {pg["v1"]}', f'verse_to: {pg["v2"]}']
        if k > 0:
            q = names[k - 1]
            fm += [f'prev_url: "/caryl/job/zh/{q["slug"]}/"', f'prev_label: "{label(q)}"']
        if k + 1 < len(names):
            q = names[k + 1]
            fm += [f'next_url: "/caryl/job/zh/{q["slug"]}/"', f'next_label: "{label(q)}"']
        fm += [f'en_url: "/caryl/job/{slug}/"', 'zh: true', '---']
        raw = (ZH_RAW / f'{slug}.md').read_text(encoding='utf-8')
        check_blocks(slug, raw)
        body = clean(raw)
        body = sect_names.annotate(body, (EN / f'{slug}.md').read_text(encoding='utf-8'), 'cy-orig')
        body = orig_dedupe(body)
        path.write_text('\n'.join(fm) + '\n\n' + body + '\n', encoding='utf-8')

    # 各章目录页：至少有一篇已译的章才出
    chs = sorted({pg['ch'] for pg in names if 'ch' in pg})
    for ch in chs:
        secs = [pg for pg in pages if pg.get('ch') == ch]
        path = OUT / f'{ch}.md'
        date = max((meta.get(pg['slug'], '') for pg in secs), default='') or existing_date(path) or now
        fm = ['---', 'layout: caryl-job-chapter', 'book_id: job', f'book_name: "{BOOK_NAME_ZH}"',
              f'title: "约伯记 第{cn(ch)}章"', f'subtitle: "{AUTHOR_EN}"', f'date: {date}', f'chapter: {ch}',
              'verse_from: 1', f'verse_to: {NV_ALL[ch]}', f'en_url: "/caryl/job/{ch}/"', 'zh: true', '---']
        lst = []
        for pg in secs:
            v = f'第 {pg["v1"]}' + (f'–{pg["v2"]}' if pg['v2'] != pg['v1'] else '') + ' 节'
            if pg['slug'] in done:
                lst.append(f'<li><a href="{{{{ site.baseurl }}}}/caryl/job/zh/{pg["slug"]}/">{v}'
                           f'<small>约伯记 {pg["short"]}</small></a></li>')
            else:
                lst.append(f'<li><a class="cy-other" href="{{{{ site.baseurl }}}}/caryl/job/{pg["slug"]}/">'
                           f'{v}<small>英文</small></a></li>')
        path.write_text('\n'.join(fm) + '\n\n<ul class="cy-chtoc">\n' + '\n'.join(lst) + '\n</ul>\n', encoding='utf-8')

    (EN / 'index.html').write_text(build_index(pages, done, set(chs)), encoding='utf-8')
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'publish_caryl_job_en.py'), '--apply'],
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


def build_index(pages, done, zh_chs):
    """中文首页：章格子（有已译段的章链中文目录；其余链英文章页、虚线框），下列各部卷首（已译的链中文）。
    底本说明只留在英文首页。"""
    out = ['---', 'layout: caryl-job-book', 'book_id: job', f'book_name: "{BOOK_NAME_ZH}"',
           f'title: "{BOOK_NAME_ZH}"', f'author: "{AUTHOR_ZH}（Joseph Caryl，1602–1673）"',
           'edition: "An Exposition with Practical Observations upon the Book of Job · 伦敦，十二部，1643–1666"',
           'en_url: "/caryl/job/en/"', 'zh: true', '---', '', '<h2 class="cy-group">各章</h2>']
    part_of = {c: (p, tcp) for p, tcp, (a, b), _ in PARTS for c in range(a, b + 1)}
    cells = []
    for c in range(1, 43):
        p, tcp = part_of[c]
        if c in zh_chs:
            cells.append(f'<li><a href="{{{{ site.baseurl }}}}/caryl/job/zh/{c}/">第 {c} 章<small>第{CN[p]}部</small></a></li>')
        else:
            why = '尚未翻译' if tcp else '据扫描 OCR，尚未翻译'
            cells.append(f'<li><a class="cy-other" href="{{{{ site.baseurl }}}}/caryl/job/{c}/" title="{why}，链英文">'
                         f'第 {c} 章<small>第{CN[p]}部 · 英文</small></a></li>')
    out.append('<ul class="cy-chgrid">' + ''.join(cells) + '</ul>')
    fr = [pg for pg in pages if pg['group'] == 'front' and pg['slug'] in done]
    if fr:
        out.append('<h2 class="cy-group">各部卷首</h2>')
        for p, tcp, (a, b), year in PARTS:
            items = [pg for pg in fr if pg['part'] == p]
            if not items:
                continue
            out.append(f'<p class="cy-part">第{CN[p]}部 · 约伯记 {a}–{b} 章<small>{year}</small></p>')
            out.append('<ul class="cy-toc cy-partlist">' + ''.join(
                f'<li><a href="{{{{ site.baseurl }}}}/caryl/job/zh/{pg["slug"]}/">{pg["cn"]}<small>{pg["label"]}</small></a></li>'
                for pg in items) + '</ul>')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    main()
