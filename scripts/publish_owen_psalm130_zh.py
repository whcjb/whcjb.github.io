#!/usr/bin/env python3
"""owen_raw/psalm130/zh_chapters/<章>.md → owen/psalm130/zh/<页>.md（中文版）+ zh/index.html（中文书首页）。

分页与英文版相同：卷首两章各一页，其余照 publish_owen_psalm130_en.PAGES 把各章并成页（一页的章全部译完才出中文页）。

与英文版共用 owen-psalm130-chapter / owen-psalm130-book 两个 layout，靠 `zh: true` 切换（中文页挂经文引用弹层，layout 里已接）。
章名取 owen_raw/psalm130/titles_zh.tsv；上下页导航只在已出中文的页之间串；date 取 zh_meta.json 里该页各章译完时刻的最晚者。
版式照英文页（publish_owen_psalm130_en.print_format，Goold 1850 印本体例）对应排，见下 print_format；
跑完回调 publish_owen_psalm130_en.py（英文页挂 zh_url）与 build_commentaries_index.py（历代解经入口有中文就指中文）。
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sect_names   # noqa: E402
import publish_owen_psalm130_en as E   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'owen_raw' / 'psalm130'
ZH_RAW = RAW / 'zh_chapters'
EN = ROOT / 'owen' / 'psalm130'
OUT = EN / 'zh'
META = RAW / 'zh_meta.json'
BASE = '/owen/psalm130'
ORDER = ['prefatory-note', 'to-the-reader'] + [str(n) for n in range(1, 40)]
BOOK = '欧文《诗篇 130 篇实践讲解》'
ORIG_NAME = re.compile(r"（([A-Za-zÀ-ÿÆæŒœ][A-Za-zÀ-ÿÆæŒœ .,'’&-]*)）")


def load_titles():
    pages, groups = {}, {}
    for line in (RAW / 'titles_zh.tsv').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):
            continue
        r = line.split('\t')
        if r[0] == 'GROUP':
            groups[r[1]] = r[2]
        else:
            pages[r[0]] = r[1]
    return pages, groups


# ── 照英文页的印本版式（用户 2026-12-03：「按照最新的英文版格式，严格按照英文版格式重新排版」）──
# 结构逐项对应 E.print_format：大段标题居中写进正文、各章无标题只空行、提要居中小字、RULE 小节标题、
# 全篇经文一节一段、卷首两篇小号字。中文无大小写之分，「全大写」「章首一词小型大写」两项不适用；
# 中英各章段落与小节标题一一对应（逐章核过），小节标题按位置取英文的 Rule 序号，英文印本不出的 div4 名中文也不出。
PRINT_TITLE = {'prefatory-note': '编者说明', 'to-the-reader': '致读者', 'psalm': '诗篇第一百三十篇讲解',
               'v1-2': '第一、二节', 'v3': '第三节', 'v4-1': '第四节', 'v5-6': '第五、六节', 'v7-8': '第七、八节'}
ROMAN = {'I': '一', 'II': '二', 'III': '三', 'IV': '四', 'V': '五', 'VI': '六', 'VII': '七', 'VIII': '八',
         'IX': '九', 'X': '十', 'XI': '十一'}
SUB = re.compile(r'<h3 class="op-sub">(.*?)</h3>\n\n(<[^\n]*)')


def print_rules(zh, en):
    """一章之内：第 k 个小节标题照英文第 k 个处理——Rule N → 「规则N」，其余不出。"""
    en_t = [m.group(1) for m in SUB.finditer(en)]
    assert len(en_t) == len(SUB.findall(zh)), '中英小节标题数对不上'
    k = iter(en_t)

    def rule(m):
        t, nxt = next(k), m.group(2)
        if not t.startswith('Rule '):
            return nxt
        cls = 'op-rule-hd op-hd-rule' if nxt.startswith('<p class="op-arg">') else 'op-rule-hd'
        return f'<h3 class="{cls}">规则{ROMAN[t[5:]]}</h3>\n\n{nxt}'
    return SUB.sub(rule, zh)


def print_format(slug, h, en_titles):
    """中文页正文 → 照英文页的印本版式。en_titles: {章号: 英文章名}，用来认 PRINT_HD 两个真标题。"""
    if slug == 'psalm':
        h = re.sub(r'<p class="op-verse">(第 1 节．.*?)</p>',
                   lambda m: '\n\n'.join(f'<p class="op-ps">{v}</p>' for v in m.group(1).split('<br>')), h, count=1, flags=re.S)

    def sec(m):
        sid, t = m.group(1), m.group(2)
        if en_titles[sid[1:]] in E.PRINT_HD:
            return f'<h2 class="op-hd{" op-hd-rule" if E.PRINT_HD[en_titles[sid[1:]]][1] else ""}" id="{sid}">{t}</h2>'
        return f'<div class="op-brk" id="{sid}"></div>'
    h = re.sub(r'<h2 class="op-sec" id="(s\d+)">(.*?)</h2>', sec, h)
    if slug == 'to-the-reader':
        h = h.replace('<p>基督徒读者：</p>', '<p class="op-salute">基督徒读者：</p>', 1)
    if slug in PRINT_TITLE:
        t = f'<h1 class="op-ptitle{" op-hd-under" if slug in E.PRINT_RULE else ""}">{PRINT_TITLE[slug]}</h1>\n\n'
        m = re.match(r'<nav class="op-sects">.*?</nav>\n\n', h)
        h = h[:m.end()] + t + h[m.end():] if m else t + h
    return h


def fm_value(text, key):
    m = re.search(rf'^{key}: "?(.*?)"?$', text, re.M)
    return m.group(1).strip() if m else None


def main():
    chs = [s for s in ORDER if (ZH_RAW / f'{s}.md').exists()]
    if not chs:
        sys.exit('zh_chapters 里没有任何已译的章')
    titles, groups = load_titles()
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    now = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)

    def chapter(s):
        en = (E.CH_DIR / f'{s}.md').read_text(encoding='utf-8')
        body = (ZH_RAW / f'{s}.md').read_text(encoding='utf-8').strip()
        body = ORIG_NAME.sub(r'<span class="op-orig">（\1）</span>', body)
        return print_rules(sect_names.annotate(body, en, 'op-orig'), en)

    en_titles = {c: fm_value((E.CH_DIR / f'{c}.md').read_text(encoding='utf-8'), 'title') for c in ORDER}
    # 页：(slug, 中文页名, 副题, 所含各章)
    pages = [(f, titles[f], '', [f]) for f in E.FRONT]
    for slug, group, _, zt, a, b in E.PAGES:
        sub = f'{groups[group]}（{E.V4_NO[slug]}）' if slug in E.V4_NO else ''
        pages.append((slug, zt, sub, [str(k) for k in range(a, b + 1)]))
    done = [pg for pg in pages if all(c in chs for c in pg[3])]
    for k, (slug, title, sub, cs) in enumerate(done):
        fm = ['---', 'layout: owen-psalm130-chapter', 'book_id: psalm130', f'book_name: "{BOOK}"',
              f'title: "{title}"'] + ([f'subtitle: "{sub}"'] if sub else []) + [
              f'date: {max(meta.get(c, now) for c in cs)}']
        if k > 0:
            fm += [f'prev_url: "{BASE}/zh/{done[k - 1][0]}/"', f'prev_label: "{done[k - 1][1]}"']
        if k + 1 < len(done):
            fm += [f'next_url: "{BASE}/zh/{done[k + 1][0]}/"', f'next_label: "{done[k + 1][1]}"']
        fm += [f'en_url: "{BASE}/{slug}/"', 'zh: true', 'print: true']
        if slug in PRINT_TITLE:
            fm.append(f'print_title: "{PRINT_TITLE[slug]}"')
        if slug in E.PRINT_SIZE:
            fm.append(f'print_cls: {E.PRINT_SIZE[slug]}')
        fm.append('---')
        body = chapter(cs[0]) if slug in E.FRONT else E.merge_chapters(
            [(int(c), titles[c], chapter(c)) for c in cs], title)
        body = print_format(slug, body, en_titles)
        (OUT / f'{slug}.md').write_text('\n'.join(fm) + '\n\n' + body + '\n', encoding='utf-8')
    for old in OUT.glob('*.md'):                     # 旧的逐章页
        if old.stem.isdigit():
            old.unlink()

    # 中文书首页：与英文首页同一张平铺目录（未出中文的页标「英文」指英文页）
    done_slugs = {pg[0] for pg in done}
    toc = [E.toc_html(True, {pg[0]: pg[1] for pg in pages}, titles, done_slugs)]
    idx = ['---', 'layout: owen-psalm130-book', 'book_id: psalm130', f'book_name: "诗篇 130 篇实践讲解"',
           'author: "约翰·欧文（John Owen，1616–1683）"', 'hero: "诗篇 130 篇"',
           'tagline: "约翰·欧文 实践讲解 · A Practical Exposition upon Psalm CXXX"',
           'edition: "1668 年初版 · 据 Goold 编《欧文全集》第 6 卷"',
           f'title: "{BOOK}"', f'en_url: "{BASE}/"', 'zh: true', '---', ''] + toc + [
        '', '<div class="op-note">',
        f'<p class="op-note-zh"><b>文本说明。</b>中译已上线 {len(chs)} / {len(ORDER)} 章{"" if len(chs) == len(ORDER) else "；未译完的页暂只有英文"}。'
        '英文底本是 CCEL（基督教经典电子图书馆）录入本，所据为 Goold 编《欧文全集》第 6 卷；斜体、脚注照该本。'
        '经文照和合本；欧文自己的直译按他的字面译出。书名页、出版许可与 CCEL 所附索引未收。</p>',
        '</div>', '']
    (OUT / 'index.html').write_text('\n'.join(idx), encoding='utf-8')

    for cmd in ('publish_owen_psalm130_en.py', 'build_commentaries_index.py'):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts' / cmd)], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f'{cmd} 失败：{r.stderr[-400:]}')
    print(f'中文 {len(chs)} 章 → {len(done)} 页已写出')


if __name__ == '__main__':
    main()
