#!/usr/bin/env python3
"""司布真《大卫的宝库》：两证人比对结果（spurgeon_scan_diff.py book → ~/spurgeon_scans/book_cands.jsonl）→ 改正表。

    python3 scripts/spurgeon_scan_fix.py stats          # 各类计数
    python3 scripts/spurgeon_scan_fix.py review         # 列待人工判的（打分可疑 / 邻近另有差异 / 跨度大）
    python3 scripts/spurgeon_scan_fix.py write          # 自动类 + review_ok.tsv 里判「改」的 → spurgeon_raw/psalms/scan_fixes.tsv

判据（两份独立扫描件 OCR 一致、只有发布文本不同，才进候选）：
  num/head  提纲编号、节标题等录入本体例 → 不动
  mod/lex   录入本的编辑式现代化（-eth/-est 词尾、'tis、英美拼法、古词换今词，见 SPELL / LEX）→ 按体例不动
  auto      其余词级差异（漏词、多词、错词、OCR 残字）且孤立、全书二元词频不反对 → 照印本改
  review    改后词频明显更差（防印本自身误植，如 32 篇 he his pardoned）、邻近 3 词内另有差异、含数字或跨度 > 4 词
必须对着同一份已发布页面生成并一次套用：生成后改了页面，候选里的词序号就作废，要重跑 diff book。
"""
import html
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spurgeon_scan_diff import SCAN, ROOT, norm, page_text, is_word, book_freq   # noqa: E402

CANDS = SCAN / 'book_cands.jsonl'
OUT = ROOT / 'spurgeon_raw' / 'psalms' / 'scan_fixes.tsv'
REVIEW_OK = ROOT / 'spurgeon_raw' / 'psalms' / 'scan_review.tsv'

NUM = re.compile(r"^[\s\(\)\.,;:—\-ivxlcIVXLC\d a-h?]*$")
HEAD = re.compile(r'HINTS|EXPLANATORY|EXPOSITION|NOTES|SAYINGS|PREACHER|^WORKS|PSALM [LXVI]|H I N T S|E X P')
SPELL = [('or', 'our'), ('ize', 'ise'), ('ized', 'ised'), ('izing', 'ising'), ('ization', 'isation'), ('er', 're'), ('ers', 'res'),
         ('l', 'll'), ('led', 'lled'), ('ling', 'lling'), ('er', 'ller'), ('ense', 'ence'), ('asy', 'acy'), ('ence', 'ency'),
         ('ic', 'ical'), ('ction', 'xion'), ('ful', 'full'), ('ment', 'ement'), ('ance', 'ancy')]
LEX = {('complaint', 'plaint'), ('happy', 'gladsome'), ('burden', 'burthen'), ('burdens', 'burthens'), ('burdened', 'burthened'),
       ('aye', 'ay'), ('loath', 'loth'), ('etc', '&c'), ('etc', 'c'), ('said', 'quoth'), ('says', 'quoth'), ('down', 'adown'),
       ('even', "e'en"), ('the', "th'"), ('wrapped', 'wrapt'), ('cannot', "can't"), ('behooves', 'behoves'), ('behooved', 'behoved'),
       ('practise', 'practice'), ('practice', 'practise'), ('woeful', 'woful'), ('woefully', 'wofully'), ('it is', "'tis"),
       ('it was', "'twas"), ('diverse', 'divers'), ('bent', 'bended'), ('you', 'thou'), ('you may', 'thou mayst'), ('to', 'unto'),
       ('until', 'till'), ('til', 'till'), ('pretenses', 'pretences'), ('pretense', 'pretence'), ('offense', 'offence'),
       ('offenses', 'offences'), ('defense', 'defence'), ('jail', 'gaol'), ('dropped', 'dropt'), ('stopped', 'stopt'), ('mixed', 'mixt'),
       ('fixed', 'fixt'), ('learned', 'learnt'), ('connection', 'connexion'), ('reflection', 'reflexion'), ('show', 'shew'),
       ('showed', 'shewed'), ('shown', 'shewn'), ('shows', 'shews'), ('showeth', 'sheweth'), ('among', 'amongst'), ('while', 'whilst'),
       ('amid', 'amidst'), ('toward', 'towards'), ('afterward', 'afterwards'), ('over', "o'er"), ('ever', "e'er"), ('never', "ne'er"),
       ('i think', 'methinks'), ('without supplies', 'unsupplied'), ('propensity', 'propension'), ('fullness', 'fulness'),
       ('instill', 'instil'), ('fulfill', 'fulfil'), ('skillful', 'skilful'), ('willful', 'wilful'), ('dullness', 'dulness'),
       ('mold', 'mould'), ('molded', 'moulded'), ('plow', 'plough'), ('gray', 'grey'), ('cheerful', 'chearful'),
       ('lodestone', 'loadstone'), ('ecstasy', 'ecstacy'), ('apostasy', 'apostacy'), ('traveler', 'traveller'),
       ('immovable', 'immoveable'), ('does', 'doth'), ('has', 'hath'), ('biased', 'biassed'), ('moveable', 'movable'), ('judgment', 'judgement'), ('acknowledgment', 'acknowledgement')}


PRON = {('you', 'thou'), ('you', 'thee'), ('you', 'ye'), ('your', 'thy'), ('your', 'thine'), ('yours', 'thine'), ('you', 'thy')}


def toks(s):
    return [x for x in (norm(w) for w in s.replace('’', "'").split()) if x]


def archaic(a, b):
    if b.endswith('eth'):
        st = b[:-3]
        return a in {st + 's', st + 'es', st[:-1] + 's' if len(st) > 2 and st[-1] == st[-2] else '#',
                     st[:-1] + 'ies' if st.endswith('i') else '#'}
    if b.endswith('dst'):
        return a in (b[:-3] + 'dest', b[:-3] + 'd')
    if b.endswith('st') and not b.endswith('est'):
        return a == b[:-2] + 'est'
    if b.endswith('est') and len(b) > 5:                      # thou deservest → deserve 不算：会造出 thou deserve
        pass
    if b.endswith(("'d", "’d")):
        return a in (b[:-2] + 'ed', b[:-2] + 'd')
    for x, y in SPELL:
        if b.endswith(y) and a == b[:len(b) - len(y)] + x:
            return True
    return False


def klass(r):
    p, f = r['pub'], r['f']
    if NUM.match(p) and NUM.match(f):
        return 'num'
    if HEAD.search(f) and not toks(p):
        return 'head'
    tp, tf = toks(p), toks(f)
    if (' '.join(tp), ' '.join(tf)) in LEXN:
        return 'lex'
    pron = any((x, y) in PRON for x, y in zip(tp, tf))
    if len(tp) == len(tf) and tp and all(x == y or (x, y) in LEXN or (x, y) in PRON or archaic(x, y)
                                         or pron and y in (x + 'est', x + 'st', x[:-1] + 'est') for x, y in zip(tp, tf)):
        return 'mod'                                           # 含 thou→you 一类：连带动词 contrivest→contrive
    if len(tf) == 1 and len(tp) == 2 and tp[0] in ('most', 'more') and tf[0][:3] == tp[1][:3]:
        return 'mod'                                           # divinest → most divine
    return 'word'


LEXN = {(' '.join(toks(a)), ' '.join(toks(b))) for a, b in LEX}


def variant(r):
    """单词替换：发布文本是全书常用词、印本那个词全书几乎不用（≤2 次）→ 多半是录入本把古字换成今字（alway、astonied、
    frighted、naturallie、ecstacies），按体例不动；偶有真错（landflood），列出来过一眼。"""
    tp, tf = toks(r['pub']), toks(r['f'])
    if len(tp) != len(tf) or not tp:
        return False
    fr = book_freq()
    diff = [(x, y) for x, y in zip(tp, tf) if x != y]       # 多词时每个不同处都得是这种（A Crystal Mirror → Chrystal Mirrour）
    return bool(diff) and all(fr[y] <= 2 and fr[x] >= 3 and is_word(x) for x, y in diff)


_bi = None


def lm():
    global _bi
    if _bi is None:
        uni, bi = Counter(), Counter()
        for f in (ROOT / 'spurgeon' / 'psalms').glob('*.md'):
            t = [norm(w) for w in page_text(f.stem)]
            uni.update(t)
            bi.update(zip(t, t[1:]))
        _bi = (uni, bi)
    return _bi


def score(ws):
    uni, bi = lm()
    return sum(math.log((bi[(x, y)] + 0.05) / (uni[x] + 1)) for x, y in zip(ws, ws[1:]))


def odd(r, pub):
    """改后新出现的二元组里有「两个常用词、全书几乎没连用过」的（如 he his），而改前各二元组都常见 → 疑印本误植。"""
    uni, bi = lm()
    i1, i2 = r['i1'], r['i2']
    a = [norm(w) for w in pub]
    left, right = a[max(0, i1 - 1):i1], a[i2:i2 + 1]
    new = left + toks(r['f']) + right
    old = left + a[i1:i2] + right
    bad = [(x, y) for x, y in zip(new, new[1:]) if uni[x] > 300 and uni[y] > 300 and bi[(x, y)] <= 1]
    return bool(bad) and all(bi[(x, y)] >= 3 for x, y in zip(old, old[1:]))


BOOKS = re.compile(r'\b(Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|Samuel|Kings|Chronicles|Nehemiah|Esther|Job|'
                   r'Psalms?|Proverbs|Ecclesiastes|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|'
                   r'Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|Mark|Luke|John|Acts|Romans|Corinthians|Galatians|'
                   r'Ephesians|Philippians|Colossians|Thessalonians|Timothy|Titus|Philemon|Hebrews|James|Peter|Jude|Revelation|Hebrew|verse)\b')


def structural(r):
    """录入本与印本的版式差：印本节首重引经文、Verse N. 的位置、经文出处写法、证人把 so/O 读成 80/0。"""
    p, f = r['pub'], r['f']
    tp, tf = toks(p), toks(f)
    if not tp and len(tf) > 4:
        return True                                          # 印本「Verse 5.」后重引的整节经文，录入本不录
    if re.match(r'^"?Verses?\b', p) and not tf or re.fullmatch(r'Verses? [\d, -]+\.?', p.strip('"')):
        return True
    if BOOKS.search(p) and re.search(r'\d', p):
        return True
    if re.fullmatch(r"[\s\W]*(80|0|8|S)[\s\W]*", f) or re.fullmatch(r'[•·,;\s]*0', f.strip()):
        return True
    return False


def garbled(r):
    """发布文本是全书罕见的非词、印本是常见词 → 录入残字，照印本改。"""
    uni, _ = lm()
    tp, tf = toks(r['pub']), toks(r['f'])
    return (len(tp) == len(tf) == 1 and not is_word(tp[0]) and uni[tp[0]] <= 3 and is_word(tf[0])
            and uni[tf[0]] >= 3)


def verdict(r, pub, auto_regions=None):
    k = klass(r)
    if k != 'word':
        return k, 0
    if structural(r):
        return 'struct', 0
    if garbled(r):
        return 'auto', 0
    if variant(r):
        return 'var', 0
    tp, tf = toks(r['pub']), toks(r['f'])
    if tp and tf and len(tp) != len(tf) or re.search(r'[•■|*#/\\<>~^_{}]', r['f']) or 'verse' in tp + tf:
        return 'review', 0                                     # 分合词、证人带杂点、跨到节标题：对齐不可靠
    if len(tp) == len(tf) == 1 and not is_word(tf[0]) and not is_word(tp[0]):
        return 'review', 0                                     # 两边都不是词（人名、M'Cheyne 读成 MCheyne）
    if len(tp) == len(tf) == 1 and r['f'].rstrip().endswith('.') and tp[0].startswith(tf[0]) and tp[0] != tf[0]:
        return 'struct', 0                                     # Hebrew → Heb.：录入本展开缩写
    a = [norm(w) for w in pub]
    if not tp and any(w in a[max(0, r['i1'] - 3):r['i1'] + 3] for w in tf):
        return 'review', 0                                     # 插的词就在旁边：多半是词序对调（He never is → He is never）

    if re.search(r'\d', r['pub'] + r['f']) or max(r['i2'] - r['i1'], len(toks(r['f']))) > 4 or odd(r, pub):
        return 'review', 0
    if r['near'] and (auto_regions is None or any(tuple(x) not in auto_regions for x in r['near'])):
        return 'review', 1
    return 'auto', 0


def verdicts(d, pub):
    """先不看邻近定一轮，再把「邻近差异全都会被一起改」的放行。"""
    first = {(r['i1'], r['i2']): verdict(r, pub, set())[0] for r in d['rows']}
    base0 = {k for k, v in first.items() if v == 'auto'}
    base = {k for k, v in first.items() if v == 'auto' or (v == 'review' and _only_near(d, k, pub))}
    out = [(r, verdict(r, pub, base)[0]) for r in d['rows']]
    a = [norm(w) for w in pub]
    ins = [(r['i1'], set(toks(r['f']))) for r in d['rows'] if r['i1'] == r['i2']]
    dels = [(r['i1'], set(a[r['i1']:r['i2']])) for r in d['rows'] if r['i2'] > r['i1'] and not toks(r['f'])]
    swap = {i for i, w in ins for j, x in dels if abs(i - j) <= 4 and w & x} | \
           {j for i, w in ins for j, x in dels if abs(i - j) <= 4 and w & x}
    return [(r, 'review' if v == 'auto' and r['i1'] in swap else v) for r, v in out]   # 一插一删同词 = 词序对调


def _only_near(d, k, pub):
    r = next(r for r in d['rows'] if (r['i1'], r['i2']) == k)
    return klass(r) == 'word' and not structural(r) and not (re.search(r'\d', r['pub'] + r['f']) or
                                       max(r['i2'] - r['i1'], len(toks(r['f']))) > 4 or odd(r, pub))


def load():
    out = []
    for l in CANDS.read_text().splitlines():
        d = json.loads(l)
        out.append(d)
    return out


# ---- HTML 层套改 ----

def html_tokens(body):
    """与 page_text 同样的切词，返回每词在 body 里的 [起, 止)。"""
    keep = [True] * len(body)
    for m in re.finditer(r'<h2[^>]*>.*?</h2>', body, re.S):
        for i in range(m.start(), m.end()):
            keep[i] = False
    chars = []                                                    # (字符, html 偏移)
    i = 0
    while i < len(body):
        if not keep[i]:
            chars.append((' ', i)); i += 1; continue
        if body[i] == '<':
            j = body.find('>', i)
            chars.append((' ', i)); i = j + 1; continue
        if body[i] == '&':
            m = re.match(r'&(#\d+|#x[0-9a-f]+|\w+);', body[i:], re.I)
            if m:
                for c in html.unescape(m.group(0)):
                    chars.append((c, i))
                i += len(m.group(0)); continue
        chars.append((body[i], i)); i += 1
    spans, cur = [], None
    for c, off in chars:
        if c.isspace():
            if cur:
                spans.append(cur); cur = None
        else:
            cur = [off, off + 1] if cur is None else [cur[0], off + 1]
    if cur:
        spans.append(cur)
    return spans


def core_sub(tok, new):
    """把发布词 tok 的字母部分换成 new，保留前后标点。"""
    m = re.match(r"^([^\w]*)(.*?)([^\w]*)$", tok, re.S)
    return m.group(1) + new + m.group(3)


def make_fix(body, spans, r):
    i1, i2 = r['i1'], r['i2']
    tf = [re.sub(r"^[^\w]+|[^\w']+$", '', w) for w in r['f'].replace('’', "'").split()]
    tf = [w for w in tf if w]
    if i2 > i1:
        s, e = spans[i1][0], spans[i2 - 1][1]
        seg = body[s:e]
        if '<' in seg and i2 - i1 != len(tf):
            return None
        if not tf:                                               # 删词：连同前面一个空白
            s2 = s - 1 if s > 0 and body[s - 1] == ' ' else s
            e2 = e if s2 < s else (e + 1 if body[e:e + 1] == ' ' else e)
            return s2, e2, ''
        if i2 - i1 == len(tf):
            parts, pos = [], s
            for k in range(i1, i2):
                parts.append(body[pos:spans[k][0]])
                parts.append(core_sub(body[spans[k][0]:spans[k][1]], tf[k - i1]))
                pos = spans[k][1]
            return s, e, ''.join(parts)
        return s, e, core_sub(seg, ' '.join(tf)) if '<' not in seg else None
    # 插词：放在第 i1 词前
    if i1 >= len(spans):
        return None
    s = spans[i1][0]
    return s, s, ' '.join(tf) + ' '


def unique_ctx(body, s, e, new):
    for k in range(8, 200, 6):
        a, b = max(0, s - k), min(len(body), e + k)
        while a > 0 and body[a - 1] not in ' >': a -= 1
        while b < len(body) and body[b] not in ' <': b += 1
        old = body[a:b]
        if '\t' in old or '\n' in old:
            return None
        if body.count(old) == 1:
            return old, body[a:s] + new + body[e:b]
    return None


def main():
    cmd = sys.argv[1]
    data = load()
    pubs = {d['n']: page_text(str(d['n'])) for d in data}
    if cmd == 'stats':
        c = Counter(v for d in data for r, v in verdicts(d, pubs[d['n']]))
        print(c)
        return
    if cmd == 'review':
        for d in data:
            for r, v in verdicts(d, pubs[d['n']]):
                if v == 'review':
                    print(f"{d['n']}:{r['i1']}\t{' '.join(r['ctx'][0].split()[-4:])} [{r['pub']}→{r['f']}] "
                          f"{' '.join(r['ctx'][1].split()[:4])}")
        return
    if cmd == 'write':
        ok = {}
        if REVIEW_OK.exists():
            for l in REVIEW_OK.read_text(encoding='utf-8').splitlines():
                c = l.split('\t')
                if len(c) >= 2 and not l.startswith('#'):
                    ok[c[0]] = c[1]
        manual = {}
        for l in (ROOT / 'spurgeon_raw' / 'psalms' / 'manual_fixes.tsv').read_text(encoding='utf-8').splitlines():
            c = l.split('\t')
            if len(c) >= 3 and not l.startswith('#'):
                manual.setdefault(c[0], []).append((c[1].replace('\\n', '\n'), c[2].replace('\\n', '\n')))
        rows, skipped = [], 0
        for d in data:
            n = d['n']
            body = (ROOT / 'spurgeon' / 'psalms' / f'{n}.md').read_text(encoding='utf-8').split('\n---\n', 1)[1]
            spans = html_tokens(body)
            assert len(spans) == len(pubs[n]), (n, len(spans), len(pubs[n]))
            edits = []
            for r, v in verdicts(d, pubs[n]):
                key = f"{n}:{r['i1']}"
                if ok.get(key) == '不改' or not (v == 'auto' or (v in ('review', 'var') and ok.get(key) == '改')):
                    continue
                fx = make_fix(body, spans, r)
                if fx is None:
                    skipped += 1; continue
                edits.append((fx, r, d['head']['f']))
            work = body                                          # 照发布脚本的顺序模拟：先补未落盘的人工条目，再逐条套
            for m in manual.get(str(n), []):
                if work.count(m[0]) == 1:
                    work = work.replace(m[0], m[1])
            for (s, e, new), r, tag in edits:
                u = unique_ctx(body, s, e, new)
                if u is None or work.count(u[0]) != 1:
                    skipped += 1; continue
                work = work.replace(u[0], u[1])
                rows.append(f"{n}\t{u[0]}\t{u[1]}\t扫描件 {tag}:{r['leaf']}（两证人一致）")
        OUT.write_text('# 两证人比对自动生成（scripts/spurgeon_scan_fix.py write），勿手改；人工判的见 scan_review.tsv\n'
                       + '\n'.join(rows) + '\n', encoding='utf-8')
        print(len(rows), 'fixes;', skipped, 'skipped')


if __name__ == '__main__':
    main()
