#!/usr/bin/env python3
"""translate_murray.py —— 慕理《罗马书注释》（NICNT 1959/1965）英文 md → 中文 md。**只在本地，不提交、不推送**（版权期内，见记忆
murray-romans-local-only；murray_raw/ 与 murray/ 都在 .gitignore 里）。

照 translate_bridges_proverbs 的路子：质检闸、<译文> 标签、占位符遮盖、严重问题不入缓存全部复用 translate_alexander_acts；
短段附前后段英文；CLI 调用走 translate_filibi.call_claude → claude_usage.call_cli（--safe-mode --strict-mcp-config
--disallowedTools '*' + --system-prompt：不发工具定义、MCP、CLAUDE.md、skills、hooks）。

**翻译底本 = 发布底本**：murray_raw/romans/en/<篇>.md（murray_chain.sh 的产物，murray_publish.py 也读它）。
英文还在边校边改（用户 2026-12-14 选「边译边校」）：校对改到的段缓存键会变、`--resume` 自动重译，没改的段照旧命中。
  - md 哨兵先换成标签再遮盖：⁅斜体⁆ → <em>，⸢n⸣ → <fn n="n"/>（单个占位符，模型看不到注号数字），⏎ → <br>；译完换回哨兵；
  - 罗马书各章的经文块（`> N …`）**不送模型**：每节由程序填和合本（assets/cuv.json 第 45 卷），节内注号挂在该节之后；
  - 段首节号标签（「1, 2 」「21-23 」）原样保留，只译其后正文；`#### (3:1-8)` 范围行、`**1-8**` 经文范围、`---`、`## Footnotes` 原样；
  - 注文行 `- p.94: ⸢1⸣ 文` 保留前缀、译注文；标题行保留 `#` 前缀、译标题；
  - 导论两段手排大纲（manual_blocks/*.html）逐行译成 manual_blocks/<篇>.zh.html。

缓存  murray_raw/romans/zh_cache/<md5>.txt   ← 必须保留
输出  murray_raw/romans/zh/<篇>.md          ← 翻完 chmod 444
时刻  murray_raw/romans/zh_meta.json        ← 每篇译完的时刻

用法：python3 -u scripts/translate_murray.py --dry-run --all
      python3 -u scripts/translate_murray.py --section romans-03 --limit 6     # 试译前 6 段，只打印不写出
      python3 -u scripts/translate_murray.py --all --resume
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
RAW = ROOT / 'murray_raw' / 'romans'
SRC = RAW / 'en'
OUT_DIR = RAW / 'zh'
CACHE = RAW / 'zh_cache'
META = RAW / 'zh_meta.json'
BLOCKS = RAW / 'manual_blocks'
KEY_NS = 'MURRAY_ROM::'
MAX_CHARS = 3200
SHORT_CTX = 300
MIN_FREE = 300 * 2**20
ORDER = (['v1-00-editor-preface', 'v1-01-author-preface', 'v1-02-introduction']
         + [f'romans-{n:02d}' for n in range(1, 9)]
         + [f'v1-appendix-{c}' for c in 'abcd']
         + ['v2-00-editor-preface', 'v2-01-author-preface', 'v2-02-introduction']
         + [f'romans-{n:02d}' for n in range(9, 17)]
         + [f'v2-appendix-{c}' for c in 'abcdef'])
CUV = json.loads((ROOT / 'assets' / 'cuv.json').read_text(encoding='utf-8'))['45']   # 罗马书

T.SRC, T.RAW, T.OUT_DIR, T.CACHE, T.META, T.KEY_NS = SRC, RAW, OUT_DIR, CACHE, META, KEY_NS
T.BAD_LOG, T.ITALIC_LOG, T.ACCEPTED = RAW / 'zh_translate_issues.log', RAW / 'zh_italic_notes.log', RAW / 'zh_accepted.txt'

SYSTEM_BASE = (
    "你是一位熟悉改革宗神学与新约希腊文释经的中文译者，正在翻译约翰·慕理（John Murray，1898–1975，"
    "威斯敏斯特神学院系统神学教授）的《罗马书注释》（The Epistle to the Romans，新国际新约注释 NICNT，"
    "上卷 1959、下卷 1965）。\n"
    "此书体例：先列美国标准译本（ASV）经文，再逐节或逐段释经；正文论证严谨、层层推进，常用（1）（2）分条；"
    "脚注里大量讨论希腊文语法、抄本异文，并征引迈尔、桑戴与黑德兰、贺智、加尔文等注释家的话。\n"
    "译文要沉稳、准确、读得懂：先求意思对，再求通顺，最后才是文气；长句可以拆，逻辑关系（因果、让步、转折、条件）"
    "不能丢、更不能弄反。不要译成佶屈聱牙的欧化长句，也不要冲淡成通俗读物。不增不删：原文每一句、每个引语、每个出处都要译出。\n"
    "严格规则：\n"
    "1. 只输出译文，不加任何说明，不重复原文，不要前言、解释或译注\n"
    "2. 形如 ⟦3⟧ 的占位符代表排版标签（斜体、脚注角标、换行），**必须原样逐个保留**，个数一致；"
    "成对的斜体占位符可随中文语序整对挪动，但先开后合、不可交叉；单个的脚注角标占位符跟在它所注的那个词或那句话后面\n"
    "3. 引用经文的原句（双引号里的），能对上和合本某节的，一律照抄和合本措辞（引到罗马书本章经文的，照下面所附本章和合本）；"
    "慕理自己直译希腊文、与和合本措辞不同的（常见「literally rendered」「more literally」或他与译本对比时），"
    "按他的英文字面译，不硬套和合本。只给出处、没有引经文的，只译出处，不补经文\n"
    "4. 经文出处：书卷名换和合本全称，章节照写阿拉伯数字，格式「（马太福音 18:3、4）」「（哥林多前书 15:24–28）」；"
    "只有章节、没有书卷名的（3:26、ch. 6）指罗马书，照写「3:26」「第 6 章」；vs. / ver. N → 第 N 节；vss. → 第……节；"
    "cf. → 参；ff. → 以下；I Cor. / II Cor. → 哥林多前书 / 哥林多后书（罗马数字是卷序）；LXX → 七十士译本；"
    "A.V. → 钦定本；the version / ASV → 美国标准译本；NEB → 新英文圣经\n"
    "5. 引注缩写：op. cit. → 前引书；ad loc. → 注该处；ad 3:4 → 注 3:4；idem / ibid. → 同上；et al. → 等；"
    "E. T. → 英译本；p. / pp. → 第……页；n. → 注；ms. / mss. → 抄本；书名、期刊名、出版地、年份照录英文原文不译"
    "（如 Critical and Exegetical Commentary on the Epistle to the Romans (New York, 1926)），只译其中的英文连接说明\n"
    "6. 希腊文、希伯来文、拉丁文、德文逐字照抄，拼法、重音一概照原文（看似拼错也不改），原文里没有的一个字母也不许添；"
    "抄本符号（ℵ A B C D G P⁴⁶ ℵᶜ D* 1739 等）照抄\n"
    "7. **凡音译出来的人名，每段首次出现都要括注原名（照本段英文的拼法）**，例如「迈尔（Meyer）」。"
    "和合本里本来就有的圣经人名地名不括注（亚伯拉罕、大卫）。英文原文没写的原名不要补，不要编。全书人名一律："
    "Meyer → 迈尔；Sanday and Headlam → 桑戴与黑德兰；Hodge / Charles Hodge → 贺智；Calvin → 加尔文；"
    "Lightfoot / J. B. Lightfoot → 莱特富特；Gifford → 吉福德；Philippi → 菲利皮；Godet → 戈德；Haldane → 霍尔丹；"
    "Shedd → 谢德；Barrett → 巴雷特；Liddon → 利登；Denney → 丹尼；Alford → 阿尔福德；Barth / Karl Barth → 巴特；"
    "Nygren → 虞格仁；Leenhardt → 林哈特；Dodd → 多德；Bruce / F. F. Bruce → 布鲁斯；Lagrange → 拉格朗日；"
    "Arndt and Gingrich → 阿恩特与金里奇；Moulton and Milligan → 莫尔顿与米利根；Owen → 欧文；Warfield → 华腓德；"
    "Vos → 霍志恒；Morison → 莫里森；Stuart / Moses Stuart → 斯图尔特；Winer → 威纳；Burton → 伯顿；Bengel → 本格尔；"
    "Field → 菲尔德；Luther → 路德；Augustine → 奥古斯丁；Chrysostom → 屈梭多模；Cullmann → 库尔曼；"
    "Ridderbos → 里德博斯；Stonehouse / Ned B. Stonehouse → 斯通豪斯；Berkouwer → 伯寇伟；Turretin → 杜仁田；Arminius / Arminian → 阿民念 / 阿民念派；"
    "Zahn → 查恩；Hort → 霍特；Tertullian → 德尔图良；Ramsay → 兰赛；Hengstenberg → 亨斯滕贝格；Delitzsch → 德里慈；"
    "Edward J. Young → 爱德华·杨；Pelagius / Pelagian → 柏拉纠 / 柏拉纠派；"
    "希伯来文动词字干：Qal → 基本式；Piel → 加强主动式；Hiphil → 使役主动式；Hithpael → 反身加强式\n"
    "8. 术语全书一律、照和合本、互不撞词：justification / justify → 称义（称……为义）；the righteousness of God → 神的义；"
    "righteousness → 义；propitiation → 挽回祭；expiation → 赎罪；redemption → 救赎；reconciliation / reconcile → 和好；"
    "impute / imputation → 归算；reckon → 算；faith → 信心；works → 行为；works of law → 律法的行为；law → 律法；"
    "grace → 恩典；the free gift → 白白的恩赐；wrath → 忿怒；condemnation → 定罪；judgment → 审判；sin → 罪；"
    "trespass → 过犯；transgression → 违背（过犯）；the flesh → 肉体；the Spirit / Holy Spirit → 圣灵；"
    "adoption → 儿子的名分；sanctification → 成圣；glorification → 得荣耀；election / the elect → 拣选 / 选民；"
    "foreknow / foreknowledge → 预先知道 / 预知；predestinate / predestination → 预定；call / calling → 召 / 呼召；"
    "effectual calling → 有效的呼召；union with Christ → 与基督联合；the old man → 旧人；the body of sin → 罪身；"
    "Gentiles → 外邦人；circumcision → 割礼；covenant → 约；promise → 应许；remnant → 余数；hardening → 刚硬；"
    "the apostle → 使徒；forensic → 法庭的；exegesis → 释经；expositors / interpreters → 解经家；commentators → 注释家；"
    "intention (of God) → 意图；will (of God) → 旨意；from everlasting → 从亘古（「亘」不可写作「亡」）\n"
    "9. 称神、基督、圣灵的代词一律用「他」（和合本体例），不用「祂」；God 译「神」，不译「上帝」\n"
    "10. **不得把任何英文词原样留在中文句子里**（括注的原名、照录的书名与外文引文除外）；"
    "慕理讨论某个英文译法（如 “through faith”“the version”）时，把那个说法译成中文并加引号，必要时括注英文\n"
    "11. 中文用全角标点；引语用 “ ” 与 ‘ ’，不用「」『』\n"
)


def system_for(slug):
    m = re.fullmatch(r'romans-(\d\d)', slug)
    if not m:
        return SYSTEM_BASE
    ch = str(int(m.group(1)))
    vv = CUV[ch]
    text = ' '.join(f'{v} {vv[v].replace("　", "").strip()}' for v in sorted(vv, key=int))
    return SYSTEM_BASE + f"\n附：罗马书第 {ch} 章和合本（释经里引到这些经文时照抄）：\n{text}\n"


class DiskLow(RuntimeError):
    pass


class TimeUp(RuntimeError):
    pass


def check_disk():
    free = shutil.disk_usage(RAW).free
    if free < MIN_FREE:
        raise DiskLow(f'磁盘剩余 {free / 2**20:.0f} MB < {MIN_FREE / 2**20:.0f} MB')


QUOTES = str.maketrans({'「': '“', '」': '”', '『': '‘', '』': '’'})
VNUM = re.compile(r'^(\d+[ab]?(?:\s?[,\-–]\s?\d+[ab]?)*)(\s)')


# ── 节题 / 大纲编号：程序换成中文，不交给模型（规范：目录类格式一律程序生成）──────────────
ROMAN = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100}
CN = '零一二三四五六七八九'
GAN = dict(zip('ABCDEFGH', '甲乙丙丁戊己庚辛'))
RE_LABEL = re.compile(r'^(⁅?)([IVXL]{1,6}|[A-H])(\.?)(⁆?)(?=\s|$)')


def roman_int(s):
    n = 0
    for a_, b_ in zip(s, s[1:] + ' '):
        v = ROMAN[a_]
        n += -v if b_ != ' ' and ROMAN.get(b_, 0) > v else v
    return n


def cn_num(n):
    if n < 10:
        return CN[n]
    if n < 20:
        return '十' + (CN[n % 10] if n % 10 else '')
    return CN[n // 10] + '十' + (CN[n % 10] if n % 10 else '')


def label_zh(lab):
    """'IX' → '九、'；'B' → '乙、'。认不出返回 None。"""
    if lab in GAN:
        return GAN[lab] + '、'
    if re.fullmatch(r'[IVXL]+', lab):
        return cn_num(roman_int(lab)) + '、'
    return None


# ── 哨兵 ↔ 标签 ──────────────────────────────────────────────────────────
def to_tags(s):
    s = re.sub(r'⁆(\s+)⁅', r'\1', s)                         # 相邻斜体词并成一段
    s = s.replace('⁅', '<em>').replace('⁆', '</em>')
    s = re.sub(r'⸢(\d+)⸣', r'<fn n="\1"/>', s)
    s = re.sub(r'\s*⏎\s*', '<br>', s)
    return s


def from_tags(s):
    s = re.sub(r'<em>(.*?)</em>', lambda m: '⁅' + m.group(1) + '⁆', s, flags=re.S)
    s = re.sub(r'<fn n="(\d+)"/>', r'⸢\1⸣', s)
    s = re.sub(r'\s*<br>\s*', ' ⏎ ', s)
    return s


def split_long(b):
    if len(b) <= MAX_CHARS:
        return [b]
    pieces = re.split(r'([.?!;][”"’)]?(?:<fn n="\d+"/>)?)\s+(?=[“"‘A-Z(<])', b)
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


VERSE_SRC = {   # (章, 英文经文开头) → 取和合本哪几节（印出的节号照英文）
    ('2', 'a corrector of the foolish'): ['20'],   # 原书误印节号 22（英文照录），经文是第 20 节；曾填成第 22 节、重复一节
    ('16', 'Gaius my host'): ['23', '24'],         # ASV 16:23 含以拉都、括土；本站 cuv.json 把这半节编作 24
}


def verse_zh(line, ch):
    """`> 25 whom God set forth …⸢3⸣  ` → `> 25 和合本…⸢3⸣  `；节内注号挂在该节之后。"""
    m = re.match(r'^> (\d+) (.*?)(\s*)$', line)
    if not m or m.group(1) not in CUV[ch]:
        raise SystemExit(f'认不出的经文行（第 {ch} 章）：{line[:100]!r}')
    marks = ''.join(re.findall(r'⸢\d+⸣', m.group(2)))
    src = next((v for (c, head), v in VERSE_SRC.items() if c == ch and m.group(2).startswith(head)), [m.group(1)])
    text = ''.join(CUV[ch][v].replace('　', '').strip() for v in src)
    out, depth = [], 0                                # 和合本 9:25 引文里又用 “ ” 套 “ ”：内层换成 ‘ ’
    for c in text:
        if c == '“':
            out.append('“' if depth == 0 else '‘'); depth += 1
        elif c == '”' and depth:
            depth -= 1; out.append('”' if depth == 0 else '’')
        else:
            out.append(c)
    text = ''.join(out)
    return f'> {m.group(1)} {text}{marks}  '


def blocks(slug):
    """→ [(kind, text)]，kind: text（送模型，已换成标签）/ keep（原样）。按序拼回即成中文 md。"""
    src = (SRC / f'{slug}.md').read_text(encoding='utf-8')
    m = re.fullmatch(r'romans-(\d\d)', slug)
    ch = str(int(m.group(1))) if m else None
    out = []
    for ln in src.split('\n'):
        if out:
            out.append(('keep', '\n'))
        am = re.fullmatch(r'## APPENDIX ([A-F])', ln)
        if am:
            out.append(('keep', f'## 附录 {am.group(1)}'))       # 附录标签程序生成，不交模型（曾出「附录 A」「附录二」两种）
            continue
        if (not ln.strip() or ln.startswith('# ') or ln in ('---', '@@BLOCK@@', '## Footnotes')
                or re.fullmatch(r'## ROMANS\s+\S{1,6}', ln) or ln.startswith('#### (') or re.fullmatch(r'\*\*.+\*\*', ln)):
            out.append(('keep', ln))
            continue
        if ln.startswith('> ') and ch:
            out.append(('keep', verse_zh(ln, ch)))
            continue
        pre, body = '', ln
        h = re.match(r'^(#{2,5} |> |- p\.\S+: ⸢\d+⸣ ?)(.*)$', ln)
        if h:
            pre, body = h.group(1), h.group(2)
        if re.match(r'^(?:###|#####) ', pre or ''):          # #### 是署名 / 范围行，不换（F. F. Bruce 的 F 曾被当编号）
            lm = RE_LABEL.match(body)
            if lm and label_zh(lm.group(2)):
                rest = body[lm.end():].lstrip()
                if lm.group(1) and not lm.group(4) and rest:
                    rest = '⁅' + rest                    # ⁅I. The Terms⁆：编号剥掉，斜体照旧包住其后文字
                pre = pre + label_zh(lm.group(2))
                body = rest
        elif ch:
            v = VNUM.match(ln)
            if v:
                pre, body = v.group(0), ln[v.end():]
        trail = re.search(r'\s*$', body).group(0)
        body = body[:len(body) - len(trail)] if trail else body
        out.append(('keep', pre))
        if not re.search(r'[A-Za-z]', re.sub(r'[⁅⁆]|⸢\d+⸣', '', body)):
            out.append(('keep', body))
        else:
            for n, piece in enumerate(split_long(to_tags(body))):
                if n:
                    out.append(('keep', ' '))
                out.append(('text', piece))
        out.append(('keep', trail))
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
    base = ("把下面这段慕理《罗马书注释》的英文译成简体中文。"
            "整段通读后再译，保证上下文连贯；逐一保留 ⟦N⟧ 占位符；"
            "把译文完整放在 <译文> 与 </译文> 之间，标签外的文字一律丢弃。\n\n")
    check_disk()
    raw = tf.call_claude(base + ctx_block(ctx) + text, timeout=900, label=label)
    out = keep_stars(T.restore_greek(T.tidy(T.take_tagged(raw)), text), text, label)
    diff = T.structural_diff(text, out)
    if diff:
        print(f'    [retry-struct] {label}: {diff[:90]}', flush=True)
        with T.BAD_LOG.open('a', encoding='utf-8') as fh:
            fh.write(f'[{label}·first] {diff[:120]}\n  RAW: {raw[:400]!r}\n')
        fix = (f"上一版译文有结构问题：{diff}。\n重译下面这段。**必须逐一保留** ⟦N⟧ 占位符（一个不少、不重复；成对的斜体占位符可随中文语序整对挪动，但先开后合、不可交叉）；"
               "原文没有的外文不许添；**不得把任何英文词原样留在中文句子里**。"
               "把译文完整放在 <译文> 与 </译文> 之间，标签外的文字一律丢弃。\n\n")
        for k in (1, 2):
            out2 = keep_stars(T.restore_greek(T.tidy(T.take_tagged(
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


def translate_list(bl, slug, resume, limit=0, deadline=0, html=False):
    idx = [i for i, (k, _) in enumerate(bl) if k == 'text']
    todo = idx[:limit] if limit else idx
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
        zh = re.sub(r'\s*\n\s*', '', T.unmask(translate_one(masked, resume, f'{slug}#{c}', ctx), tags))
        zh = zh.translate(QUOTES).replace('　', '')
        done[i] = zh if html else from_tags(zh)   # 和合本「　神」的全角空格不进正文
        if c % 10 == 0:
            print(f'  [{slug}] {c}/{len(todo)} 段', flush=True)
    return todo, done


def stats(bl):
    idx = [i for i, (k, _) in enumerate(bl) if k == 'text']
    keys = {tf.md5key(KEY_NS + T.mask(bl[i][1])[0]) for i in idx}
    hit = sum((CACHE / f'{k}.txt').exists() for k in keys)
    miss_chars = sum(len(bl[i][1]) for i in idx
                     if not (CACHE / f'{tf.md5key(KEY_NS + T.mask(bl[i][1])[0])}.txt').exists())
    return idx, keys, hit, miss_chars


def manual_block(slug, resume, deadline):
    """导论手排大纲 manual_blocks/<篇>.html → <篇>.zh.html。整份大纲一次送译（行间 <nl/> 空标签占位）：
    逐行送时一行只有几个字，模型两次把推敲 / CLI 上下文吐进译文（2026-12-14 outline#21、#11），一次送全份能看到结构。
    编号 span 换成空标签占位、译完由程序换成中文编号；英文行末有句点的，中文行末统一「。」"""
    src = BLOCKS / f'{slug}.html'
    if not src.exists():
        return
    lines = src.read_text(encoding='utf-8').split('\n')
    en = '<nl/>'.join(re.sub(r'<span class="mr-on">([^<]*)</span>',
                             lambda m: f'<mron n="{m.group(1).strip()}"/>', ln) for ln in lines)
    _, done = translate_list([('text', en)], f'{slug}·outline', resume, 0, deadline, html=True)
    zh_lines = done[0].split('<nl/>')
    if len(zh_lines) != len(lines):
        raise T.SevereTranslation(f'{slug}·outline: 行数 {len(zh_lines)} ≠ {len(lines)}')
    out = []
    for e_, z in zip(lines, zh_lines):
        z = re.sub(r'<mron n="([^"]*)"/>', lambda m: '<span class="mr-on">'
                   + (label_zh(m.group(1).rstrip('.')) or m.group(1)) + '</span>', z.strip())
        if re.search(r'\.</p>$', e_):
            z = re.sub(r'[。.]?</p>$', '。</p>', z)
        out.append(z)
    dst = BLOCKS / f'{slug}.zh.html'
    dst.write_text('\n'.join(out), encoding='utf-8')
    print(f'  ✓ 大纲 {dst.name}', flush=True)


def keep_stars(zh, en, label):
    """T.fix_italics 见 * 落单就删光全段 *——慕理的斜体走 <em>，* 只会是抄本符号（D* ℵ* B*），全书 13 处曾被删掉。"""
    return zh


# ── 出稿校正（2026-12-15 中译抽查第 16 章后加）：每次出稿都跑，只改出稿、不动缓存、不调模型 ──────────
ZH_FIXES = RAW / 'zh_fixes.tsv'          # 篇\t原串\t新串：个别段的译误，照英文核定；不命中报警
NAME_UNIFY = [                           # 同一人名 / 术语前后几种译法 → 定一种（提示词第 7 条同步）
    (r'察恩|灿恩|扎恩', '查恩'), (r'霍尔特|贺特', '霍特'), (r'特土良', '德尔图良'), (r'拉姆齐', '兰赛'),
    (r'亨斯滕伯格', '亨斯滕贝格'), (r'(?:弗朗茨·)?德利奇', '德里慈'), (r'杨以德', '爱德华·杨'), (r'伯拉纠', '柏拉纠'),
    (r'希特帕尔（Hithpael）字干', '反身加强式（Hithpael）'), (r'卡尔（Qal）字干', '基本式（Qal）'),
    (r'附录([甲乙丙丁戊己])', lambda m: '附录 ' + 'ABCDEF'['甲乙丙丁戊己'.index(m.group(1))]),   # 全书作「附录 A」
    (r'神权国度|神治国度|神权体制|神治体制|神权治理', '神权政体'),   # theocratic / Theocracy 全书一译
    (r'卡尔式', '基本式'), (r'皮埃勒式', '加强主动式'), (r'希弗伊勒式', '使役主动式'), (r'希特帕埃[勒尔]式', '反身加强式'),
]
ZH_TERMS = {                             # 只在某一篇统一的译名（篇内要与和合本经文一致）
    'romans-11': [(r'(?<!转离)过犯', '过失')],   # trespass：和合本 11:11、12 作「过失」（第 5 章照 5:15 作「过犯」）
}
SIGLA = re.compile(r'(?<![A-Za-z])([ℵA-Z])(\*?)(?![A-Za-z])')
EN_LAB = re.compile(r'(?<![\d:])\(([ivx]+|[a-h]|\d)\)')
ZH_LAB = re.compile(r'(?<![\d:])[（(]([ivx]+|[a-h]|\d|[甲乙丙丁戊])[)）]')
LEAD = re.compile(r'^(\d+[ab]?(?:[,\-–、]\s?\d+[ab]?)*\s)?')


def restore_stars(en, zh):
    """英文抄本串里的 X* 在中文里丢了星号：按抄本字母序列对齐补回。"""
    import difflib
    a = [m.groups() for m in SIGLA.finditer(en)]
    zm = list(SIGLA.finditer(zh))
    if not any(s for _, s in a) or not zm:
        return zh
    sm = difflib.SequenceMatcher(None, [x for x, _ in a], [m.group(1) for m in zm], autojunk=False)
    add = {zm[j].end(1) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag == 'equal'
           for i, j in zip(range(i1, i2), range(j1, j2)) if a[i][1] and not zm[j].group(2)}
    for pos in sorted(add, reverse=True):
        zh = zh[:pos] + '*' + zh[pos:]
    return zh


def fix_labels(en, zh):
    """列项编号照英文：段首「1.」「(i)」与行内 (a)/(i)/(1) 都不许改写（曾 (i)→（1）、1.→（1）、(a)→（甲））。"""
    le, lz = LEAD.match(en).end(), LEAD.match(zh).end()
    me = re.match(r'(\d+)\.\s', en[le:])
    mz = re.match(r'(?:[（(](\d+)[)）]|(\d+)[．.])\s?', zh[lz:])
    if me and mz and (mz.group(1) or mz.group(2)) == me.group(1) and not EN_LAB.match(en[le:]):
        zh = zh[:lz] + me.group(1) + '. ' + zh[lz + mz.end():]
    el, zl = EN_LAB.findall(en), list(ZH_LAB.finditer(zh))
    if el and len(el) == len(zl):
        for lab, m in reversed(list(zip(el, zl))):
            zh = zh[:m.start()] + f'（{lab}）' + zh[m.end():]
    return zh


def zh_post(slug, body):
    en = (SRC / f'{slug}.md').read_text(encoding='utf-8').split('\n')
    zl = body.split('\n')
    for i, (e, z) in enumerate(zip(en, zl)):
        if z.startswith(('> ', '#')) or not z.strip():
            continue
        z = re.sub(r'^(?:<|&lt;|lt;)/?译文>', '', z)                     # 漏出的标签残渣（romans-09 一处）
        z = restore_stars(e, z).replace('P46', 'P⁴⁶')
        z = fix_labels(e, z)
        z = re.sub(r'([。；，：！？）])[ \t]+(?=[一-鿿“])', r'\1', z)     # 句读后多出的空格
        z = re.sub(r'(\d+:\d+[a-c]?(?:[、–-]\d+[a-c]?)*)，(?=\d+:\d)', r'\1；', z)  # 经文出处之间用分号（照英文 ;）
        z = re.sub(r'(?<=[一-鿿])(?=\d+:\d)', ' ', z)                       # 出处前后与汉字之间留空（3:5的 → 3:5 的）
        z = re.sub(r'(\d+:\d+[a-c]?(?:[–-]\d+(?::\d+)?[a-c]?)?)(?=[一-鿿])', r'\1 ', z)
        z = re.sub(r'第(?=\d)', '第 ', z)                                   # 第8节 → 第 8 节（全书体例）
        z = re.sub(r'(?<=\d)([ab]?)(?=[节章页卷期])', r'\1 ', z)
        z = re.sub(r'⁅参⁆ +(?=[一-鿿])', '⁅参⁆', z)
        z = re.sub(r'⁅参⁆(?=\d)', '⁅参⁆ ', z)
        z = re.sub(r'第 ?([IVXL]+) ?卷', lambda m: f'第{cn_num(roman_int(m.group(1)))}卷', z)   # 第 II 卷 → 第二卷（全书统一）
        for pat, rep in NAME_UNIFY + ZH_TERMS.get(slug, []):
            z = re.sub(pat, rep, z)
        z = re.sub(r'(附录 [A-F])(?=[一-鿿])', r'\1 ', z)
        zl[i] = z
    body = '\n'.join(zl)
    if ZH_FIXES.exists():
        for ln in ZH_FIXES.read_text(encoding='utf-8').splitlines():
            if not ln.strip() or ln.startswith('#'):
                continue
            s, old, new = ln.split('\t')
            if s != slug:
                continue
            if old in body:
                body = body.replace(old, new)
            elif new not in body:
                print(f'  ⚠ zh_fixes 未命中 [{slug}] {old[:40]}', flush=True)
    return body


def run_section(slug, resume, dry, limit=0, deadline=0, rebuild=False):
    tf.SYSTEM = system_for(slug)
    bl = blocks(slug)
    idx, keys, hit, miss_chars = stats(bl)
    print(f'[{slug}] 需翻译 {len(idx)} 段，已缓存 {hit}，待调用 {len(keys) - hit}，约 {miss_chars:,} 字符', flush=True)
    if dry:
        return len(keys) - hit, miss_chars
    if rebuild and hit < len(keys):
        print(f'  ⏭ [{slug}] 有 {len(keys) - hit} 段没缓存，--rebuild 不翻译、本篇不重出', flush=True)
        return
    todo, done = translate_list(bl, slug, resume, limit, deadline)
    if limit:
        for i in sorted(done):
            print('-----', bl[i][1][:400], '\n=====', done[i][:900])
        return
    if (BLOCKS / f'{slug}.html').exists():
        manual_block(slug, resume, deadline)
    body = ''.join(done.get(i, t) for i, (k, t) in enumerate(bl))
    body = body.replace('⁅⁆', '')                         # 斜体里只有被译没的冠词（⁅The⁆ Usage → 用法）
    body = zh_post(slug, body)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dst = OUT_DIR / f'{slug}.md'
    if dst.exists():
        os.chmod(dst, 0o644)
    dst.write_text(body, encoding='utf-8')
    os.chmod(dst, 0o444)
    after = sum((CACHE / f'{k}.txt').exists() for k in keys)
    meta = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
    if slug not in meta or after > hit or not resume:
        meta[slug] = subprocess.run(['date', '+%Y-%m-%d %H:%M'], capture_output=True, text=True).stdout.strip()
        META.write_text(json.dumps(meta, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    print(f'✓ 写入 {dst.relative_to(ROOT)}（{dst.stat().st_size:,} bytes，已 chmod 444；只在本地，不提交）', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--section', action='append', default=[])
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--rebuild', action='store_true',
                    help='只用缓存重出中文（出稿校正改了之后用）：不调用模型，有段没缓存的篇整篇跳过')
    ap.add_argument('--limit', type=int, default=0, help='试译：只译前 N 段，只打印不写出')
    ap.add_argument('--max-seconds', type=int, default=0, help='到时在段与段之间停下（exit 5）')
    a = ap.parse_args()
    secs = ORDER if a.all else a.section
    if not secs:
        ap.error('--section 或 --all')
    deadline = time.time() + a.max_seconds if a.max_seconds else 0
    if a.rebuild:
        a.resume = True

        def no_model(*_a, **_k):
            raise SystemExit('⛔ --rebuild 不许调用模型')
        tf.call_claude = no_model
    tot_calls = tot_chars = 0
    for s in secs:
        try:
            r = run_section(s, a.resume, a.dry_run, a.limit, deadline, a.rebuild)
            if a.dry_run and r:
                tot_calls += r[0]; tot_chars += r[1]
        except TimeUp as e:
            print(f'⏸ 到时停下：{e}', flush=True)
            sys.exit(5)
        except DiskLow as e:
            print(f'⛔ 磁盘空间不足，中止：{e}', flush=True)
            sys.exit(43)
        except T.SevereTranslation as e:
            print(f'⛔ [{s}] 有段落重试后仍不合格，本篇不写出：{e}', flush=True)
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
