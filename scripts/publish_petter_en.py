#!/usr/bin/env python3
"""petter_raw/mark/en_chapters/*.md（+ 判读表）→ petter/mark/*.md

    python3 scripts/publish_petter_en.py            # 试跑
    python3 scripts/publish_petter_en.py --apply

乔治·佩特《马可福音注释》1661。共用 tcp_publish.Book：讲次单位 `<章>-<首节>[b|c…]`（同一首节连讲几讲依次加字母），
每章一页目录 `<章>.md`。每讲原是一次主日讲道，经文框里有讲道日期（页边旁注），章目录注出。

**同一首节、在原书里紧挨着的几讲合成一页**（用户 2026-12-04 定），页名取第一讲的 slug，页内每讲前一行
`.pt-lecture` 讲题（id `lecture-N`）；被并掉的旧网址出跳转页。原书交替讲两节的（10:29 / 10:30 / 10:29 第三讲）不并。
翻译仍按讲：每讲单独渲染一份到 petter_raw/mark/en_pages/<slug>.md（translate_petter.py 读它）。

录入本只到原书 p.884（第十一章末）：书首页第 12–16 章标灰并注明；第十一章末讲 `〈MISSING:1〉` 换成一行说明。
卷首字母索引的页码是原书页码：≤ 884 的链到那一讲页里的页码锚点，其余照录。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petter_common as tc  # noqa: E402
import tcp_publish  # noqa: E402
from extract_petter import NV, NV_ALL  # noqa: E402

RE_MISS = re.compile(r'\n*〈MISSING:1〉\n*')
END_NOTE = ('<p class="pt-endnote">The transcription ends here. The copy filmed for EEBO (British Library) lacks everything '
            'after p. 884, so the commentary on chapters 12–16 is not available on this site. '
            '录入本所据大英图书馆藏本缺原书第 884 页以后的全部内容，第 12–16 章的注释本站暂缺。</p>')
ORD = ['', '', '2nd', '3rd'] + [f'{k}th' for k in range(4, 20)]
ORD_WORD = ['', 'First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth']
EN_PAGES = tc.RAW / 'en_pages'
REDIRECT = '''---
layout: null
sitemap: false
---
<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Redirecting…</title>
<link rel="canonical" href="{{{{ site.baseurl }}}}{url}">
<meta http-equiv="refresh" content="0; url={{{{ site.baseurl }}}}{url}">
<script>location.replace('{{{{ site.baseurl }}}}{url}' + location.hash.replace(/^$/, '{hash}'));</script>
</head><body><a href="{{{{ site.baseurl }}}}{url}{hash}">{url}{hash}</a></body></html>
'''


def nth_of(slug):
    """讲次：'1-40' → 1，'1-40b' → 2。"""
    k = re.search(r'\d([a-z])$', slug)
    return ord(k.group(1)) - ord('a') + 1 if k else 1


def base_of(slug):
    return re.sub(r'(?<=\d)[a-z]$', '', slug)


def with_head(head, body):
    """讲题行插在本讲经文框前（讲首若是章题 ##，讲题行在章题之后）；没有经文框就放最前。"""
    k = body.find('<div class="pt-text"')
    if 0 <= k < 3000:
        return body[:k] + head + '\n\n' + body[k:]
    return head + '\n\n' + body


def merge_runs(od):
    """讲 slug → 合并后所在页 slug（同一首节、原书里紧挨着的几讲并成一页，取第一讲的 slug）。"""
    run, head = {}, None
    for x in od['sections']:
        if not (head and base_of(x['slug']) == base_of(head)):
            head = x['slug']
        run[x['slug']] = head
    return run


def date_of(body):
    """经文框里的讲道日期旁注（「June 28. 1618.」）。框里没有就空。"""
    m = re.search(r'<div class="pt-text" markdown="1">(.*?)\n\n</div>', body, re.S)
    if not m:
        return ''
    d = re.search(r'<span class="pt-margin" markdown="1">(.*?)</span>', m.group(1))
    return re.sub(r'<[^>]+>|\*', '', d.group(1)).strip() if d else ''


class Petter(tcp_publish.Book):
    def load_page(self, slug):
        md = super().load_page(slug)
        if '〈MISSING:1〉' in md:
            md = RE_MISS.sub('\n\n', md).rstrip() + '\n\n' + END_NOTE
        if slug == 'alphabetical-table':
            md = self.link_table(md)
        return md

    def page_map(self):
        """原书页码 → 所在发布页 slug。"""
        if not hasattr(self, '_pm'):
            pm = {}
            run = merge_runs(self.tc.order())
            for slug in self.tc.order()['order']:
                for n in re.findall(r'<span class="pt-pb" id="p(\d+)"', self.tc.read_src(slug)):
                    pm.setdefault(int(n), run.get(slug, slug))
            self._pm = pm
        return self._pm

    def link_table(self, md):
        pm = self.page_map()

        def one(m):
            n = int(m.group(0))
            if n in pm:
                return f'<a href="{{{{ site.baseurl }}}}/{self.slug}/{self.book}/{pm[n]}/#p{n}">{n}</a>'
            return m.group(0)

        def para(m):                           # 只动每条末尾那串页码（「…, 1434, 1615 1616」）
            txt = m.group(2)
            k = re.search(r'(?:[ ,.;]*\b\d{1,4}\b)+[ .,;]*$', txt)
            if not k:
                return m.group(0)
            return m.group(1) + txt[:k.start()] + re.sub(r'\b\d{1,4}\b', one, txt[k.start():]) + m.group(3)
        return re.sub(r'(<p class="pt-ix(?:term|sub)" markdown="1">)(.*?)(</p>)', para, md)

    def lectures(self):
        """一讲一份（翻译单位）：title / short / rng 带讲次与讲道日期。"""
        pages = super().build_pages()
        for p in pages:
            if p['group'] != 'section':
                continue
            n = nth_of(p['slug'])
            d = date_of(p['body'])
            p['nth'], p['preached'] = n, d
            if n > 1:
                p['title'] = f'{p["rng"]} ({ORD[n]} lecture)'
                p['short'] = f'{p["short"]} ({ORD[n]})'
            p['rng'] = p['rng'] + (f' · preached {d}' if d else '')
        return pages

    def build_pages(self):
        """同一首节紧挨着的几讲并成一页（slug 取第一讲）；单讲页照旧。p['lects'] = 本页各讲。"""
        out = []
        for p in self.lectures():
            last = out[-1] if out else None
            if (p['group'] == 'section' and last and last['group'] == 'section'
                    and base_of(p['slug']) == base_of(last['lects'][0]['slug'])):
                last['lects'].append(p)
                continue
            p = dict(p, lects=[p]) if p['group'] == 'section' else p
            out.append(p)
        for p in out:
            ls = p.get('lects')
            if not ls:
                continue
            if len(ls) == 1:                      # 单讲页：讲题行只写讲道日期（经文框旁的日期旁注由 layout 隐去）
                if ls[0]['preached']:
                    p['body'] = with_head(self.lecture_head(ls[0], single=True), p['body'])
                continue
            ch, v1, v2 = p['ch'], min(x['v1'] for x in ls), max(x['v2'] for x in ls)
            p.update(v1=v1, v2=v2, title=self.rng(ch, v1, v2),
                     short=f'{ch}:{v1}' + ('' if v1 == v2 else f'–{v2}'))
            d = ls[0]['preached']
            p['rng'] = f'{self.rng(ch, v1, v2)} · {len(ls)} lectures' + (f', from {d}' if d else '')
            p['body'] = '\n\n'.join(with_head(self.lecture_head(x), x['body']) for x in ls)
        return out

    @staticmethod
    def lecture_head(x, single=False):
        if single:
            return f'<p class="pt-lecture" id="lecture-{x["nth"]}"><span class="pt-lecdate">Preached {x["preached"]}</span></p>'
        d = f' · <span class="pt-lecdate">preached {x["preached"]}</span>' if x['preached'] else ''
        return f'<p class="pt-lecture" id="lecture-{x["nth"]}">The {ORD_WORD[x["nth"]]} Lecture{d}</p>'

    def _anchor(self, slug, page):              # 首页逐条说明的位置链接：讲 → 合并页
        return super()._anchor(merge_runs(self.tc.order()).get(slug, slug), page)

    def merged_map(self, pages=None):
        """讲 slug → (所在页 slug, 页内锚点)。并掉的讲指向 #lecture-N，独立成页的指向自己。"""
        m = {}
        for p in pages or self.build_pages():
            for x in p.get('lects', []):
                m[x['slug']] = (p['slug'], f'#lecture-{x["nth"]}' if len(p['lects']) > 1 else '')
        return m

    def publish(self, apply):
        pages = super().publish(apply)
        if not apply:
            return pages
        # 翻译底本：每讲单独渲染一份（与合并前的发布页正文逐字相同，zh_cache 才对得上）
        EN_PAGES.mkdir(exist_ok=True)
        for x in self.lectures():
            if x['group'] == 'section':
                (EN_PAGES / f'{x["slug"]}.md').write_text(
                    f'---\ntitle: "{x["title"]}"\n---\n\n' + self.render_body(x['body'], x) + '\n', encoding='utf-8')
        # 被并掉的旧网址 → 跳转页（.html：pretty 网址不变，也不让历代解经扫描当正文页）
        for slug, (to, h) in self.merged_map(pages).items():
            if to != slug:
                (self.OUT / f'{slug}.md').unlink(missing_ok=True)
                (self.OUT / f'{slug}.html').write_text(
                    REDIRECT.format(url=f'/{self.slug}/{self.book}/{to}/', hash=h), encoding='utf-8')
        return pages

    def build_index(self, pages):
        idx = super().build_index(pages)
        return idx.replace('<small>not on this site</small>', '<small>lacking in the source</small>')


def about_en(f):
    return [
        '<p><b>About this text.</b> EEBO-TCP A54583 (London: J. Streater for George Sawbridge, 1661; Wing P1888), '
        'keyed by hand from the EEBO microfilm of the British Library copy; CC0. That copy is imperfect: it lacks '
        'everything after p. 884, so the transcription ends with chapter 11 and the commentary on chapters 12–16 '
        'is wanting. Original spelling and italics are retained; the long s is printed as s. Page numbers of the '
        'original are kept as in-page anchors. Each page is one lecture, as preached at Brede from June 1618 '
        'onward; the date in the margin of each text is the author’s own. The marginal heads of the original '
        '(<i>Observ.</i>, <i>Use</i>, <i>Quest.</i>, <i>Answ.</i> …) are shown as small tags in the text. '
        'Two lecture headings disagree with the text they introduce (7:33–34 headed “33, 24”; 8:31 headed “Mark 7. 31.”); '
        'the 1661 page images show these are misprints in the original. They are left as printed, and the pages are named by the true verse.</p>',
        f'<p><b>Illegible places.</b> The keyers marked {f["n"]} places they could not read from the film images. '
        f'{f["w"]} have been read from the page images so far; {f["c"]} are editorial conjectures, set in a sans-serif face, '
        f'in brackets and tinted: <span class="pt-conj">[like this]</span>; each is listed below with the trace seen on the page. The rest remain marked <span class="pt-gap">in red</span>.</p>']


def about_zh(f):
    return [
        '<p class="pt-note-zh"><b>文本说明。</b>本书据 EEBO-TCP 人工录入本 A54583（伦敦 1661 年，J. Streater 印、'
        'George Sawbridge 发售，Wing P1888；作者身后由其弟约翰·佩特出版并作序），录入所据为大英图书馆藏本的 EEBO 缩微胶片。'
        '该藏本残缺，缺原书第 884 页以后的全部内容，<b>录入本止于第十一章，第 12–16 章的注释暂缺</b>。'
        '保留原书拼写与斜体，长 ſ 作 s；印本页码保留为页内锚点。每页是一讲，原是作者 1618 年 6 月起在布雷德（Brede）逐主日所讲，'
        '经文旁的日期是原书页边所记的讲道日期；原书页边的纲目标记（Observ. 观察、Use 应用、Quest. 问、Answ. 答等）在正文中以小标签显示。'
        '有两处讲题与经文对不上（7:33–34 题作「33, 24」；8:31 题作「Mark 7. 31.」），对照 1661 年原版影像，是原书印错，录入无误；正文照原书，页名按真节号。'
        f'录入本有 {f["n"]} 处读不出的字，对照 1661 年原版胶片影像（Internet Archive，希腊文与缺整词处取原生分辨率）'
        f'已看图读出 {f["w"]} 处；{f["c"]} 处墨淡褪色、只认得出部分字形，由编者推补，正文中改用无衬线字体、加方括号、另色并加虚下划线标出，'
        '形如 <span class="pt-conj">[like this]</span>，鼠标停留可见说明，逐条列在下面；其余标红留在明面。'
        '判读记录见 <code>petter_raw/mark/</code>。</p>']


BOOK = Petter(
    tc=tc, NV=NV, slug='petter', book='mark', P='pt', layout='petter-chapter',
    author='George Petter', years='?–1654', name='Petter on Mark', ref='Mark',
    edition='A Learned, Pious, and Practical Commentary upon the Gospel according to St. Mark · '
            'London: J. Streater for George Sawbridge, 1661',
    front=[('title', 'Title Page', 'London, 1661'),
           ('preface', 'The Preface to the Pious Reader', 'by John Petter, the author’s brother, 1661'),
           ('alphabetical-table', 'An Alphabetical Table', 'The principal matters of the Commentary')],
    back=[],
    back_label='',
    all_chapters=list(NV_ALL),
    about_en=about_en, about_zh=about_zh,
    witness_zh='1661 年原版胶片影像（原生分辨率）')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    BOOK.publish(a.apply)


if __name__ == '__main__':
    main()
