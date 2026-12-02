#!/usr/bin/env python3
"""司布真《大卫的宝库》英文页 ↔ 两份独立扫描件 OCR 三方比对，列出可疑处供看图判读。

    python3 scripts/spurgeon_scan_diff.py 32            # 列本篇可疑处（按印本叶分组）
    python3 scripts/spurgeon_scan_diff.py 32 --all      # 连单证人、低置信的也列

证人 F：纽约 Funk & Wagnalls 版扫描件（archive.org tbc-spurgeon-ch-treasury-of-david-vol-N-YYYY，SCANS_F），
        PDF 存 ~/spurgeon_scans/vN.pdf（判读图从这里按词框裁），文字层词框缓存 vN_words.json；
证人 L：伦敦版扫描件（src/frontmatter/scans.txt 那套）的 hOCR 检索文本，只作第二证人。
两证人 OCR 一致、只有发布文本不同 → 强嫌疑（★）；发布文本是生僻非词而证人是常见词 → 弱嫌疑（☆，--all 才列）。
比对用已发布页面（spurgeon/psalms/<篇>.md，即已套过 manual_fixes.tsv 的成品）。
读图账 spurgeon_raw/psalms/scan_ledger.tsv：每叶只读一次，判读结论当场落账（改的同时落 manual_fixes.tsv），
以后同一叶的问题只查账，不再出图。
"""
import html
import json
import re
import subprocess
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN = Path.home() / 'spurgeon_scans'
LEDGER = ROOT / 'spurgeon_raw' / 'psalms' / 'scan_ledger.tsv'
SCANS_F = {v: f'tbc-spurgeon-ch-treasury-of-david-vol-{y}' for v, y in
           {1: '1-1882', 2: '2-1885', 4: '4-1882', 5: '5-1886', 6: '6-1882', 7: '7-1886'}.items()}
# tbc 第 3 卷那件没有 OCR 产物：53–57 篇改用 Marshall 六卷本第 2 卷（T2，27–57 篇），58–78 篇用其第 3 卷（T3，58–87 篇）
VOLS = {1: 1, 2: 27, 3: 53, 4: 79, 5: 104, 6: 119, 7: 125}
EXTRA_F = {'T2': ('thetreasuryofdav02spuruoft', range(53, 58)), 'T3': ('thetreasuryofdav03spuruoft', range(58, 79))}


def wit_f(n):
    """第 n 篇的证人 F → (tag, ident)；tag 也是 PDF / 词框缓存的文件名前缀。"""
    for tag, (ident, rng) in EXTRA_F.items():
        if n in rng:
            return tag, ident
    v = vol_of(n)
    return f'v{v}', SCANS_F[v]


def vol_of(n):
    return max(v for v, s in VOLS.items() if s <= n)


def ia_get(ident, suffix, dst):
    if not dst.exists():
        subprocess.run(['curl', '-sL', '--retry', '3', '-o', str(dst),
                        f'https://archive.org/download/{ident}/{ident}{suffix}'], check=True)
        if dst.suffix == '.gz':
            subprocess.run(['gunzip', '-kf', str(dst)], check=True)
    return dst


def search_words(ident, tag):
    """hOCR 检索文本 → [(叶, 词)]，叶从 1 起（= PDF 页号）。"""
    t = ia_get(ident, '_hocr_searchtext.txt.gz', SCAN / f'{tag}_search.txt.gz')
    ia_get(ident, '_hocr_pageindex.json.gz', SCAN / f'{tag}_pageindex.json.gz')
    txt = (SCAN / f'{tag}_search.txt').read_bytes().decode('utf-8')
    idx = json.loads((SCAN / f'{tag}_pageindex.json').read_text())
    return [(i + 1, w) for i, (a, b, _, _) in enumerate(idx) for w in txt[a:b].split()]


def f_words(n):
    """证人 F：[(叶, x0, y0, x1, y1, 词)]；PDF 下全（tag.pdf.ok）后用 PDF 文字层（带词框），否则用检索文本（无词框）。"""
    tag, ident = wit_f(n)
    cache = SCAN / f'{tag}_words.json'
    if cache.exists():
        return json.loads(cache.read_text())['words']
    pdf = SCAN / f'{tag}.pdf'
    if not (SCAN / f'{tag}.pdf.ok').exists():
        if '--fetch-pdf' not in sys.argv:          # 只做比对时不必等 PDF：检索文本足够，没有词框
            return [[leaf, 0, 0, 0, 0, w] for leaf, w in search_words(ident, tag)]
        pdf.unlink(missing_ok=True)
        ia_get(ident, '.pdf', pdf)
        (SCAN / f'{tag}.pdf.ok').touch()
    out = subprocess.run(['pdftotext', '-bbox', str(pdf), '-'], capture_output=True, text=True, check=True).stdout
    words, sizes, leaf = [], {}, 0
    for line in out.splitlines():
        m = re.match(r'\s*<page width="([\d.]+)" height="([\d.]+)"', line)
        if m:
            leaf += 1
            sizes[leaf] = [float(m.group(1)), float(m.group(2))]
            continue
        m = re.match(r'\s*<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*)</word>', line)
        if m:
            words.append([leaf, *(round(float(m.group(i)), 1) for i in range(1, 5)), html.unescape(m.group(5))])
    cache.write_text(json.dumps({'words': words, 'sizes': sizes}))
    return words


def l_words(v):
    ident = (ROOT / 'spurgeon_raw' / 'psalms' / 'src' / 'frontmatter' / 'scans.txt').read_text().split('\n')[v - 1].split()[1]
    return search_words(ident, f'L{v}')


def page_text(slug):
    t = (ROOT / 'spurgeon' / 'psalms' / f'{slug}.md').read_text(encoding='utf-8')
    t = t.split('\n---\n', 1)[1]
    t = re.sub(r'<h2[^>]*>.*?</h2>', ' ', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    return html.unescape(t).split()


def norm(w):
    w = w.replace('’', "'").replace('‘', "'").replace('ſ', 's').lower()
    return re.sub(r"[^\w']+", '', w).strip("'")


_freq = None


def book_freq():
    global _freq
    if _freq is None:
        _freq = Counter()
        for f in (ROOT / 'spurgeon' / 'psalms').glob('*.md'):
            _freq.update(norm(w) for w in page_text(f.stem))
        for f in (ROOT / 'spurgeon' / 'psalms' / '119').glob('*.md'):
            _freq.update(norm(w) for w in page_text('119/' + f.stem))
    return _freq


_dict = None


def is_word(w):
    global _dict
    if _dict is None:
        _dict = {x.strip().lower() for x in open('/usr/share/dict/words')}
    w = norm(w)
    return w in _dict or (w.endswith("'s") and w[:-2] in _dict) or (w.endswith('s') and w[:-1] in _dict) \
        or (w.endswith('ed') and (w[:-2] in _dict or w[:-1] in _dict)) or (w.endswith('ing') and w[:-3] in _dict) \
        or (w.endswith('eth') and w[:-3] in _dict) or (w.endswith('est') and w[:-3] in _dict)


def align(a, wit):
    """发布词序 a 与证人词序对齐 → {(i1, i2): 证人原文}（只收 replace/delete 区段）以及起止位置。"""
    b = [norm(w) for w in wit]
    pos = {}
    for j, x in enumerate(b):
        if len(x) > 5:
            pos.setdefault(x, []).append(j)
    votes = Counter()                     # 开头 400 词里的长词在证人里的位置，按「证人位置 − 发布位置」投票定起点
    for i, x in enumerate(a[:400]):
        if len(x) > 5 and len(pos.get(x, ())) < 40:
            for j in pos.get(x, ()):
                votes[(j - i) // 50] += 1
    best = max(0, max(votes, key=votes.get) * 50 - 100)
    end = min(len(b), best + int(len(a) * 1.5) + 400)
    sm = SequenceMatcher(None, a, b[best:end], autojunk=False)
    big = [bl for bl in sm.get_matching_blocks() if bl.size >= 6]
    lo, hi = big[0].b, big[-1].b + big[-1].size
    regions = {}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal' and lo <= j1 <= hi:
            regions[(i1, i2)] = (best + j1, best + j2)
    return regions, best + lo, best + hi, sum(bl.size for bl in sm.get_matching_blocks())


REF = re.compile(r'\b(Ps|Ge|Ex|Le|Nu|De|Jos|Jud|Ru|Isa|Jer|Eze|Da|Ho|Mt|Mr|Lu|Joh|Ac|Ro|Co|Ga|Eph|Php|Col|Heb|Jas|Re|Pr|Ec|So|Job|1Co|2Co|1Sa|2Sa|1Ki|2Ki|1Ch|2Ch|Ne|Es)\b|\d+:\d+')


def load_ledger():
    seen = {}
    if LEDGER.exists():
        for l in LEDGER.read_text(encoding='utf-8').splitlines():
            c = l.split('\t')
            if len(c) > 2 and c[1].isdigit():
                seen.setdefault((c[0], int(c[1])), []).append(c)
    return seen


def candidates(n, show_all=False):
    v = vol_of(n)
    pub = page_text(str(n))
    a = [norm(w) for w in pub]
    fw = f_words(n)
    lw = l_words(v)
    rf, f0, f1, mf = align(a, [w[-1] for w in fw])
    rl, l0, l1, ml = align(a, [w[-1] for w in lw])
    freq = book_freq()
    head = dict(n=n, v=v, f=wit_f(n)[0], leaves=(fw[f0][0], fw[f1 - 1][0]), words=len(a), match_f=mf, match_l=ml)
    rows = []
    diffs = []                                         # 与证人 F 的全部实差区段（判「孤立」用）
    for (i1, i2), (j1, j2) in sorted(rf.items()):
        sf = re.sub(r'\d+ EXPOSITIONS OF THE PSALMS\.|PSALM THE [A-Z-]+\.( \d+)?', '', ' '.join(w[-1] for w in fw[j1:j2]))
        if ''.join(a[i1:i2]) != ''.join(norm(w) for w in sf.split()):
            diffs.append((i1, i2))
    for (i1, i2), (j1, j2) in sorted(rf.items()):
        sa = ' '.join(pub[i1:i2])
        sf = ' '.join(w[-1] for w in fw[j1:j2])
        sf = re.sub(r'\d+ EXPOSITIONS OF THE PSALMS\.|PSALM THE [A-Z-]+\.( \d+)?', '', sf).strip()
        if REF.search(sa) or '- ' in sf or sf.endswith('-') or sa == 'Verse' or sa.startswith('(') and not sf:
            continue
        na, nf = ''.join(a[i1:i2]), ''.join(norm(w) for w in sf.split())
        if na == nf:
            continue
        lm = rl.get((i1, i2))
        if lm is None:                       # 重复词处两边对齐落点可能错开几个词：同长、同文的区段就近认
            lm = next((rl[k] for k in rl if abs(k[0] - i1) <= 6 and k[1] - k[0] == i2 - i1
                       and a[k[0]:k[1]] == a[i1:i2]), None)
        sl = ' '.join(w[-1] for w in lw[lm[0]:lm[1]]) if lm else None
        if sl is not None:
            sl = re.sub(r'\d+ EXPOSITIONS OF THE PSALMS\.|PSALM THE [A-Z-]+\.( \d+)?', '', sl).strip()
        nl = ''.join(norm(w) for w in sl.split()) if lm else None
        strong = lm is not None and nl == nf and (nf != '' or i2 > i1)
        if strong and i2 == i1 and (len(nf) < 2 or nf.isdigit() or nf.isupper()):
            continue                                   # 证人多出页眉、页码、注号
        weak = (not strong and i2 - i1 == 1 and j2 - j1 == 1 and not is_word(pub[i1]) and freq[a[i1]] <= 2
                and is_word(fw[j1][-1]))
        if not (strong or (show_all and weak)):
            continue
        rows.append(dict(leaf=fw[min(j1, len(fw) - 1)][0], mark='★' if strong else '☆', i1=i1, i2=i2, pub=sa, f=sf, l=sl,
                         ctx=(' '.join(pub[max(0, i1 - 5):i1]), ' '.join(pub[i2:i2 + 5])), fj=(j1, j2),
                         near=[d for d in diffs if d != (i1, i2) and d[0] <= i2 + 3 and d[1] >= i1 - 3]))
    return head, rows, fw


def book(lo, hi):
    """全书扫：每篇可疑处追加到 ~/spurgeon_scans/book_cands.jsonl（已扫过的篇跳过）。"""
    out = SCAN / 'book_cands.jsonl'
    done = {json.loads(l)['n'] for l in out.read_text().splitlines()} if out.exists() else set()
    with out.open('a') as f:
        for n in range(lo, hi + 1):
            if n in done or n == 119:
                continue
            head, rows, fw = candidates(n)
            for r in rows:
                r['ctx'] = list(r['ctx'])
            f.write(json.dumps(dict(n=n, head=head, rows=rows), ensure_ascii=False) + '\n')
            f.flush()
            print(n, head['match_f'], head['words'], len(rows), flush=True)


def main():
    if sys.argv[1] == 'book':
        return book(int(sys.argv[2]), int(sys.argv[3]))
    n = int(sys.argv[1])
    head, rows, fw = candidates(n, '--all' in sys.argv)
    seen = load_ledger()
    if '--crops' in sys.argv:
        todo = [r for r in rows if (head['f'], r['leaf']) not in seen]
        for f in crops(n, todo, fw):
            print('图', f)
    print(f'Ps {n} · vol {head["v"]} · F 叶 {head["leaves"][0]}–{head["leaves"][1]} · 发布 {head["words"]} 词 · '
          f'对上 F {head["match_f"]} / L {head["match_l"]} · 可疑 {len(rows)}')
    for r in rows:
        mark = ' [已读]' if (head['f'], r['leaf']) in seen else ''
        print(f'#{rows.index(r) + 1}\t{r["leaf"]}{mark}\t{r["mark"]}\t…{r["ctx"][0]} 【{r["pub"]}】 {r["ctx"][1]}…\tF【{r["f"]}】 L【{r["l"]}】')



def crops(n, rows, fw, per_image=12):
    """每条可疑处按证人 F 的词框裁该行（上下各带半行），标号拼图；同一叶只进一张图。图存 ~/spurgeon_scans/crops/。"""
    from PIL import Image, ImageDraw, ImageFont
    v = wit_f(n)[0]
    sizes = json.loads((SCAN / f'{v}_words.json').read_text())['sizes']
    out = SCAN / 'crops'
    out.mkdir(exist_ok=True)
    dpi = 220
    pages = {}
    pieces = []
    for k, r in enumerate(rows):
        j1, j2 = r['fj']
        span = fw[j1:j2] or fw[max(j1 - 1, 0):j1 + 1]
        leaf = span[0][0]
        if leaf not in pages:
            p = out / f'{v}_{leaf}.png'
            if not p.exists():
                subprocess.run(['pdftoppm', '-f', str(leaf), '-l', str(leaf), '-r', str(dpi), '-png', '-singlefile',
                                str(SCAN / f'{v}.pdf'), str(p.with_suffix(''))], check=True)
            pages[leaf] = Image.open(p)
        im = pages[leaf]
        pw, ph = sizes[str(leaf)]
        sx, sy = im.width / pw, im.height / ph
        y0 = min(w[2] for w in span); y1 = max(w[4] for w in span)
        lh = y1 - y0 if len(span) == 1 else 10
        box = (int(pw * 0.06 * sx), int((y0 - lh * 0.9) * sy), int(pw * 0.94 * sx), int((y1 + lh * 0.9) * sy))
        c = im.crop(box)
        d = ImageDraw.Draw(c)
        for w in span:
            d.rectangle([(w[1] * sx - box[0] - 2, w[2] * sy - box[1] - 2), (w[3] * sx - box[0] + 2, w[4] * sy - box[1] + 2)],
                        outline=(255, 0, 0), width=2)
        pieces.append((k + 1, leaf, c))
    files = []
    font = ImageFont.load_default()
    groups, cur = [], []
    for pc in pieces:                       # 按叶装箱：同一叶的条目不拆到两张图里
        if cur and len(cur) >= per_image and cur[-1][1] != pc[1]:
            groups.append(cur); cur = []
        cur.append(pc)
    if cur:
        groups.append(cur)
    for g, grp in enumerate(groups):
        W = max(c.width for _, _, c in grp) + 70
        H = sum(c.height + 6 for _, _, c in grp)
        canvas = Image.new('RGB', (W, H), 'white')
        y = 0
        for k, leaf, c in grp:
            ImageDraw.Draw(canvas).text((4, y + c.height // 2 - 6), f'#{k}', fill=(200, 0, 0), font=font)
            canvas.paste(c, (66, y))
            y += c.height + 6
            ImageDraw.Draw(canvas).line([(0, y - 3), (W, y - 3)], fill=(150, 150, 150))
        f = out / f'ps{n}_{g + 1}.png'
        canvas.save(f)
        files.append(f)
    return files


if __name__ == '__main__':
    main()
