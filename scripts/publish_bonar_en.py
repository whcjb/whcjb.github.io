#!/usr/bin/env python3
"""博纳尔《诗篇中的基督与教会》英文版发布：bonar_raw/psalms → bonar/psalms/

    python3 scripts/publish_bonar_en.py

输入：
  units.json            Monergism 录入本正文（extract_bonar.py），希伯来文是 ⟪id⟫ 占位
  hebrew_fixes.tsv      希伯来文看 1859 初版定稿（没列的 id 用 work/hebrew_runs.json 的重建结果）
  notes_1859.tsv        1859 初版脚注（bonar_notes_build.py 生成）
  work/note_sites.json  录入本里每个注号的位置（单元、段号、前后文）
  manual_fixes.tsv      编者改正：单元 psalm-N 的套正文，note-N 的已在 notes_1859 里套过；
                        首页的编者改动表列全部 editor 条目
  index_note.md         首页文本说明（中英两段 + 中文条目列表）
  print_quotes.json     印本里小号缩排的引文段（bonar_print_quotes.py 据 hOCR 生成）
输出：
  bonar/psalms/index.html、preface.md、1.md … 150.md、degrees.md（照 1859 印本版式，见 print_format）
  bonar_raw/psalms/en_chapters/<页>.md  未套版式的同一正文——翻译脚本与中文发布脚本的底本
                        （英文页套版式会拆段、加标记，底本若跟着变，已译各段就对不上了；司布真 12-03 踩过）
"""
import html
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'bonar_raw' / 'psalms'
OUT = ROOT / 'bonar' / 'psalms'
BOOK_NAME = 'Bonar on the Psalms'
BASE = '/bonar/psalms'
CH_DIR = RAW / 'en_chapters'


def tsv(name):
    return [l.rstrip('\n').split('\t') for l in open(RAW / name, encoding='utf-8')
            if l.strip() and not l.startswith('#')]


def hebrew_map():
    runs = {r['id']: r['text'] for r in json.load(open(RAW / 'work' / 'hebrew_runs.json'))}
    for r in tsv('hebrew_fixes.tsv'):
        runs[int(r[0])] = r[1]
    return runs


def he(s):
    return f'<span class="bn-he" lang="he" dir="rtl">{s}</span>'


HEB = re.compile(r'[֐-׿יִ-ﭏ]+(?:[\s־]+[֐-׿יִ-ﭏ]+)*')


def inline_note(t):
    """脚注正文：*斜体* → <em>，「 / 」→ 换行，希伯来文包 rtl。"""
    t = html.escape(t, quote=False)
    t = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', t)
    t = t.replace(' / ', '<br>')
    return HEB.sub(lambda m: he(m.group(0)), t)


def norm_para(p):
    p = p.replace('⁣', '')
    p = re.sub(r'-\n', '-', p)
    return re.sub(r'\s*\n\s*', ' ', p).strip()


def unit_key(u):
    return 'preface' if u['type'] == 'preface' else 'songs-of-degrees' if u['type'] == 'section' else f"psalm-{u['num']}"


def main():
    units = json.load(open(RAW / 'units.json', encoding='utf-8'))
    heb = hebrew_map()
    notes = {int(r[0]): r[1] for r in tsv('notes_1859.tsv')}
    dup = {int(r[0]) for r in tsv('notes_map.tsv') if r[1].startswith('DUP')}
    sites = json.load(open(RAW / 'work' / 'note_sites.json'))
    fixes = [r for r in tsv('manual_fixes.tsv')]
    stamp = datetime.now().strftime('%Y-%m-%d %H:%M')

    # 录入本第 18 篇第 2 段是页间误断（「1 Sam. / 23:28)」），并回上一段
    for u in units:
        if u['type'] == 'psalm' and u['num'] == 18 and u['paras'][2].startswith('23:28)'):
            u['paras'][1] = u['paras'][1].rstrip() + ' ' + u['paras'].pop(2)
            for s in sites:
                if s['unit'] == 'psalm-18' and isinstance(s['para'], int) and s['para'] >= 2:
                    s['para'] = s['para'] - 1 if s['para'] > 2 else 1

    by_unit = {}
    for s in sites:
        by_unit.setdefault(s['unit'], []).append(s)

    OUT.mkdir(parents=True, exist_ok=True)
    pages, bad = [], []
    for u in units:
        key = unit_key(u)
        paras = [norm_para(p) for p in u['paras']]
        for r in fixes:
            if r[0] == key and r[4] == 'editor':
                hits = [i for i, p in enumerate(paras) if r[1] in p]
                if len(hits) != 1 or paras[hits[0]].count(r[1]) != 1:
                    bad.append(f'{key}: 编者改正「{r[1]}」命中 {len(hits)} 段')
                    continue
                paras[hits[0]] = paras[hits[0]].replace(r[1], r[2])
        # 注号落位：按出现先后编号（每页从 1 起）
        local, title_note = [], None
        for s in sorted(by_unit.get(key, []), key=lambda s: s['n']):
            local.append(s)
        k = 0
        marks = {}   # 段号 → [(在段中的位置, 记号长度, 本页号, 全书号)]
        for s in local:
            n = s['n']
            if n in dup:
                k_here = None
            else:
                k += 1
                k_here = k
            if s['para'] == 'head':
                title_note = (k_here, n)
                continue
            pi = s['para']
            p = paras[pi]
            raw_before = re.sub(r'\s*\n\s*', ' ', re.sub(r'-\n', '-', s['before'].replace('\u2063', '')))
            ctx = raw_before + s['mark']
            pos = p.find(ctx)
            if pos < 0 or p.find(ctx, pos + 1) >= 0:
                # 前文里有行尾连字符等写法差异时，只取末尾 25 字再试（仍须唯一命中）
                ctx = raw_before[-25:] + s['mark']
                pos = p.find(ctx)
                if pos < 0 or p.find(ctx, pos + 1) >= 0:
                    bad.append(f'{key}: 注 {n} 落位失败')
                    continue
            at = pos + len(ctx) - len(s['mark'])
            marks.setdefault(pi, []).append((at, len(s['mark']), k_here, n))
        body = []
        for i, p in enumerate(paras):
            segs, last = [], 0
            for at, ln, kk, n in sorted(marks.get(i, [])):
                seg = p[last:at]
                segs.append(html.escape(seg.rstrip() if kk is not None else seg, quote=False))
                if kk is not None:
                    segs.append(f'\x00{kk}\x00')
                last = at + ln
            segs.append(html.escape(p[last:], quote=False))
            t = ''.join(segs)
            t = re.sub(r'⟪(\d+)⟫', lambda m: he(heb[int(m.group(1))]), t)
            t = re.sub(r'\x00(\d+)\x00',
                       lambda m: f'<sup class="bn-fn"><a href="#fn-{m.group(1)}" id="fnref-{m.group(1)}">{m.group(1)}</a></sup>', t)
            m = re.match(r'^(\d+(?:–\d+)?)\s+(?=[A-Z(“"\'(])', t)
            if m and (i == 0 or key == 'psalm-119'):
                t = f'<span class="bn-vr">{m.group(1)}</span>' + t[m.end():]
            # 篇旨：初版每篇末另起一行斜体印出（「…we may inscribe as the title of this Psalm,」之后），
            # 录入本丢了斜体、成了普通段落 → 末段且上一段以字母或逗号收尾的，标作 bn-sum
            is_sum = (i == len(paras) - 1 and i > 0 and re.search(r'[A-Za-z,]$', paras[i - 1].strip()))
            body.append(f'<p class="bn-sum">{t}</p>' if is_sum else f'<p>{t}</p>')
        foot = []
        for s in local:
            n = s['n']
            if n in dup:
                continue
            kk = sum(1 for x in local if x['n'] <= n and x['n'] not in dup)
            foot.append(f'<p id="fn-{kk}"><a class="bn-back" href="#fnref-{kk}">{kk}</a>{inline_note(notes[n])}</p>')
        if foot:
            body.append('<div class="bn-notes">\n' + '\n'.join(foot) + '\n</div>')
        if key == 'preface':
            slug, title = 'preface', 'Preface'
        elif key == 'songs-of-degrees':
            slug, title = 'degrees', 'The Songs of Degrees'
        else:
            slug, title = str(u['num']), f"Psalm {u['num']}"
        sym = {}
        for s in local:
            if s['n'] not in dup:
                sym[str(sum(1 for x in local if x['n'] <= s['n'] and x['n'] not in dup))] = s['mark']
        pages.append(dict(slug=slug, title=title, body='\n\n'.join(body), sym=sym,
                          title_note=title_note[0] if title_note else None))
    if bad:
        print('\n'.join(bad))
        raise SystemExit(1)

    zh_done = {p.stem for p in (RAW / 'zh_chapters').glob('*.md')}
    quotes = json.loads((RAW / 'print_quotes.json').read_text(encoding='utf-8'))
    for i, pg in enumerate(pages):
        old = OUT / f'{pg["slug"]}.md'
        m = re.search(r'^date: (.+)$', old.read_text(encoding='utf-8'), re.M) if old.exists() else None
        fm = ['---', 'layout: bonar-chapter', 'book_id: psalms', f'book_name: "{BOOK_NAME}"',
              f'title: "{pg["title"]}"', f'date: {m.group(1) if m else stamp}']   # 重跑不改已发布页的日期
        if pg['slug'] in zh_done:
            fm.append(f'zh_url: "{BASE}/zh/{pg["slug"]}/"')
        if pg['title_note']:
            fm.append(f'title_note: {pg["title_note"]}')
        if i > 0:
            fm += [f'prev_url: "{BASE}/{pages[i-1]["slug"]}/"', f'prev_label: "{pages[i-1]["title"]}"']
        if i + 1 < len(pages):
            fm += [f'next_url: "{BASE}/{pages[i+1]["slug"]}/"', f'next_label: "{pages[i+1]["title"]}"']
        fm.append('---')
        CH_DIR.mkdir(exist_ok=True)
        (CH_DIR / f'{pg["slug"]}.md').write_text('\n'.join(fm) + '\n\n' + pg['body'] + '\n', encoding='utf-8')
        fm.insert(-1, 'print: true')
        if pg['slug'] == 'preface':
            fm.insert(-1, 'print_cls: bn-pref')        # 序言印本用大一号字（hOCR 62 对正文 55）
        (OUT / f'{pg["slug"]}.md').write_text('\n'.join(fm) + '\n\n' + print_format(pg, quotes) + '\n', encoding='utf-8')

    write_index(pages, fixes)
    print(len(pages), 'pages;', sum(p['body'].count('class="bn-fn"') for p in pages)
          + sum(1 for p in pages if p['title_note']), 'note refs')


# ── 照 1859 Nisbet 印本版式（用户 2026-12-03：「对照 pdf，把排版严格按照 pdf 改了，字号，字体，缩进，标题等严格与 pdf 一致」）──
# 证人 IA christhischurchi00bona：hOCR 量字号、缩进，看过的叶记在 bonar_raw/psalms/layout_pages.tsv。只作用于英文发布页。
#   · 篇题「PSALM CXX.」全大写罗马数字居中；序言「PREFACE.」、总论「SONGS OF DEGREES.」同。第 119 篇题下一行小号大写副题。
#   · 印本篇首印整篇经文（小号），录入本只剩节号范围「1–6」→ 在经文的位置另起一行小号居中印范围；第 119 篇各段同。
#   · 经文之后（及序言、总论）首段首词大首字母 + 小型大写（录入本作全大写 THE → The 套小型大写）。
#   · 文中引文（多为诗体逐行）小号、左缩，前后略空：段号见 print_quotes.json，段首对不上就报错。
#   · 上行之诗总论的十五篇总览：「Psa. 120.—…」悬挂缩进，两行分组语居中。
#   · 脚注注号照印本的 * † ‡（每印本页重起；录入本保留了原记号）。
#   · 录入本没有的卷首卷末照印本补（用户 2026-12-03「title page，献词，等 pdf 所有的原文，站上没有的，都照 pdf 加上」；
#     看图结论见 layout_pages.tsv n6/n7/n16/n473）：序言页前补书名页与书名页背面印刷所行；第 1 篇篇题上补正文首页的书名三行；
#     第 150 篇末补卷末印刷所行。印本无献词、无目录。只出英文页（同司布真：卷首原文不进中文页）。
FM_TITLE = ('<div class="bn-fm">\n<h2 class="bn-fm-lab" id="title">Title Page</h2>\n<div class="bn-tp">'
            '<p class="tp-big">CHRIST AND HIS CHURCH</p><p class="tp-tiny">IN THE</p><p class="tp-big tp-wide">BOOK OF PSALMS.</p>'
            '<p class="tp-tiny tp-by">BY</p><p class="tp-auth">REV. ANDREW A. BONAR,</p>'
            '<p class="tp-tiny">AUTHOR OF THE MEMOIR OF THE REV. R. M. M‘CHEYNE, ETC.</p>'
            '<p class="tp-city">LONDON :</p><p class="tp-pub">JAMES NISBET &amp; CO., BERNERS STREET.</p><p class="tp-tiny tp-year">MDCCCLIX.</p>'
            '</div>\n<div class="bn-tp bn-verso"><p class="tp-tiny">EDINBURGH : PRINTED BY JOHN GREIG AND SON.</p></div>\n</div>')
FM_HEAD = ('<div class="bn-head1"><p class="tp-big">CHRIST AND HIS CHURCH</p><p class="tp-tiny">IN THE</p>'
           '<p class="tp-big">BOOK OF PSALMS.</p><p class="tp-rule"></p></div>')
FM_END = '<div class="bn-fm bn-colophon"><div class="bn-tp bn-verso"><p class="tp-tiny">EDINBURGH : PRINTED BY JOHN GREIG &amp; SON.</p></div></div>'
ROMAN = [(100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]


def roman(n):
    out = ''
    for v, r in ROMAN:
        while n >= v:
            out, n = out + r, n - v
    return out


def lead_sc(t):
    """段首全大写的首词 → 首字母大写其余小写，套小型大写（印本「WE could」= 大 W + 小型大写 E）。"""
    m = re.match(r'([A-Z])([A-Z’\']+)\b', t)
    return t if not m else f'<span class="bn-lead">{m.group(1)}{m.group(2).lower()}</span>{t[m.end():]}'


def print_format(pg, quotes, zh_title=None):
    """zh_title：中文页（publish_bonar_zh.py 调用）的篇题。中英段落一一对应（发布前由调用方核过），
    引文段号照英文用，段首文字不核。"""
    slug, sym = pg['slug'], pg['sym']
    head, _, notes = pg['body'].partition('<div class="bn-notes">')
    ps = re.findall(r'<p( class="[^"]*")?>(.*?)</p>', head, re.S)
    q = {} if slug == 'degrees' else quotes.get(slug, {})
    for k, pre in ({} if zh_title else q).items():
        got = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<sup.*?</sup>', '', ps[int(k)][1]))).strip()[:30]
        if got != pre:
            raise SystemExit(f'{slug} 第 {k} 段段首「{got}」与 print_quotes.json「{pre}」对不上：先重跑 bonar_print_quotes.py')
    fn = '' if not pg['title_note'] else (f'<sup class="bn-fn"><a href="#fn-{pg["title_note"]}" id="fnref-{pg["title_note"]}">'
                                           f'{sym.get(str(pg["title_note"]), "*")}</a></sup>')
    title = zh_title or {'preface': 'PREFACE.', 'degrees': 'SONGS OF DEGREES.'}.get(slug) or f'PSALM {roman(int(slug))}.'
    cls = {'preface': ' bn-pt-pref', 'degrees': ' bn-pt-deg'}.get(slug, '')
    out = [f'<h1 class="bn-ptitle{cls}">{title}{fn}</h1>']
    if not zh_title and slug == 'preface':
        out.insert(0, FM_TITLE)
    if not zh_title and slug == '1':
        out.insert(0, FM_HEAD)
    lead = slug in ('preface', 'degrees')
    for k, (c, p) in enumerate(ps):
        c = (c or '').strip()
        if slug == '119' and k == 0:
            out.append(f'<p class="bn-pssub">{p}</p>')
            lead = True
            continue
        m = re.match(r'<span class="bn-vr">(.*?)</span>', p)
        if m:
            out.append(f'<p class="bn-range">{m.group(1)}</p>')
            p, lead = p[m.end():], True
        if lead and not c:
            p, lead = lead_sc(p), False
        if slug == 'degrees' and p.startswith('Psa. '):
            out.append(f'<p class="bn-syn">{p}</p>')
        elif slug == 'degrees' and p.endswith('—') and len(p) < 70:
            out.append(f'<p class="bn-syn-hd">{p}</p>')
        elif str(k) in q:
            out.append(f'<p class="bn-q">{p}</p>')
        else:
            out.append(f'<p {c}>{p}</p>' if c else f'<p>{p}</p>')
    h = '\n\n'.join(out)
    if notes:
        h += '\n\n<div class="bn-notes">' + notes
    if not zh_title and slug == '150':
        h += '\n\n' + FM_END
    # 注号：正文 sup 与页末回链都显示印本记号
    h = re.sub(r'(<sup class="bn-fn"><a href="#fn-(\d+)" id="fnref-\2">)\2(</a>)', lambda m: m.group(1) + sym[m.group(2)] + m.group(3), h)
    return re.sub(r'(<a class="bn-back" href="#fnref-(\d+)">)\2(</a>)', lambda m: m.group(1) + sym[m.group(2)] + m.group(3), h)


def md_inline(t):
    t = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'\*([^*]+)\*', r'<i>\1</i>', t)
    return HEB.sub(lambda m: he(m.group(0)), t)


def fix_where(unit):
    if unit.startswith('note-'):
        return '脚注 ' + unit[5:]
    return {'preface': '序言', 'songs-of-degrees': '上行之诗'}.get(unit) or unit.replace('psalm-', '第 ') + ' 篇'


# 诗篇按希伯来传统分五卷（各卷以颂赞结尾：41:13、72:19、89:52、106:48、150）
PSALM_BOOKS = [(1, 41), (42, 72), (73, 89), (90, 106), (107, 150)]
ZH_ROMAN = '一二三四五'


def psalm_summary(path):
    """篇末博纳尔给该篇拟的题名（`.bn-sum`），做目录方块的悬停提示；没有就空。"""
    if not path.exists():
        return ''
    m = re.findall(r'<p class="bn-sum">(.*?)</p>', path.read_text(encoding='utf-8'), re.S)
    return html.escape(re.sub(r'<[^>]+>', '', m[-1]).strip()) if m else ''


def toc_html(done, zh):
    """书首页目录：五卷各一个区块（.bn-vol），bonar-book layout 的脚本把它们做成标签页（照司布真诗篇首页，用户 2026-12-03）。
    序言放在卷一卷头右侧的按钮（如司布真的 Front Matter）；上行之诗总论排在第 120 篇前、占两格。
    中文版里未译的篇（不在 done 里）画虚线、指英文页。中英两个生成器共用。"""
    base = BASE + ('/zh' if zh else '')

    def href(slug):
        return f'{{{{ site.baseurl }}}}{base if slug in done else BASE}/{slug}/'

    def tile(slug, label, num, cls='bn-tile'):
        if slug in done:
            src = OUT / ('zh' if zh else '') / f'{slug}.md'
            tip = psalm_summary(src)
            t = f' title="{tip}"' if tip else ''
            return f'  <a class="{cls}" href="{href(slug)}"{t}><span>{label}</span>{num}</a>'
        return (f'  <a class="{cls} bn-tile-other" href="{href(slug)}" title="尚未翻译，先看英文">'
                f'<span>English</span>{num}</a>')

    out = ['<div class="bn-vols">']
    for k, (a, b) in enumerate(PSALM_BOOKS):
        no = f'卷{ZH_ROMAN[k]}' if zh else f'Book {"I II III IV V".split()[k]}'
        rng = f'第 {a}–{b} 篇' if zh else f'Psalms {a}–{b}'
        out += ['<section class="bn-vol">', '<div class="bn-vol-head">',
                f'<h2 class="bn-vol-no">{no}</h2>', f'<span class="bn-vol-range">{rng}</span>']
        if k == 0:
            other = '' if 'preface' in done else ' class="bn-tile-other" title="尚未翻译，先看英文"'
            out.append(f'<span class="bn-vol-front"><a{other} href="{href("preface")}">{"序言" if zh else "Preface"}</a></span>')
        out += ['</div>', '<div class="bn-grid">']
        for n in range(a, b + 1):
            if n == 120:
                out.append(tile('degrees', 'Songs of Degrees' if zh else '上行之诗',
                                '上行之诗' if zh else 'Songs of Degrees', 'bn-tile bn-tile-span'))
            out.append(tile(str(n), 'Psalm', n))
        out += ['</div>', '</section>']
    out.append('</div>')
    return '\n'.join(out)


def note_html(lang):
    """index_note.md 里 `## en` / `## zh` 一节渲染成首页「版本与校勘」的 HTML。
    zh 节的「- **项目**　说明」条目渲染成两栏 <dl>；其余段落照常。"""
    src = re.sub(r'<!--.*?-->', '', (RAW / 'index_note.md').read_text(encoding='utf-8'), flags=re.S)
    sect = re.search(rf'^## {lang}\n(.*?)(?=^## |\Z)', src, re.S | re.M).group(1).strip()
    out = []
    for block in sect.split('\n\n'):
        lines = block.strip().split('\n')
        items = [re.match(r'- \*\*(.+?)\*\*\s*(.*)', l) for l in lines]
        if all(items):
            out.append('<dl class="bn-facts">' + ''.join(
                f'<dt>{m.group(1)}</dt><dd>{md_inline(m.group(2))}</dd>' for m in items) + '</dl>')
        elif all(l.startswith('- ') for l in lines):
            out.append('<ul>' + ''.join(f'<li>{md_inline(l[2:])}</li>' for l in lines) + '</ul>')
        else:
            out.append(f'<p>{md_inline(" ".join(lines))}</p>')
    return '\n'.join(out)


def editor_details(fixes, label):
    """首页可展开的编者改动表：manual_fixes.tsv 里类别 editor 的全部条目。"""
    rows = [r for r in fixes if len(r) > 4 and r[4] == 'editor']
    tbl = ''.join(
        f'<tr><td>{fix_where(r[0])}</td>'
        f'<td>{md_inline(html.escape(r[1], quote=False))}</td><td>{md_inline(html.escape(r[2], quote=False))}</td>'
        f'<td>{html.escape(r[3], quote=False)}</td></tr>' for r in rows)
    return (f'<details class="bn-ed"><summary>{label} <b>{len(rows)}</b></summary>\n'
            f'<table><thead><tr><th>位置</th><th>原样</th><th>改作</th><th>依据</th></tr></thead><tbody>{tbl}</tbody></table></details>')


def write_index(pages, fixes):
    note = note_html('en')
    ed = editor_details(fixes, 'Editorial changes')
    toc = toc_html(set(p['slug'] for p in pages), zh=False)
    out = f'''---
layout: bonar-book
book_id: psalms
book_name: "Christ and His Church in the Book of Psalms"
author: "Andrew A. Bonar (1810–1892)"
edition: "London: James Nisbet, 1859"
title: "Bonar on the Psalms"
{'zh_url: "' + BASE + '/zh/"' + chr(10) if (OUT / 'zh' / 'index.html').exists() else ''}---

{toc}
<div class="bn-note">
<h2 class="bn-group">About this Text</h2>
{note}
{ed}
</div>
'''
    (OUT / 'index.html').write_text(out, encoding='utf-8')


if __name__ == '__main__':
    main()
