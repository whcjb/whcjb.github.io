# 巴罗夫《何西阿书讲解》抽章实读校勘记录

底本是 EEBO-TCP 人工双录入本（不是 OCR），对照杜克藏本实物扫描（第 2–4 卷同版；第 1 卷证人是 1643 初版、他版，只作旁证）。
随机抽一段（站上一页），逐页对影像读（每叶只读一次，读过的叶与结论记 `read_pages.tsv`，抽样自动跳过、再用到时照账本结论），错处落 `tcp_fixes.tsv`（词句）、`gap_review.tsv`（缺字），整类的在抽取层改判据。

| 轮 | 日期 | 抽中 | 印本页 | 页数 | 本段错处 | 每页 |
|---|---|---|---|---|---|---|
| 1 | 2026-11-26 | 第 3 卷 10:12 | pp. 442–487（456 后原书页码跳到 467） | 36 | 约 30（正文词句 11、斜体 5、缺字 6、旁注正斜整条颠倒 4 条） | ≈ 0.8 |
| 2 | 2026-11-26 | 第 2 卷 7:9–12 | pp. 677–684 | 8 | 2（词句 1、希伯来旁注 1）＋段首首字一类 | ≈ 0.25 |
| 3 | 2026-11-26 | 第 2 卷 5:15 | pp. 510–527 | 18 | 12（词句 3、漏页边标记 1、缺字 8——其中希伯来／希腊旁注 6）＋页边纯序号一类 | ≈ 0.7 |
| 4 | 2026-11-26 | 第 3 卷 9:9 | pp. 203–210 | 8 | 3（词句 2、斜体边界 1）＋第 3 卷英文旁注底子一类 | ≈ 0.4 |
| 5 | 2026-11-26 | 第 4 卷 11:2–3 | pp. 23–41（p.42 只两行，叶留给 11:4） | 19 | 11（词句 7、标点 3、录入本擅补 1）＋段尾小标题一类 | ≈ 0.6 |
| 6 | 2026-11-26 | 第 3 卷 10:6（及 10:7 首） | pp. 392–402 | 11 | 2（标点 1、斜体边界 1）＋四类整类 | ≈ 0.2 |
| 7 | 2026-11-26 | 第 2 卷 5:6（及 5:7 首） | pp. 404–417 | 14 | 2（希伯来旁注 2）＋两类整类 | ≈ 0.15 |
| 8 | 2026-11-27 | 第 2 卷 6:7–8（及 6:9 首） | pp. 622–629 | 8 | 1（标点 1）＋两类整类 | ≈ 0.13 |
| 9 | 2026-11-27 | 第 3 卷 9:10（及 9:11 首） | pp. 211–220 | 10 | 6（词 1、标点 1、缺字 3、旁注正斜 1）＋两类整类 | ≈ 0.6 |
| 10 | 2026-11-27 | 第 4 卷 12:5（及 12:6 首） | pp. 270–274、285–289（原书页码跳 275–284） | 10 | 2（词 2）＋上标一类 | ≈ 0.2 |
| 11 | 2026-11-27 | 第 4 卷 12:8 | pp. 324–334（p.329 印作 229） | 11 | 16（词 12、旁注 2、小标题 2）＋三类整类 | ≈ 1.5 |
| 12 | 2026-11-30 | 第 3 卷 9:8（及 9:9 首） | pp. 191–202 | 12 | 8（正斜 5、漏词 1、标点 1、连字符 1）＋正斜一类（全书 113 段）＋词句三类（全书漏词 4、连字符 3、逗号 12，缺字 3 组） | ≈ 0.7 |
| 13 | 2026-11-30 | 第 2 卷 5:9 | pp. 449–456 | 8 | 1（标点 1）＋漏标点一类（全书 45 处） | ≈ 0.13 |
| 14 | 2026-11-30 | 第 4 卷 12:7 | pp. 310–323（312、313 原书印作 309、299） | 14 | 6（小标题并段 1、错字 2、逗号 1、旁注 2）＋第 12 轮误翻 1＋四类整类 | ≈ 0.5 |
| 15 | 2026-11-30 | 第 3 卷 9:17 | pp. 291–298 | 8 | 5（实词误录 1、拼错 1、书卷缩写 1、出处漏句点 1、问号作句点 1）＋三类整类 | ≈ 0.6 |

## 第 1 轮（10:12）

整类（抽取层 `extract_burroughs.py`）：
- **拉丁旁注正斜颠倒**：原书拉丁旁注底子是斜体、出处人名与英文连接词正体，录入本只给正体部分标 `<hi>`，抽出来恰好反了
  （本段 Hierom、Arias Mont.、Paratus sum、Ipsa gratiarum actio 四条；另在第 1、2、4 卷各抽一条看图核实：
  1643 初版 p.95 Cujus faciem、第 2 卷 p.376 Septuag./Calv.、第 4 卷 p.510 Pareus，印法相同）。
  格林希尔那条整条正斜互换规则接进来，但它的外文判据（英文虚词 < 15%）在本书把英文短旁注（Use to Ministers.、Fair Skins foul Souls…）也判成外文，
  改为：三字母以上小写词 ≥ 2 个、其中本书正文常用词（≥ 20 次）不到三分之一，且有拉丁虚词或多数词带拉丁词尾。全书 229 条旁注翻转（四卷 104／32／50／43）。
  旁注改动后缺字组原串有 66 组带上／去掉斜体号，判读表 1930 条仍全部对上落盘。

逐条（`tcp_fixes.tsv`）：Prophe→Prophet、God making→Gods making、Jesu→Jesus、Minister/Ministers 互误两处、they fruit→thy fruit、
take it is it is→as it is、Righteousnes→Righteousness、Graviora eras→cras、Well, [but what seed?] It is not every seed（录入本漏 3 词）；
斜体边界：「You will say,」原书正体、问句斜体（本段与 9:6 p.187 两处，全书只此两处这样标）、like a large field…（原书正体）、It is time.（原书斜体）；
terrarñ 后多出的缩写横（缺字判读后 TCP 的 cmbAbbrStroke 留成孤立附加符）。

缺字（`gap_review.tsv`）：希伯来旁注 לפי חסד（p.448）、יורה à ירה（p.478）；meâ、colli、dispairing、Obs.。p.453 希伯来字仍判不了（已有 `?`）。

全书同类查过、不改：
- 重复词（the the、in in、as as…）70 处：证人 OCR 同页也重复的 51 处；其余 19 处裁图看了 7 处，都是原书行末重排时多印一词（find in / in Matth.、must must、as as），原书误植照录。
- 英文旁注 p.467「Subjection is either passive…」原书底子斜体、人名正体，录入本反标；只此一条英文长注，未改。
- 旁注序号（p.477–478 页边的 1. 2. 3. 4.）录入本未录，不补。
- 段末 `▪`（录入者没认出的标点）本段 17 处未判，留着。

## 第 2 轮（7:9–12）

- 逐条：p.682「as the Doves but」→「as the Dove; but」（tcp_fixes）；p.680 页边希伯来 פותה（gid 2073）。
  该旁注原先只剩〈Greek〉、按约定不出脚注，补字后出脚注。
- 整类（`burroughs_common.dropcaps`）：原书段首花饰首字后余字小型大写（THE word、GOD hath、THEY are），录入本没标 decorInit、
  旧规则只认两字母首词（IN、WE）和 WEe 式，三字母以上的全大写首词漏认；段首先有旁注的（`[^5] THE word`）也漏。规则放宽后全书补认 33 处，逐条看过都在经文框或标题后的段首。
- 查过不改：p.677「one one night」、p.679「Mini-/nisters」原书行末重印；页边序号（1. 2. 3.）录入本不录，照旧。
- 已知未做：全书只剩〈Greek〉的希伯来旁注（站上不出脚注）尚有若干，需逐条看图，未在本轮处理。

## 第 3 轮（5:15）

- 逐条（tcp_fixes）：p.510「I will not, not leave you; there it two」→「not, not, not … there is two」（来 13:5 五重否定，录入本漏一个 not）；
  p.511「desturbs He even and Earth」→「Heaven」；p.515 页边「Obs. 3.」录入本漏。
- 缺字（gap_review）：希腊／希伯来旁注 6 条照影像补（来 13:5 οὐ μή σε ἀνῶ…、יאשמו、ישחרנני שחר、ὀρθρίσουσι、צקון לחש、ζέοντες）；Damned.、consciance（原书拼法）。
- 整类（`extract_burroughs.prep`）：页边只印一个序号（2、3、4…）的，录入本记作空 `<milestone type="tcpmilestone" n="…"/>`，抽取时整类丢掉。
  段内的改排成页边纲目标记，全书恢复 521 处（四卷 145／221／125／0；p.678「2 3 4」、p.522「2」看图核过）。块级的（章节间）不动。
  新标记不计入分页词数（否则 9:2 段跨过阈值多切出 9-4 页、改动网址）；缺字组编号与判读表全部仍对上。
- 查过不改：页边「Answ. 2」「Answ. 3」类——原书多半只印数字（p.522、p.526），单位是录入者补的，但录入本里补的和原书印出的（Obs. 1–5 各条都印）写法完全相同，规则分不开，照录入本。
  原书误植照录：Sainss、Remakable（录入本已正作 Remarkable，不动）、Isa. 16.14（应作 26.14）、how much better it it。

## 第 4 轮（9:9）

- 逐条（tcp_fixes）：p.203「superstition take, in」→「takes in」；p.208「greatest cause of evil」→「causes」；
  p.209「Sixtly,」段正斜颠倒（原书 Sixtly 正体、论点斜体、「even the men of Gibeah…」正体）。
- 整类（`extract_burroughs.GR.italic_base`）：**第 3 卷 pp. 1–441 的英文旁注原书是斜体底子**（人名、Use／Obs. 等标签正体），
  录入本照例只给正体部分标 `<hi>`，抽出来恰好反了——第 1 轮看的 pp. 442–487 恰在分界之后（正体底子），所以当时只翻了拉丁旁注。
  做法：逐叶用证人词框找出页边旁注、量笔画倾斜（逐行平移求列投影方差最大），第 3 卷全卷画出分布：叶 38–约 430 几乎全斜，此后以正体为主；
  再按卷分段裁图核（第 3 卷 p.10/13/68/110/114/203/204/206/271/420/430/431 斜、p.501/504 正；第 4 卷 6 条、第 2 卷前三轮所见全正体）。
  斜体底子页上英文旁注整条正斜互换；纲目标签（Obs. 2、Use.、Expos. 1. …，含带缺字记号的）与条首序号保持正体。全书改动约 1090 条旁注（含先前拉丁规则的重算）。
  p.467 那条长注落在分界之后仍是斜体，单列。9:6「Use To those that say…」翻转后正合原书，改正表原串同步。
  缺字组编号与判读表全部仍对上。

## 第 5 轮（11:2–3）

- 逐条（tcp_fixes）：wrenched→wretched、good I and→good Land（申 9:6）、delign→design（旁注）、befides→besides、opes→ones；
  标点 maze;→maze,、weak;→weak,、Canaan 后补句点；p.30「went out of their their Country」——原书印作「went out their their」（误植），录入本擅补 of，照原书。
- 整类（`extract_burroughs.prep`）：原书居中的逐句小标题（「But they knew not that I healed them.」）录入本录成上一段段尾的 `<q>`，
  站上并进了上段。段尾 `<q>`（前为句末标点、段落随即结束、无子元素、≤160 字）挪出段落，与其他段外 `<q>` 一样排 jb-quote。
  全书 35 处（第 4 卷 34、第 2 卷 1）；分页、缺字组编号不变。
- 查过不改：经文框站上整框斜体、内部 em 转正体，与原书斜体经文、正体人名一致；Fifhly、thm、healteh、aud、Chap. 44. 86、Psal. 10. 3 原书误植照录；p.24 页眉误作 Chap. 10。

## 第 6 轮（10:6）

逐条：p.397「go on; at length」→「go on, at length」；p.402（10:7 首）「Your King (saith the Prophet) he shall be…」正斜颠倒。

整类（本轮正文几乎无错，收获都在版式）：
1. **段首花饰首字**（`burroughs_common.RE_DROP`）：首词全大写后接大写起头的词（WHAT King、THE Lord、GODS Works、MY Brethren）也认；JESUS CHRIST 这类连串全大写不认。全书 +18。
2. **单词旁注不翻**（`extract_burroughs.RE_LABEL`）：上轮第 3 卷斜体底子规则把只有一个词的旁注（Jareb.、Hierom.、Bethel.）也翻成斜体；
   看图 Jareb./Hierom./Author./England./Calvin. 正体，仅 London. 斜体——按多数，单词旁注保持录入本原样。
3. **「First, 论点」正斜颠倒**（`burroughs_common.RE_ORDINAL`）：段首序数词斜体、旁注、整句论点正体的，原书是序数词正体、论点斜体
   （p.396 First/Secondly、p.67 Secondly、p.11 Fourthly 看图），全书 7 处翻正；同类其余几十处录入本本来就对。
4. **经文框专名**（`extract_burroughs.mark_names`）：原书经文框「经文斜体、专名正体」，第 2、3 卷录入本框内专名多半没标
   （第 3 卷 20 处全未标、第 2 卷 22/29 未标；p.392 Assyria/Jareb、p.402 Samaria 看图），按专名表补标，站上框内 em 转正体后与原书一致。全书 59 处。

查过不改：p.399「Divers other things…」录入本录作 `<q><p>` 块，原书确是缩进块，照排。

## 第 7 轮（5:6）

正文无录入错；页边希伯来 חלץ（p.412）、בגדו（p.417，5:7 首）补字。

整类：
1. **论点块并进上段**（`extract_burroughs.prep`，第 5 轮段尾 `<q>` 规则放宽）：原书逐条论点（Obs.）居中排成斜体缩进块，
   录入本录成上段段尾的 `<q>`；第 5 轮只认「前文句末标点、`<q>` 内无子元素」的。本段 p.404「the Note is this, That ⟨论点⟩」、
   p.408「Thence this Note likewise, ⟨论点⟩」两种都漏：`<q>` 内只有旁注 `<note>` 或 `<hi>` 的也收，前文以 That/this/thus 或「Note…,」「observe,」收尾的也收。
   全书再拆 48 处（含原 35 处之外的 13 处）。p.261「He found him in Bethel…」（带页边 Text.）看图核过。
2. **「引语, 论点」正斜颠倒扩充**（`burroughs_common.RE_ORDINAL`）：上轮只认序数词起头的整段；本段 p.407「Again observe,」、p.410「Further,」
   同样是引语正体、论点斜体被反标。扩到 Again/Further/But secondly/That 等一两个词的引语，允许段首或块首先有旁注、页码锚点，句末带旁注或页边序号。
   全书共 23 处翻正（含上轮 7 处）。

查过不改：p.412 页边「Obs. 1」录入本插在句中（与原书页边位置对应），站上排成行内标记，不挪；Tea（原书斜体 Y 误作 T）录入本已正作 Yea；
au、commeth our、Isa. 29.16 原书误植照录。

## 希伯来文／希腊文全书补字（2026-11-27）

录入本凡希伯来、希腊字一律记作「〈in non-Latin alphabet〉」缺字，此前只在抽章时顺带补了几十条，全书仍有 280 余组标红或判「?」。本轮全书逐组看图：
新判读表现成的整页裁图（整行宽、近原分辨率，`witness/sheets/gk{1-4}_*.jpg`）定位不准的，再按旁注所对正文找到前后叶整条页边看（多数是旁注排在前一叶页脚）。

- **新补**：第 2 卷 113、第 3 卷 53（含西弗吉尼亚本补杜克本页边残缺的 2 条）、第 4 卷 6、第 1 卷 103（初版影像，方括号）。
- **旧判读改正**：先前判「?」、这次看清的 30 余条（如 1332 לבט、1335 אשם、2107 לא יוכלו נקין、2596–2598、2845–2849）；
  先前读错或只录一半的：1273 ῥαβδομαντεία→βελομαντεία（原书第二词是以箭占卜）、2168 דבר→רבו、2167 ירה→תורה ירה、2398 עוה→עוה עון עין ענה、
  785 原推作旁注的 ὑπερεπερίσσευσεν，实为正文「a second ὑπὲρ.」。
- 体例：原书末字 ם 常印成方框（铅字缺），照经文补 ם，备注注明；原书拼法与经文不同的照原书（186 שמחתו、1214 ואמאסאך），不改；
  希腊合字（ȣ、ϗ、缩写 θεοῦ）照通行写法展开。
- **仍未补的 19 组**：字形判不定的 6 组（793、1208、1821、2566、2567、2619，备注写了可见字形）；原书同处没有外文字的 3 组（35、829、2532）；第 1 卷初版页边不见该注（多为 1652 新增）的 10 组。
- **另记、未改**（录入本漏了外文字之外的字，涉及缺字组编号，不在本轮动）：p.68 旁注 ab 前原书有 ויחלו；p.384 旁注原书作「אסר pro איסר à יסר」，录入本漏首尾两词；
  第 1 卷「idem ו cum אחרי」漏 ו；p.198 旁注 officere 原书作 afficere。

## 第 8 轮（6:7–8）

8 页逐页整页读一次（这几叶上一轮补希伯来字时只看过页边外文字，正文没读）。正文只有一处：p.626「take care, for him」→「take care for him」（tcp_fixes）。

整类：
1. **花饰首字 VV**（`burroughs_common.RE_DROP`）：原书无 W 铅字，段首花饰 W 是一整块 VV，录入本照录作 VV；
   旧规则只放大第一个 V，站上成了「V + VEE reade」。改成 VV 整块放大，全书 25 处（VVEE、VVhat、VVe、VVhen…）。
2. **短拉丁旁注没翻斜体**（`extract_burroughs.short_latin`）：拉丁旁注原书斜体底子、录入本只标正体部分，第 1 轮的判据要求至少两个三字母以上小写词，
   夹在希伯来／希腊字旁的一两个拉丁词（p.627「און Vanitas.」、p.623「Psa. 14.5, ibi tinuerunt; i. e. tunc」）漏掉。
   放宽为：旁注带外文字缺字、余下的词（出处缩写、人名、纲目标签除外）英文常用词不到一半、有拉丁虚词或词尾，即整条正斜互换；LATIN_MARK 补 ibi/tunc/nunc/ita 等。
   全书 21 条翻正，其中 11-4「Erupisset … Beza」、12-2「supplantavit / operatus est」、6-9「Nunquid desolatio … Mont.」原先拉丁正体、人名斜体，恰好反了；
   试跑时把 11-10「Vatablus in notis」「Vulgat.」当成拉丁翻反，出处人名表补上后复原。3-1、6-3、6-9 三条上一轮补字时看过图，与翻后一致。
3. 顺带改正上一轮补字笔误：535 Mendatcs → Mendaces（录入本 Mendat•s 的 t 是误录，整组照初版）。

查过不改：monnt Sinai、Paeadise、geference 录入本已正，不动；tinuerunt、corruted、Devil is is、thns 原书如此照录（thns 录入本已正）。

## 第 9 轮（9:10）

抽段时先查账本，整段一叶都没看过的才抽（上一轮 6:7 有 4 叶补字时看过页边，又整页读了一遍，不再这样）。10 页各整页读一次。

逐条：p.216「and Apostate that leaves」→「an Apostate」；p.218「Moab; and」→「Moab, and」（tcp_fixes）；
缺字 p.215 nec、ill，p.217「Perit judicium, & quum…」的 &（gap_review，看图）；
p.217 旁注「Perit judicium, & quum res transit in affectum.」原书正体，同页其余拉丁旁注都斜体，排字不一，规则判不出，列入 `extract_burroughs.LATIN_ROMAN` 单条保持正体。

整类：
1. **段首斜体时花饰首字没认**（`burroughs_common.RE_DROP_IT`）：段落以经文引语起头、录入本整段首词连同首字标斜体（`*AS for* Ephraim.]`、`*THey make the King glad.]`），
   旧规则要求行首就是大写字母，前面有 `*` 就漏了。花饰首字本身正体，提到 `*` 前。全书 19 处（p.220 看图：A 花饰、S for 斜体）。
2. **斜体底子页条首纲目标签**（`extract_burroughs.GR.note`）：第 3 卷 pp. 1–441 英文旁注斜体底子，录入本整条无 `<hi>` 的整条翻成斜体，
   但条首「Expos. 4」「Use」「Caution」「Applic.」原书正体（p.218「Expos. 4 *prefer'd.*」看图）。只动录入本整条无 `<hi>` 的，标签移出斜体，全书 12 条。
   录入本有 `<hi>` 的（Answ, 1. *of others*、Obs. 1. *Of Persons*）标法各异，不动。

查过不改：小标题「They went to BAAL-PEOR」原书 Baal-Peor 小型大写，录入本全大写，站上照显；Chap. 7. 12 首字母原书切边（缺字照留）。

## 第 10 轮（12:5）

账本里一叶都没看过的段才抽。原书页码 274 后跳到 285（印刷时页码错排，叶是连续的）。10 页各整页读一次。

逐条（tcp_fixes）：p.271「the wholeworks of Creation」→「whol works」；p.285 旁注「Iebovah」→「Iehovah」（h 误认作 b，全书只此一处）。

整类：**上标缩写当斜体出**（`extract_burroughs.prep` + `burroughs_common.load`）：原书 wᶜʰ、wᵗʰ、9ᵗʰ、13ˡʸ、Mʳ 等上标缩写，录入本标 `<hi rend="sup">`，
抽取时跟普通 `<hi>` 一样出成斜体（站上「w*ch*」「13*ly*」）。改出 `<sup>`，全书 58 处（p.272「in wᶜʰ much」看图）。

查过不改：p.273 旁注条末页边序号「1」并进上一条旁注（录入本如此，与第 2 轮页边序号同例）；p.285 旁注「[* Alwaies …]」原书带星号与方括号对应正文 Lord*，录入本未录，不补；
St Paul 原书 Sᵗ 上标，录入本作 St，不改。

## 第 11 轮（12:8）

11 页各整页读一次（账本里都没看过）。这一段录入质量明显差于前几轮所抽，错处集中在词句。

逐条（tcp_fixes）：circumvenced→circumvented、Ward→Word、Labhor→I abhor、conceipred→conceipted、a men→a man、beforting→besotting、
guiliness→guiltiness、borther→brother、knowledge→knowledg（原书拼法）；旁注 in meis factus→factis、「*A true* Convert」→「A true *Convert*」（录入本正斜反标）；
p.330 段尾「In all my labors.」前文以逗号收尾、原书单独一行斜体，单条拆出（tcp_fixes 支持字面 `\n`）。

整类：
1. **长 s 误录作 f**（tcp_fixes 39＋6 条）：p.326 finful、p.329 feest、p.331 fin 看图都是 ſ。录入者把 ſ 认作 f，造出 finful/finners/fuch/felves/confider/Himfelf/prefently 这类非词，
   或 fins/fame/forest/fouls 这类恰好是别的词。全书扫描：首字母或词中一个 f 换成 s 后是本书常用词（≥ 8 次）、原词罕见（≤ 3 次）的，逐个看上下文，
   确是 ſ 的才改（fame 只改 the fame liberty/wonderfull 两处，拉丁 mori fame 不动；fouls of the heaven 是 fowls 不动；a third loft、flew in his face、fee、feat 不动）。
   全书共 45 处，除看图的 3 处外未逐条看图。
2. **段尾经文小标题并进上段**（`extract_burroughs.prep` 段尾 `<q>` 规则）：前文句末标点落在 `<hi>` 里、`<hi>` 后只有空白时（p.325「*they much glory in what they have got.* ⟨I am become rich…⟩」）规则漏判。
   改为取 `<q>` 前最后一个 `<hi>` 的文字判断。全书再拆 20 处（p.329「He said he was rich…」、p.330「—In all my labors…」看图证实）。
3. **拉丁旁注虚词表**（`LATIN_MARK`）：补 ac/mihi/tibi/sibi/ipse/simul 等，p.328「Populus me sibilat, at mihi plaudo…」原书斜体被漏；全书 4 条翻正，均成句拉丁。

查过不改：Prophte（原书误植）、Sentences(… them.) 原书括号不配；页码 329 原书印作 229。

## 第 12 轮（9:8）

12 页各整页读一次（账本里都没看过）。

逐条（tcp_fixes）：p.200「those who, otherwise were」→ 去逗号；p.201「in this Prophesie by being thus plain」→「Prophesie but by being」（录入本漏 but）；
p.202（9:9 首）「deeply-*rooted*」→「deeply *rooted*」。

整类：**正斜整段标反／漏标**（`burroughs_common.italic_segs` + `italic_segs.tsv`）。本段 5 处都是这一类：
Obs. 论点整句原书斜体、录入本一个 `<hi>` 都没标（p.193 No cause so ill…、p.194 They would not wholly depart…、p.195 And hatred in the house of God.、p.197 What is the side…）；
p.193「It must needs be…as much as any.」原书斜体、其后正体，录入本恰好反标。第 5–7 轮的 RE_ORDINAL 只认「一两个词的引语, 论点」这一种句型，这几处都不在其内。
同页 p.199「Those who have interest in God…」带 Obser. 旁注、原书却是正体——不能按「有 Obs. 就斜体」一刀切，只能看图。
做法：逐页把录入本整页词序与证人 ABBYY 词序单调对齐（difflib；斜体 OCR 多乱码，等长替换块按一对一认），每一截（行内按 `*` 切分）取段首 10 词、长截再取段尾 8 词，
量证人词框笔画倾斜（正体 ≈0、斜体 ≈0.2，本段 30 截全部分得开）；再逐词量，找出同一截里「正体引语＋斜体论点」的分界（Another Observation is this, *That…*）。
守卫（抽验时看图发现的三种误判，各加一道）：
- 一截对上的证人词在页上不连续的不用；段尾探针必须紧接段首探针之后——斜体论点 OCR 乱码，对齐会挂到下一句的正体复述上（p.124「Fourth Meditation… That there is more evil…」、p.456「Those things that carnal hearts rest upon…」两处看图证实）；
- 站上斜体、量成正体的截，同一行没有「站上正体、量成斜体」佐证的不采信（上一条的误判都是这个方向）；
- 出处（Jer. 22. 18.）数字直立，整截量出来偏正体，单独翻的不采信。
判定：一行里量到的截全与站上相反（ALL）→ 整行正斜互换（没量到的短截随之翻）；反向截 ≥4 且是相合截 3 倍以上 → 除相合截外整行翻；其余只翻量到且反的截。
抽验：p.336（5:8 Another Observation is this, 引语正体论点斜体）、p.318（And again thirdly, 正体、问句斜体）、p.134（First, *How shall I give thee up*）、p.364（Secondly, They are but as *small dust*）看图与判定一致。
全书第 2–4 卷落 113 段（第 2 卷 11、第 3 卷 82、第 4 卷 20；整行 86、多数 4、局部 23，其中截内分界 18）；判不定（同截首尾相反）19 段未动。第 3 卷远多于他卷，与第 4 轮旁注斜体底子同出一卷，录入者标法不一。

**第 1 卷**（当时未做，2026-11-30 用户定折中做法后补做，见文末「第 1 卷初版旁证」）。证人是 1643 初版（他版），量出 120 余段与 1652 录入本正斜相反，多是经文小标题整句（For the whole land hath gone a whoring from the Lord.）和「*Further.* 经文」。

整类（补做）：**漏词／多词、多连字符、多逗号**（tcp_fixes 19 条＋gap_review 3 组）。本段三处词句错当初只改了本页，补做全书。
做法：沿用上面的整页单调对齐（第 2–4 卷，同版证人），在两侧各 ≥3 词完全对上的地方取差异——
证人多出一个本书常用词（≥30 次）＝漏词候选、录入本多出一词＝多词候选、录入本「X-Y」对证人两词（同一行）＝连字符候选、
对上的词录入本带逗号而证人该词无标点且不在行末＝多逗号候选（证人逗号读成 `^` 或挂到下一词前的剔除）。逐条裁行看图（不读整页）。
- 漏词：候选 412 条，绝大多数是证人 OCR 把分号读成 j、旁注词串入正文；看图 18 条，确认 4 处——p.134（第 2 卷）found written *upon* the staves、
  p.298（第 3 卷）make use *of* it、p.46 It's *a* great judgment、p.503 all in *a* perplexity。另 p.174（第 4 卷）「as a God, 〈…〉 do not…It's 〈◊〉, 〈◊〉 〈…〉 upon him」是缺字，看图读作 and／true／to look（gap 2614–2616）。
- 多词：候选 56 条，多是录入本页边标记（Use.、Answ.、序号）并进正文；看图 8 条，原书都有，不改。
- 连字符：候选 48 条，证人带连字符的 38 条不看；看图 10 条，原书无连字符 3 处——p.346 God-would、p.537 as-you、p.566（第 2 卷）seed-time；
  其余（Cart-rope、Trades·men、Soul·satisfying、Beth·aven 等）原书有连字符（含行中凸点式），不改。
- 多逗号：候选 43 条，剔除后看图 27 条，原书无逗号 12 处（第 2 卷 this, Citie／high, places／They, would／with, all；第 3 卷 beest, high／things, of；
  第 4 卷 you, because／fulfilled, concerning／thee, now, it／Word, that／thought, of／desire, a gift）；p.156「And that, man」影像似有逗号、看不清，不改。
所看裁行都记进 read_pages.tsv（crop）。局限：只抓得到证人 OCR 在该处读得干净的；斜体段 OCR 多乱码，那里的漏词、逗号这一法看不到。
第 1 卷证人是 1643 初版，词句差异不能直接当录入错；后按折中做法只改明显录入错，见文末「第 1 卷初版旁证」。

查过不改：the the（p.191）、have have（p.198）原书重印；Fower、Aud 原书误植（Aud 录入本已正）；p.196「2 King 9. 11.」影像 King 后似有句点，看不清，未改。

## 第 13 轮（5:9）

8 页各整页读一次（账本里都没看过）。这一段录入质量很好。

逐条（tcp_fixes）：p.452「shall fail and cursed」→「fail; and cursed」（录入本漏分号）。

整类：**录入本漏标点**（tcp_fixes 45 条）。与第 12 轮「多逗号」反向：沿用整页单调对齐（第 2–4 卷），在两边都对上的词里找证人该词带标点、录入本没有、且不在行末的
（对上的块放宽到 3 词——p.452 本例证人把 of it shall 粘成一词，块只剩 2 词，仍漏抓）。
- 逗号／分号／冒号／问号：候选 113 条，裁行看图 110 条，确认 24 处——with us, no hurt、cruelty here, there、hot Iron; which、hate them, and、Oaths, new、lyes, for、
  Priest, their、concubines, a、gone? thou、worship; they、adulterers, for、Tavern, in、defilement, they、That is, when *He* suffereth（录入本还把 He 录作 is）、
  hearts, that、saith he, you、spirit; God、Church, therefore、sweet, and、go, and、promises, and、man of, than、upon, they、Devil, and。
  其余是证人污点或 OCR 把逗号挂错词。
- 句点：候选 66 条几乎都是污点，看图 61 条，只挑出一个子类——**书卷缩写后漏点**（Chap 4.、Psal 77.、1 Sam 16.、2 King 9.（第 12 轮 p.196 看不清的那处）、1 King 11.）。
  这一子类改在文本里全扫：第 2–4 卷正文书卷缩写后直接跟数字的（Acts、Amos、Joel、Mark 这类全名除外）52 处逐条裁图，原书带点的 21 处改正
  （另含旁注 Psal 103. 2. Urged. 一处）；原书本就不带点的（Exod 33.7、2 Chron 26、Heb 10.3、Hos 14.4、Psal 27.12、2 King 15、vers 9 等）照原书；
  看不清或裁图没裁到的 6 处（Isa 29.16、Isa 42.4、Ezek 16、Ezek 17.10、Gen 28.10、2 King 1, 9）未改。带点的写法全书约 1900 处，不带点的有的是原书排字如此，不能一律补。
局限：对齐法只抓得到证人 OCR 在该处读得干净的；旁注里的书卷缩写只顺带改了一处，没有单独扫；第 1 卷（他版证人）未扫。
所看整页与裁行都记进 read_pages.tsv。

## 第 14 轮（12:7）

14 页各整页读一次（按「整段一叶没看过、6–14 页」抽，全书只剩这一段）。

逐条（tcp_fixes）：p.314 necessiries→necessities；p.315「surely, God hath」去逗号；p.319 旁注「non-gaudet」→「non gaudet」、「the thud Heir」→「third」。
p.315 页底「burdon」原书切边、o/e 看不清，未改；p.317「ten Cubics」字母看不准，未改。

整类：
1. **段尾经文小标题／论点漏拆**（`extract_burroughs.prep` 段尾 `<q>` 规则，全书再拆 39 条）。p.310「Observe that, ⟨Men by their sin may lose…⟩」原书单独一行斜体，站上并在上段正体里。查出三个漏洞：
   前文是长 s 原文（Obſerve）没归一化；`<q>` 里夹页码／行末连字符／缺字（`pb`／`g`／`gap`／`label`）的一律跳过（p.3「When Israel was a Child.」、p.520「In their affliction…」）；
   前文以逗号收尾的引出语（And then, ／and mark, ／It follows,）不认。三处都改。守卫：`<q rend="inline">`（第 2 卷录入本对加边引号的正体引语专门这样标，p.344「“Though they are to be reproved…」看图）不拆；
   逗号引出的 `saying,` 之后、以及（this, ／Note／observe 之外）超过 100 字的不拆（p.95「“As their prosperous…」、p.454「“Lord there are…」看图）；p.316「“I cannot get an estate by God…」录入本没标 rend，列 `Q_RUNIN` 单条不拆。
   新拆 39 条裁行看图 34 条（其余定位不到的都是经文小标题或 Obs. 论点），全部与原书相合。第 11 轮手工拆「In all my labors.」那条 tcp_fixes 已由规则覆盖，删去。
2. **第 12 轮正斜翻转误翻**（`italic_segs.tsv` 删 15 条、改 3 条）。p.2 那截「And this is the scope…」被整截翻成斜体：测量时段尾经文小标题（斜体）还并在同一截里、跨了页，量到的是小标题。
   查第 12 轮翻转里跨页的截 11 条逐条看图，误翻 3 条（11-1、4-2 局部、8-8 局部），其余 8-11、9-8、9-13、10-1、10-2、8-13 与原书相合；
   另有 9 条因本轮抽取改动段落结构变了（段尾 <q> 拆出），原测量作废，一并撤掉（含上面 3 条中的 11-1）。
   本段 p.321「Ezek. 33. 14, 15. And when I *say…*」是另一种误翻：一截内分界（`@`）切在出处后第 3 词，把经文开头几个词翻回正体。查全部 11 条截内分界，看图改 3 条（分界前移到出处末）、撤 2 条（12-12 Look unto the Rock、12-7 by the iniquity of thy TRAFFICK）。
3. **字母误录**（tcp_fixes 36 条）。necessiries 一类：整页对齐后 1:1 对上的词里，录入本词全书 ≤2 次、证人词 ≥10 次、编辑距离 ≤2 的列出（90 条，撇号缩写与 OCR 噪声剔除后裁图 54 条），
   确认 36 处：cell→tell（2）、fatten→fasten、tor→for、cables→tables、cated→cared、pump→pomp、nored→noted、hody→body、yur→your、lokng→long、tbe→the、bonus→bonds、beged→beget、
   meroy/meroie/meroiful→mercy/mercie/merciful、decision→derision、Flighth→Eighth、Prophat→Prophet、sone→sons、horer→honor、ane→and 等。不改：Idolators、fild、dally、poluted、shaming、hardoned、wouid、provokt、Betbel、hegan、wheretis（原书如此）。
4. **多逗号补扫**（tcp_fixes 4 条）：第 12 轮的多逗号扫描对上块放宽到 3 词（同第 13 轮），多出 25 条看图，确认 could not, but／for *Jacob,* that／they, were／If thou, hast 四处。本段 p.315 那处证人 OCR 不干净，仍抓不到。
所看整页与裁行都记进 read_pages.tsv。

## 第 15 轮（9:17）

8 页各整页读一次（账本里都没整页读过；裁行读过的叶照账本口径不算）。

逐条（tcp_fixes）：p.291「there he described」→ describes；p.292「particular interst」→ interest；p.295「1 King, 3. 9.」→ 1 Kings（原书本行作 Kings）、
「Jer. 13. 15 Give ear」→ 15.；p.298「how are they wanderers among the Nations.」→ ?。
查过不改：Ordinrnces、theee、littls、searth、drnger、My God well cast（原书误植）；p.294 旁注「by Ps. 40. 6」与 p.297 旁注「Bible marg」后的缺字记号，原书同处无字或在切口，照第 9 轮前例不补。

整类（只做第 2–4 卷，同版影像可分录入错与原书误植；第 1 卷无同版影像，这一轮不碰）：
1. **拼错（不成词）**。第 14 轮的证人对齐法抓不到 interst——证人 OCR 在这类词上多半读烂。改用不靠证人的字典法：全书只出现 1 次、与一个出现 ≥20 次的词编辑距离 1、
   滤掉本期拼法异体（e/i/y 互换、末尾加减 e、双写、u/v、i/j、ck/c）和 web2 词典里有的词（含词形还原），再去掉已判过的，剩 235 条，裁行 222 条（13 条定位不到）。
   **绝大多数是原书误植、录入员照录**（seveval、somewat、beause、onother、pleople、Migistrates、trerchery、arument、hurrible、covince、Clalf、strrnge、canuot〔旁注〕、Levil〔旁注〕……），不改。
   录入错 22 处：wherea→whereas、thruths→truths、linners→sinners（长 s）、pulicie→policie、libety→liberty、olone→alone、Jeroboan→Jeroboam、grewn→grown、rottetnness→rottenness、
   Merey→Mercy、Aposile→Apostle（长 s＋t）、iniqnity→iniquity、comsorts→comforts、Idelatrous→Idolatrous、preterment→preferment、slout→stout、dishoner→dishonor、righteons→righteous、
   Liyon→Lyon、imitten→smitten、agreat→a great、beforeh and→beforehand。
2. **实词误录（成词，多为词尾 s/d）**。对齐后 1:1 替换、两词都常用、只差词尾（d/s、ed/es、有无 s、th/s）的 134 条，绝大多数是证人 OCR 把逗号、长 s 读成 s 或「?」；
   取录入本词不带标点、证人词干净的 18 条裁行，录入错 11 处：no body take→takes、God strike→strikes、which open→opens、God call→calls、the instruments of→instrument、
   of the Tribe→Tribes、he thinks→think（原书如此）、those motive→motives、former time→times、your books:→book:、the Judge→Judges；另裁问句时见 his rebuke.→rebukes.。
   p.291 described 这一处证人 OCR 把整词读烂（hedcfcribes），对齐法看不到；这一类只抓得到证人读得干净的。
3. **出处末漏句点**。录入本「书卷名 章. 节 大写词」节号后无句点的全书 3 处，裁行：p.364「Isa. 37. 20」、p.377「Hab. 3. 16」原书有句点，改（连同本段共 3 处）。
   证人对齐法出的 18 条都是页边序号（Obs. 2.、2.），不属此类。
4. **King/Kings、问号**：「1 King,」带逗号的全书另 2 处（5-1、8-11），一处原书作 King,，一处裁不到，不改；
   疑问词起头、以句点收尾的分句 9 处裁行，原书都是句点，不改。

所看整页与裁行（281 条）都记进 read_pages.tsv。

## 第 1 卷初版旁证（2026-11-30，用户定折中做法）

第 1 卷 1652 再版无影像，证人只有 1643 初版（他版）。用户定：先看规律，规律成立的整类改；词句只改明显录入错，版本异文一律不动。

**一、经文小标题正斜（italic_segs 133 条：第 1 卷 85、第 2–4 卷 48）**
- 规律先在同版卷上看：第 2–4 卷「VER. N」下的经文小标题，同版影像整行斜体（人名也在斜体里，不另排正体），录入本有一批整行没标。
  全书 ≤30 词、整行无标或整行斜体的短行逐行量笔画倾斜（第 12 轮按截量的扫描漏了这一批），与站上相反的 62 行逐行裁图：
  51 行确认（p.40 By swearing… 起；p.202「…daies of GIBEAH」末词原书正体，只翻前 10 词），其中 3 行取不到唯一键未落（见下），落 48 条（第 2 卷 25、第 3 卷 13、第 4 卷 10），
  11 行定位挂到正文行内的同句引文（p.382、p.512、p.115、p.129、p.156、p.242、p.42、p.57、p.133、p.410、p.499），不判。
- 第 1 卷：初版同一规律（经文小标题整行斜体）；录入本又有「*Verse* 6. 经文」「*Further.* 经文」这种标签斜体、经文正体的，
  与这套书「讲解正体、经文斜体」的排法整行相反，是录入员给整行斜体里的反差字（标签、人名）标了 `<hi>`，与第 4 轮旁注、第 12 轮第 3 卷同一类。
  - 短行 63 行裁图（初版）：53 处是独立成行的经文小标题、初版整行斜体，落 54 条（p.463 那行键取旁注文字；每条所点的行都对得上裁图相合的句子）；10 行定位挂到正文行内引句或列表项（p.5、p.14、p.103、p.120、p.198、p.350、p.417、p.449、p.501、p.506），不判。
  - 第 12 轮量出的整行反标长行 43 行：扉页、Obs. 论点、拉丁译文、普通讲解段共 9 行不动；其余 34 行（经文小标题带标签、讲解引经文整句）裁图 29 行（5 行裁不到），
    26 行相合；裁片不在该处的 3 行（1-10 Further. In the place…、2-5 Then shew them the forme…、2-9 Againe, I will take away…）保守撤掉，落 31 行。
  - 同句在别行里整句出现、取不到唯一键的 3 行（第 2–4 卷）未落：4-5 p.84 Therefore shalt thou fall…（4-3 章首经文列表里有同句）、7-2 p.539 They make the King glad…、10-11 p.393 But I passed over upon her fair neck:。
- 未动：jb-quote（站上按小标题排的粗体经文行，第 12 轮起就不在正斜校对范围）；第 1 卷 PART 类（一行里局部相反）41 行——局部差异分不清录入还是版本，不改。

**二、词句（tcp_fixes 92 条，全在第 1 卷）**
- 字母误录 90 条：沿用第 14 轮的筛法（整页对齐后 1:1 对上、录入本词全书 ≤2 次、初版词 ≥10 次、编辑距离 ≤2）得 155 条，只取不成词或明显误键的：
  pophesied、thereforre、betweeen、caunot、Ged、Lood、siug、uuto、thsoe、berroth、sext→Text、falth→saith、lews→Iews、bedevoured→be devoured、hath pared→spared、gan→can 等。
  不改：拼法异体（vvritten、knovv、dovvn、VVherefore、beleive、trueth、woolves、maryed、chalenge、struke）、词汇异文（scared/feared、enjoyest/enjoyed、priced/prized、wisdomes、belongest）、
  两可（stould 是 should 还是 would、milks、dais、sonns）、带 • 或 ⟦⟧ 的（归缺字流程；⟦sent aay⟧ 是初版影像原样）。
  这一类在 1652 版本身也可能是误植，无影像可核；按「明显录入错」处理，改正后与初版一致。
- 漏冠词 2 条：漏词候选只看初版多出 a/an/the 的 8 条，补 p.225「Christ is *a* great scandall」、p.502「it is *a* tender, a precious thing」；
  其余（at evening、a sore and grievous、hath been plotting 等）两版都通，属异文，不动。

所看裁行（第 2–4 卷同版 62、第 1 卷初版 100）都记进 read_pages.tsv（crop，「第1卷初版旁证轮」）。
