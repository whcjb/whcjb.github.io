#!/usr/bin/env python3
"""smith_raw/<书>/zh_chapters/*.md → smith/<书>/zh/*.md（史密斯三部诗篇讲解中文版）。

    python3 scripts/publish_smith_zh.py                  # 三本都发（有译稿的才发）
    python3 scripts/publish_smith_zh.py --book psalm51

骨架照 publish_burroughs_zh.py。英文版由 publish_tcp_psalm.py 生成（smith/<书>/<slug>.md），中文版另放 zh/：
- 中文页与英文页共用 smith-<书>-chapter / smith-<书>-book 两个 layout，靠 `zh: true` 切换（中文页才挂经文引用弹层、
  不放英文入口）；英文页的「中文版 →」由 layout 按 URL 在 site.pages 里查，不改英文 md。
- 中文目录 smith/<书>/zh/index.html：已译的篇链中文，未译的链英文页、虚线框；右上角「English edition →」。
  英文首页（publish_tcp_psalm 生成）不动，「中文版 →」由 layout 查 zh/ 首页在不在。
- 上下篇导航**只在已译的篇之间串**（指向未译的篇等于送读者去 404）。
- date 取 zh_meta.json 里该篇**实际译完的时刻**；取不到才沿用已发布文件原值，再取不到才用当前时间。
- 跑完重建「历代解经」数据（有了 zh/index.html，入口改指中文目录）。
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import translate_smith as T  # noqa: E402  篇目顺序、类名前缀、书名

FM_DATE = re.compile(r'^date:\s*(.+)$', re.M)
FM = lambda t, k: (re.search(rf'^{k}:\s*"?(.*?)"?\s*$', t, re.M) or [None, ''])[1]   # noqa: E731
EDITION = {'psalm51': '1614', 'psalm90': '1656', 'psalm1': '1616'}
FRONT_ZH = {'title': '书名页', 'dedication': '献辞', 'to-the-reader': '致读者', 'doctrines': '要义一览',
            'the-psalm': '全篇经文', 'prayers': '祷文', 'introduction': '总论', 'the-title': '诗题'}
PART_ZH = '〇一二三四五六七八九'


def label(book: str, slug: str) -> str:
    """导航、目录用的短名：献辞 / 诗题 / 第 5–6 节 / 第 1 节 · 之二。"""
    if slug in FRONT_ZH:
        return FRONT_ZH[slug]
    m = re.fullmatch(r'v(\d+)(?:-(\d+))?', slug)
    if not m:
        return slug
    a, b = m.group(1), m.group(2)
    en_title = FM((T.ROOT / 'smith' / book / f'{slug}.md').read_text(encoding='utf-8'), 'title')
    if b and 'Part' in en_title:                     # 诗 1 篇 v1-2 = 第 1 节第 2 部分
        return f'第 {a} 节 · 之{PART_ZH[int(b)]}'
    return f'第 {a}–{b} 节' if b else f'第 {a} 节'


def title_zh(book: str, slug: str) -> str:
    ps = T.BOOKS[book][4]
    if slug in ('the-title', 'introduction'):
        return f'诗篇第 {ps} 篇 · {FRONT_ZH[slug]}'
    m = re.fullmatch(r'v(\d+)(?:-(\d+))?', slug)
    if m:
        en_title = FM((ROOT / 'smith' / book / f'{slug}.md').read_text(encoding='utf-8'), 'title')
        if m.group(2) and 'Part' in en_title:
            return f'诗篇 {ps}:{m.group(1)} · 之{PART_ZH[int(m.group(2))]}'
        return f'诗篇 {ps}:{m.group(1)}' + (f'–{m.group(2)}' if m.group(2) else '')
    return label(book, slug)


def subtitle_zh(book: str, slug: str) -> str:
    en = (ROOT / 'smith' / book / f'{slug}.md').read_text(encoding='utf-8')
    m = re.search(r'pp\. (\d+)–(\d+) of the (\d{4}) edition', FM(en, 'subtitle'))
    if m:
        return f'{m.group(3)} 年版第 {m.group(1)}–{m.group(2)} 页'
    return FM(en, 'title')          # 卷首卷末：副标题写英文原题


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


def clean(body: str, P: str) -> str:
    body = re.sub(r'(?<!\*)\*\*(?!\*)', '', body)
    body = re.sub(r'<<<[^>]*>>>', '', body)
    body = REF_BOOK_ITALIC.sub(_unitalic_ref, body)        # 斜体包住的书卷名拆出来，经文弹层才认得
    body = re.sub(r'^(#+ .*)$', lambda m: m.group(1).replace('*', ''), body, flags=re.M)
    # HTML 块里的行（书名页 tpg-l、献辞抬头 ded-head、落款 ded-tail 等以 <div 开头的行）不经 Markdown：
    # 模型按遮盖时的约定给斜体写了 *…*，这里换回 <i>…</i>，否则页面露出星号（试译诗 51 篇献辞「*埃塞克斯*」，2026-12-13）
    body = re.sub(r'^<div\b.*$', lambda m: re.sub(r'(?<![*A-Za-z0-9])\*([^*\n<>]+?)\*(?![*A-Za-z0-9])', r'<i>\1</i>', m.group(0)),
                  body, flags=re.M)
    # 首字下沉：中文首字装回空框（跳过前面的分页标记与斜体星号）
    body = re.sub(rf'<span class="{P}-dropcap"></span>((?:<span class="{P}-pb"[^>]*></span>)*)(\*?)([^\s<*])',
                  rf'\1\2<span class="{P}-dropcap">\3</span>', body)
    return body.strip()


def existing_date(path: Path):
    if not path.exists():
        return None
    m = FM_DATE.search(path.read_text(encoding='utf-8')[:800])
    return m.group(1).strip() if m else None


def publish_book(book: str, now: str) -> int:
    T.set_book(book)
    P, zh_name, en_name, ed, ps, order = T.BOOKS[book]
    done = [s for s in order if (T.OUT_DIR / f'{s}.md').exists()]
    if not done:
        return 0
    meta = json.loads(T.META.read_text(encoding='utf-8')) if T.META.exists() else {}
    out = ROOT / 'smith' / book / 'zh'
    out.mkdir(parents=True, exist_ok=True)
    book_name = f'史密斯{zh_name}'
    for k, slug in enumerate(done):
        path = out / f'{slug}.md'
        date = meta.get(slug) or existing_date(path) or now
        fm = ['---', f'layout: smith-{book}-chapter', f'book_id: {book}', f'book_name: "{book_name}"',
              f'title: "{title_zh(book, slug)}"', f'subtitle: "{subtitle_zh(book, slug)}"', f'date: {date}']
        if k > 0:
            fm += [f'prev_url: "/smith/{book}/zh/{done[k - 1]}/"', f'prev_label: "{label(book, done[k - 1])}"']
        if k + 1 < len(done):
            fm += [f'next_url: "/smith/{book}/zh/{done[k + 1]}/"', f'next_label: "{label(book, done[k + 1])}"']
        fm += [f'en_url: "/smith/{book}/{slug}/"', 'zh: true', '---']
        body = clean((T.OUT_DIR / f'{slug}.md').read_text(encoding='utf-8'), P)
        path.write_text('\n'.join(fm) + '\n\n' + body + '\n', encoding='utf-8')
    (out / 'index.html').write_text(build_index(book, done, now, meta), encoding='utf-8')
    return len(done)


def cell(book: str, slug: str, done, P: str, small: str = '') -> str:
    sm = f'<small>{small}</small>' if small else ''
    if slug in done:
        return f'  <a href="{{{{ site.baseurl }}}}/smith/{book}/zh/{slug}/">{label(book, slug)}{sm}</a>'
    return (f'  <a class="{P}-other" href="{{{{ site.baseurl }}}}/smith/{book}/{slug}/" title="暂只有英文">'
            f'{label(book, slug)}<small>英文</small></a>')


def build_index(book: str, done, now: str, meta: dict) -> str:
    P, zh_name, en_name, ed, ps, order = T.BOOKS[book]
    cfg = __import__('publish_tcp_psalm').BOOKS[f'smith-{book}']
    date = max((meta.get(s, '') for s in done), default='') or now
    out = ['---', f'layout: smith-{book}-book', f'book_id: {book}', f'book_name: "史密斯{zh_name}"',
           f'hero: "{zh_name.strip("《》")}"', f'tagline: "塞缪尔·史密斯（Samuel Smith）· 诗篇第 {ps} 篇讲解"',
           f'edition: "{cfg["tagline"].split(" · ")[1]} · {cfg["edition"]}"',
           f'title: "史密斯{zh_name}"', f'date: {date}', f'en_url: "/smith/{book}/"', 'zh: true', '---', '']
    i0 = next(i for i, s in enumerate(order) if s in ('the-title', 'introduction'))
    front = order[:i0]
    back = [s for s in order[i0:] if s in FRONT_ZH and s not in ('the-title', 'introduction', 'prayers')]
    body = [s for s in order[i0:] if s not in back]
    out += [f'<div class="{P}-sec-hd">卷首</div>', f'<div class="{P}-fronts">']
    out += [cell(book, s, done, P) for s in front]
    out += ['</div>', f'<div class="{P}-sec-hd {P}-sec-hd-main">讲解</div>', f'<div class="{P}-grid">']
    for s in body:
        en = (ROOT / 'smith' / book / f'{s}.md').read_text(encoding='utf-8')
        m = re.search(r'pp\. (\d+–\d+)', FM(en, 'subtitle'))
        out.append(cell(book, s, done, P, f'第 {m.group(1)} 页' if m else ''))
    out.append('</div>')
    if back:
        out += [f'<div class="{P}-sec-hd">卷末</div>', f'<div class="{P}-fronts">']
        out += [cell(book, s, done, P) for s in back] + ['</div>']
    n = sum(1 for s in order if s in done)
    out += [f'<div class="{P}-note">',
            f'<p>{cfg["about_zh"]}</p>',
            f'<p>中译已上线 {n} / {len(order)} 篇；虚线框的篇暂只有英文，点进去是英文页。原书录入本里读不出的字，中文里同样标红留在明面。'
            f'页码按原书（{EDITION[book]} 年版）。底本与录入说明见<a href="{{{{ site.baseurl }}}}/smith/{book}/">英文版首页</a>。</p>',
            '</div>']
    return '\n'.join(out) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--book', action='append', default=[], choices=list(T.BOOKS))
    a = ap.parse_args()
    now = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True, check=True).stdout.strip()
    total = 0
    for book in a.book or T.BOOK_ORDER:
        n = publish_book(book, now)
        if n:
            print(f'发布中文 {book}：{n}/{len(T.BOOKS[book][5])} 篇 → smith/{book}/zh/')
        total += n
    if not total:
        sys.exit('zh_chapters 里没有任何已译的篇')
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build_commentaries_index.py')],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 历代解经数据重建失败：' + r.stderr[-300:], file=sys.stderr)


if __name__ == '__main__':
    main()
