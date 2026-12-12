#!/usr/bin/env python3
"""帕金斯《加拉太书注释》书末「Common Places handled in this Commentarie」（要点表）→ 中英各一页。

底本：EEBO-TCP A09383 <div type="list_of_topics">（56 条），对照 1604 影像叶 680–681 校过：
  · 第 23 条 TCP 缺一字母「Couenan•s」，影像也糊——据词义补 t，标成编者推补；
  · 第 24 条 TCP 缺「•aw」，影像可辨 L → Law，直接补；
  · 第 52 条「Of Merit of workes. 594.31」原书误印：论功德在第 564–571 页（594 页讲的是教会），
    页面照印 594.31，加编者注，链接指 564。
链接：印本页码 → 含该页锚点 #pN 的网页（英文、中文页各自同一 slug）。行号只照印，网页断行与原书不同，不能定位到行。
输出：perkins/galatians/common-places.md、perkins/galatians/zh/common-places.md（layout perkins-chapter，套 .pk-print）。
date 取首次生成时刻；已存在的文件保留原 date（CLAUDE.md：已有文件的时间不要修改）。
"""
import re, json, glob, os, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / 'perkins' / 'galatians'
SRC = ROOT / 'perkins_raw' / 'galatians' / 'src' / 'A09383.xml'

# 中文译文（第 N 条）：译名照本书中译——先行的恩典、归算、补赎、司法律法、基督徒的自由……
ZH = {
 1: '人怎能确知圣经是神的话？', 2: '我们怎能确知牧者的呼召出于神？', 3: '论法利赛主义。',
 4: '论人归正时先行的恩典与协同的恩典。', 5: '论说谎，是否总是罪？', 6: '论起誓的方式与用处。',
 7: '信心是否会失落？', 8: '论补赎，或赔还。', 9: '论犹太人与外邦人的分别。',
 10: '详论称义。', 11: '论基督的顺服。', 12: '论称义的信心与领受。',
 13: '怎样过谨守、敬虔、公义的生活：诸般准则。', 14: '基督怎样在我们里面活着，又怎能知道？', 15: '我们怎样因信而活？',
 16: '论论断。', 17: '论巫术，何为行巫术的？', 18: '论归算，与所归算的义。',
 19: '论律法的咒诅。', 20: '今生无人能完全遵守律法。', 21: '律法与福音的分别。',
 22: '基督怎样为我们成了咒诅？', 23: '是否一切盟约都当遵守，守到什么地步？', 24: '论司法律法。',
 25: '详论洗礼。', 26: '论父母为子女定婚姻与职业的权柄。', 27: '论父差遣子的奥秘。',
 28: '基督怎样服在律法以下？', 29: '论守日子。', 30: '论好的嫉妒。',
 31: '论多妻。', 32: '我们的母亲——教会——当在何处寻得？答十种理由。', 33: '论属灵的辖制。',
 34: '论基督徒的自由。', 35: '论祈祷咒诅，或咒诅人。', 36: '论基督徒自由的正用与滥用。',
 37: '论弟兄相爱。', 38: '论基督徒的和睦与同心。', 39: '论圣灵，与顺着圣灵而行。',
 40: '论肉体与圣灵的争战。', 41: '论拜偶像。', 42: '论异端。',
 43: '论仇恨。', 44: '论凶杀。', 45: '论醉酒与饕餮。',
 46: '论忍耐。', 47: '论良善。', 48: '论节制。',
 49: '论贪图虚名。', 50: '详论基督徒的责备。', 51: '律法与福音何处相合，何处不同？',
 52: '论善行的功德。', 53: '论良善的种类，与当守的准则。', 54: '论守时日。',
 55: '强迫人接受真宗教是否合乎正道？', 56: '详论书信的题记与附言。',
}

def items():
    s = SRC.read_text(encoding='utf-8')
    i = s.find('<div type="list_of_topics"'); blk = s[i:s.find('</div>', i)]
    out = []
    for it in re.findall(r'<item>(.*?)</item>', blk, re.S):
        it = re.sub(r'<gap[^>]*>\s*<desc>.*?</desc>\s*</gap>', '•', it, flags=re.S)
        it = re.sub(r'</?hi>', '', it); it = re.sub(r'<[^>]+>', '', it)
        it = re.sub(r'\s+', ' ', it).replace('&amp;', '&').strip()
        out.append(it)
    assert len(out) == 56, len(out)
    return out

def parse(it):
    m = re.match(r'(\d+) (.*?[?.!]) ((?:\d.*))$', it)
    n, text, refs = int(m.group(1)), m.group(2), m.group(3)
    pages = [int(x) for x in re.findall(r'(?<![\d.])(\d{2,3})(?=\.\s*\d|\b(?!\.))', refs)]
    return n, text, refs, pages

def pmap(zh):
    d = {}
    for f in sorted(glob.glob(str(BOOK / ('zh/*.md' if zh else '*.md')))):
        slug = os.path.basename(f)[:-3]
        for m in re.finditer(r'data-p="(\d+)"', Path(f).read_text(encoding='utf-8')):
            d.setdefault(int(m.group(1)), slug)
    return d

def page_refs(refs):
    """'158. 2. & 429. & 431' → [(158,'158.2'), (429,'429'), (431,'431')]；保留原书的 & / and / &c."""
    toks = re.split(r'(\s*(?:&c\.|&|and)\s*)', refs)
    return toks

def build(zh):
    pm = pmap(zh)
    pre = '/perkins/galatians/zh/' if zh else '/perkins/galatians/'
    lis = []
    for it in items():
        n, text, refs, _ = parse(it)
        if n == 23: text = text.replace('Couenan•s', 'Couenan<span class="pk-gap" title="原书此字模糊，据词义补">t</span>s')
        if n == 24: text = text.replace('•aw', 'Law')
        assert '•' not in text, it
        # 页码、行号：逐段换成链接
        def link(m):
            p, ln = int(m.group(1)), m.group(2)
            tgt = 564 if (n == 52 and p == 594) else p
            slug = pm[tgt]
            shown = f'{p}.{ln}' if ln else f'{p}'
            note = '<span class="pk-cp-ed" title="原书误印；论功德在第 564 页起">〔564〕</span>' if n == 52 else ''
            return f'<a href="{{{{ site.baseurl }}}}{pre}{slug}/#p{tgt}">{shown}</a>{note}'
        r = refs.replace('&c.', '&amp;c.').replace(' & ', ' &amp; ').replace('.&', '. &amp;')
        r = re.sub(r'(?<![\d])(\d{2,3})(?:\.\s*(\d{1,2})(?!\d))?(?=\.?\s*(?:&|and|$|\.))', link, r)
        r = r.rstrip('.') if not r.endswith('&amp;c.') else r
        first = re.search(r'#p(\d+)', r).group(1)
        body = ZH[n] if zh else text
        head = f'<span class="pk-cp-n">{n}</span><span class="pk-cp-t">{body}</span>'
        lis.append(f'<li id="cp-{n}">{head}<span class="pk-cp-p">{r}</span></li>')
    if zh:
        fm_title, h = '本注释所论要点', ('<h2 class="pk-cp-h"><span class="pk-cp-big">所论要点</span>'
             '<span class="pk-cp-mid">本注释书中</span></h2>\n<p class="pk-cp-note">前一数字为页码，后一数字为行数。</p>')
    else:
        fm_title, h = 'Common Places handled in this Commentarie', ('<h2 class="pk-cp-h"><span class="pk-cp-big">COMMON PLACES</span>'
             '<span class="pk-cp-mid">HANDLED IN THIS</span><span class="pk-cp-small">Commentarie.</span></h2>\n'
             '<p class="pk-cp-note">The first figure shewes the page, the second the line.</p>')
    out = BOOK / ('zh/common-places.md' if zh else 'common-places.md')
    date = None
    if out.exists():
        m = re.search(r'^date:\s*(.+)$', out.read_text(encoding='utf-8'), re.M); date = m and m.group(1).strip()
    date = date or subprocess.check_output(['date', '+%Y-%m-%d %H:%M'], text=True).strip()
    fm = ['---', 'layout: perkins-chapter', 'book_id: galatians',
          f'book_name: "{"珀金斯《加拉太书注释》" if zh else "Perkins on Galatians"}"',
          f'title: "{fm_title}"', f'date: {date}',
          f'prev_url: "{pre}conclusion/"', f'prev_label: "{"结语" if zh else "The Conclusion"}"']
    fm += ['zh: true', 'en_url: "/perkins/galatians/common-places/"'] if zh else ['zh_url: "/perkins/galatians/zh/common-places/"']
    fm.append('---')
    html = '\n'.join(fm) + '\n\n<div class="pk-cp">\n' + h + '\n<ol class="pk-cp-list">\n' + '\n'.join(lis) + '\n</ol>\n</div>\n'
    out.write_text(html, encoding='utf-8')
    print('写出', out.relative_to(ROOT), len(lis), '条')

if __name__ == '__main__':
    build(False); build(True)
