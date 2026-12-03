#!/usr/bin/env python3
"""bonar_raw/psalms/zh_chapters/<篇>.md → bonar/psalms/zh/<篇>.md（中文版）+ zh/index.html（中文书首页）。

与英文版共用 bonar-chapter / bonar-book 两个 layout，靠 `zh: true` 切换（中文页挂经文引用弹层，layout 里已接）。
上下篇导航只在已译的篇之间串；date 取 zh_meta.json 里该篇实际译完的时刻。
跑完回调 publish_bonar_en.py（英文页挂 zh_url）与 build_commentaries_index.py（历代解经入口有中文就指中文）。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sect_names   # noqa: E402
import publish_bonar_en   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'bonar_raw' / 'psalms'
ZH_RAW = RAW / 'zh_chapters'
EN = ROOT / 'bonar' / 'psalms'
OUT = EN / 'zh'
META = RAW / 'zh_meta.json'
ORDER = ['preface'] + [str(n) for n in range(1, 120)] + ['degrees'] + [str(n) for n in range(120, 151)]
BOOK = '博纳尔《诗篇中的基督与教会》'
ORIG_NAME = re.compile(r"（([A-Za-zÀ-ÿÆæŒœ][A-Za-zÀ-ÿÆæŒœ .,'’&-]*)）")


def title(slug):
    return {'preface': '序言', 'degrees': '上行之诗'}.get(slug, f'诗篇第 {slug} 篇')


def short(slug):
    return {'preface': '序言', 'degrees': '上行之诗'}.get(slug, f'第 {slug} 篇')


def fm_value(text, key):
    m = re.search(rf'^{key}: (.*)$', text, re.M)
    return m.group(1).strip() if m else None


def main():
    done = [s for s in ORDER if (ZH_RAW / f'{s}.md').exists()]
    if not done:
        sys.exit('zh_chapters 里没有任何已译的篇')
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    now = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    quotes = json.loads((RAW / 'print_quotes.json').read_text(encoding='utf-8'))
    for k, s in enumerate(done):
        en = (RAW / 'en_chapters' / f'{s}.md').read_text(encoding='utf-8')   # 未套版式的英文正文
        fm = ['---', 'layout: bonar-chapter', 'book_id: psalms', f'book_name: "{BOOK}"',
              f'title: "{title(s)}"', f'date: {meta.get(s, now)}']
        tn = fm_value(en, 'title_note')
        if tn:
            fm.append(f'title_note: {tn}')
        if k > 0:
            fm += [f'prev_url: "/bonar/psalms/zh/{done[k - 1]}/"', f'prev_label: "{short(done[k - 1])}"']
        if k + 1 < len(done):
            fm += [f'next_url: "/bonar/psalms/zh/{done[k + 1]}/"', f'next_label: "{short(done[k + 1])}"']
        fm += [f'en_url: "/bonar/psalms/{s}/"', 'zh: true', 'print: true']
        if s == 'preface':
            fm.append('print_cls: bn-pref')
        fm.append('---')
        body = (ZH_RAW / f'{s}.md').read_text(encoding='utf-8').strip()
        body = ORIG_NAME.sub(r'<span class="bn-orig">（\1）</span>', body)
        body = sect_names.annotate(body, en, 'bn-orig')
        # 译稿里偶有字落在 </p> 外（第 21 篇「这正是</p>的意思：」），套版式只收段内文字，先并回前一段，不丢字
        body = re.sub(r'</p>([^<\n]+)(?=\n)', r'\1</p>', body)
        # 版式照英文页（publish_bonar_en.print_format，1859 印本体例；用户 2026-12-03「中文的版式严格按照英文重新排版」）：
        # 中英段落逐段对应才套，引文段号、注号记号都取英文的
        shape = lambda t: [(c or '') + ('V' if 'bn-vr' in p[:40] else '') for c, p in
                           re.findall(r'<p( class="[^"]*")?>(.*?)</p>', t.split('<div class="bn-notes">')[0], re.S)]
        if shape(body) != shape(en.split('---\n', 2)[2]):
            sys.exit(f'{s}：中英段落结构对不上，不能照英文套版式')
        sym = dict(re.findall(r'href="#fn-(\d+)" id="fnref-\1">([^<]+)<', (EN / f'{s}.md').read_text(encoding='utf-8')))
        body = publish_bonar_en.print_format(dict(slug=s, sym=sym, body=body, title_note=tn), quotes, zh_title=title(s))
        (OUT / f'{s}.md').write_text('\n'.join(fm) + '\n\n' + body + '\n', encoding='utf-8')

    # 中文书首页：目录（与英文版同一套五卷方块，未译的篇虚线指英文页）+ 文本说明（中文段与改动表）
    ed = publish_bonar_en.editor_details(publish_bonar_en.tsv('manual_fixes.tsv'), '编者改动逐条表')
    prog = '' if len(done) == len(ORDER) else f'<p class="bn-prog">中译已上线 {len(done)} / {len(ORDER)} 篇；未译的篇暂只有英文。</p>\n'
    idx = ['---', 'layout: bonar-book', 'book_id: psalms', f'book_name: "{BOOK}"', f'title: "{BOOK}"',
           'author: "安德鲁·博纳尔（Andrew A. Bonar，1810–1892）"',
           'edition: "Christ and His Church in the Book of Psalms · 伦敦 1859"',
           'en_url: "/bonar/psalms/"', 'zh: true', '---', '',
           publish_bonar_en.toc_html(set(done), zh=True),
           f'<div class="bn-note">\n<h2 class="bn-group">版本与校勘</h2>\n{prog}{publish_bonar_en.note_html("zh")}\n{ed}\n</div>', '']
    (OUT / 'index.html').write_text('\n'.join(idx), encoding='utf-8')

    for cmd in (['publish_bonar_en.py'], ['build_commentaries_index.py']):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts' / cmd[0])], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f'{cmd[0]} 失败：{r.stderr[-400:]}')
    print(f'中文 {len(done)} 篇已写出')


if __name__ == '__main__':
    main()
