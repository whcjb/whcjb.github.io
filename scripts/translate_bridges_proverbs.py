#!/usr/bin/env python3
"""translate_bridges_proverbs.py —— 布里奇斯《箴言释义》英文页 bridges/proverbs/en/<页>.md → 中文 raw（本站新译，替换 RTF 中译）。

照 translate_bridges_ecclesiastes 的路子：质检闸、<译文> 标签、占位符遮盖、严重问题不入缓存全部复用 translate_alexander_acts；
短段附前后段英文；CLI 调用走 translate_filibi.call_claude → claude_usage.call_cli（--safe-mode --strict-mcp-config
--disallowedTools '*' + --system-prompt）。

英文页是 publish_bridges_proverbs_en.py 生成的（底本：sg-audiotreasures 修订本录入，勘误表退回、旁注恢复之后的成品）。
**翻译底本 = 发布对齐的底本**：英文页一改（重跑英文发布），缓存键随段落变；改英文前先想清楚哪些段会重译。
  - <p class="ec-verse">（经文段）**不送模型**：每节由程序填和合本（assets/cuv.json 第 20 卷），节号 span 原样保留；
    布里奇斯的旁注异读「(…, Marg.)」中文不出（和合本自带小注），经文里的脚注角标挂在该节和合本经文之后；
  - <p>（解经）、<p class="ec-poem">（引诗，行间 <br>）逐段送模型；小型大写 <span class="ec-sc"> 去标签留字；
  - 章末脚注 <div class="bg-notes"> 逐条处理：**只给经文出处的注由程序换和合本书卷名**（不送模型），带文字的注逐条送模型。
  - 每章的系统提示附本章和合本经文，解经里引到本章经文时照抄和合本措辞。

缓存  bridges_raw/proverbs/zh_cache/<md5>.txt   ← 必须保留
输出  bridges_raw/proverbs/zh_chapters/<页>.md  ← 翻完 chmod 444
时刻  bridges_raw/proverbs/zh_meta.json         ← 每页译完的时刻（发布按页查表）

用法：python3 -u scripts/translate_bridges_proverbs.py --dry-run --all
      python3 -u scripts/translate_bridges_proverbs.py --section 9 --limit 3      # 试译前 3 段，只打印不写出
      python3 -u scripts/translate_bridges_proverbs.py --section 9 --resume --max-seconds 540
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translate_filibi as tf          # noqa: E402
import translate_alexander_acts as T   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'bridges' / 'proverbs' / 'en'
RAW = ROOT / 'bridges_raw' / 'proverbs'
OUT_DIR = RAW / 'zh_chapters'
CACHE = RAW / 'zh_cache'
META = RAW / 'zh_meta.json'
KEY_NS = 'BRIDGES_PROV::'
MAX_CHARS = 3200
SHORT_CTX = 300
MIN_FREE = 300 * 2**20
ORDER = ['preface'] + [str(n) for n in range(1, 32)] + ['conclusion']
CUV = json.loads((ROOT / 'assets' / 'cuv.json').read_text(encoding='utf-8'))['20']   # 箴言

T.SRC, T.RAW, T.OUT_DIR, T.CACHE, T.META, T.KEY_NS = SRC, RAW, OUT_DIR, CACHE, META, KEY_NS
T.BAD_LOG, T.ITALIC_LOG, T.ACCEPTED = RAW / 'zh_translate_issues.log', RAW / 'zh_italic_notes.log', RAW / 'zh_accepted.txt'

SYSTEM_BASE = (
    "你是一位熟悉改革宗神学与清教徒传统的中文译者，正在翻译查理·毕列志（Charles Bridges，1794–1869，"
    "英国圣公会福音派牧师）的《箴言释义》（An Exposition of the Book of Proverbs，1846 年初版，作者修订本）。\n"
    "此书体例：逐节或逐段讲解箴言，先释经义，再转到属灵应用与劝勉；常引清教徒、教父与古典作家的话（单引号）、"
    "大量串引经文（双引号，后附出处）；多用破折号连缀短语、感叹与反问，语气恳切、带牧者的温度。\n"
    "译文要沉稳、准确、读得懂：先求意思对，再求通顺，最后才是文气；长句可以拆，破折号串起的短语照中文习惯处理，"
    "逻辑关系（因果、让步、转折、条件）不能丢、更不能弄反。不要译成佶屈聱牙的欧化长句，也不要冲淡成通俗读物，"
    "不增不删：原文每一句、每个引语、每个出处都要译出。\n"
    "严格规则：\n"
    "1. 只输出译文，不加任何说明，不重复原文，不要前言、解释或译注\n"
    "2. 形如 ⟦3⟧ 的占位符代表排版标签（脚注角标、斜体、换行等），**必须原样逐个保留**，个数、先后都与原文一致；"
    "脚注角标的占位符跟在它所注的那个词或那句话后面\n"
    "3. 引用经文的原句（双引号里的），能对上和合本某节的，一律照抄和合本措辞（引到箴言本章经文的，照下面所附本章和合本）；"
    "毕列志明显是在转述、意译或把几节揉在一起的，按他的英文字面译，不硬套和合本。只给出处、没有引经文的，只译出处，不补经文\n"
    "4. 经文出处：书卷名换和合本全称，章节照写阿拉伯数字，格式「（箴言 3:5）」「（马太福音 18:3、4）」"
    "「（列王纪上 4:30–33）」；Chapter / Chap.（指本书）→ 箴言；Verse / ver.（本章）→ 第 N 节；Comp. / Compare → 参；"
    "Ib. / Ibid. → 同上；with → 并；marg. / margin / M. R. → 小字（边注异读）；Ecclus. → 便西拉智训；Wisd. → 所罗门智训\n"
    "5. 拉丁文、希腊文、希伯来文逐字照抄，拼法也照原文（看似拼错也不改，意思可放在括注里），原文里没有的一个字母也不许添\n"
    "6. `&c.` → ……（不作「等等」）\n"
    "7. **凡音译出来的人名、书名，每段首次出现都要括注原名（照本段英文的拼法）**："
    "奥古斯丁（Augustine）、霍尔主教（Bp. Hall）。和合本里本来就有的圣经人名地名不括注（所罗门、大卫、约伯）。"
    "英文原文没写的原名不要补，不要编。常引作者的中文名全书一律：Bp. Hall → 霍尔主教；Bp. Patrick → 帕特里克主教；"
    "Bp. Reynolds → 雷诺兹主教；Bp. Sanderson → 桑德森主教；Bp. Taylor → 泰勒主教；Bp. Hopkins → 霍普金斯主教；"
    "Bp. Lowth → 洛斯主教；Bp. Butler → 巴特勒主教；Bp. Horne → 霍恩主教；Sir M. Hale / Sir Matthew Hale → 黑尔爵士；"
    "Henry / Matthew Henry → 亨利；Scott / Mr. Scott → 司各特；Lawson → 劳森；Cartwright → 卡特赖特；Muffet → 马费特；"
    "Jermin → 杰明；Dr. Good → 古德博士；Dr. South → 索思博士；Dr. Barrow → 巴罗博士；Holden → 霍尔登；Geier → 盖尔；"
    "Schultens → 舒尔滕斯；Michaelis → 米凯利斯；Lavater → 拉瓦特；Diodati → 迪奥达蒂；Witsius → 维特修斯；Mede → 米德；"
    "Leighton / Abp. Leighton → 雷登；Owen / Dr. Owen → 欧文；Charnock → 查诺克；Flavel → 弗莱维尔；Bunyan → 班扬；"
    "Herbert → 赫伯特；Cowper → 考珀；Young → 扬格；Cecil / Mr. Cecil → 塞西尔；Pascal → 帕斯卡；Luther → 路德；"
    "Calvin → 加尔文；Augustine → 奥古斯丁；Chrysostom → 屈梭多模；Jerome → 耶柔米；Seneca → 塞涅卡；Cicero → 西塞罗；"
    "Horace → 贺拉斯；Bacon / Lord Bacon → 培根\n"
    "8. 术语照和合本箴言、全书一律、互不撞词：wisdom → 智慧；understanding → 聪明；knowledge → 知识；instruction → 训诲；"
    "discretion → 谋略；prudence → 灵明；the prudent → 通达人；the simple → 愚蒙人；the fool → 愚昧人；folly → 愚妄；"
    "the scorner → 亵慢人；the sluggard / the slothful → 懒惰人；the froward → 乖僻人；the upright → 正直人；"
    "the wicked → 恶人；the righteous → 义人；the strange woman → 淫妇；the fear of the LORD → 敬畏耶和华；"
    "reproof → 责备；correction → 管教；the rod → 杖；the LORD → 耶和华；Providence → 神的护理（护理）；"
    "grace → 恩典；godliness → 敬虔；the world → 世界；worldling → 属世的人；the Gospel → 福音；the Saviour → 救主；"
    "child of God → 神的儿女；eternity → 永恒；conscience → 良心；repentance → 悔改；faith → 信心；"
    "the Church → 教会；the Christian → 基督徒；the ungodly → 不敬虔的人；Inspiration → 默示；the Sacred Canon → 圣经正典\n"
    "9. 称神、基督、圣灵的代词一律用「他」（和合本体例），不用「祂」\n"
    "10. **不得把任何英文词原样留在中文句子里**（专名后括注的原名、照抄的外文引文除外）\n"
    "11. 引诗译成整齐的中文诗行，行数与原文相同，行间的占位符照原样保留在对应位置；末行若是出处，照译出处\n"
)


def system_for(slug):
    if not slug.isdigit():
        return SYSTEM_BASE
    vv = CUV[slug]
    text = ' '.join(f'{v} {vv[v]}' for v in sorted(vv, key=int))
    return SYSTEM_BASE + f"\n附：箴言第 {slug} 章和合本（解经里引到这些经文时照抄）：\n{text}\n"


class DiskLow(RuntimeError):
    pass


class TimeUp(RuntimeError):
    pass


def check_disk():
    free = shutil.disk_usage(RAW).free
    if free < MIN_FREE:
        raise DiskLow(f'磁盘剩余 {free / 2**20:.0f} MB < {MIN_FREE / 2**20:.0f} MB')


QUOTES = str.maketrans({'「': '“', '」': '”', '『': '‘', '』': '’'})
RE_OPEN = re.compile(r'<p( class="(?:ec-verse|ec-poem|bg-center)")?>')
RE_SC = re.compile(r'<span class="ec-sc">(.*?)</span>')
RE_VN = re.compile(r'<span class="ec-vn" id="v(\d+)">([^<]*)</span>')
RE_SUP = re.compile(r'<sup class="bg-fn">.*?</sup>')
RE_NOTE = re.compile(r'(<p id="fn-\d+"><a class="bg-back" href="#fnref-\d+">\d+</a>)(.*)(</p>)$')

# ── 只给出处的脚注：程序换和合本书卷名，不送模型 ──────────────────────────────
BOOKS = [  # (英文写法正则, 和合本全称)；长的写法在前
    (r'1 Samuel', '撒母耳记上'), (r'2 Samuel', '撒母耳记下'), (r'1 Kings', '列王纪上'), (r'2 Kings', '列王纪下'),
    (r'1 Chronicles', '历代志上'), (r'2 Chronicles', '历代志下'), (r'1 Corinthians', '哥林多前书'),
    (r'2 Corinthians', '哥林多后书'), (r'1 Thessalonians', '帖撒罗尼迦前书'), (r'2 Thessalonians', '帖撒罗尼迦后书'),
    (r'1 Timothy', '提摩太前书'), (r'2 Timothy', '提摩太后书'), (r'1 Peter', '彼得前书'), (r'2 Peter', '彼得后书'),
    (r'1 John', '约翰一书'), (r'2 John', '约翰二书'), (r'3 John', '约翰三书'),
    (r'Genesis', '创世记'), (r'Exodus', '出埃及记'), (r'Leviticus', '利未记'), (r'Numbers', '民数记'),
    (r'Deuteronomy', '申命记'), (r'Joshua', '约书亚记'), (r'Judges', '士师记'), (r'Ruth', '路得记'), (r'Ezra', '以斯拉记'),
    (r'Nehemiah', '尼希米记'), (r'Esther', '以斯帖记'), (r'Job', '约伯记'), (r'Psalms?', '诗篇'), (r'Proverbs', '箴言'),
    (r'Ecclesiastes', '传道书'), (r'Song of Solomon|Canticles', '雅歌'), (r'Isaiah', '以赛亚书'), (r'Jeremiah', '耶利米书'),
    (r'Lamentations', '耶利米哀歌'), (r'Ezekiel', '以西结书'), (r'Daniel', '但以理书'), (r'Hosea', '何西阿书'),
    (r'Joel', '约珥书'), (r'Amos', '阿摩司书'), (r'Obadiah', '俄巴底亚书'), (r'Jonah', '约拿书'), (r'Micah', '弥迦书'),
    (r'Nahum', '那鸿书'), (r'Habakkuk', '哈巴谷书'), (r'Zephaniah', '西番雅书'), (r'Haggai', '哈该书'),
    (r'Zechariah', '撒迦利亚书'), (r'Malachi', '玛拉基书'), (r'Matthew', '马太福音'), (r'Mark', '马可福音'),
    (r'Luke', '路加福音'), (r'John', '约翰福音'), (r'Acts', '使徒行传'), (r'Romans', '罗马书'), (r'Galatians', '加拉太书'),
    (r'Ephesians', '以弗所书'), (r'Philippians', '腓立比书'), (r'Colossians', '歌罗西书'), (r'Titus', '提多书'),
    (r'Philemon', '腓利门书'), (r'Hebrews', '希伯来书'), (r'James', '雅各书'), (r'Jude', '犹大书'), (r'Revelation', '启示录'),
    (r'Ecclesiasticus|Ecclus\.', '便西拉智训'), (r'Wisdom', '所罗门智训'),
    (r'Chapter|Chap\.', '箴言'),
]
RE_BOOK = re.compile(r'\b(' + '|'.join(b for b, _ in BOOKS) + r')\b(?=\s*\d)')
REF_WORDS = {'Compare', 'Comp.', 'with', 'and', 'also', 'See', 'see', 'Ib.', 'Ibid.', 'Ibid', 'Verse', 'Verses',
             'ver.', 'margin', 'marg.', 'M.', 'R.', 'M.R.'}
RE_BOOK_ONLY = re.compile(r'(?:' + '|'.join(b for b, _ in BOOKS) + r')')


def ref_only(text):
    """注文只有书卷名、章节数字、Compare/with/Ib. 之类连接词与标点。逐词判断（整串正则在长注文上会灾难性回溯）。"""
    t = re.sub(r'<[^>]+>', '', text).strip()
    if not t or len(t) > 400 or not re.search(r'\d', t):
        return False
    t = RE_BOOK_ONLY.sub(' ', t)
    for w in t.split():
        w2 = w.strip(',;:()')
        if not w2 or re.fullmatch(r'[\d:.,;–\-]+', w2) or w2 in REF_WORDS or w2.rstrip('.') + '.' in REF_WORDS:
            continue
        return False
    return True


def ref_zh(text):
    """「Matthew 25:34. Compare Job 5:19; 7:3.」→「马太福音 25:34。参约伯记 5:19；7:3。」"""
    t = re.sub(r'<[^>]+>', '', text).strip()
    t = RE_BOOK.sub(lambda m: next(z for b, z in BOOKS if re.fullmatch(b, m.group(1))) + ' ', t)
    t = re.sub(r'\b(?:Verses|Verse|ver\.)\s+(\d+(?:[-–,]\s*\d+)*)', lambda m: '第 ' + m.group(1).replace(', ', '、') + ' 节', t)
    for en, zh in (('Compare', '参'), ('Comp.', '参'), ('Ibid.', '同上'), ('Ibid', '同上'), ('Ib.', '同上'),
                   (' with ', '，并'), (' and ', '、'), ('See ', '见'), ('see ', '见'), (' also ', '，又'),
                   ('margin', '小字'), ('marg.', '小字'), ('M. R.', '小字'), ('M.R.', '小字')):
        t = t.replace(en, zh)
    t = re.sub(r'(\d),\s*(?=\d)', r'\1、', t)          # 3:5, 6 → 3:5、6
    t = re.sub(r'(\d)-(\d)', r'\1–\2', t)
    t = re.sub(r'\.\s+(?=\S)', '；', t)
    t = re.sub(r';\s*', '；', t)
    t = re.sub(r'\.\s*$', '。', t)
    t = re.sub(r'\s*([，；。、])\s*', r'\1', t)
    t = re.sub(r'(参|见|同上)\s+', r'\1', t)
    t = re.sub(r'[,，]\s*(?=[，小])', '', t)            # 「2:5, with」→「2:5，并」；「16:15, marg.」→「16:15，小字」
    t = t.replace('小字', '，小字').replace('，，小字', '，小字').replace('；，小字', '；小字')
    t = re.sub(r'(?<=[一-鿿])\s*(?=\d)', ' ', t)       # 书卷名与章号之间留一个空格
    t = re.sub(r' {2,}', ' ', t)
    t = t.replace('；，', '；').replace('；。', '。')
    t = re.sub(r'(\d)\.(?=[，；])', r'\1', t)
    t = re.sub(r',\s*$', '', t.rstrip('。')).rstrip(',') + ('。' if t.endswith('。') else '')
    if re.search(r'[A-Za-z]', t):
        return None                                      # 认不全，交给模型
    return t if t.endswith('。') else t + '。'


def to_src(inner):
    return RE_SC.sub(r'\1', inner)


def verse_zh(inner, slug):
    """经文段 → 和合本。保留节号 span；旁注异读不出；经文里的脚注角标挂在该节和合本之后。"""
    parts = RE_VN.split(inner)          # ['', v, 显示号, 文, v, 显示号, 文…]
    out = []
    for k in range(1, len(parts), 3):
        v, shown, en = parts[k], parts[k + 1], parts[k + 2]
        sups = ''.join(RE_SUP.findall(en))
        out.append(f'<span class="ec-vn" id="v{v}">{shown}</span> {CUV[slug][v]}{sups}')
    if not out:
        raise SystemExit(f'[{slug}] 经文段认不出节号：{inner[:120]!r}')
    return ''.join(out)


def split_long(b):
    if len(b) <= MAX_CHARS:
        return [b]
    pieces = re.split(r'([.?!;][”"’)]?(?:<sup class="bg-fn">.*?</sup>)?)\s+(?=[“"‘A-Z(*])', b)
    sents = [pieces[i] + (pieces[i + 1] if i + 1 < len(pieces) else '') for i in range(0, len(pieces), 2)]
    out, cur = [], ''
    for s in sents:
        if cur and len(cur) + len(s) + 1 > MAX_CHARS:
            out.append(cur); cur = s
        else:
            cur = (cur + ' ' + s).strip()
    if cur:
        out.append(cur)
    return out


def body_of(slug):
    return (SRC / f'{slug}.md').read_text(encoding='utf-8').split('\n---\n', 1)[1].strip()


def blocks(slug):
    """→ [(kind, text)]，kind: text（送模型）/ keep（原样）。按序拼回即成页面正文。"""
    out = []
    for n, b in enumerate(body_of(slug).split('\n\n')):
        if n:
            out.append(('keep', '\n\n'))
        if b.startswith('<div class="bg-notes">'):
            lines = b.split('\n')
            out.append(('keep', lines[0] + '\n'))
            for ln in lines[1:-1]:
                m = RE_NOTE.match(ln)
                if not m:
                    raise SystemExit(f'[{slug}] 认不出的脚注行：{ln[:120]!r}')
                out.append(('keep', m.group(1)))
                z = ref_zh(m.group(2)) if ref_only(m.group(2)) else None
                out.append(('keep', z) if z else ('text', to_src(m.group(2))))
                out.append(('keep', m.group(3) + '\n'))
            out.append(('keep', lines[-1]))
            continue
        m = RE_OPEN.match(b)
        if not m or not b.endswith('</p>'):
            raise SystemExit(f'[{slug}] 认不出的块：{b[:120]!r}')
        inner = b[len(m.group(0)):-4]
        out.append(('keep', m.group(0)))
        if m.group(1) and 'ec-verse' in m.group(1):
            out.append(('keep', verse_zh(inner, slug)))
        else:
            src = to_src(inner)
            if 'ec-poem' in (m.group(1) or ''):
                out.append(('text', src))          # 诗不拆
            else:
                out += [('text', piece) for piece in split_long(src)]
        out.append(('keep', '</p>'))
    return out


def ctx_block(ctx):
    if not ctx:
        return ''
    return ("【上下文】下面是这段前后的原文，只帮助理解这段在说什么，**不要翻译、不要输出、不要评论**：\n"
            f"<上下文>\n{ctx}\n</上下文>\n\n【要翻译的这段】\n")


def translate_one(text, resume, label, ctx=''):
    key = tf.md5key(KEY_NS + text)
    f = CACHE / f'{key}.txt'
    if resume and f.exists() and f.stat().st_size > 0:
        cached = f.read_text(encoding='utf-8')
        if not T.structural_diff(text, cached) or key in T.accepted_keys():
            return cached
        print(f'    [cache-reject] {label}: {T.structural_diff(text, cached)[:90]}', flush=True)
    base = ("把下面这段毕列志《箴言释义》的英文译成简体中文。"
            "整段通读后再译，保证上下文连贯；逐一保留 ⟦N⟧ 占位符；"
            "把译文完整放在 <译文> 与 </译文> 之间，标签外的文字一律丢弃。\n\n")
    check_disk()
    raw = tf.call_claude(base + ctx_block(ctx) + text, timeout=900, label=label)
    out = T.fix_italics(T.restore_greek(T.tidy(T.take_tagged(raw)), text), text, label)
    diff = T.structural_diff(text, out)
    if diff:
        print(f'    [retry-struct] {label}: {diff[:90]}', flush=True)
        with T.BAD_LOG.open('a', encoding='utf-8') as fh:
            fh.write(f'[{label}·first] {diff[:120]}\n  RAW: {raw[:400]!r}\n')
        fix = (f"上一版译文有结构问题：{diff}。\n重译下面这段。**必须逐一保留** ⟦N⟧ 占位符（一个不少、不重复；成对的斜体占位符可随中文语序整对挪动，但先开后合、不可交叉）；"
               "原文没有的外文不许添；**不得把任何英文词原样留在中文句子里**。"
               "把译文完整放在 <译文> 与 </译文> 之间，标签外的文字一律丢弃。\n\n")
        for k in (1, 2):
            out2 = T.fix_italics(T.restore_greek(T.tidy(T.take_tagged(
                tf.call_claude(fix + ctx_block(ctx) + text, timeout=900, label=f'{label}·retry{k}'))), text),
                text, f'{label}·retry{k}')
            if not T.structural_diff(text, out2):
                out = out2
                break
            if not T.is_severe(T.structural_diff(text, out2)) or T.is_severe(diff):
                out, diff = out2 or out, T.structural_diff(text, out2 or out)
        else:
            with T.BAD_LOG.open('a', encoding='utf-8') as fh:
                fh.write(f'[{label}] {T.structural_diff(text, out)}\n  EN: {text[:160]!r}\n  ZH: {out[:160]!r}\n')
            if T.is_severe(T.structural_diff(text, out)):
                raise T.SevereTranslation(f'{label}: {T.structural_diff(text, out)[:120]}')
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(out, encoding='utf-8')
    return out


def plain(b):
    return re.sub(r'\s+', ' ', T.RE_ANY.sub(' ', b)).strip()


def run_section(slug, resume, dry, publish, limit=0, deadline=0):
    tf.SYSTEM = system_for(slug)
    bl = blocks(slug)
    idx = [i for i, (k, _) in enumerate(bl) if k == 'text']
    todo = idx[:limit] if limit else idx
    keys = {tf.md5key(KEY_NS + T.mask(bl[i][1])[0]) for i in todo}
    hit = sum((CACHE / f'{k}.txt').exists() for k in keys)
    chars = sum(len(bl[i][1]) for i in todo)
    print(f'[{slug}] 需翻译 {len(todo)} 段，已缓存 {hit}，待调用 {len(keys) - hit}，约 {chars:,} 字符', flush=True)
    if dry:
        return len(keys) - hit, sum(len(bl[i][1]) for i in todo
                                    if not (CACHE / f'{tf.md5key(KEY_NS + T.mask(bl[i][1])[0])}.txt').exists())
    done = {}
    for c, i in enumerate(todo, 1):
        b = bl[i][1]
        masked, tags = T.mask(b)
        cached = (CACHE / f'{tf.md5key(KEY_NS + masked)}.txt').exists()
        if deadline and not cached and time.time() > deadline:
            raise TimeUp(f'{slug} 第 {c}/{len(todo)} 段前到时，已缓存的段下次 --resume 直接取用')
        ctx = ''
        if len(plain(b)) < SHORT_CTX:
            p = idx.index(i)
            prev = plain(bl[idx[p - 1]][1])[-600:] if p > 0 else ''
            nxt = plain(bl[idx[p + 1]][1])[:600] if p + 1 < len(idx) else ''
            ctx = (('【前】' + prev + '\n') if prev else '') + (('【后】' + nxt) if nxt else '')
        done[i] = re.sub(r'\s*\n\s*', '', T.unmask(translate_one(masked, resume, f'{slug}#{c}', ctx), tags))
        done[i] = done[i].translate(QUOTES)
        if c % 10 == 0:
            print(f'  [{slug}] {c}/{len(todo)} 段', flush=True)
    if limit:
        for i in sorted(done):
            print('-----', bl[i][1][:300], '\n=====', done[i][:700])
        return
    body = ''.join(done.get(i, t) for i, (k, t) in enumerate(bl))
    body, missing = T.annotate_terms(body, body_of(slug))
    if missing:
        print(f'    [names] {slug}: 英文源里有 {missing}，译文里没有原名、也找不到已知中文写法，未自动补', flush=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dst = OUT_DIR / f'{slug}.md'
    if dst.exists():
        os.chmod(dst, 0o644)
    dst.write_text(body + '\n', encoding='utf-8')
    os.chmod(dst, 0o444)
    after = sum((CACHE / f'{k}.txt').exists() for k in keys)
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    if slug not in meta or after > hit or not resume:
        meta[slug] = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True).stdout.strip()
        META.write_text(json.dumps(meta, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    print(f'✓ 写入 {dst}（{dst.stat().st_size:,} bytes，已 chmod 444）', flush=True)
    if publish:
        autopublish(slug)


def autopublish(slug):
    """译完一页：发布中文页并提交推送。发布失败 = ⛔，整批停（exit 43）。"""
    pub = ROOT / 'scripts' / 'publish_bridges_proverbs_zh.py'
    r = subprocess.run([sys.executable, str(pub)], cwd=ROOT, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(f'⛔ [autopublish] 发布失败，整批停：{r.stderr[-300:]}', flush=True)
        sys.exit(43)
    paths = ['bridges/proverbs', 'bridges_raw/proverbs/zh_chapters', 'bridges_raw/proverbs/zh_cache',
             'bridges_raw/proverbs/zh_meta.json', 'bridges_raw/proverbs/zh_translate_issues.log',
             'bridges_raw/proverbs/zh_italic_notes.log', '_data/commentaries.yml']
    paths = [p for p in paths if (ROOT / p).exists()]
    subprocess.run(['git', 'add', '--', *paths], cwd=ROOT, check=False, timeout=120)
    label = {'preface': '前言', 'conclusion': '总结'}.get(slug, f'第 {slug} 章')
    c = subprocess.run(['git', 'commit', '-q', '-m', f'feat(bridges/proverbs): 箴言释义本站新译 · {label}（自动发布）\n\n'
                        'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>', '--', *paths],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    if c.returncode == 0:
        ps = subprocess.run(['git', 'push', '-q', 'origin', 'master'], cwd=ROOT, capture_output=True, text=True, timeout=300)
        if ps.returncode != 0:
            subprocess.run(['git', 'pull', '-q', '--rebase', '--autostash', 'origin', 'master'], cwd=ROOT,
                           capture_output=True, text=True, timeout=300)
            ps = subprocess.run(['git', 'push', '-q', 'origin', 'master'], cwd=ROOT, capture_output=True, text=True, timeout=300)
        print('    [autopublish] 已提交' + ('并推送' if ps.returncode == 0 else f'，推送失败 {ps.stderr[:160]}'), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--section', action='append', default=[])
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--no-publish', action='store_true')
    ap.add_argument('--limit', type=int, default=0, help='试译：只译前 N 段，只打印不写出')
    ap.add_argument('--max-seconds', type=int, default=0, help='前台分段跑：到时在段与段之间停下（exit 5）')
    a = ap.parse_args()
    secs = ORDER if a.all else a.section
    if not secs:
        ap.error('--section 或 --all')
    deadline = time.time() + a.max_seconds if a.max_seconds else 0
    tot_calls = tot_chars = 0
    for s in secs:
        try:
            r = run_section(s, a.resume, a.dry_run, not a.no_publish, a.limit, deadline)
            if a.dry_run and r:
                tot_calls += r[0]; tot_chars += r[1]
        except TimeUp as e:
            print(f'⏸ 到时停下：{e}', flush=True)
            sys.exit(5)
        except DiskLow as e:
            print(f'⛔ 磁盘空间不足，中止：{e}', flush=True)
            sys.exit(43)
        except T.SevereTranslation as e:
            print(f'⛔ [{s}] 有段落重试后仍不合格，本篇不写出、不发布：{e}', flush=True)
            sys.exit(3)
        except RuntimeError as e:
            if 'limit' in str(e).lower():
                print(f'⛔ 额度用尽，中止：{e}', flush=True)
                sys.exit(42)
            raise
    if a.dry_run:
        print(f'合计待调用 {tot_calls} 段，约 {tot_chars:,} 字符', flush=True)


if __name__ == '__main__':
    main()
