#!/usr/bin/env python3
"""司布真《大卫的宝库》中文版发布：spurgeon_raw/psalms/zh_chapters/<页>.md → spurgeon/psalms/zh/<页>.md

zh_chapters 由 scripts/translate_spurgeon_psalms.py 生成（斜体是 *…*，节标题已按表译）。本脚本：
  - *…* 转回 <em>（页面是 HTML 段落，kramdown 不处理块内 markdown）；
  - 前言：date 取 zh_meta.json（每篇真正译完的时刻）；上一篇 / 下一篇只链已有中文页的；
  - 中文目录 spurgeon/psalms/zh/index.html：照英文目录的结构，已译的指中文页，未译的虚线格指英文页；
  - 给已译篇的英文页、英文目录补 zh_url（版式据此显示「中文版 →」）。
跑完再跑 build_commentaries_index.py，「历代解经」入口即改指中文目录。

用法：python3 scripts/publish_spurgeon_psalms_zh.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from translate_spurgeon_psalms import all_slugs   # noqa: E402
import spurgeon_print_format as PF                 # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'spurgeon_raw' / 'psalms'
SRC = RAW / 'zh_chapters'
EN = ROOT / 'spurgeon' / 'psalms'
OUT = EN / 'zh'
META = RAW / 'zh_meta.json'


def em(t: str) -> str:
    """标签外的 *…* → <em>…</em>。"""
    parts = re.split(r'(<[^<>]+>)', t)
    return ''.join(p if p.startswith('<') else re.sub(r'\*([^*\n]+?)\*', r'<em>\1</em>', p) for p in parts)


def fix_stray(slug: str, body: str) -> str:
    """模型偶尔把斜体星号对错，em() 之后剩单个 `*` 露在页面上。逐段对英文：英文那段本来没有字面星号的，
    才删中文里落单的星号（英文页全书有 26 处字面星号，如注号，不能一律删）。"""
    en = PF.base_body(slug) if slug != 'preface' and not slug.startswith('vol') else \
        (EN / f'{slug}.md').read_text(encoding='utf-8').split('\n---\n', 1)[1]     # 英文底本（未套印本版式，与中文逐块对应）
    en_blocks = [b.strip() for b in en.split('\n\n') if b.strip() and not b.strip().startswith('<div class="td-fm">')]
    zh_blocks = body.split('\n\n')
    if len(en_blocks) != len(zh_blocks):
        print(f'  ⚠ {slug}: 中英块数不等（{len(en_blocks)}/{len(zh_blocks)}），不修星号', file=sys.stderr)
        return body
    n = 0
    for i, (e, z) in enumerate(zip(en_blocks, zh_blocks)):
        if '*' in re.sub(r'<[^<>]+>', '', e):
            continue
        parts = re.split(r'(<[^<>]+>)', z)
        k = sum(p.count('*') for p in parts if not p.startswith('<'))
        if k:
            zh_blocks[i] = ''.join(p if p.startswith('<') else p.replace('*', '') for p in parts)
            n += k
    if n:
        print(f'  {slug}: 去掉落单星号 {n} 个', file=sys.stderr)
    return '\n\n'.join(zh_blocks)


def sec_titles(slug: str, body: str) -> str:
    """节标题（<h2 class="td-sec">）一律按英文底本查表重写，不用模型译的：第 119 篇每组的
    「EXPOSITION OF VERSES 1 TO 8」「NOTES ON VERSES 1 TO 8」不在翻译脚本的表里，曾送模型，
    译出「札记 / 注释 / 解经札记 / 解经札记与警句」四种（12-04 查出）。中英逐块对应，按块号取英文标题。"""
    from translate_spurgeon_psalms import sec_zh
    if slug == 'preface' or slug.startswith('vol'):
        return body
    en = [b.strip() for b in PF.base_body(slug).split('\n\n') if b.strip() and not b.strip().startswith('<div class="td-fm">')]
    zh = body.split('\n\n')
    if len(en) != len(zh):
        return body                                   # 块数不等由 apply_zh 报错
    for i, (e, z) in enumerate(zip(en, zh)):
        m = re.match(r'^(<h2 class="td-sec"[^>]*>)([^<]*)</h2>$', e)
        if m and not z.startswith('<h2'):
            continue
        if m:
            t = sec_zh(slug, m.group(2))
            if t:
                zh[i] = f'{m.group(1)}{t}</h2>'
            continue
        # 第 119 篇札记的「Whole eight verses, 1-8.」：印本版式表不改这种标签，模型各译各的（「第1至8节全段。」
        # 「全段八节，第1至8节。」），按英文统一
        m = re.match(r'<p><b class="td-v">Whole eight verses, (\d+)\s*[-–—]\s*(\d+)\.</b>', e)
        if m:
            zh[i] = re.sub(r'^<p><b class="td-v">[^<]*</b>[—\s]*', f'<p><b class="td-v">全段八节，第 {m.group(1)}—{m.group(2)} 节</b>——', z)
    return '\n\n'.join(zh)


def poem_attrib(slug: str, body: str) -> str:
    """诗行块末的署名（印本另起一行，英文页 `…<br> <em>Henry Vaughan.</em>`）模型常接在末句后面。
    中英诗行块按次序对应；英文末行是署名、中文恰少一个 <br> 的，在中文署名前补 <br>。
    署名起点：英文署名里的拉丁人名（首个词）在中文末行出现处，往前退到它所在的 <em> 或「——」。"""
    en = re.findall(r'<p class="td-poem">(.*?)</p>', (EN / f'{slug}.md').read_text(encoding='utf-8'), re.S)
    zh = list(re.finditer(r'<p class="td-poem">(.*?)</p>', body, re.S))
    if len(en) != len(zh):
        return body
    out, last = [], 0
    for e, zm in zip(en, zh):
        z = zm.group(1)
        tail = re.split(r'<br>\s*', e)[-1]
        name = re.search(r"[A-Z][\w'.]*", re.sub(r'<[^>]+>', '', tail))
        if e.count('<br>') == z.count('<br>') + 1 and re.match(r'(?:<em>)?\s*[—-]*\s*(?:<em>)?[A-Z]', tail) \
                and len(re.sub(r'<[^>]+>', '', tail)) < 90 and name:
            zl = z.rfind('<br>') + 1
            p = z.find(name.group(0).rstrip('.'), zl)
            if p > 0:
                q = z.rfind('<em>', zl, p)
                if q < 0 or '</em>' in z[q:p]:             # 人名不在斜体里：退到「——」
                    q = z.rfind('——', zl, p)
                if q >= 0:
                    if z[q - 2:q] == '——':                 # 「——<em>」一起挪
                        q -= 2
                    z = z[:q].rstrip() + '<br>' + z[q:]
        out.append(body[last:zm.start(1)] + z)
        last = zm.end(1)
    return ''.join(out) + body[last:]


FIXES = RAW / 'zh_print_fixes.tsv'


def manual(slug: str, body: str) -> str:
    """zh_print_fixes.tsv：<篇>\\t<原文>\\t<改作>\\t<依据>（\\n 表换行）。自动对不上印本的诗行、经文块位置等，手工照英文页改。
    原文找不到即停：中文重译过，要重核这一条。"""
    if not FIXES.exists():
        return body
    for ln in FIXES.read_text(encoding='utf-8').splitlines():
        if not ln.strip() or ln.startswith('#'):
            continue
        s, old, new = ln.split('\t')[:3]
        if s != slug:
            continue
        old, new = old.replace('\\n', '\n'), new.replace('\\n', '\n')
        if body.count(old) != 1:
            raise SystemExit(f'中文 {slug}：zh_print_fixes 原文出现 {body.count(old)} 次（应为 1）：{old[:40]}')
        body = body.replace(old, new)
    return body


def lord(t: str) -> str:
    """英文 L<small>ORD</small> 的小型大写被模型搬进中文，成了「耶<small>和华</small>」「*耶*<small>*和华*</small>」
    「耶和华<small></small>」，页面上「耶」大「和华」小。中文「耶和华」不用小字：拆掉只包着「耶和华」片段（或空）的
    <small>，拆开后相邻的斜体（`**`）并回一段。"""
    t2 = re.sub(r'<small>(\*?(?:耶和华|耶和|和华|耶|和|华)?\*?)</small>', r'\1', t)
    if t2 != t:
        t2 = re.sub(r'(?<=[耶和华])\*\*|\*\*(?=[耶和华])', '', t2)
    return t2


def label(slug: str) -> str:
    if slug == 'preface':
        return '序'
    if slug.startswith('119/'):
        a, b = slug.split('/')[1].split('-')
        return f'诗篇 119 篇 {a}–{b} 节'
    return f'诗篇 {slug} 篇'


def set_fm(path: Path, key: str, val: str) -> None:
    """在 front matter 里加 / 改一行 key: "val"（幂等）。"""
    t = path.read_text(encoding='utf-8')
    head, sep, rest = t.partition('\n---\n')
    line = f'{key}: "{val}"'
    if re.search(rf'^{key}:', head, re.M):
        head = re.sub(rf'^{key}:.*$', line, head, flags=re.M)
    else:
        head += '\n' + line
    new = head + sep + rest
    if new != t:
        path.write_text(new, encoding='utf-8')


def toc_zh(have: set) -> str:
    """英文目录的 <ul>/<h2> 部分照搬，改链接与标签。"""
    t = (EN / 'index.html').read_text(encoding='utf-8').split('\n---\n', 1)[1]
    t = t.split('<div class="td-note">')[0].strip()

    def link(m):
        slug, text = m.group(1).strip('/'), m.group(2)
        text = {'Preface': '序', 'Whole Psalm': '全篇', 'Front Matter': '书名页 · 序 · 作者索引'}.get(text, text)
        m = re.fullmatch(r'Vol\. ([IV]+) · Ps (\d+)–(\d+)', text)
        if m:
            text = f'第{"一二三四五六七"[["I", "II", "III", "IV", "V", "VI", "VII"].index(m.group(1))]}卷 · 诗 {m.group(2)}–{m.group(3)} 篇'
        if slug in have:
            return f'<a href="{{{{ site.baseurl }}}}/spurgeon/psalms/zh/{slug}/">{text}</a>'
        return (f'<a class="td-en-only" href="{{{{ site.baseurl }}}}/spurgeon/psalms/{slug}/" '
                f'title="暂只有英文">{text}</a>')
    t = re.sub(r'<a href="\{\{ site\.baseurl \}\}/spurgeon/psalms/([^"]*)"(?: title="[^"]*")?>(.*?)</a>', link, t)
    zhn = '一二三四五六七'
    t = re.sub(r'<h2 class="td-vol-no">Vol\. ([IV]+)</h2>',
               lambda m: f'<h2 class="td-vol-no">第{zhn[["I", "II", "III", "IV", "V", "VI", "VII"].index(m.group(1))]}卷</h2>', t)
    t = re.sub(r'<span class="td-vol-range">Psalms (\d+)–(\d+) · (\d+)</span>',
               r'<span class="td-vol-range">诗篇 \1–\2 篇 · \3 年</span>', t)
    t = t.replace('>Psalm 119, by sections of eight verses<', '>诗篇 119 篇 · 每八节一段<')
    return t


def main():
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    order = all_slugs()
    have = [s for s in order if (SRC / f'{s}.md').exists()]
    for s in have:
        printed = s.isdigit() or s.startswith('119/')   # 各篇与第 119 篇各组都套印本版式（12-04 前漏了 119 各组）
        body = fix_stray(s, em(lord((SRC / f'{s}.md').read_text(encoding='utf-8'))).strip())
        body = sec_titles(s, body)
        if printed:
            body = PF.apply_zh(s, body)                # 照英文印本版式（经文块、分段、诗行、标签）
            body = manual(s, poem_attrib(s, body))
            en_po = re.findall(r'<p class="td-poem">(.*?)</p>', (EN / f'{s}.md').read_text(encoding='utf-8'), re.S)
            zh_po = re.findall(r'<p class="td-poem">(.*?)</p>', body, re.S)
            bad = [i for i, (a, b) in enumerate(zip(en_po, zh_po)) if a.count('<br>') != b.count('<br>')]
            if len(en_po) != len(zh_po) or bad:          # 12-10 查出第 1 篇三行诗并成一行；只提示，不停批次
                print(f'  ⚠ {s}: 诗行块与英文分行不符（第 {bad} 块，共 {len(en_po)}/{len(zh_po)} 块），查后补 zh_print_fixes.tsv',
                      file=sys.stderr)
            en_vb = (EN / f'{s}.md').read_text(encoding='utf-8').count('class="td-vb"')
            zh_vb = body.count('class="td-vb"')
            if zh_vb != en_vb:                         # 版式没套上就别发：12-04 前 119 各组漏套，15 组上线才发现
                raise SystemExit(f'中文 {s}：经文块 {zh_vb}/{en_vb} 与英文不符，版式没套上')
        i = order.index(s)
        prev = next((x for x in reversed(order[:i]) if x in have), None)
        nxt = next((x for x in order[i + 1:] if x in have), None)
        fm = ['---', 'layout: spurgeon-psalms-chapter', 'book_id: psalms', 'book_name: "大卫的宝库"',
              f'title: "{label(s)}"', f'date: {meta[s]}', 'zh: true', f'en_url: "/spurgeon/psalms/{s}/"']
        if printed:
            fm.append('print: true')
        if prev:
            fm += [f'prev_url: "/spurgeon/psalms/zh/{prev}/"', f'prev_label: "{label(prev)}"']
        if nxt:
            fm += [f'next_url: "/spurgeon/psalms/zh/{nxt}/"', f'next_label: "{label(nxt)}"']
        fm.append('---')
        dst = OUT / f'{s}.md'
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text('\n'.join(fm) + '\n\n' + body + '\n', encoding='utf-8')
        set_fm(EN / f'{s}.md', 'zh_url', f'/spurgeon/psalms/zh/{s}/')
    hs = set(have)
    idx =['---', 'layout: spurgeon-psalms-book', 'book_id: psalms', 'book_name: "大卫的宝库"',
           'author: "司布真（Charles Haddon Spurgeon，1834–1892）"', 'edition: "七卷，伦敦，1869–1885"',
           'title: "司布真《大卫的宝库》"', 'zh: true', 'en_url: "/spurgeon/psalms/"', '---', '',
           toc_zh(hs), '']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'index.html').write_text('\n'.join(idx), encoding='utf-8')
    set_fm(EN / 'index.html', 'zh_url', '/spurgeon/psalms/zh/')
    print(f'✓ 中文 {len(have)} 页：{", ".join(have)}', file=sys.stderr)


if __name__ == '__main__':
    main()
