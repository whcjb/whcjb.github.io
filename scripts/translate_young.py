#!/usr/bin/env python3
"""translate_young.py —— 杨（E. J. Young）《以赛亚书注释》第一卷（NICOT 1965/1972）英文 md → 中文 md。
**只在本地，不提交、不推送**（版权期内；young_raw/ 与 young/ 都在 .gitignore 里，同慕理罗马书）。

由 translate_murray.py 改来：质检闸、<译文> 标签、占位符遮盖、严重问题不入缓存，全部复用 translate_alexander_acts；
CLI 调用走 translate_filibi.call_claude。与慕理不同处：
  - 经文块（`> N …`）是杨自己的译文（原序：「semiliteral translation」），**送模型译**，不填和合本；
    提示词要求措辞尽量贴近和合本、与和合本不同处照杨的英文；
  - 标题 `## I. … (1:1—12:6)`：编号与范围由程序保留（I.→一、 A.→甲、，1. a. 照留），只把题目送模型。

翻译底本 = 发布底本：young_raw/isaiah/en/<篇>.md（young_assemble.py 的产物）。
缓存  young_raw/isaiah/zh_cache/<md5>.txt   输出  young_raw/isaiah/zh/<篇>.md（chmod 444）   时刻  young_raw/isaiah/zh_meta.json
用法：python3 -u scripts/translate_young.py --dry-run --all
      python3 -u scripts/translate_young.py --section isa-01-01 --limit 6
      python3 -u scripts/translate_young.py --all --resume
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
RAW = ROOT / 'young_raw' / 'isaiah'
SRC = RAW / 'en'
OUT_DIR = RAW / 'zh'
CACHE = RAW / 'zh_cache'
META = RAW / 'zh_meta.json'
BLOCKS = RAW / 'manual_blocks'
KEY_NS = 'YOUNG_ISA::'
MAX_CHARS = 3200
SHORT_CTX = 300
MIN_FREE = 300 * 2**20
ORDER = ['preface', 'introduction', 'outline', 'isa-01-01', 'isa-01-10', 'isa-02-01', 'isa-03-01', 'isa-05-01',
         'isa-06-01', 'isa-07-01', 'isa-08-01', 'isa-09-08', 'isa-11-01', 'isa-13-01', 'isa-15-01',
         'appendix-1', 'appendix-2', 'appendix-3']

T.SRC, T.RAW, T.OUT_DIR, T.CACHE, T.META, T.KEY_NS = SRC, RAW, OUT_DIR, CACHE, META, KEY_NS
T.BAD_LOG, T.ITALIC_LOG, T.ACCEPTED = RAW / 'zh_translate_issues.log', RAW / 'zh_italic_notes.log', RAW / 'zh_accepted.txt'

SYSTEM_BASE = (
    "你是一位熟悉改革宗神学与旧约希伯来文释经的中文译者，正在翻译爱德华·杨（Edward J. Young，1907–1968，"
    "威斯敏斯特神学院旧约教授）的《以赛亚书注释》第一卷（The Book of Isaiah, Vol. I，新国际旧约注释 NICOT，1965）。\n"
    "此书体例：每段先列杨自己从希伯来文直译的经文，再逐节释经；释义里常先引经文短语（斜体）再加破折号解说；"
    "脚注里大量讨论希伯来文语法、经文异文、古代近东文献（亚述年鉴、乌加列文献），并征引德里慈、亚历山大、加尔文、杜姆等注释家。\n"
    "译文要沉稳、准确、读得懂：先求意思对，再求通顺，最后才是文气；长句可以拆，逻辑关系（因果、让步、转折、条件）"
    "不能丢、更不能弄反。不要译成佶屈聱牙的欧化长句，也不要冲淡成通俗读物。不增不删：原文每一句、每个引语、每个出处都要译出。\n"
    "严格规则：\n"
    "1. 只输出译文，不加任何说明，不重复原文，不要前言、解释或译注\n"
    "2. 形如 ⟦3⟧ 的占位符代表排版标签（斜体、脚注角标、换行），**必须原样逐个保留**，个数一致；"
    "成对的斜体占位符可随中文语序整对挪动，但先开后合、不可交叉；单个的脚注角标占位符跟在它所注的那个词或那句话后面\n"
    "3. 经文：杨的经文段是他自己的直译，译时措辞尽量贴近和合本（意思相同的照抄和合本字句），"
    "杨的译法与和合本意思不同处（他常特意直译希伯来文），照他的英文译，不硬套和合本。"
    "释义里引用经文短语也一样。LORD / Lord（指神的名字，原书小型大写，OCR 常作 Lorp、Lorn）→ 耶和华；"
    "the Lord of hosts → 万军之耶和华；the Lord（Adonai）→ 主；the Holy One of Israel → 以色列的圣者\n"
    "4. 经文出处：书卷名换和合本全称，章节照写阿拉伯数字，格式「（以赛亚书 7:14）」「（列王纪下 16:5–9）」；"
    "只有章节、没有书卷名的（7:14、chap. 6）指以赛亚书，照写「7:14」「第 6 章」；v. / vv. N → 第 N 节；"
    "cf. → 参；ff. → 以下；1 Kings / 2 Chron. → 列王纪上 / 历代志下；Isa. → 以赛亚书\n"
    "5. 引注缩写：op. cit. → 前引书；in loc. / ad loc. → 注该处；idem / ibid. → 同上；et al. → 等；"
    "p. / pp. → 第……页；n. → 注；书名、期刊名（JBL、VT、ZAW、ANET 等缩写）、出版地、年份照录原文不译，只译其中的英文连接说明\n"
    "6. 希伯来文、希腊文、阿卡德文、拉丁文、德文、荷兰文逐字照抄，拼法、元音点、重音一概照原文（看似拼错也不改），"
    "原文里没有的一个字母也不许添；希伯来词的拉丁转写（hazon、goi、hoi、Sim‘u šamayim）照抄转写，必要时括注中文意思\n"
    "7. **凡音译出来的人名，每段首次出现都要括注原名（照本段英文的拼法）**，例如「德里慈（Delitzsch）」。"
    "和合本里本来就有的圣经人名地名不括注（以赛亚、亚哈斯、乌西雅）。英文原文没写的原名不要补，不要编。全书人名一律："
    "Delitzsch → 德里慈；Alexander / J. A. Alexander → 亚历山大；Calvin → 加尔文；Drechsler → 德雷克斯勒；Duhm → 杜姆；"
    "Gesenius → 格森纽斯；Rosenmüller → 罗森米勒；Vitringa → 维特林加；Hengstenberg → 亨斯登堡；Gray / G. B. Gray → 格雷；"
    "Marti → 马尔蒂；Procksch → 普罗克施；Kissane → 基桑；Skinner → 斯金纳；Barnes → 巴恩斯；König → 柯尼希；"
    "Fischer → 菲舍尔；Penna → 彭纳；Herntrich → 亨特里希；Mowinckel → 莫温克尔；Gordon / C. H. Gordon → 戈登；"
    "Albright → 奥尔布赖特；Pritchard → 普里查德；Luther → 路德；Jerome → 哲罗姆；Ibn Ezra → 伊本·以斯拉；Kimchi → 金希；"
    "Rashi → 拉什；Lowth → 洛思；Ewald → 埃瓦尔德；Dillmann → 狄尔曼；Cheyne → 切恩；Eichrodt → 艾希罗特；Von Rad → 冯·拉德；"
    "Machen → 梅钦；Vos → 霍志恒；Warfield → 华腓德；Keizer → 凯泽；Steinmann → 施泰因曼；Bentzen → 本岑；Engnell → 恩内尔\n"
    "8. 术语全书一律：Messiah / Messianic → 弥赛亚 / 弥赛亚的；theocracy / theocratic → 神权国度 / 神权国度的；"
    "the covenant → 约；remnant → 余民；the Day of the Lord → 耶和华的日子；Immanuel → 以马内利；virgin / ‘almah → 童女；"
    "sign → 兆头（以赛亚书 7:14 和合本）；Sprout / Branch of the Lord → 耶和华的苗；Masoretic text / M → 马所拉文本；"
    "LXX / B (Septuagint) → 七十士译本；Targum → 他尔根；Vulgate → 武加大译本；Peshitta / Syr. → 叙利亚文译本；"
    "Qumran / 1Q → 库姆兰；Qal → 卡尔式；Niphal → 尼弗阿勒式；Piel → 皮埃勒式；Pual → 普阿勒式；Hiphil → 希弗伊勒式；"
    "Hophal → 霍弗阿勒式；Hithpael → 希特帕阿勒式；perfect → 完成式；imperfect → 未完成式；participle → 分词；"
    "infinitive → 不定式；imperative → 命令式；construct → 附属形；waw consecutive → 连续式 waw；paronomasia → 谐音双关；"
    "prophecy / prophet → 预言 / 先知；revelation → 启示；inspiration → 默示；judgment → 审判；salvation → 救恩；"
    "holiness / holy → 圣洁 / 圣；grace → 恩典；sin → 罪；iniquity → 罪孽；transgression → 过犯；"
    "intention (of God) → 意图；will (of God) → 旨意；decree → 预旨；from everlasting → 从亘古\n"
    "9. 称神、基督、圣灵的代词一律用「他」（和合本体例），不用「祂」；God 译「神」，不译「上帝」\n"
    "10. **不得把任何英文词原样留在中文句子里**（括注的原名、照录的书名与外文引文除外）；"
    "杨讨论某个英文译法（如 “corrupters” “the version”）时，把那个说法译成中文并加引号，必要时括注英文\n"
    "11. 中文用全角标点；引语用 “ ” 与 ‘ ’，不用「」『』\n"
)


def system_for(slug):
    return SYSTEM_BASE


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
    s = re.sub(r'⸢([0-9a-z*]+)⸣', r'<fn n="\1"/>', s)
    s = re.sub(r'\s*⏎\s*', '<br>', s)
    return s


def from_tags(s):
    s = re.sub(r'<em>(.*?)</em>', lambda m: '⁅' + m.group(1) + '⁆', s, flags=re.S)
    s = re.sub(r'<fn n="([0-9a-z*]+)"/>', r'⸢\1⸣', s)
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


def verse_zh(line, ch):
    """`> 25 whom God set forth …⸢3⸣  ` → `> 25 和合本…⸢3⸣  `；节内注号挂在该节之后。"""
    m = re.match(r'^> (\d+) (.*?)(\s*)$', line)
    if not m or m.group(1) not in CUV[ch]:
        raise SystemExit(f'认不出的经文行（第 {ch} 章）：{line[:100]!r}')
    marks = ''.join(re.findall(r'⸢[0-9a-z*]+⸣', m.group(2)))
    return f'> {m.group(1)} {CUV[ch][m.group(1)].replace("　", "").strip()}{marks}  '


def blocks(slug):
    """→ [(kind, text)]，kind: text（送模型，已换成标签）/ keep（原样）。按序拼回即成中文 md。"""
    src = (SRC / f'{slug}.md').read_text(encoding='utf-8')
    ch = None                                    # 经文块送模型译（杨自己的译文），不填和合本
    expo = slug.startswith('isa-')
    out = []
    for ln in src.split('\n'):
        if out:
            out.append(('keep', '\n'))
        am = re.fullmatch(r'#{2,5} Appendix (I{1,3})', ln)
        if am:
            out.append(('keep', ln.split(' ')[0] + f' 附录{"一二三"[len(am.group(1)) - 1]}'))   # 附录标签程序生成
            continue
        if not ln.strip() or ln.startswith('# ') or ln in ('---', '@@BLOCK@@', '## Footnotes'):
            out.append(('keep', ln))
            continue
        hm = re.match(r'^(#{2,5} )(?:([IVX]{1,4}|[A-D])\.|(\d{1,2}\.|[a-h]\.)) (.*?) (\([^()]*\))$', ln)
        if hm:                                   # 纲目标题：编号、范围程序管，只译题目
            lab = (label_zh(hm.group(2)) if hm.group(2) else hm.group(3) + ' ')
            out.append(('keep', hm.group(1) + lab))
            out.append(('text', to_tags(hm.group(4))))
            out.append(('keep', ' ' + hm.group(5)))
            continue
        pre, body = '', ln
        h = re.match(r'^(#{2,5} |> \d{1,2} |> |- p\.\S+: ⸢[0-9a-z*]+⸣ ?)(.*)$', ln)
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
        elif expo and not ln.startswith('> '):
            v = VNUM.match(ln)
            if v:
                pre, body = v.group(0), ln[v.end():]
        trail = re.search(r'\s*$', body).group(0)
        body = body[:len(body) - len(trail)] if trail else body
        out.append(('keep', pre))
        if not re.search(r'[A-Za-z]', re.sub(r'[⁅⁆]|⸢[0-9a-z*]+⸣', '', body)):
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
    base = ("把下面这段杨（E. J. Young）《以赛亚书注释》的英文译成简体中文。"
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


def run_section(slug, resume, dry, limit=0, deadline=0):
    tf.SYSTEM = system_for(slug)
    bl = blocks(slug)
    idx, keys, hit, miss_chars = stats(bl)
    print(f'[{slug}] 需翻译 {len(idx)} 段，已缓存 {hit}，待调用 {len(keys) - hit}，约 {miss_chars:,} 字符', flush=True)
    if dry:
        return len(keys) - hit, miss_chars
    todo, done = translate_list(bl, slug, resume, limit, deadline)
    if limit:
        for i in sorted(done):
            print('-----', bl[i][1][:400], '\n=====', done[i][:900])
        return
    if (BLOCKS / f'{slug}.html').exists():
        manual_block(slug, resume, deadline)
    body = ''.join(done.get(i, t) for i, (k, t) in enumerate(bl))
    body = body.replace('⁅⁆', '')                         # 斜体里只有被译没的冠词（⁅The⁆ Usage → 用法）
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
    ap.add_argument('--limit', type=int, default=0, help='试译：只译前 N 段，只打印不写出')
    ap.add_argument('--max-seconds', type=int, default=0, help='到时在段与段之间停下（exit 5）')
    a = ap.parse_args()
    secs = ORDER if a.all else a.section
    if not secs:
        ap.error('--section 或 --all')
    deadline = time.time() + a.max_seconds if a.max_seconds else 0
    tot_calls = tot_chars = 0
    for s in secs:
        try:
            r = run_section(s, a.resume, a.dry_run, a.limit, deadline)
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
