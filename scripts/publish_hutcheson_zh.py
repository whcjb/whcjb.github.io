#!/usr/bin/env python3
"""hutcheson_raw/john/zh_chapters/*.md → hutcheson/john/zh/*.md（中文版）。

    python3 scripts/publish_hutcheson_zh.py

骨架照搬 publish_perkins_zh.py。与英文版共用 hutcheson-chapter / hutcheson-book 两个 layout，
靠 `zh: true` 切换（中文页才挂经文引用弹层）。

- 上下篇导航**只在已译的篇之间串**（指向未译的篇等于送读者去 404）。
- date 取 zh_meta.json 里该篇**实际译完的时刻**；取不到才沿用已发布文件原值，再取不到才用当前时间。
- 正文整章一页 zh/<章>.md（2026-12-03 起与英文版同构，各段原样连排；「历代解经」与对照抽屉按章号找页面），只收已译的段。
- 书的首页 /hutcheson/john/ 换成中文目录，英文目录在 /en/。首页只出目录，不带文本说明与缺字逐条表
  （2026-12-03 用户要求去掉；about() / conj_table() 仍留在 publish_hutcheson_en.py 里备用）。
- 章顶 verse-nav 的中文版数据 _data/hutcheson_john_zh.json 只含已译的页。
- 跑完回调 publish_hutcheson_en.py，让英文页补上「中文版 →」。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_hutcheson_en as pe  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'hutcheson_raw' / 'john'
ZH_RAW = RAW / 'zh_chapters'
META = RAW / 'zh_meta.json'
PAGES = RAW / 'pages_en.json'
EN = ROOT / 'hutcheson' / 'john'
OUT = EN / 'zh'
BOOK_NAME_ZH = '赫奇森《约翰福音注释》'
AUTHOR_ZH = '乔治·赫奇森'
AUTHOR_EN = 'George Hutcheson'   # 页面副标题一律写英文原名（用户 2026-10-16 定）
FM_DATE = re.compile(r'^date:\s*(.+)$', re.M)

FRONT_LABEL = {
    'title': ('书名页', '伦敦，1657'),
    'calamy': ('致基督徒读者', 'Edmund Calamy'),
    'dedication': ('献辞', '致韦姆斯与巴克卢两位伯爵夫人'),
    'reader': ('致读者', AUTHOR_EN),
    'argument': ('论旨', AUTHOR_EN),
    'errata': ('勘误表', AUTHOR_EN),
}


def label(p):
    if 'ch' in p:
        a, b = p['v1'], p['v2']
        return f'约翰福音 {p["ch"]}:{a}' + (f'-{b}' if b != a else '')
    return FRONT_LABEL[p['slug']][0]


def subtitle(p):
    return AUTHOR_EN if 'ch' in p else FRONT_LABEL[p['slug']][1]


# 原书分条「2. …」各自成段——段首「数字 + 点 + 空格」会被 kramdown 当成有序列表、
# 从 1 重新编号（第 2 条显示成 1.）。转义那个点，原样显示（2026-10-19，同雷登）。
RE_OL = re.compile(r'^(\d+)\. ', re.M)


def clean(body: str) -> str:
    # 相邻两段斜体在译文里常被并成 `**`；本书的 `**N**` 是节号粗体，只合并「孤立的」`**`
    body = re.sub(r'(?<![*\d])\*\*(?![*\d])', '', body)
    body = re.sub(r'<<<[^>]*>>>', '', body)
    body = RE_OL.sub(r'\1\\. ', body)
    return body.strip()


def existing_date(path: Path):
    if not path.exists():
        return None
    m = FM_DATE.search(path.read_text(encoding='utf-8')[:800])
    return m.group(1).strip() if m else None


def main():
    pages = json.loads(PAGES.read_text(encoding='utf-8'))
    done = {p.stem for p in ZH_RAW.glob('*.md')}
    names = [p for p in pages if p['slug'] in done]
    if not names:
        sys.exit('zh_chapters 里没有任何已译的篇')
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    now = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True,
                         check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)

    # 与英文版同构（2026-12-03 用户定）：卷首、书末各自成页，正文整章一页（各段原样连排）。
    # 只收已译的段；一章一段都没译就不出该章页。
    site = [p for p in names if 'ch' not in p and p.get('group') == 'front']
    nav = {}
    for ch in range(1, 22):
        secs = [p for p in names if p.get('ch') == ch]
        if not secs:
            continue
        bodies = [clean((ZH_RAW / f'{p["slug"]}.md').read_text(encoding='utf-8')) for p in secs]
        for body in bodies:
            for v in re.findall(r'id="john-\d+-(\d+)"', body):
                nav.setdefault(str(ch), []).append({'v': int(v), 'slug': str(ch)})
        # date：本章最后译完那一段的时刻
        dates = [meta.get(p['slug']) for p in secs if meta.get(p['slug'])]
        site.append(dict(slug=str(ch), ch=ch, v1=1, v2=secs[-1]['v2'], body='\n\n'.join(bodies),
                         date=max(dates) if dates else (existing_date(OUT / f'{ch}.md') or now)))
    site += [p for p in names if 'ch' not in p and p.get('group') == 'tail']

    def zlabel(q):
        return f'约翰福音第 {q["ch"]} 章' if 'ch' in q else label(q)

    for k, p in enumerate(site):
        slug = p['slug']
        path = OUT / f'{slug}.md'
        date = p.get('date') or meta.get(slug) or existing_date(path) or now
        fm = ['---', 'layout: hutcheson-chapter', 'book_id: john',
              f'book_name: "{BOOK_NAME_ZH}"', f'title: "{zlabel(p)}"',
              f'subtitle: "{subtitle(p)}"', f'date: {date}']
        if 'ch' in p:
            fm += [f'chapter: {p["ch"]}', f'verse_from: {p["v1"]}', f'verse_to: {p["v2"]}']
        if k > 0:
            q = site[k - 1]
            fm += [f'prev_url: "/hutcheson/john/zh/{q["slug"]}/"', f'prev_label: "{zlabel(q)}"']
        if k + 1 < len(site):
            q = site[k + 1]
            fm += [f'next_url: "/hutcheson/john/zh/{q["slug"]}/"', f'next_label: "{zlabel(q)}"']
        fm += [f'en_url: "/hutcheson/john/{slug}/"', 'zh: true', '---']
        # 书名页：照英文扉页（1657 原书版式）的分行、字号手排中文版（manual_pages/title_zh.html）
        tp = RAW / 'manual_pages' / f'{slug}_zh.html'
        if 'ch' in p:
            body = p['body']
        elif tp.exists():
            body = tp.read_text(encoding='utf-8').strip()
        else:
            body = clean((ZH_RAW / f'{slug}.md').read_text(encoding='utf-8'))
        path.write_text('\n'.join(fm) + '\n\n' + pe.margin_to_notes(body) + '\n', encoding='utf-8')
    # 旧的按段页撤下（旧网址由 404.html 跳到整章页该节）
    for f in OUT.glob('*-*.md'):
        if re.fullmatch(r'\d+-\d+', f.stem):
            f.unlink()
    (ROOT / '_data' / 'hutcheson_john_zh.json').write_text(
        json.dumps(nav, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    (EN / 'index.html').write_text(build_index(names, pages), encoding='utf-8')
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'publish_hutcheson_en.py'), '--apply'],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 英文页回调失败：' + r.stderr[-300:], file=sys.stderr)
    # 对照抽屉里中文版的章范围（ch_to）随已译章数增长：每次发布都重建「历代解经」数据
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build_commentaries_index.py')],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print('⚠️ 历代解经数据重建失败：' + r.stderr[-300:], file=sys.stderr)
    print(f'发布中文 {len(names)}/{len(pages)} 篇 → {OUT}')


def build_index(names, pages):
    out = ['---', 'layout: hutcheson-book', 'book_id: john', f'book_name: "{BOOK_NAME_ZH}"',
           f'author: "{AUTHOR_ZH}（George Hutcheson，1615–1674）· 爱丁堡福音牧师"',
           'edition: "An Exposition of the Gospel of Jesus Christ according to John · 伦敦 Ralph Smith，1657"',
           f'title: "{BOOK_NAME_ZH}"', 'en_url: "/hutcheson/john/en/"', 'zh: true', '---', '']
    url = lambda slug: f'{{{{ site.baseurl }}}}/hutcheson/john/zh/{slug}/'
    front = [p for p in names if p['slug'] in ('title', 'calamy', 'dedication', 'reader', 'argument')]
    tail = [p for p in names if p['slug'] == 'errata']
    chs = sorted({p['ch'] for p in names if 'ch' in p})
    out += pe.index_nav([(url(p['slug']), label(p)) for p in front], [(url(ch), ch) for ch in chs],
                        [(url(p['slug']), label(p)) for p in tail], 'zh')
    if len(names) < len(pages):   # 全书译完就不再挂进度
        out.append(f'<p class="hc-progress">中译已上线 {len(names)} / {len(pages)} 篇，逐篇推进；未译的篇见'
                   '<a href="{{ site.baseurl }}/hutcheson/john/en/">英文版</a>。</p>')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    main()
