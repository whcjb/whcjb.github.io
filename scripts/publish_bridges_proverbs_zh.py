#!/usr/bin/env python3
"""布里奇斯《箴言释义》本站新译：bridges_raw/proverbs/zh_chapters/<页>.md → bridges/proverbs/<页>.md（替换 RTF 中译）

    python3 scripts/publish_bridges_proverbs_zh.py        # translate_bridges_proverbs.py 每译完一页自动调用

- 只替换已译出的页；未译的页仍是改革宗翻译社（RTF）译本，原样不动（文件由 publish_bridges_proverbs.py 生成）；
- URL、背景图（header-img）、版式照旧：layout bridges-chapter——整屏背景图、毛玻璃正文卡、解经单元
  （经文块置顶 + 「注释」竖排按钮展开）、每单元首段首字下沉、经文楷体；
- 一个单元 = 一段经文（可连排几节）+ 其后直到下一段经文的全部解经；锚点 #pv-章-起-止（与 RTF 页相同）；
- 章末脚注（英文修订本保留的原书脚注）排在全部单元之后；
- 页名：英文 conclusion → 中文 summary（「总结」，沿用 RTF 页的 URL）；
- date 取 zh_meta.json（该页译完的时刻）；front matter 写 en_url（layout 不渲染章节页的英文链接）、translation: site；
- 书卷首页只留书名和章节网格（pill_cols: 8），简介正文、出处说明、「本站校订」都撤下。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'bridges_raw' / 'proverbs'
ZH_SRC = RAW / 'zh_chapters'
META = RAW / 'zh_meta.json'
OUT = ROOT / 'bridges' / 'proverbs'
BASE = '/bridges/proverbs'
ORDER = ['preface'] + [str(n) for n in range(1, 32)] + ['conclusion']
BOOK_ZH = '箴言书注释'
AUTHOR = '查理·毕列志（Charles Bridges）'

RE_P = re.compile(r'<p( class="([^"]+)")?>(.*?)</p>', re.S)
RE_VN = re.compile(r'<span class="ec-vn" id="v(\d+)">([^<]*)</span>\s*')


def page(slug):
    return 'summary' if slug == 'conclusion' else slug


def label(slug):
    return {'preface': '前言', 'conclusion': '总结'}.get(slug, f'第 {slug} 章')


def lead(p):
    """首段加首字下沉；段首是引号、书名号、括号的不下沉（下沉的会是标点）。"""
    m = RE_P.match(p)
    if m and not m.group(1) and not re.match(r'[“‘「『《〈（(<]', m.group(3)):
        return '<p class="bridges-lead">' + m.group(3) + '</p>'
    return p


def split_notes(body):
    i = body.find('<div class="bg-notes">')
    return (body, '') if i < 0 else (body[:i].rstrip(), body[i:].strip())


def units(slug, body):
    main, notes = split_notes(body)
    paras = [m.group(0) for m in RE_P.finditer(main)]
    if not slug.isdigit():
        out = '\n\n'.join([lead(paras[0])] + paras[1:])
        return out + ('\n\n' + notes if notes else '')
    out, cur = [], None
    for p in paras:
        m = RE_P.match(p)
        if m.group(2) == 'ec-verse':
            if cur:
                out.append(cur)
            parts = RE_VN.split(m.group(3))
            cur = dict(vv=[(int(parts[k]), parts[k + 2].strip()) for k in range(1, len(parts), 3)], body=[])
        else:
            if cur is None:
                raise SystemExit(f'[{slug}] 第一段经文之前有正文：{p[:80]}')
            cur['body'].append(p)
    out.append(cur)
    html = []
    for u in out:
        a, b = u['vv'][0][0], u['vv'][-1][0]
        ref = f'{a}' if a == b else f'{a}-{b}'
        verses = '\n\n'.join(f'{v} {t}' for v, t in u['vv'])
        body = '\n\n'.join([lead(u['body'][0])] + u['body'][1:]) if u['body'] else ''
        html.append(f'''<div class="bridges-unit" id="pv-{slug}-{ref}" data-ref="箴言 {slug}:{ref}">
<div class="bridges-unit-head" markdown="1">

<div class="bridges-scripture" markdown="1">

{verses}

</div>

</div>

<div class="bridges-body" markdown="1">

{body}

</div>
</div>''')
    return '\n\n'.join(html) + ('\n\n' + notes if notes else '')


def old_header(pg):
    f = OUT / f'{pg}.md'
    m = re.search(r'^header-img: (.+)$', f.read_text(encoding='utf-8'), re.M) if f.exists() else None
    return m.group(1).strip() if m else 'bridges-bg-01.jpg'


def main():
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    done = [s for s in ORDER if (ZH_SRC / f'{s}.md').exists()]
    for i, s in enumerate(ORDER):
        if s not in done:
            continue
        pg = page(s)
        body = (ZH_SRC / f'{s}.md').read_text(encoding='utf-8').strip()
        fm = ['---', 'layout: bridges-chapter', 'book_id: proverbs', f'book_name: {BOOK_ZH}', f'author: "{AUTHOR}"',
              f'header-img: {old_header(pg)}', f'title: "{BOOK_ZH} · {label(s)}"', f'date: {meta[s]}',
              'translation: site']
        fm += [f'chapter: {s}', 'total_chapters: 31'] if s.isdigit() else [f'section: {pg}']
        fm.append(f'en_url: "{BASE}/en/{s}/"')
        if i:
            fm += [f'prev_url: {BASE}/{page(ORDER[i-1])}/', f'prev_label: "{label(ORDER[i-1])}"']
        if i + 1 < len(ORDER):
            fm += [f'next_url: {BASE}/{page(ORDER[i+1])}/', f'next_label: "{label(ORDER[i+1])}"']
        fm.append('---')
        title = '# ' + (f'箴言第 {s} 章' if s.isdigit() else label(s))
        (OUT / f'{pg}.md').write_text('\n'.join(fm) + '\n' + title + '\n\n' + units(s, body) + '\n', encoding='utf-8')
    fix_index(done)
    print(f'{len(done)} 页本站新译已发布：{", ".join(done)}')


def fix_index(done):
    """首页只留书名和章节网格：旧的简介正文、出处说明、「本站校订」都撤下。"""
    f = OUT / 'index.html'
    fm = f.read_text(encoding='utf-8').split('\n---\n', 1)[0] + '\n'
    for key in ('source_note', 'revision_note'):
        fm = re.sub(rf'\n{key}: \|\n(?:  .*\n?)*', '\n', fm)
    fm = re.sub(r'\npill_cols: .*', '', fm.rstrip('\n')) + '\npill_cols: 8'
    f.write_text(fm + '\n---\n', encoding='utf-8')

if __name__ == '__main__':
    main()
