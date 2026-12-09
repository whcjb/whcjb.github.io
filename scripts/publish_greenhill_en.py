#!/usr/bin/env python3
"""greenhill_raw/ezekiel/en_chapters/*.md（+ 判读表）→ greenhill/ezekiel/*.md

    python3 scripts/extract_greenhill.py --apply && python3 scripts/publish_greenhill_en.py            # 试跑
    python3 scripts/publish_greenhill_en.py --apply

威廉·格林希尔《以西结书释义》五卷（1645–1662）。共用 tcp_publish.Book：一段经文一页（页名 `<章>-<首节>`，
分段见 extract_greenhill.py），每章一页目录 `<章>.md`。卷首：五卷各自的书名页与献辞／致读者书，第一卷的
「致真理的爱慕者」「全书引言」，以及第一章前的总论（prolegomena）。
缺字按 gap_review.tsv（看图读出）回填；推断（P:）待用户同意后进 gap_approved.tsv。
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import greenhill_common as tc  # noqa: E402
import greenhill_front as GF  # noqa: E402  卷首 8 篇照原书分行
import tcp_publish  # noqa: E402
from extract_greenhill import NV, VOLS  # noqa: E402

FRONT_SUB = {'prolegomena': 'The general preface to the whole exposition (Vol. I, 1645)'}


def front():
    od = json.loads((tc.RAW / 'order.json').read_text(encoding='utf-8'))
    out = []
    for f in od['front']:
        chs = next(c for t, y, c in VOLS if t == f['tcp'])
        sub = FRONT_SUB.get(f['slug'], f'Chapters {chs[0]}–{chs[-1]} · {f["year"]} · EEBO-TCP {f["tcp"]}')
        out.append((f['slug'], f['title'], sub))
    return out


def reprint_counts():
    """推补表各类条数 + 重排本核对后仍未落的（删去 / 两本冲突）。首页说明照此生成，表改首页跟着变。"""
    appr = {r[0]: r[2] for r in tc._tsv('gap_approved.tsv')}
    chk = tc._tsv('reprint_check.tsv')
    k = collections.Counter(appr.values())
    sites = {str(s['gid']): s for s in json.loads((tc.RAW / 'gap_sites.json').read_text(encoding='utf-8'))}
    read = {r[0] for r in tc._tsv('gap_review.tsv') if len(r) > 1 and r[1] not in ('', '?') and not r[1].startswith('P:')}
    grk = [g for g, s in sites.items() if 'Greek' in s['tcp']]
    gleft = collections.Counter(sites[g]['vol'] for g in grk if g not in appr and g not in read)
    return dict(same=k['重排本同'], alt=k['重排本改'], ctx=k['正文旁证'], film=k['胶片清楚'] + k['胶片残字'],
                ed2=k['第二版影像'], rgk=k['重排本补字'], frag=k['残字合重排本'], gleft=sum(gleft.values()), gleft2=gleft[2],
                gone=sum(1 for r in chk if r[3] == '缺' and r[0] not in appr),
                clash=sum(1 for r in chk if r[3] == '异' and r[0] not in appr),
                checked=len(chk))


def about_en(f):
    r = reprint_counts()
    vols = '; '.join(f'Vol. {i} (ch. {c[0]}–{c[-1]}, {y}): {t}' for i, (t, y, c) in enumerate(VOLS, 1))
    return [
        '<p><b>About this text.</b> Greenhill delivered this exposition as weekly lectures in London and published it '
        f'in five volumes between 1645 and 1662. The text here is the keyed transcription of the first editions made by the '
        f'Text Creation Partnership from the EEBO microfilms ({vols}), released under CC0. Original spelling and italics are '
        'retained; the long s is printed as s. Page numbers of the original are kept as in-page anchors; each volume is '
        'paged from 1. The commentary is divided here into passages of a few verses each, following the sections of the '
        'original where the transcription marks them; the fourth volume (chapters 20–29), which has no such divisions in '
        'the transcription, is divided at the verses it quotes. The marginal heads of the original (<i>Note 1</i>, '
        '<i>Observ. 1</i> …) are printed at the head of the paragraph, as in the original. The errata lists, the tables of matters and of Scripture places, '
        'and the booksellers’ advertisements are not included.</p>',
        f'<p><b>Illegible places.</b> The transcription is incomplete at {f["n"]} places: letters or words the keyers could not '
        'read from the film images, and the Greek and Hebrew, which they did not transcribe. They have been filled as follows.</p>',
        '<p>(1) <b>Read from the film.</b> Each place was checked against the EEBO film images of the same editions (Internet Archive): '
        f'{f["w"]} could be read there and are printed as plain text.</p>',
        f'<p>(2) <b>Checked against a second copy.</b> At {r["checked"]} places the film itself is blotted or show-through covers the '
        'letters, and only a conjecture was possible. The film, and the TCP keyers who worked from it, are one and the same copy, so '
        'each conjecture was checked against a copy printed from a different original: the Edinburgh reprint of 1863 '
        '(J. Nichol, ed. James Sherman; Internet Archive <i>anexpositionofth00greeuoft</i>). '
        f'{r["same"] + r["alt"] + r["ctx"]} places are filled from that check and shown in <span class="gh-conj">[brackets]</span>: '
        f'{r["same"]} where the reprint has the same word as the conjecture (the original spelling is kept); '
        f'{r["alt"]} where the reprint differs and is followed (chapter and verse numbers restored to the original style); '
        f'{r["ctx"]} where the reprint drops the passage but its English rendering or verse range confirms the conjecture. '
        f'At {r["film"]} places a second look at the film settled the reading where the reprint had altered it; '
        'there the film is followed, including an evident misprint of the original (fifteen <i>thousand</i> miles), which is kept. '
        'The reprint modernises spelling, so it confirms the word, not the original spelling.</p>',
        f'<p><b>Greek and Hebrew.</b> The keyers left the Greek and Hebrew blank. In Volumes III–V they were read from the film. '
        'Volume I has no film of the 1645 first edition, so '
        f'{r["ed2"]} places were read from the film of the second edition (1649) at the same place. Volume II has no legible film, and '
        f'there and wherever the film is unreadable {r["rgk"]} places were supplied from the 1863 reprint, page by page; these too are '
        'in brackets. A marginal note that consisted only of an unreadable Greek word is not shown as a footnote.</p>',
        f'<p><b>Volumes I–II, partly legible words.</b> Where the keyers left part of an English or Latin word with one or two letters '
        f'illegible, and the 1863 reprint has at the same place a word that matches the surviving letters exactly (and that word occurs '
        f'elsewhere in the book), the missing letters are supplied from the reprint: {r["frag"]} places, in brackets. '
        'The original spelling of the surviving letters is kept.</p>',
        f'<p>(3) <b>Still open.</b> The remaining places stay <span class="gh-gap">in red</span>. They include {r["gone"]} '
        'where the reprint omits the Latin, Greek or marginal note altogether (every one checked on the reprint’s page images), '
        f'{r["clash"]} where the film and the reprint disagree, and {r["gleft"]} Greek or Hebrew words ({r["gleft2"]} of them in '
        'Volume II) that neither the film nor the reprint supplies: Sherman generally dropped the Greek and Hebrew and kept only '
        'the English rendering. Only another copy of the first editions of Volumes I–II could settle them.</p>']

def about_zh(f):
    r = reprint_counts()
    return [
        '<p class="gh-note-zh"><b>文本说明。</b>格林希尔在伦敦每周的「讲解讲座」上逐节讲解以西结书，1645 至 1662 年间分五卷出版：'
        '第一卷第 1–5 章（1645）、第二卷第 6–13 章（1649）、第三卷第 14–19 章（1651）、第四卷第 20–29 章（1658）、第五卷第 30–48 章（1662）。'
        '本站正文据 EEBO-TCP 对这五卷初版的人工录入本（A85666、A85667、A42015、A85668、A42016，CC0 公共领域授权），'
        '保留原书拼写与斜体，长 ſ 作 s；印本页码保留为页内锚点，各卷页码自 1 起。'
        '每页一段经文：录入本标了分段的照原书分段，第四卷（第 20–29 章）录入本没有分段，按书中所引经文的节号切分。'
        '原书页边的纲目标记（Note 1、Observ. 1 等）在正文中以小标签显示。各卷勘误表、主题索引、经文索引与书商广告未收。</p>',
        f'<p class="gh-note-zh">录入本不完整之处共 {f["n"]} 处，包括录入者读不出的字母和词，以及没有录入的希腊文、希伯来文。补法如下（推补共 {f["c"]} 处，逐条见文末表）：</p>',
        '<p class="gh-note-zh">①<b>看胶片读出。</b>逐处对照同版的 EEBO 胶片影像（Internet Archive），'
        f'看得清的 {f["w"]} 处直接补成正文，不加标记。</p>',
        f'<p class="gh-note-zh">②<b>对照另一实物。</b>其中 {r["checked"]} 处胶片本身就被墨团、透印盖住，只能推断。'
        'TCP 录入本也是照这同一份胶片录的，两者算不得两个证据；所以这些推断逐条对照了另一本实物排出的书——'
        '1863 年爱丁堡 Nichol 重排本（James Sherman 编，Internet Archive <i>anexpositionofth00greeuoft</i>），逐页看图。'
        f'据此补出 {r["same"] + r["alt"] + r["ctx"]} 处，正文以<span class="gh-conj">[方括号]</span>另色标出：'
        f'重排本与推断同词的 {r["same"]} 处，照原书拼法写；重排本与推断不同的 {r["alt"]} 处，照重排本写（章节号换回原书写法）；'
        f'重排本删去原文、但正文所留英译或节号区间与推断相合的 {r["ctx"]} 处，照推断写。'
        f'另有 {r["film"]} 处复看胶片可以定字、而重排本改过的，照胶片写，原书误植也照录（如 fifteen <i>thousand</i> miles）。'
        '各处以原版影像为准：影像清楚，照影像；影像被盖住，才看重排本。'
        '重排本已改现代拼法，只能证明是哪个词，不能证明原书怎么拼。逐条依据见下表，核对记录见 '
        '<code>greenhill_raw/ezekiel/reprint_check.tsv</code>。</p>',
        '<p class="gh-note-zh"><b>希腊文、希伯来文。</b>录入本一概没录。第三至五卷照胶片读出；'
        f'第一卷没有 1645 初版的影像，{r["ed2"]} 处据 1649 年第二版胶片同处读出；'
        f'第二卷没有可读的原版影像，连同各卷胶片读不出的地方，{r["rgk"]} 处据 1863 重排本逐页翻到同处补出。这两类也加方括号。'
        '旁注里只有一个读不出的希腊词、别无他字的，不出脚注。</p>',
        f'<p class="gh-note-zh"><b>第一、二卷的残字。</b>录入本把一个英文或拉丁词录了一部分、缺一两个字母的，'
        f'如果 1863 重排本同处的词与录下的字母逐字相合（且这个词本书别处也出现过），就按重排本补上所缺字母，共 {r["frag"]} 处，'
        '同样加方括号；录下的字母照原书拼法不动。</p>',
        f'<p class="gh-note-zh">③<b>仍读不出的</b>照旧<span class="gh-gap">标红</span>留在明面，其中有：重排本把拉丁文、希腊文或旁注整句删去、'
        f'无可对照的 {r["gone"]} 处（都已逐页看图核实）；胶片残字与重排本对不上、尚待定夺的 {r["clash"]} 处；'
        f'以及胶片和重排本都给不出的希腊文、希伯来文 {r["gleft"]} 处（第二卷占 {r["gleft2"]} 处）——Sherman 重排时大多删了原文、只留英译，'
        '要补齐只能等找到第一、二卷初版的另一份影像。判读记录见 <code>greenhill_raw/ezekiel/gap_review.tsv</code>。</p>']

BOOK = tcp_publish.Book(
    tc=tc, NV=NV, slug='greenhill', book='ezekiel', P='gh', layout='greenhill-chapter',
    author='William Greenhill', years='1591–1671', name='Greenhill on Ezekiel', ref='Ezekiel',
    edition='An Exposition of the Prophet Ezekiel, with Useful Observations thereupon · '
            'London, 5 vols., 1645–1662',
    front=front(), back=[], back_label='',
    about_en=about_en, about_zh=about_zh,
    witness_zh='原版影像',
    margin_footnotes=True,                         # 页边旁注排成页底脚注（与加尔文注释一致）
    conj_note_col=4,
    conj_intro_zh='以下各处录入本标为读不出，原版胶片影像上也被墨团、透印盖住。编者对照 1863 年爱丁堡 Nichol 重排本'
                  '（Sherman 编，另一实物排印，见 Internet Archive anexpositionofth00greeuoft）补出：重排本与编者推断同词的，'
                  '照原书拼法写；不同的，照重排本写（章节号换回原书体例）。重排本已改现代拼法，只能证词，不能证原书拼法。'
                  '希腊文、希伯来文据 1649 年第二版胶片或重排本补出的，也列在表中，依据栏注明出处页。')


# 照初版印本的版式落进 md（版式本身在 _layouts/greenhill-chapter.html 的 .gh-print）。
# translate_greenhill.py 按段 md5 读缓存，md 一动该段就要重译：只动已译完的章，后面的章译完再放宽。
PRINT_MD_UPTO = 27
RE_GH_TEXT = re.compile(r'(<div class="gh-text" markdown="1">\n)(.*?)(\n</div>)', re.S)
RE_VNO = re.compile(r'^((?:<span class="gh-pb"[^>]*></span>)?)\*(\d{1,2})\*(?= )', re.M)
# 第四卷卷首书题（1658 p.1，v4 bim_0008 的 OCR 字高：AN／UPON THE 与正文大写同高，PROPHESY、EZEKIEL 约 3.7、3.5 倍）
V4_TITLE = ('AN Exposition continued UPON THE PROPHESY OF EZEKIEL.\n{: .gh-h-c .gh-h-it}',
            '<span class="gh-tl gh-tl-s">AN</span> <span class="gh-tl gh-tl-m">Exposition continued</span> '
            '<span class="gh-tl gh-tl-s">UPON THE</span> <span class="gh-tl gh-tl-l">PROPHESY</span> '
            '<span class="gh-tl gh-tl-s">OF</span> <span class="gh-tl gh-tl-xl">EZEKIEL.</span>\n{: .gh-h-c .gh-h-book}')


def print_md(apply):
    """第四卷段前经文的节号（`*2* Then came…`）→ `.gh-vno`（印本挂在左边空里）；第四卷卷首书题分行定字号。幂等。"""
    n = 0
    for f in sorted(tc.ROOT.joinpath('greenhill', 'ezekiel').glob('*-*.md')):
        m = re.match(r'(\d+)-\d+$', f.stem)
        if not m or int(m.group(1)) > PRINT_MD_UPTO:
            continue
        t0 = f.read_text(encoding='utf-8')
        t = RE_GH_TEXT.sub(lambda g: g[1] + RE_VNO.sub(r'\1<span class="gh-vno">\2</span>', g[2]) + g[3], t0)
        t = t.replace(*V4_TITLE)
        if t != t0:
            n += 1
            if apply:
                f.write_text(t, encoding='utf-8')
    # 卷首 8 篇：标题、落款照原书分行（scripts/greenhill_front.py；翻译读底本时 unprint 换回）
    for slug in GF.SLUGS:
        f = tc.ROOT / 'greenhill' / 'ezekiel' / f'{slug}.md'
        t0 = f.read_text(encoding='utf-8')
        t = GF.apply(slug, t0)
        if t != t0:
            n += 1
            if apply:
                f.write_text(t, encoding='utf-8')
    print(f'印本版式落 md：{n} 篇（第 1–{PRINT_MD_UPTO} 章 + 卷首）', file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    BOOK.publish(a.apply)
    print_md(a.apply)


if __name__ == '__main__':
    main()
