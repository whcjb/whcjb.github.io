#!/usr/bin/env python3
"""司布真诗篇：英文页按扫描件校勘（e12d876f68、3cfbe5f2fd）后，把已译篇（1–64、序言）的翻译缓存迁到新键。

缓存键 = md5(KEY_NS + 遮盖后的英文段)，英文一改键就变，--resume 会整段重译。本脚本把改前 / 改后英文逐段配对：
  carry   改动不影响译文（冠词、单复数、标点、录入残字、拼写）→ 旧译文原样搬到新键；
  swap    改的是译文里照录的英文（括注的人名、书名、拉丁文）→ 旧译文里把旧词换成新词再搬；
  redo    意思变了（换了实词、补回 / 删掉实词）→ 不搬，留给 translate_spurgeon_psalms.py --resume 重译。
判定写进 spurgeon_raw/psalms/zh_carry.tsv（篇·段号、类、改动），可人工改类后加 --apply 重跑。

    python3 scripts/spurgeon_zh_carry_cache.py                 # 只列
    python3 scripts/spurgeon_zh_carry_cache.py --apply         # 按 zh_carry.tsv 搬缓存（旧文件不删）
"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translate_spurgeon_psalms as T   # noqa: E402
from spurgeon_scan_diff import is_word, norm   # noqa: E402

A, tf = T.A, T.A.tf
ROOT = T.ROOT
BASE = '65d9562377'                       # 校勘前最后一版
TSV = ROOT / 'spurgeon_raw' / 'psalms' / 'zh_carry.tsv'
# 虚词（及其录入残字 out/ne/form/nay/bath）：互换、增删不改变中译。否定词 not/no/never 不在此列
MINOR = set('''a an the of to in on at by for and or nor as that than then is it its it's be been being am are was were
so his he him her she we us our out i me my mine thee thou thy thine ye you your their them they these those this thus
who whom which what whose has had have hath would should will shall may might must can could do does did doth up
with from unto into upon amid among amongst here there where when if ne form nay bath ar ho tho till until'''.split())


def old_units(slug):
    t = subprocess.run(['git', 'show', f'{BASE}:spurgeon/psalms/{slug}.md'], cwd=ROOT, capture_output=True,
                       text=True, check=True).stdout
    keep = T.body_of
    T.body_of = lambda s: re.sub(r'<em>([^<>]*)</em>', r'*\1*', re.sub(
        r'(?ms)^<div class="td-fm">.*?(?:\n\n|\Z)', '', t.split('\n---\n', 1)[1].strip()).strip())
    try:
        return T.units_of(slug)
    finally:
        T.body_of = keep


def words(b):
    return re.sub(r'⟦\d+⟧|\*', ' ', b).split()


def same_stem(x, y):
    x, y = norm(x), norm(y)
    if not x or not y:
        return True
    if x.rstrip('s') == y.rstrip('s') or x + "'" == y or x.replace("'", '') == y.replace("'", ''):
        return True
    return difflib.SequenceMatcher(None, x, y).ratio() >= 0.8 and x[:2] == y[:2] and \
        not (is_word(x) and is_word(y) and len(x) == len(y))     # 两个都是真词、只差一两个字母（hard/hand）→ 换词


def classify(ob, nb, zh):
    """→ (类, 改动说明, 替换对)"""
    a, b = words(ob), words(nb)
    kinds, notes, subs = set(), [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        x, y = ' '.join(a[i1:i2]), ' '.join(b[j1:j2])
        notes.append(f'{x}→{y}')
        tx, ty = [norm(w) for w in a[i1:i2] if norm(w)], [norm(w) for w in b[j1:j2] if norm(w)]
        if tx == ty:
            kinds.add('carry'); continue                                 # 只差标点、大小写
        core = re.sub(r'^[^\w]+|[^\w]+$', '', x)
        if core and len(core) >= 4 and zh.count(core) == 1:              # 旧词照录在译文里（括注原名、拉丁文），且只一处
            subs.append((core, re.sub(r'^[^\w]+|[^\w]+$', '', y))); kinds.add('swap'); continue
        if len(tx) == len(ty) and all(p == q or same_stem(p, q) for p, q in zip(tx, ty)):
            kinds.add('carry'); continue
        if all(not is_word(w) for w in tx) and len(tx) == len(ty) == 1:
            kinds.add('carry'); continue                                 # 录入残字：译者当时已按上下文读通
        if set(tx + ty) <= MINOR:
            kinds.add('carry'); continue
        kinds.add('redo')
    k = 'redo' if 'redo' in kinds else 'swap' if 'swap' in kinds else 'carry'
    return k, '；'.join(notes), subs


def main():
    apply = '--apply' in sys.argv
    if apply:
        fixed = {}
        for l in TSV.read_text(encoding='utf-8').splitlines()[1:]:
            c = l.split('\t')
            fixed[c[0]] = c[1]
    rows, stat = [], {}
    for slug in ['preface'] + [str(n) for n in range(1, 65)]:
        ou, nu = old_units(slug), T.units_of(slug)
        if len(ou) != len(nu):
            raise SystemExit(f'{slug}: 段数 {len(ou)} ≠ {len(nu)}')
        j = 0
        for (ko, ob), (kn, nb) in zip(ou, nu):
            if kn != 'text':
                continue
            j += 1
            om, nm = A.mask(ob)[0], A.mask(nb)[0]
            if om == nm:
                continue
            of = A.CACHE / f'{tf.md5key(A.KEY_NS + om)}.txt'
            nf = A.CACHE / f'{tf.md5key(A.KEY_NS + nm)}.txt'
            if not of.exists():
                raise SystemExit(f'{slug}#{j}: 旧缓存不在 {of.name}')
            zh = of.read_text(encoding='utf-8')
            k, note, subs = classify(om, nm, zh)
            key = f'{slug}#{j}'
            if apply:
                k = fixed.get(key, k)
                if k in ('carry', 'swap') and not nf.exists():
                    for x, y in subs if k == 'swap' else []:
                        zh = zh.replace(x, y)
                    nf.write_text(zh, encoding='utf-8')
            stat[k] = stat.get(k, 0) + 1
            rows.append(f'{key}\t{k}\t{note[:300]}')
    if not apply:
        TSV.write_text('篇#段\t类\t改动（改前→改后）\n' + '\n'.join(rows) + '\n', encoding='utf-8')
    print(stat)


if __name__ == '__main__':
    main()
