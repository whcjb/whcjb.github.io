#!/usr/bin/env python3
"""translate_bonar.py —— 博纳尔《诗篇中的基督与教会》英文版 bonar/psalms/<篇>.md → 中文 raw。

质检闸、<译文> 标签、占位符遮盖、严重问题不入缓存全部复用 translate_alexander_acts；短段附前后段英文、
磁盘检查照 translate_foote。CLI 调用走 translate_filibi.call_claude → claude_usage.call_cli，
自动带 --safe-mode --strict-mcp-config --disallowedTools '*' + --system-prompt。

底本是 publish_bonar_en.py 写出的未套版式英文正文 bonar_raw/psalms/en_chapters/（发布页套了印本版式，不用），HTML 段落（<p>…</p>），这里逐段送模型：
  - 希伯来文 <span class="bn-he">…</span> 整个遮成一个占位符（模型碰不到希伯来字母）；
  - 脚注号 <sup class="bn-fn">…</sup> 换成 [^fN] 再遮；节号范围 <span class="bn-vr"> 是标签，照遮；
  - <em> 换成星号让模型对位，回来再换回 <em>；
  - 页末脚注（.bn-notes 里每条 <p id="fn-N">）只送注文。
篇名由程序给：Psalm N → 诗篇第 N 篇；Preface → 序言；The Songs of Degrees → 上行之诗。

缓存  bonar_raw/psalms/zh_cache/<md5>.txt   ← 必须保留
输出  bonar_raw/psalms/zh_chapters/<篇>.md  ← 翻完 chmod 444
时刻  bonar_raw/psalms/zh_meta.json         ← 每篇译完的时刻（发布按篇查表）

用法：python3 -u scripts/translate_bonar.py --dry-run --all
      python3 -u scripts/translate_bonar.py --section 117 --resume      # 单路；自动发布
      python3 -u scripts/translate_bonar.py --section 1 --limit 3       # 试译前 3 段，只打印不写出
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translate_filibi as tf          # noqa: E402
import translate_alexander_acts as T   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'bonar_raw' / 'psalms' / 'en_chapters'   # 未套版式的英文正文；发布页 bonar/psalms 套了 1859 印本版式，不能当底本
RAW = ROOT / 'bonar_raw' / 'psalms'
OUT_DIR = RAW / 'zh_chapters'
CACHE = RAW / 'zh_cache'
META = RAW / 'zh_meta.json'
KEY_NS = 'BONAR_PSALMS::'
MAX_CHARS = 3200
SHORT_CTX = 300
MIN_FREE = 300 * 2**20
ORDER = ['preface'] + [str(n) for n in range(1, 120)] + ['degrees'] + [str(n) for n in range(120, 151)]

T.SRC, T.RAW, T.OUT_DIR, T.CACHE, T.META, T.KEY_NS = SRC, RAW, OUT_DIR, CACHE, META, KEY_NS
T.BAD_LOG, T.ITALIC_LOG, T.ACCEPTED = RAW / 'zh_translate_issues.log', RAW / 'zh_italic_notes.log', RAW / 'zh_accepted.txt'
RE_HE = r'<span class="bn-he"[^>]*>[^<]*</span>'
T.RE_ANY = re.compile(RE_HE + r'|\[\^f\d+\]|' + T.RE_ANY.pattern)

SYSTEM = (
    "你是一位精通希伯来文、熟悉改革宗神学的中文译者，正在翻译安德鲁·博纳尔（Andrew A. Bonar, 1810–1892，苏格兰自由教会牧师）"
    "的《诗篇中的基督与教会》（Christ and His Church in the Book of Psalms，伦敦 1859）。\n"
    "此书体例：逐篇讲论诗篇，不逐节详注。每篇先点出这篇诗的主题，再顺着经文讲下去，处处指出诗篇里说话的是基督（「那义者」）"
    "或祂的教会，常带出基督受苦、复活、再来与将来的国度；偶尔辨析希伯来文词义，引奥古斯丁、亨斯腾伯格、霍斯利、托卢克等家。"
    "文风是十九世纪苏格兰讲道人的灵修释经散文，句子长、语气热切、多感叹与设问。"
    "译文要沉稳、准确、读得懂：先求意思对，再求通顺，最后才是文气；长句可以拆，但逻辑关系不能丢。"
    "不要译成佶屈聱牙的欧化长句，也不要冲淡成通俗读物。\n"
    "严格规则：\n"
    "1. 只输出译文，不加任何说明，不重复原文，不要前言、解释或译注\n"
    "2. 形如 ⟦3⟧ 的占位符代表希伯来文、脚注号或排版标签，**必须原样逐个保留**，个数、先后都与原文一致；"
    "脚注号紧跟它所注的词句；希伯来文占位符放在中文里对应那个词的位置\n"
    "3. 星号 `*` 是斜体标记，开合各一个、必须成对。中文对应部分照样用 `*` 包，一处对一处，不要并、不要增，不要只包一个字或标点\n"
    "4. 引用诗篇或其他经文的原句（引号里的整句），一律照抄和合本措辞；但他明说是自己的直译或另一种译法时"
    "（literally / more exactly / rendered / Hengstenberg's rendering 之类），按他的英文字面译，不换和合本。"
    "只给出处、没有引经文的，只译出处，不补经文\n"
    "5. 经文出处：书卷名换和合本全称，章节数字照原样（Psa. 22:1 → 诗篇 22:1；Matt. 26:38 → 马太福音 26:38；"
    "Rev. 19:3 → 启示录 19:3；1 Sam. 2:10 → 撒母耳记上 2:10）；`ver. 5` / `verse 5` → 第 5 节；"
    "罗马数字章号照写成阿拉伯数字（Psalm xxii. → 诗篇 22 篇；Isa. xiv. 9 → 以赛亚书 14:9）\n"
    "6. 希腊文、拉丁文、德文、法文、意大利文**逐字照抄，一个字母、一个重音符号都不许改**，"
    "**原文里没有的希腊文、希伯来文一个字母也不许添**；希腊词后用圆括号附中文译义；整句拉丁引文、整首拉丁诗保留原文，"
    "后面括注中文大意\n"
    "7. `&c.` → ……（不作「等等」）；`i.e.` / `i. e.` → 即；`e.g.` → 例如；`viz.` → 即；`q. d.` → 意思是说；"
    "`Hengst.` → 亨斯腾伯格；` / ` 是诗行分隔，原样保留\n"
    "8. **凡音译出来的人名、学派与教派名、书名，每段首次出现都要括注原名（照本段英文的拼法）**："
    "奥古斯丁（Augustine）、亨斯腾伯格（Hengstenberg）、霍斯利（Horsley）、托卢克（Tholuck）、霍恩（Horne）、"
    "阿利克斯（Allix）、巴克莱（Barclay）、路德（Luther）、加尔文（Calvin）、布坎南（Buchanan）、格塞纽斯（Gesenius）。"
    "和合本里本来就有的圣经人名地名不括注。英文原文没写的原名不要补，不要编\n"
    "9. 术语全书一律、互不撞词：the Righteous One → 那义者；the Just One → 那公义者；Messiah → 弥赛亚；"
    "the Church → 教会；Head and members → 元首与肢体；the Second Coming / Second Advent → 第二次降临；"
    "the Kingdom → 国度；Antichrist → 敌基督；Calvary → 各各他；the upper room → 楼房（和合本）；the Tabernacle → 会幕；the Temple → 圣殿；Zion → 锡安；"
    "Selah → 细拉；the Chief Musician → 伶长；Song(s) of Degrees → 上行之诗；Michtam → 金诗；Maschil → 训诲诗；"
    "Hallelujah → 哈利路亚；Hallel → 哈利尔颂；Jehovah → 耶和华；the Lord → 主（经文里照和合本作「耶和华」）；atonement → 赎罪；"
    "propitiation → 挽回祭；redemption → 救赎；justification → 称义；election / the elect → 拣选 / 选民；"
    "the Gospel → 福音；from everlasting → 从亘古（「亘」不可写作「亡」）；Arminian → 阿民念派；"
    "Keri / Ketibh → 读法（Keri）/ 写法（Ketibh）；Septuagint → 七十士译本；Vulgate → 武加大译本；"
    "the English version / our version → 英文钦定本；Prayer-Book version → 公祷书译本\n"
    "10. 称神、基督、圣灵的代词一律用「他」（和合本体例），不用「祂」\n"
    "11. **不得把任何英文词原样留在中文句子里**（专名后括注的原名、照抄的外文引文除外）\n12. 原书分段有时把一句话断在两段，段界是占位符，中文照样在占位符处断开：引诗的上下行照诗行断开；每篇末尾博纳尔先写一句引子（we may inscribe as the title of this Psalm, / we may describe this Psalm as 之类），然后另起一行印出这篇诗的篇旨——这时引子句**以冒号「：」收尾**（如「我们可以给这篇诗题名为：」），篇旨那一行译成简短的标题式短语，句末标点照原文"
)

TITLES = {'preface': '序言', 'degrees': '上行之诗'}


class DiskLow(RuntimeError):
    pass


def check_disk():
    free = shutil.disk_usage(RAW).free
    if free < MIN_FREE:
        raise DiskLow(f'磁盘剩余 {free / 2**20:.0f} MB < {MIN_FREE / 2**20:.0f} MB')


RE_SUP = re.compile(r'<sup class="bn-fn"><a href="#fn-(\d+)" id="fnref-\1">\1</a></sup>')
RE_NOTE = re.compile(r'^(<p id="fn-(\d+)"><a class="bn-back" href="#fnref-\2">\2</a>)(.*)(</p>)$')


def to_src(inner):
    """英文页段内 HTML → 送模型的形态（[^fN]、*斜体*）。"""
    inner = RE_SUP.sub(r'[^f\1]', inner)
    return re.sub(r'<em>(.*?)</em>', r'*\1*', inner)


def to_page(zh):
    zh = re.sub(r'\[\^f(\d+)\]', r'<sup class="bn-fn"><a href="#fn-\1" id="fnref-\1">\1</a></sup>', zh)
    return re.sub(r'\*([^*\n]+)\*', r'<em>\1</em>', zh)


def split_long(b):
    if len(b) <= MAX_CHARS:
        return [b]
    pieces = re.split(r'([.?!][”"’)]?)\s+(?=[“"‘A-Z(*])', b)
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


def blocks(slug):
    """→ [(kind, text)]，kind: text（送模型）/ keep（原样）。按序拼回即成页面正文。

    录入本常把一句话拆成两段（引诗的上下行、每篇末「…the speaker in the」+ 篇旨那一行）：上一段以字母或逗号收尾时，
    与下一段合成一个单元送模型，段落标签 </p>\n\n<p> 遮成占位符原样保留——各段照旧，模型看得到整句。"""
    t = (SRC / f'{slug}.md').read_text(encoding='utf-8').split('\n---\n', 1)[1].strip()
    items = []          # ('p', pre, src, post) | ('raw', line)；之间的分隔另记
    seps = []
    for bi, b in enumerate(t.split('\n\n')):
        for li, line in enumerate(b.split('\n')):
            if items:
                seps.append('\n' if li else '\n\n')
            m = RE_NOTE.match(line)
            if m:
                items.append(('note', m.group(1), to_src(m.group(3)), m.group(4)))
            elif re.match(r'<p( class="bn-sum")?>', line) and line.endswith('</p>'):
                op = line[:line.index('>') + 1]
                items.append(('p', op, to_src(line[len(op):-4]), '</p>'))
            else:
                items.append(('raw', line))
    out = []
    i = 0
    while i < len(items):
        if i:
            out.append(('keep', seps[i - 1]))
        it = items[i]
        if it[0] == 'raw':
            out.append(('keep', it[1])); i += 1
            continue
        pre, src, post = it[1], it[2], it[3]
        j = i
        while (it[0] == 'p' and j + 1 < len(items) and items[j + 1][0] == 'p'
               and re.search(r'[A-Za-z,]\s*$', T.RE_ANY.sub('', items[j][2]))
               and len(src) + len(items[j + 1][2]) < MAX_CHARS):
            src += items[j][3] + seps[j] + items[j + 1][1] + items[j + 1][2]
            j += 1
        out.append(('keep', pre))
        if not re.search(r'[A-Za-z]', T.RE_ANY.sub('', src)):
            out.append(('keep', from_src(src)))
        else:
            for k, piece in enumerate(split_long(src)):
                out.append(('text', piece))
        out.append(('keep', items[j][3]))
        i = j + 1
    return out


def from_src(src):
    return to_page(src)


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
    base = ("把下面这段博纳尔《诗篇中的基督与教会》的十九世纪英文译成简体中文。"
            "整段通读后再译，保证上下文连贯；逐一保留 `*` 斜体标记与 ⟦N⟧ 占位符；"
            "把译文完整放在 <译文> 与 </译文> 之间，标签外的文字一律丢弃。\n\n")
    check_disk()
    raw = tf.call_claude(base + ctx_block(ctx) + text, timeout=900, label=label)
    out = T.fix_italics(T.restore_greek(T.tidy(T.take_tagged(raw)), text), text, label)
    diff = T.structural_diff(text, out)
    if diff:
        print(f'    [retry-struct] {label}: {diff[:90]}', flush=True)
        with T.BAD_LOG.open('a', encoding='utf-8') as fh:
            fh.write(f'[{label}·first] {diff[:120]}\n  RAW: {raw[:400]!r}\n')
        fix = (f"上一版译文有结构问题：{diff}。\n重译下面这段。**必须逐一保留** ⟦N⟧ 占位符（个数与先后都要对上）；"
               "希腊文逐字照抄、原文没有的不许添；**不得把任何英文词原样留在中文句子里**。"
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


def run_section(slug, resume, dry, publish, limit=0):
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
        ctx = ''
        if len(plain(b)) < SHORT_CTX:
            p = idx.index(i)
            prev = plain(bl[idx[p - 1]][1])[-600:] if p > 0 else ''
            nxt = plain(bl[idx[p + 1]][1])[:600] if p + 1 < len(idx) else ''
            ctx = (('【前】' + prev + '\n') if prev else '') + (('【后】' + nxt) if nxt else '')
        masked, tags = T.mask(b)
        done[i] = to_page(T.unmask(translate_one(masked, resume, f'{slug}#{c}', ctx), tags))
        if c % 10 == 0:
            print(f'  [{slug}] {c}/{len(todo)} 段', flush=True)
    if limit:
        for i in sorted(done):
            print('-----', bl[i][1][:300], '\n=====', done[i][:700])
        return
    body = ''.join(done.get(i, t) for i, (k, t) in enumerate(bl))
    body, missing = T.annotate_terms(body, (SRC / f'{slug}.md').read_text(encoding='utf-8'))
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
    pub = ROOT / 'scripts' / 'publish_bonar_zh.py'
    try:
        r = subprocess.run([sys.executable, str(pub)], cwd=ROOT, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            print(f'    [autopublish] 发布失败 {r.stderr[-300:]}', flush=True)
            return
        paths = ['bonar/psalms', 'bonar_raw/psalms/zh_chapters', 'bonar_raw/psalms/zh_cache', 'bonar_raw/psalms/zh_meta.json',
                 'bonar_raw/psalms/zh_translate_issues.log', 'bonar_raw/psalms/zh_italic_notes.log',
                 '_data/commentaries.yml', '_data/compare_sources.yml', 'commentaries/psalms/index.html']
        paths = [p for p in paths if (ROOT / p).exists()]
        subprocess.run(['git', 'add', '--', *paths], cwd=ROOT, check=False, timeout=120)
        name = TITLES.get(slug, f'第 {slug} 篇')
        c = subprocess.run(['git', 'commit', '-q', '-m', f'feat(bonar): 诗篇中的基督与教会中译 · {name}（自动发布）\n\n'
                            'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>', '--', *paths],
                           cwd=ROOT, capture_output=True, text=True, timeout=120)
        if c.returncode == 0:
            ps = subprocess.run(['git', 'push', '-q', 'origin', 'master'], cwd=ROOT, capture_output=True, text=True, timeout=300)
            if ps.returncode != 0:          # 别的会话刚推过：先 rebase 再推一次
                subprocess.run(['git', 'pull', '-q', '--rebase', '--autostash', 'origin', 'master'], cwd=ROOT,
                               capture_output=True, text=True, timeout=300)
                ps = subprocess.run(['git', 'push', '-q', 'origin', 'master'], cwd=ROOT, capture_output=True, text=True, timeout=300)
            print('    [autopublish] 已提交' + ('并推送' if ps.returncode == 0 else f'，推送失败 {ps.stderr[:160]}'), flush=True)
    except Exception as e:                                   # noqa: BLE001
        print(f'    [autopublish] 异常，已跳过：{e}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--section', action='append', default=[])
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--no-publish', action='store_true')
    ap.add_argument('--limit', type=int, default=0, help='试译：只译前 N 段，只打印不写出')
    a = ap.parse_args()
    tf.SYSTEM = SYSTEM
    secs = ORDER if a.all else a.section
    if not secs:
        ap.error('--section 或 --all')
    tot_calls = tot_chars = 0
    for s in secs:
        try:
            r = run_section(s, a.resume, a.dry_run, not a.no_publish, a.limit)
            if a.dry_run and r:
                tot_calls += r[0]; tot_chars += r[1]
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
