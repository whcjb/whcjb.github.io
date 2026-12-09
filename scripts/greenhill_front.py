#!/usr/bin/env python3
"""greenhill_front.py —— 格林希尔《以西结书释义》卷首 8 篇照原书印本排（2026-12-09）。

卷首的献辞、致读者、引言、总论，原书标题逐行字号不一、落款分行（套语、署名、日期左右并排），
md 里都是一整行。这里按篇记「原文 → 分行 HTML」，中英各一份：
  - publish_greenhill_en.print_md / publish_greenhill_zh.print_md 发布时套上（幂等）；
  - translate_greenhill.body_of 读英文底本时用 unprint() 换回，缓存键与块数都不变。
标题、落款都仍是同一块（不加空行），中英逐块对齐不受影响。

依据：证人胶片（greenhill_raw/ezekiel/witness）v1 0002/0007/0008/0013/0014/0016、v3 0002/0007、
v4 0002/0006、v5 0002/0009，每图读一次。第二卷（vol2-dedication）无胶片，照同书别卷献辞的格式排，未核实。
第一卷用的是 1649 年第二版胶片（1645 初版网上无影像），与书名页同。

layout 另据 FRONT 给页面挂类：.gh-front、.gh-inv（底子斜体，md 的 * 标在正体处，整篇正斜翻转）、
.gh-fbig / .gh-fmid（正文放大）。
"""

# 底子斜体：读图核实正文以斜体为底、md 的星号落在正体词上（第一卷献辞、总论、第二卷献辞是正体为底）
INV = {'vol1-well-willers', 'vol1-introduction', 'vol3-dedication', 'vol4-dedication', 'vol5-to-the-reader'}
# 正文字号：第一卷献辞、致读者约正文卷 1.5 倍；第五卷致读者约 1.3 倍；其余同正文卷
SIZE = {'vol1-dedication': 'gh-fbig', 'vol1-well-willers': 'gh-fbig', 'vol5-to-the-reader': 'gh-fmid'}
SLUGS = ['vol1-dedication', 'vol1-well-willers', 'vol1-introduction', 'prolegomena',
         'vol2-dedication', 'vol3-dedication', 'vol4-dedication', 'vol5-to-the-reader']


def L(cls, html):
    return f'<span class="gh-fl {cls}">{html}</span>'


def H(*lines):
    return ' '.join(L(c, h) for c, h in lines)


UP = '<span class="gh-up">{}</span>'
ORIG = '<span class="gh-orig">[{}]</span>'

# 标题：(原文, 分行)。gh-fl-s 宽字距小号 / n 1.2 / m 1.45 / l 1.75 / xl 2.1 / xxl 2.5 倍；sp 宽字距；blk 两端对齐成块
HEAD_EN = {
    'vol1-dedication': (
        'TO THE EXCELLENT PRINCESSE, And most hopefull Lady, THE PRINCESSE <span class="gh-up">ELIZABETH</span> HER HIGHNESSE.',
        H(('gh-fl-s', 'TO THE'), ('gh-fl-xl', 'EXCELLENT PRINCESSE,'), ('gh-fl-n', 'And most hopefull Lady,'),
          ('gh-fl-m', 'THE PRINCESSE ' + UP.format('ELIZABETH')), ('gh-fl-s', 'HER HIGHNESSE.'))),
    'vol1-well-willers': (
        'To all Wel-willers of TRUTH; Especially to the <span class="gh-up">Authours</span> and '
        '<span class="gh-up">Fautors</span> of the Expository Lectures in this Citie.',
        H(('gh-fl-xxl', 'To all Wel-willers of'), ('gh-fl-l gh-fl-sp', 'TRUTH;'),
          ('gh-fl-m', 'Especially to the ' + UP.format('Authours') + ' and'),
          ('gh-fl-n', UP.format('Fautors') + ' of the Expository Lectures'), ('gh-fl-n', 'in this Citie.'))),
    'vol1-introduction': (
        'The Introduction to the Work.',
        H(('gh-fl-l', 'The Introduction to the Work.'))),
    'prolegomena': (
        'The Antiquity, Scope and Occasion of Writing, Nature, Benefit and Parts of this Prophecie handled in the Title.',
        H(('gh-fl-l', 'The Antiquity, Scope and Occasion'), ('gh-fl-m', 'of Writing, Nature, Benefit and Parts of'),
          ('gh-fl-n', 'this Prophecie handled in the Title.'))),
    'prolegomena#2': (
        'The Book of the Prophet <span class="gh-up">Ezekiel.</span>',
        H(('gh-fl-lemma', 'The Book of the Prophet ' + UP.format('Ezekiel.')))),
    'vol2-dedication': (
        'TO ALL LOVERS OF DIVINE TRUTHS; Especially the <span class="gh-up">Undertakers</span> for the '
        'Expositorie Lectures in the Citie of LONDON.',
        H(('gh-fl-s', 'TO ALL'), ('gh-fl-l', 'LOVERS OF DIVINE TRUTHS;'),
          ('gh-fl-m', 'Especially the ' + UP.format('Undertakers') + ' for the'),
          ('gh-fl-n', 'Expositorie Lectures in the Citie of'), ('gh-fl-m gh-fl-sp', 'LONDON.'))),
    'vol3-dedication': (
        'TO The Undertakers for, and Hearers of the Expository Lectures in the City of London, '
        'and all who desire understanding in the word of God.',
        H(('gh-fl-s', 'TO'), ('gh-fl-l gh-fl-blk', 'The Undertakers for, and Hearers of the Expository Lectures '
                                                   'in the City of London, and all who desire understanding in the word of God.'))),
    'vol4-dedication': (
        'TO Those in the famous City of <span class="gh-up">London,</span> who are the Undertakers, Promoters, '
        'and Maintainers of the Expository Lectures therein, and to all others who love Truth.',
        H(('gh-fl-s', 'TO'), ('gh-fl-l', 'Those in the famous City of ' + UP.format('London,')),
          ('gh-fl-m', 'who are the Undertakers, Promoters, and'),
          ('gh-fl-n', 'Maintainers of the Expository Lectures therein,'), ('gh-fl-n', 'and to all others who love Truth.'))),
    'vol5-to-the-reader': (
        'TO THE Christian Reader. AND Especially to those, who helped on and countenanced THE EXPOSITORIE-WOORK.',
        H(('gh-fl-s', 'TO THE'), ('gh-fl-xxl', 'Christian Reader.'), ('gh-fl-n gh-fl-sp', 'AND'),
          ('gh-fl-xl', 'Especially to those, who'), ('gh-fl-m', 'helped on and countenanced'),
          ('gh-fl-n gh-fl-sp', 'THE'), ('gh-fl-n gh-fl-sp', 'EXPOSITORIE-WOORK.'))),
}

HEAD_ZH = {
    'vol1-dedication': (
        '致卓越的公主、前途无量的贵女，<span class="gh-up">伊丽莎白<span class="gh-orig">[ELIZABETH]</span></span>公主殿下。',
        H(('gh-fl-s', '致'), ('gh-fl-xl', '卓越的公主、'), ('gh-fl-n', '前途无量的贵女，'),
          ('gh-fl-m', UP.format('伊丽莎白' + ORIG.format('ELIZABETH')) + '公主'), ('gh-fl-s', '殿下。'))),
    'vol1-well-willers': (
        '致一切心向真理之人；尤致本城释经讲座的<span class="gh-up">发起人</span>与<span class="gh-up">赞助人</span>。',
        H(('gh-fl-xxl', '致一切心向'), ('gh-fl-l gh-fl-sp', '真理之人；'), ('gh-fl-m', '尤致本城释经讲座的'),
          ('gh-fl-n', UP.format('发起人') + '与' + UP.format('赞助人') + '。'))),
    'vol1-introduction': ('全书导言', H(('gh-fl-l', '全书导言'))),
    'prolegomena': (
        '本篇在书名之下，论述这部预言的年代、写作宗旨与缘起、性质、益处及其各部分。',
        H(('gh-fl-l', '本篇在书名之下，论述这部预言的'), ('gh-fl-m', '年代、写作宗旨与缘起、'),
          ('gh-fl-n', '性质、益处及其各部分。'))),
    'prolegomena#2': (
        '先知<span class="gh-up">以西结书。</span>',
        H(('gh-fl-lemma', '先知' + UP.format('以西结书。')))),
    'vol2-dedication': (
        '致一切热爱神圣真理的人；尤其致伦敦城<span class="gh-orig">[London]</span>释经讲座的诸位<span class="gh-up">承办人</span>。',
        H(('gh-fl-s', '致'), ('gh-fl-l', '一切热爱神圣真理的人；'), ('gh-fl-m', '尤其致伦敦城' + ORIG.format('London')),
          ('gh-fl-n', '释经讲座的诸位' + UP.format('承办人') + '。'))),
    'vol3-dedication': (
        '致伦敦城释经讲座的发起承办者与听众，并一切渴望明白神话语的人。',
        H(('gh-fl-s', '致'), ('gh-fl-l gh-fl-blk', '伦敦城释经讲座的发起承办者与听众，并一切渴望明白神话语的人。'))),
    'vol4-dedication': (
        '致著名的<span class="gh-up">伦敦<span class="gh-orig">[London]</span></span>城中发起、推动并维持城内释经讲座的诸位，并致一切爱真理的人。',
        H(('gh-fl-s', '致'), ('gh-fl-l', '著名的' + UP.format('伦敦' + ORIG.format('London')) + '城中'),
          ('gh-fl-m', '发起、推动并维持'), ('gh-fl-n', '城内释经讲座的诸位，'), ('gh-fl-n', '并致一切爱真理的人。'))),
    'vol5-to-the-reader': (
        '致基督徒读者，尤致那些协助推进并鼎力支持这部释义之作的诸位。',
        H(('gh-fl-s', '致'), ('gh-fl-xxl', '基督徒读者，'), ('gh-fl-xl', '尤致那些'),
          ('gh-fl-m', '协助推进并鼎力支持'), ('gh-fl-n gh-fl-sp', '这部释义之作的诸位。'))),
}


def CL(*parts):
    return '<div class="gh-cl">' + ''.join(parts) + '</div>'


def P(html, cls=''):
    return f'<p class="{cls}">{html}</p>' if cls else f'<p>{html}</p>'


def ROW(left, right):
    """左日期、右署名并排（原书第三、四、五卷）。"""
    return f'<div class="gh-cl-row"><p class="gh-cl-d">{left}</p>{right}</div>'


def closer(inner):
    return f'<p class="gh-closer" markdown="1">{inner}</p>'


# 落款：(原文整段, 分行)。正斜照原书（md 里落款的星号与原书多处相反：第一卷献辞套语斜体、署名正体小型大写，md 反过来）
CLOSER_EN = {
    'vol1-dedication': (
        closer('Your Highnesse most humble servant, *VVILLIAM GREENHILL.*'),
        CL(P('<em>Your Highnesse most humble servant,</em>'), P('VVILLIAM GREENHILL.', 'gh-cl-nm gh-cl-sc'))),
    'vol1-well-willers': (
        closer('Your Friend and Servant in the Lord, *W. G.*'),
        CL(P('Your Friend and Servant', 'gh-cl-in1'), P('in the Lord,'), P('<em>W. G.</em>', 'gh-cl-nm gh-cl-big'))),
    'vol2-dedication': (
        closer('*Septemb.* 28. 1649. Yours in this Work of the Lord to love and serve, W.G.'),
        CL(P('Yours in this Work of the Lord', 'gh-cl-in1'), P('to love and serve,'),
           ROW('<em>Septemb.</em> 28. 1649.', P('W.G.')))),
    'vol3-dedication': (
        closer('Yours in the work of the Lord, W. G. *The 11. month, the 27. day, 1650.*'),
        CL(P('Yours in the work of the Lord,'), ROW('The 11. month, the<br>27. day, 1650.', P('W. G.')))),
    'vol4-dedication': (
        closer('Your servant in this Expository work of the Lord. *WILLIAM GREENHILL.* *The 30th. of the 5th. month. 1658.*'),
        CL(ROW('The 30th. of the 5th.<br>month. 1658.', P('Your servant in this<br>Expository work of the<br>Lord.', 'gh-cl-c')),
           P('<em>WILLIAM GREENHILL.</em>', 'gh-cl-ctr gh-cl-sp'))),
    'vol5-to-the-reader': (
        closer('He that affactoinately desireth the spiritual, and eternall good of souls. *W. G.* The 1th. of the 3d. Month. 1662.'),
        CL(P('He that affactoinately desireth<br>the spiritual, and eternall<br>good of souls.', 'gh-cl-big gh-cl-c'),
           ROW('<em>The 1th. of the 3d. Month.</em><br>1662.', P('<em>W. G.</em>')))),
}

CLOSER_ZH = {
    'vol1-dedication': (
        closer('殿下最卑微的仆人，*威廉·格林希尔*<span class="gh-orig">[VVILLIAM GREENHILL]</span>。'),
        CL(P('<em>殿下最卑微的仆人，</em>'), P('威廉·格林希尔' + ORIG.format('VVILLIAM GREENHILL') + '。', 'gh-cl-nm gh-cl-sc'))),
    'vol1-well-willers': (
        closer('在主里作你们朋友与仆人的 *W. G.*'),
        CL(P('在主里作你们', 'gh-cl-in1'), P('朋友与仆人的'), P('<em>W. G.</em>', 'gh-cl-nm gh-cl-big'))),
    'vol2-dedication': (
        closer('1649 年*九月* 28 日。在主的这项工作中，以爱你们、服事你们为念的，W.G.'),
        CL(P('在主的这项工作中，', 'gh-cl-in1'), P('以爱你们、服事你们为念的，'),
           ROW('1649 年<em>九月</em> 28 日。', P('W.G.')))),
    'vol3-dedication': (
        closer('在主的工作上属于你们的 W. G. *1650年第11月27日*'),
        CL(P('在主的工作上属于你们的'), ROW('1650年第11月27日', P('W. G.')))),
    'vol4-dedication': (
        closer('在主这部释经之工上作你们仆人的*威廉·格林希尔<span class="gh-orig">[WILLIAM GREENHILL]</span>* *1658年5月30日*'),
        CL(ROW('1658年5月30日', P('在主这部释经之工上<br>作你们仆人的', 'gh-cl-c')),
           P('<em>威廉·格林希尔' + ORIG.format('WILLIAM GREENHILL') + '</em>', 'gh-cl-ctr gh-cl-sp'))),
    'vol5-to-the-reader': (
        closer('热切渴慕众人灵魂得着属灵与永恒之益处者，*W. G.*，1662年三月一日。'),
        CL(P('热切渴慕众人灵魂<br>得着属灵与永恒<br>之益处者，', 'gh-cl-big gh-cl-c'),
           ROW('<em>1662年三月一日。</em>', P('<em>W. G.</em>')))),
}


def _pairs(slug, zh):
    head, clo = (HEAD_ZH, CLOSER_ZH) if zh else (HEAD_EN, CLOSER_EN)
    out = [head[k] for k in (slug, slug + '#2') if k in head]
    if slug in clo:
        out.append(clo[slug])
    return out


def apply(slug, text, zh=False):
    """原文 → 印本分行。每对原文须恰好出现一次（已套过的跳过，幂等）；对不上就报错，免得悄悄漏排。"""
    for old, new in _pairs(slug, zh):
        if new in text:
            continue
        if text.count(old) != 1:
            raise ValueError(f'greenhill_front: {slug} 找不到（或不唯一）：{old[:60]}')
        text = text.replace(old, new)
    return text


def unprint(slug, text):
    """英文印本分行 → 原文（翻译底本）。"""
    for old, new in _pairs(slug, False):
        text = text.replace(new, old)
    return text
