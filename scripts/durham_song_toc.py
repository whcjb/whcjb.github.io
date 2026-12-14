"""雅歌英文首页点线目录数据：每章逐段经文的原书页码与锚点 → _data/durham_song_toc.json。

页码取 durham/songofsolomon/<章>.md 里的 <!-- PAGE N -->（1669 本页码，「第 N 页从这里起」）：
该段标题后、正文前有页码注记 → 该段从那页起；否则取段前最后一个注记；章内第一个注记前已有正文 → 首个注记减一。
锚点照 kramdown 自动 id（与 _site 章页 h2 id 一致）。段前紧挨的 ### 说话人／Part 标题（原书印在段首）一并记下。
"""
import json, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'durham/songofsolomon'


def kid(t):
    t = re.sub(r'<[^>]+>', '', t).lower()
    t = re.sub(r'[^\w\- ]', '', t)
    return t.replace(' ', '-')


def label(a, b):
    if not b or a == b:
        return f'Vers. {a}.'
    return f'Vers. {a}, {b}.' if int(b) - int(a) == 1 else f'Vers. {a}—{b}.'


def zlabel(en):
    # 中文标签照英文标签换写：Vers. 5, 6. → 第 5、6 节；Vers. 12—14. → 第 12–14 节；原书半节 Vers. 5.— / Vers.—5. → 第 5 节上半／下半
    ns = re.findall(r'\d+', en)
    if re.match(r'Vers\. ?\d+\.—$', en): return f'第 {ns[0]} 节上半'
    if re.match(r'Vers\.—\d+\.$', en): return f'第 {ns[0]} 节下半'
    if '—' in en: return f'第 {ns[0]}–{ns[1]} 节'
    return '第 ' + '、'.join(ns) + ' 节'


def chapter(n):
    lines = (SRC / f'{n}.md').read_text().split('\n')
    body = lines[lines.index('---', 1) + 1:]
    page, first, pre = None, None, []   # pre：首个注记前已开始、尚未定页的段
    secs, pend_h3, cur, ids = [], [], None, set()
    for ln in body:
        q = re.match(r'> \*\*(Vers[^*]*)\*\*', ln)
        if q and cur is not None and '—' in q.group(1) and not cur.get('q'):
            cur['l'] = q.group(1).strip(); cur['q'] = 1   # 原书半节分段（Vers. 5.— / Vers.—5.）照原样
        h2 = re.match(r'## (Verses? (\d+)(?:–(\d+))? \(.*\))', ln)
        if h2:
            i = kid(h2.group(1)); k = 0
            while (i if not k else f'{i}-{k}') in ids: k += 1
            i = i if not k else f'{i}-{k}'; ids.add(i)
            cur = {'id': i, 'l': label(h2.group(2), h2.group(3)), 'p': None, 'h': pend_h3}
            pend_h3 = []
            secs.append(cur)
            continue
        h3 = re.match(r'### (.+)', ln)
        if h3:
            pend_h3.append(re.sub(r'<[^>]+>', '', h3.group(1)).strip())
            continue
        # 正文行：按出现次序处理页码注记与文字
        for tok in re.split(r'(<!-- PAGE \d+ -->)', ln):
            m = re.match(r'<!-- PAGE (\d+) -->', tok)
            if m:
                page = int(m.group(1))
                if first is None:
                    first = page
                    for s_ in pre: s_['p'] = page - 1
                continue
            if tok.strip() and not tok.strip().startswith('<!--'):
                pend_h3 = []
                if cur is not None and cur['p'] is None:
                    if page is None: pre.append(cur); cur['p'] = -1
                    else: cur['p'] = page
    return secs


def zh_ids(n):
    # 中文章页（zh/<章>.md）段数与英文一一对应，锚点同样照 kramdown 规则（汉字保留）
    ids, out = set(), []
    for ln in (SRC / 'zh' / f'{n}.md').read_text().split('\n'):
        m = re.match(r'## (.+)', ln)
        if not m: continue
        i = kid(m.group(1)); k = 0
        while (i if not k else f'{i}-{k}') in ids: k += 1
        i = i if not k else f'{i}-{k}'; ids.add(i); out.append(i)
    return out


out = {str(n): chapter(n) for n in range(1, 9)}
for n, v in out.items():
    z = zh_ids(n)
    assert len(z) == len(v), (n, len(z), len(v))
    for x, i in zip(v, z): x['zid'] = i; x['zl'] = zlabel(x['l'])
for v in out.values():
    for x in v: x.pop('q', None)
(ROOT / '_data/durham_song_toc.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
for n, v in out.items():
    print(n, [(s['l'], s['p'], s['h']) for s in v])
