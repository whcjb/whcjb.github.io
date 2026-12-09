#!/usr/bin/env python3
"""translate_greenhill.py —— 威廉·格林希尔《以西结书释义》(An Exposition of the Prophet Ezekiel，五卷，1645–1662) 英文页 → 中文 raw。

引擎整套借 translate_alexander_matthew（司布真诗篇同款：质检闸、<译文> 标签只取标签内、占位符遮盖、restore_greek、
斜体对位、严重问题不入缓存、⛔ 即停、开跑前 preflight 块数核对）；本脚本只换输入输出、系统提示与预处理。
CLI 调用走 translate_filibi.call_claude → claude_usage.call_cli，自动带
--safe-mode --strict-mcp-config --disallowedTools '*' + --system-prompt（不发工具定义、MCP、CLAUDE.md、skills、hooks）。
不要自己拼 subprocess。

源取**已发布的英文页** greenhill/ezekiel/<slug>.md（缺字判读、tcp_fixes、正斜翻转、花饰首字都已落进去），一段经文一页。
预处理照 translate_burroughs（同为 EEBO-TCP，tcp_publish 出页）：
  - 缺字记号 <span class="gh-gap">•</span>、空标签对（分页标记 gh-pb、commentary-anchor）各整个一个占位符；
  - 脚注记号 [^7] 与脚注行首 [^7]: 各一个占位符；
  - 页边纲目标签 <span class="gh-mark">Obser. 1</span> 程序译成「观察 1」后整个占位；
  - 经文出处 <span class="gh-ref">VERS. 15.</span> 能解析的程序转成「第 15 节」整个占位，解析不了的只遮外壳、里面照译；
  - 编者推补 <span class="gh-conj" …>[词]</span>：外壳两个占位符，方括号里的照译；
  - 花饰首字 <span class="gh-dropcap">T</span>His → 空框 + This（中文首字由发布脚本装回）；
  - 分条序号 `1\\.` 送译前去掉转义（缓存键取去转义后的）；
  - 去掉标签后没有拉丁字母的块（只有希伯来文 / 出处数字）原样保留，不进模型。
章目录页（<章>.md）不译（由中文发布脚本程序生成）；五卷书名页排在最后译（整块全是排版标签，最容易卡占位符）。

输入  greenhill/ezekiel/<slug>.md（顺序取 greenhill_raw/ezekiel/order.json）
缓存  greenhill_raw/ezekiel/zh_cache/<md5>.txt     ← 必须保留，重跑成本极高
输出  greenhill_raw/ezekiel/zh_chapters/<slug>.md  ← 翻完 chmod 444
时刻  greenhill_raw/ezekiel/zh_meta.json           ← {"<slug>": 译完时刻}（发布时按篇查表，CLAUDE.md）

译完一篇即 autopublish：跑 publish_greenhill_zh.py 出中文页（失败 exit 43 整批停），再只提交本书路径与「历代解经」数据并推送。

用法（项目根目录）：
    python3 -u scripts/translate_greenhill.py --dry-run --all
    python3 -u scripts/translate_greenhill.py --section 1-1 --resume              # 单路；多路须用户特别指示
    python3 -u scripts/translate_greenhill.py --all --resume --jobs 1
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translate_alexander_matthew as A   # noqa: E402
import publish_greenhill_en as PE        # noqa: E402  只借 V4_TITLE（退印本版式）
import greenhill_front as GF             # noqa: E402  卷首分行（退印本版式）

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'greenhill' / 'ezekiel'
RAW = ROOT / 'greenhill_raw' / 'ezekiel'

A.SRC = SRC
A.RAW = RAW
A.OUT_DIR = RAW / 'zh_chapters'
A.CACHE = RAW / 'zh_cache'
A.BAD_LOG = RAW / 'zh_translate_issues.log'
A.ITALIC_LOG = RAW / 'zh_italic_notes.log'
A.META = RAW / 'zh_meta.json'
A.ACCEPTED = RAW / 'zh_accepted.txt'
A.KEY_NS = 'GREENHILL_EZEKIEL::'
A.SHORT_CTX = 300                 # 短段（脚注、纲目句、分条孤句）附前后文，只供理解、不译（巴罗夫、佩特同）
A.STRUCT_RETRIES = 3
A.CALL_TIMEOUT = lambda text: int(150 + len(text) * 0.025)   # 按段长给超时，掐掉失控长输出（司布真同）
A.PROMPT_HEAD = "把下面这段格林希尔《以西结书释义》的十七世纪英文译成简体中文。"   # 借引擎必须换书名（司布真 2#59、10#83 教训）

# 遮盖：缺字 span 与空标签对整个一个占位；脚注记号一个占位（照 translate_burroughs）
RE_GAP = re.compile(r'<span class="gh-gap"[^>]*>.*?</span>|<span class="gh-(?:mark|ref)">[^<A-Za-z]*</span>')
RE_FN = re.compile(r'\[\^\d+\]:?')
RE_EMPTY = re.compile(r'<(?P<etag>[A-Za-z][\w-]*)(?:\s[^<>]{0,400})?></(?P=etag)>')
RE_HASH = re.compile(r'(?m:^#{1,6} ?)')          # 小标题行首 `### `：模型偶尔丢掉或改动，整个一个占位
A.RE_GAP = RE_GAP
A.RE_ANY = re.compile('|'.join(x.pattern for x in (RE_HASH, RE_GAP, RE_FN, RE_EMPTY, A.RE_TAG, A.RE_IAL)))

A.SYSTEM = (
    "你是一位精通改革宗神学与早期近代英语的中文译者，正在翻译英国清教徒牧师威廉·格林希尔（William Greenhill，1591–1671，"
    "独立派，威斯敏斯特会议成员，伦敦斯特普尼堂牧师）的《以西结书释义》（An Exposition of the Prophet Ezekiel，五卷，1645–1662）。"
    "这是他在伦敦逐周讲解以西结书的讲章：每段先引经文（经文框），再逐语解释（小标题是被解释的经文短语），"
    "随后分条列出观察（Obser./Observ.），并设问答（Quest./Answ.）；口吻是讲台上的教导与劝勉，常议论当时英格兰的时局。\n"
    "原文是 1640–1660 年代的英文：拼法古旧（-nesse=-ness，onely=only，then 常作 than，doth/hath，-eth/-est，"
    "I 常作 J：Ierusalem=耶路撒冷）；所有格常不加撇号；长句多分号与冒号。要按意思读懂后译成现代中文。\n"
    "★优先级（冲突时一律按此让步）：①意思正确 ②中文读者读得懂 ③文风沉稳。为求典雅而让读者读不懂，是错译不是好译。"
    "按现代中文书面语重组语序，该拆句就拆；但**不得因为难读就删减从句或合并论点**；条目编号与层次照原文；"
    "不要译成佶屈聱牙的欧化长句，也不要冲淡成白话通俗读物。\n"
    "严格规则：\n"
    "1. 只输出译文，不加任何说明，不重复原文，不要前言、解释或译注\n"
    "2. 形如 ⟦3⟧ 的占位符代表排版标签（原书页码、经文框、小标题格式、页边纲目标签、脚注记号、编者推补外壳、花饰首字框、原书缺字记号等），"
    "**必须原样逐个保留**，个数、先后都与原文一致，放在中文里对应的位置。"
    "脚注记号（原文紧跟在某个词后的占位符）放在中文对应词语之后。"
    "一对占位符夹着几个字的（⟦7⟧[brevity]⟦8⟧ 是编者推补），把中间的字译出、两个占位符照留、**不要外加括号**；"
    "推补的方括号 [ ] 原样保留，把方括号连同里面的中文放在两个占位符之间。"
    "有的占位符是原书**缺字处**：占位符照留，按上下文把句子译通\n"
    "3. 星号 `*` 是斜体标记，开合各一个、必须成对。原文斜体的部分（人名、书卷名、拉丁词、引文、论点句、强调语），"
    "中文里对应的词照样用 `*` 包起来，一处对一处：不要把相邻两处斜体并成一处，不要自己增添斜体，"
    "不要只包一个「第」字、数字或标点\n"
    "4. **凡引用圣经经文，一律照抄和合本**；他用 KJV 或自己的译法，与和合本措辞不同时仍以和合本为准；"
    "但凡他说 that is / i. e. / q. d. 后给出的是自己的解释、意译或复述，按他的英文译；"
    "他讨论希伯来原文、七十士译本、迦勒底意译本或别家译法（the Septuagint hath…、Montanus renders…、some read it…）时，"
    "按他给出的英文译出那个译法，不要换成和合本；**原文只给出处、没有引经文的，只译出处，不要自己补出经文**\n"
    "5. 经文框里的以西结书经文、逐语解说的小标题（被解释的经文短语）照抄和合本相应字句\n"
    "6. 纲目用语全书一译：Obs./Obser./Observ./Observat. → 观察，Quest. → 问，Answ. → 答，Object. → 异议，Reas. → 理由，"
    "Use → 应用，Note → 注意；带编号的照写编号（*Obser.* 2. → *观察* 2.）\n"
    "7. `&c.` → ……（不作「等等」）；`v.` / `ver.` / `vers.` / `verse` → 第 N 节；`Chap.` → 第 N 章；"
    "`i. e.` / `that is` → 即 / 就是；`viz.` → 就是\n"
    "8. 拉丁文、希腊文、希伯来文一律保留原文，其后用圆括号附中文译义，如 *Commaticum*（简洁）；"
    "希腊文、希伯来文逐字照抄，一个字母、一个重音符号都不许改；**拉丁文也照原文逐字照抄拼法**，原文看似拼错（印本误植）也不改正、不规范化，"
    "正确的意思只体现在括注的中文译义里；**原文里没有的希腊文、希伯来文一个字母也不许添**（专名括注只写英文原名，不写希腊文；不替原文补词尾、冠词、介词）。"
    "法文（the French hath…）也照抄原文，括注中文译义\n"
    "9. 圣经书卷名、人名、地名用和合本标准译名：Ezekiel→以西结，Chebar→迦巴鲁河，Jehoiachin→约雅斤，Zedekiah→西底家，"
    "Nebuchadnezzar→尼布甲尼撒，Babylon→巴比伦，Chaldeans→迦勒底人，Tyrus/Tyre→推罗，Zidon/Sidon→西顿，Gog→歌革，Magog→玛各，"
    "Israel→以色列，Judah→犹大，Jerusalem→耶路撒冷，Samaria→撒玛利亚，Sodom→所多玛，Egypt/Aegypt→埃及，Pharaoh→法老，Ammon→亚扪\n"
    "10. 经文出处一律转成「书卷名 章:节」：Rom. 8. 28. → 罗马书 8:28；1 *Cor.* 2. 2. → 哥林多前书 2:2；"
    "*Jer.* → 耶利米书；*Esa.* / *Isa.* → 以赛亚书；*Psal.* → 诗篇；*Ezek.* → 以西结书；书卷名两侧的斜体星号去掉；"
    "本书内的 *Chap.* 3. 14. 指以西结书，译「第 3 章 14 节」\n"
    "11. **凡音译出来的专名（人名、地名、民族与教派名、著作名），每篇首次出现都要括注英文原名**，"
    "不分古今、不论中文是否早有定译：哲罗姆（Hierom）、加尔文（Calvin）、拉维特（Lavater）、波拉努斯（Polanus）；"
    "原名取原文实际的拼法。同一篇里第二次以后不再重复括注。只有和合本里本来就有的圣经人名地名不括注\n"
    "12. 引号一律用弯引号“”（嵌套时内层用‘’）\n"
    "短条目（脚注出处、纲目句、一句话的分条）也一样：只输出 <译文>…</译文>，不要在输出里讨论格式、写英文备注或思考过程。\n"
)

# 巴罗夫那份「首次出现括注原名」专名表通用于同期清教徒讲章，直接沿用
try:
    from translate_burroughs import ANNOTATE as _BA   # noqa: E402
    A.ANNOTATE = dict(_BA)
except Exception:                                      # noqa: BLE001
    A.ANNOTATE = {}

# ── 程序直译的标签 ──────────────────────────────────────────────────
MARK_ZH = [(r'Obs(?:er|erv|ervat)?', '观察'), (r'Quest|Quere', '问'), (r'Answ|Ans', '答'), (r'Object|Obj', '异议'),
           (r'Reas', '理由'), (r'Ʋse|Use', '应用'), (r'Note', '注意')]


def mark_word(s: str):
    t = s.replace('*', '').strip()
    if re.fullmatch(r'\d+\.?', t):
        return t.rstrip('.')
    for pat, zh in MARK_ZH:
        if re.match(rf'(?:{pat})\b', t):
            num = re.search(r'\d+', t)
            return f'{zh}{(" " + num.group(0)) if num else ""}'
    return None


def _mark(m):
    zh = mark_word(m.group(2))
    return f'{m.group(1)}{zh}</span>' if zh is not None else m.group(0)


def _vs(s: str) -> str:
    vs = re.findall(r'\d+', s)
    return (vs[0] + (f'–{vs[-1]}' if len(vs) > 1 else '')) if vs else ''


def ref_zh(s: str):
    """VERS. 15. / VER. 4, 5, 6, &c. / Verse 26. / EZEK. 1. / Ezekiel 1.1, 2, &c. / Ezekiel, Chap. 3. Ver. 1, 2, 3."""
    t = s.replace('*', '').strip()
    etc = '……' if '&c' in t else ''
    m = re.fullmatch(r'VERS?E?S?\.?\s*([\d,\s]+)\.?,?\s*(?:&c\.)?', t, re.I)
    if m and _vs(m.group(1)):
        return f'第 {_vs(m.group(1))} 节{etc}'
    m = re.fullmatch(r'EZEK(?:IEL)?\.?\s*(\d+)\.?', t, re.I)
    if m:
        return f'以西结书第 {m.group(1)} 章'
    m = re.fullmatch(r'Ezekiel,?\s*(\d+)\.\s*([\d,\s]+),?\s*(?:&c\.)?', t, re.I)
    if m:
        return f'以西结书 {m.group(1)}:{_vs(m.group(2))}{etc}'
    m = re.fullmatch(r'Ezekiel,?\s*Chap\.\s*(\d+)\.\s*Vers?\.\s*([\d,\s]+)\.?\s*(?:&c\.)?', t, re.I)
    if m:
        return f'以西结书 {m.group(1)}:{_vs(m.group(2))}{etc}'
    return None


def _ref(m):
    zh = ref_zh(m.group(2))
    return f'{m.group(1)}{zh}</span>' if zh is not None else m.group(0)


def _dropcap(m):
    """<span class="gh-dropcap">T</span>His → 空框 + This；VV（原书无 W 铅字）→ W。"""
    cap, rest = m.group(1), m.group(2)
    cap = 'W' if cap == 'VV' else cap
    if re.match(r'[A-Z][a-z]', rest):          # THis / WEe：花饰首字后第二字母印成大写
        rest = rest[0].lower() + rest[1:]
    return f'<span class="gh-dropcap"></span>{cap}{rest}'


RE_NUM_ESC = re.compile(r'^(\d+)\\\. ', re.M)


def body_of(slug: str) -> str:
    t = (SRC / f'{slug}.md').read_text(encoding='utf-8')
    t = t.split('\n---\n', 1)[1].strip() if t.startswith('---\n') else t.strip()
    t = GF.unprint(slug, t)                   # 卷首 8 篇的印本分行换回底本（scripts/greenhill_front.py）
    # 退掉 publish_greenhill_en.print_md 落进 md 的印本版式（节号 .gh-vno、第四卷书题分行），回到译时的底本，
    # 否则已译各段缓存键全变、--resume 重译（2026-12-08：20–27 章 44 段）；中文侧版式由 publish_greenhill_zh 另套
    t = re.sub(r'<span class="gh-vno">(\d{1,2})</span>', r'*\1*', t)
    t = t.replace(*reversed(PE.V4_TITLE))
    for _ in range(2):                        # 书名页字距 span 拆壳只留字，<i>/<em> 改星号（否则一个词被切成几个占位符）
        t = re.sub(r'<span class="ls">([^<>]*)</span>', r'\1', t)
    t = re.sub(r'<(?:i|em)>([^<>]*)</(?:i|em)>', r'*\1*', t)
    t = re.sub(r'<span class="gh-dropcap">([^<>]*)</span>(\*?[A-Za-z]*)', _dropcap, t)
    t = re.sub(r'(<span class="gh-mark">)([^<]*)</span>', _mark, t)
    t = re.sub(r'(<span class="gh-ref">)([^<]*)</span>', _ref, t)
    return RE_NUM_ESC.sub(r'\1. ', t).strip()


def units_of(slug: str):
    out = []
    for block in body_of(slug).split('\n\n'):
        b = block.strip()
        if not b:
            continue
        bare = RE_FN.sub('', A.RE_TAG.sub('', RE_GAP.sub('', b)))
        out.append(('text' if re.search(r'[A-Za-zÀ-ɏ]', bare) else 'keep', b))
    return out


def all_slugs():
    order = json.loads((RAW / 'order.json').read_text(encoding='utf-8'))['order']
    titles = [s for s in order if s.endswith('-title')]
    return [s for s in order if s not in titles] + titles


A.body_of = body_of
A.units_of = units_of
A.all_slugs = all_slugs

RAW_PATHS = ['greenhill_raw/ezekiel/zh_chapters', 'greenhill_raw/ezekiel/zh_cache',
             'greenhill_raw/ezekiel/zh_meta.json', 'greenhill_raw/ezekiel/zh_translate_issues.log',
             'greenhill_raw/ezekiel/zh_italic_notes.log']


def autopublish(slug):
    """译完一篇：有中文发布脚本就先发布（失败 → exit 43 整批停），再只 add / commit 自己这几条路径并推送。
    提交 / 推送出错只告警（下一篇会一并带上）。"""
    pub = ROOT / 'scripts' / 'publish_greenhill_zh.py'
    paths = list(RAW_PATHS)
    if pub.exists():
        r = subprocess.run([sys.executable, str(pub)], cwd=ROOT, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            print(f'⛔ [autopublish] {slug} 发布失败，批次停止（已译段都在缓存里）：\n{r.stderr[-600:]}', flush=True)
            sys.exit(43)
        paths += ['greenhill/ezekiel', '_data/compare_sources.yml', '_data/commentaries.yml']
    try:
        paths = [p for p in paths if (ROOT / p).exists()]
        subprocess.run(['git', 'add', *paths], cwd=ROOT, check=False, timeout=120)
        what = '中译（自动发布）' if pub.exists() else '中译 raw（发布脚本未写，未出中文页）'
        c = subprocess.run(['git', 'commit', '-q', '-m',
                            f'feat(greenhill/ezekiel): 以西结书释义{what} · {slug}\n\n'
                            'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>',
                            '--', *paths],             # 只提交自己这几条路径，不带走别的会话暂存的文件
                           cwd=ROOT, capture_output=True, text=True, timeout=120)
        if c.returncode == 0:
            ps = subprocess.run(['git', 'push', '-q', 'origin', 'master'], cwd=ROOT,
                                capture_output=True, text=True, timeout=300)
            print('    [autopublish] 已提交' + ('并推送' if ps.returncode == 0
                  else f'，推送失败 {ps.stderr[:160]}'), flush=True)
    except Exception as e:                                   # noqa: BLE001
        print(f'    [autopublish] 异常，已跳过：{e}', flush=True)


A.autopublish = autopublish

if __name__ == '__main__':
    A.main()
