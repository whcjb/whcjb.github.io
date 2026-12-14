#!/usr/bin/env python3
"""translate_caryl_job.py —— 约瑟·卡里尔《约伯记释义》(An Exposition with Practical Observations upon the Book of Job，
12 部，1643–1666) 英文页 → 中文 raw。

**只译 EEBO-TCP 人工录入的 8 部**（第 1–3、5、7、10–12 部 = 1–10、15–17、22–26、32–42 章，226 段）与这几部的卷首
（书名页、出版许可、致读者、全书引论）；勘误表不译。据扫描 OCR 的 4 部（11–14、18–21、27–31 章）先不译（用户 2026-12-14）。

引擎整套借 translate_alexander_matthew（格林希尔同款：质检闸、<译文> 标签只取标签内、占位符遮盖、restore_greek、
斜体对位、严重问题不入缓存、⛔ 即停、开跑前 preflight 块数核对）；本脚本只换输入输出、系统提示与预处理。
CLI 调用走 translate_filibi.call_claude → claude_usage.call_cli，自动带
--safe-mode --strict-mcp-config --disallowedTools '*' + --system-prompt（不发工具定义、MCP、CLAUDE.md、skills、hooks）。
不要自己拼 subprocess。

源取**已发布的英文页** caryl/job/<slug>.md（tcp_publish 出页），一段经文一页。预处理：
  - 缺字记号 <span class="cy-gap" …>•／〈Greek〉</span>、空标签对（分页标记 cy-pb、commentary-anchor）各整个一个占位符；
  - 页边旁注 <span class="cy-margin" markdown="1">…</span>：外壳两个占位符，里面照译；
  - 花饰首字 <span class="cy-dropcap">T</span>His → 空框 + This（中文首字由发布脚本装回）；
  - 分条序号 `1\\.` 送译前去掉转义（缓存键取去转义后的）；
  - 去掉标签后没有拉丁字母的块（只有希伯来文 / 出处数字）原样保留，不进模型。
章目录页（<章>.md）不译（由中文发布脚本程序生成）；各部书名页排在最后译（整块全是排版标签，最容易卡占位符）。

输入  caryl/job/<slug>.md（顺序取 caryl_raw/job/order.json）
缓存  caryl_raw/job/zh_cache/<md5>.txt     ← 必须保留，重跑成本极高
输出  caryl_raw/job/zh_chapters/<slug>.md  ← 翻完 chmod 444
时刻  caryl_raw/job/zh_meta.json           ← {"<slug>": 译完时刻}（发布时按篇查表，CLAUDE.md）

译完一篇即 autopublish：跑 publish_caryl_job_zh.py 出中文页（失败 exit 43 整批停），再只提交本书路径与「历代解经」数据并推送。

用法（项目根目录）：
    python3 -u scripts/translate_caryl_job.py --dry-run --all
    python3 -u scripts/translate_caryl_job.py --section 2-1 --resume              # 单路；多路须用户特别指示
    python3 -u scripts/translate_caryl_job.py --all --resume --jobs 1
    CARYL_PARTS=1 python3 -u scripts/translate_caryl_job.py --all --resume --jobs 1     # 只跑第一部
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translate_alexander_matthew as A   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'caryl' / 'job'
RAW = ROOT / 'caryl_raw' / 'job'

A.SRC = SRC
A.RAW = RAW
A.OUT_DIR = RAW / 'zh_chapters'
A.CACHE = RAW / 'zh_cache'
A.BAD_LOG = RAW / 'zh_translate_issues.log'
A.ITALIC_LOG = RAW / 'zh_italic_notes.log'
A.META = RAW / 'zh_meta.json'
A.ACCEPTED = RAW / 'zh_accepted.txt'
A.KEY_NS = 'CARYL_JOB::'
A.SHORT_CTX = 300                 # 短段（旁注、分条孤句）附前后文，只供理解、不译
A.STRUCT_RETRIES = 3
A.CALL_TIMEOUT = lambda text: int(150 + len(text) * 0.025)   # 按段长给超时，掐掉失控长输出
A.PROMPT_HEAD = "把下面这段卡里尔《约伯记释义》的十七世纪英文译成简体中文。"   # 借引擎必须换书名（司布真 2#59、10#83 教训）

# EEBO-TCP 人工录入的部（其余 4 部是 OCR，先不译）
TCP_PARTS = (1, 2, 3, 5, 7, 10, 11, 12)
# 分批跑：CARYL_PARTS=1 或 CARYL_PARTS=2,3 只排这几部（用户 2026-12-14 定先跑第一部，抽查后再续）
import os  # noqa: E402
if os.environ.get('CARYL_PARTS'):
    TCP_PARTS = tuple(int(x) for x in os.environ['CARYL_PARTS'].split(',') if int(x) in TCP_PARTS)

# 遮盖：缺字 span 与空标签对整个一个占位
RE_GAP = re.compile(r'<span class="cy-gap"[^>]*>.*?</span>')
RE_FN = re.compile(r'\[\^\d+\]:?')
RE_EMPTY = re.compile(r'<(?P<etag>[A-Za-z][\w-]*)(?:\s[^<>]{0,400})?></(?P=etag)>')
RE_HASH = re.compile(r'(?m:^#{1,6} ?)')          # 小标题行首 `### `：模型偶尔丢掉或改动，整个一个占位
A.RE_GAP = RE_GAP
A.RE_ANY = re.compile('|'.join(x.pattern for x in (RE_HASH, RE_GAP, RE_FN, RE_EMPTY, A.RE_TAG, A.RE_IAL)))

A.SYSTEM = (
    "你是一位精通改革宗神学与早期近代英语的中文译者，正在翻译英国清教徒牧师约瑟·卡里尔（Joseph Caryl，1602–1673，"
    "独立派，威斯敏斯特会议成员，伦敦桥边圣马格努斯堂牧师）的《约伯记释义》（An Exposition with Practical Observations "
    "upon the Book of Job，12 部，1643–1666）。这是他在伦敦逐节讲解约伯记的讲章：每段先引经文（经文框），"
    "再逐语解释（被解释的经文短语后常带一个右方括号，如 *There was*]），随后分条列出观察（Observe / Observ.）与应用，"
    "并设问答（Quest. / Answ.）、驳异议（Object.）；页边有旁注（出处、要点）。口吻是讲台上的教导与劝勉。\n"
    "原文是 1640–1660 年代的英文：拼法古旧（-nesse=-ness，onely=only，then 常作 than，doth/hath，-eth/-est，"
    "I 常作 J、V 常作 U：Iob=约伯，Vz=乌斯，Ʋ=U）；所有格常不加撇号；长句多分号与冒号。要按意思读懂后译成现代中文。\n"
    "★优先级（冲突时一律按此让步）：①意思正确 ②中文读者读得懂 ③文风沉稳。为求典雅而让读者读不懂，是错译不是好译。"
    "按现代中文书面语重组语序，该拆句就拆；但**不得因为难读就删减从句或合并论点**；条目编号与层次照原文；"
    "不要译成佶屈聱牙的欧化长句，也不要冲淡成白话通俗读物。\n"
    "严格规则：\n"
    "1. 只输出译文，不加任何说明，不重复原文，不要前言、解释或译注\n"
    "2. 形如 ⟦3⟧ 的占位符代表排版标签（原书页码、经文框、小标题格式、页边旁注外壳、花饰首字框、原书缺字记号等），"
    "**必须原样逐个保留**，个数、先后都与原文一致，放在中文里对应的位置。"
    "一对占位符夹着一段文字的（页边旁注），把中间的文字译出、两个占位符照留、**不要外加括号**。"
    "有的占位符是原书**缺字处**（录入者读不出的字、未录的希腊文）：占位符照留，按上下文把句子译通\n"
    "3. 星号 `*` 是斜体标记，开合各一个、必须成对。原文斜体的部分（人名、书卷名、拉丁词、引文、被解释的经文短语、强调语），"
    "中文里对应的词照样用 `*` 包起来，一处对一处：不要把相邻两处斜体并成一处，不要自己增添斜体，"
    "不要只包一个「第」字、数字或标点。逐语解释的经文短语后的右方括号 `]` 照留：*There was*] → *有一个人*]\n"
    "4. **凡引用圣经经文，一律照抄和合本**；他用 KJV 或自己的译法，与和合本措辞不同时仍以和合本为准；"
    "但凡他说 that is / i. e. / q. d. / as if he had said 后给出的是自己的解释、意译或复述，按他的英文译；"
    "他讨论希伯来原文、七十士译本、迦勒底意译本、武加大本或别家译法（the Hebrew is…、the Septuagint render…、"
    "Junius translates…、some read it…）时，按他给出的英文译出那个译法，不要换成和合本；"
    "**原文只给出处、没有引经文的，只译出处，不要自己补出经文**\n"
    "5. 经文框里的约伯记经文、逐语解说的经文短语、逐节小标题（*Verse 14.* If I sin…）照抄和合本相应字句\n"
    "6. 纲目用语全书一译：Observe / Obs. / Observ. → 观察，Quest. → 问，Answ. / Ans. → 答，Object. → 异议，"
    "Reas. → 理由，Use → 应用，Note → 注意；带编号的照写编号\n"
    "7. `&c.` → ……（不作「等等」）；`v.` / `ver.` / `vers.` / `verse` → 第 N 节；`Chap.` → 第 N 章；"
    "`i. e.` / `that is` → 即 / 就是；`viz.` → 就是\n"
    "8. 拉丁文、希腊文、希伯来文一律保留原文，其后用圆括号附中文译义，如 *Commaticum*（简洁）；"
    "希腊文、希伯来文逐字照抄，一个字母、一个重音符号都不许改；**拉丁文也照原文逐字照抄拼法**，原文看似拼错（印本误植）也不改正、不规范化，"
    "正确的意思只体现在括注的中文译义里；**原文里没有的希腊文、希伯来文一个字母也不许添**（专名括注只写英文原名，不写希腊文；不替原文补词尾、冠词、介词）。"
    "法文也照抄原文，括注中文译义；他引希伯来词的拉丁字母转写（*Ish*、*Enosh*、*Adamah*）照抄，不改写成希伯来字母\n"
    "9. 圣经书卷名、人名、地名用和合本标准译名：Job/Iob→约伯，Uz/Vz→乌斯，Eliphaz→以利法，Bildad→比勒达，Zophar→琐法，"
    "Elihu→以利户，Temanite→提幔人，Shuhite→书亚人，Naamathite→拿玛人，Buzite→布西人，Sabeans→示巴人，Chaldeans→迦勒底人，"
    "Satan→撒但，Leviathan→鳄鱼（和合本），Behemoth→河马（和合本），Israel→以色列，Edom→以东，Arabia→阿拉伯\n"
    "10. 经文出处一律转成「书卷名 章:节」：Rom. 8. 28. → 罗马书 8:28；1 *Cor.* 2. 2. → 哥林多前书 2:2；"
    "*Gen.* → 创世记；*Psal.* → 诗篇；*Esa.* / *Isa.* → 以赛亚书；*Iob* / *Job* → 约伯记；书卷名两侧的斜体星号去掉；"
    "本书内的 *Chap.* 3. 14. 指约伯记，译「第 3 章 14 节」\n"
    "11. **凡音译出来的专名（人名、地名、民族与教派名、著作名），每篇首次出现都要括注英文原名**，"
    "不分古今、不论中文是否早有定译：哲罗姆（Hierom）、加尔文（Calvin）、品尼达（Pineda）、梅西纳（Mercer）；"
    "原名取原文实际的拼法。同一篇里第二次以后不再重复括注。只有和合本里本来就有的圣经人名地名不括注\n"
    "12. 引号一律用弯引号“”（嵌套时内层用‘’）\n"
    "短条目（旁注出处、纲目句、一句话的分条）也一样：只输出 <译文>…</译文>，不要在输出里讨论格式、写英文备注或思考过程。\n"
)

# 巴罗夫那份「首次出现括注原名」专名表通用于同期清教徒讲章，直接沿用
try:
    from translate_burroughs import ANNOTATE as _BA   # noqa: E402
    A.ANNOTATE = dict(_BA)
except Exception:                                      # noqa: BLE001
    A.ANNOTATE = {}


def _dropcap(m):
    """<span class="cy-dropcap">T</span>His → 空框 + This；VV（原书无 W 铅字）→ W。"""
    cap, rest = m.group(1), m.group(2)
    cap = 'W' if cap == 'VV' else cap
    if re.match(r'[A-Z][a-z]', rest):          # THis：花饰首字后第二字母印成大写
        rest = rest[0].lower() + rest[1:]
    return f'<span class="cy-dropcap"></span>{cap}{rest}'


RE_NUM_ESC = re.compile(r'^(\d+)\\\. ', re.M)


def body_of(slug: str) -> str:
    t = (SRC / f'{slug}.md').read_text(encoding='utf-8')
    t = t.split('\n---\n', 1)[1].strip() if t.startswith('---\n') else t.strip()
    for _ in range(2):                        # 书名页字距 span 拆壳只留字，<i>/<em> 改星号（否则一个词被切成几个占位符）
        t = re.sub(r'<span class="ls">([^<>]*)</span>', r'\1', t)
    t = re.sub(r'<(?:i|em)>([^<>]*)</(?:i|em)>', r'*\1*', t)
    t = re.sub(r'<span class="cy-dropcap">([^<>]*)</span>(\*?[A-Za-z]*)', _dropcap, t)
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
    """人工录入各部：卷首（书名页除外、勘误不译）与各段按部交错；书名页排最后。"""
    o = json.loads((RAW / 'order.json').read_text(encoding='utf-8'))
    rank = {'license': 1, 'reader': 2, 'intro': 3}
    out, titles = [], []
    for part in TCP_PARTS:
        fr = [f['slug'] for f in o['front'] if f['part'] == part]
        titles += [s for s in fr if s.endswith('-title')]
        out += sorted((s for s in fr if s.split('-', 1)[1] in rank), key=lambda s: rank[s.split('-', 1)[1]])
        out += [x['slug'] for x in o['sections'] if x['part'] == part]
    return out + titles


A.body_of = body_of
A.units_of = units_of
A.all_slugs = all_slugs

RAW_PATHS = ['caryl_raw/job/zh_chapters', 'caryl_raw/job/zh_cache',
             'caryl_raw/job/zh_meta.json', 'caryl_raw/job/zh_translate_issues.log',
             'caryl_raw/job/zh_italic_notes.log']


def autopublish(slug):
    """译完一篇：有中文发布脚本就先发布（失败 → exit 43 整批停），再只 add / commit 自己这几条路径并推送。
    提交 / 推送出错只告警（下一篇会一并带上）。"""
    pub = ROOT / 'scripts' / 'publish_caryl_job_zh.py'
    paths = list(RAW_PATHS)
    if pub.exists():
        r = subprocess.run([sys.executable, str(pub)], cwd=ROOT, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            print(f'⛔ [autopublish] {slug} 发布失败，批次停止（已译段都在缓存里）：\n{r.stderr[-600:]}', flush=True)
            sys.exit(43)
        paths += ['caryl/job', '_data/compare_sources.yml', '_data/commentaries.yml']
    try:
        paths = [p for p in paths if (ROOT / p).exists()]
        subprocess.run(['git', 'add', *paths], cwd=ROOT, check=False, timeout=120)
        what = '中译（自动发布）' if pub.exists() else '中译 raw（发布脚本未写，未出中文页）'
        c = subprocess.run(['git', 'commit', '-q', '-m',
                            f'feat(caryl/job): 约伯记释义{what} · {slug}\n\n'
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
