# 赫奇森《约翰福音注释》——底本与处理链

## 著者与著作

George Hutcheson（乔治·赫奇森，1615–1674，生卒年取 TCP 编目），苏格兰盟约派，
扉页署 *Minister of the Gospel at Edenburgh*。本书逐节讲解约翰福音，每段先排出
经文，再分「Doctrine / Learn 1. 2. 3.」条列教训，是他小先知书释义之后的第二部
同体例著作。卷首有伦敦长老会牧师 Edmund Calamy 的序（*Christian Reader*）、
作者致 Wemyss 与 Buccleuch 两位伯爵夫人的献辞、作者致读者；书末有作者自拟的
勘误表。

## 底本

| | |
|---|---|
| 主底本 | **EEBO-TCP A45241**（人工录入 TEI P5），github `textcreationpartnership/A45241` |
| 版次 | London: Ralph Smith, 1657 初版，Wing H3826 / ESTC R11373；[8], 418, [1] p. |
| 授权 | EEBO-TCP Phase 2（2011-12），CC0 1.0（转录文本；不含页面影像） |
| TCP 来源页图 | ProQuest EEBO 缩微胶片 image set 48148（Cambridge University Library 藏本），221 张对开图 |
| 影像证人 | **无**——见下「缺字」 |

### 为什么不 OCR

TCP 是人工键入、校对过的文本层（old-book-ocr §2.2「有可信文本层就不要重
OCR」）。斜体（`<hi>`）、印本页码（`<pb n>`）、每段讲解前的经文（`<epigraph>`）、
花饰首字都带着。

### 归一与照原样

| 项 | 处理 | 理由 |
|---|---|---|
| 长 ſ | → s | 字形不是拼写（同一字母的词中形）。Perkins 那份 TCP 本来就没有 ſ，本书是第一次碰到 |
| `<g ref="char:V">Ʋ</g>` | → U | 同上，`HƲTCHESON` / `ƲPON` 的 U 字模 |
| 行末断词 | 拼合 | TCP `char:EOLhyphen` |
| u/v、i/j、`doth`、`then`(=than)、`beleeve`、`Sonne`、苏格兰词 `tryst` `dittay` `aggreage` `exerce` | **照原样** | 拼写即原文 |
| 印错的字（`brightnsse`、`chriſt` 小写） | 照原样 | 无影像无从核对；作者勘误表已承认 `lesser escapes in words` |
| 书末书商广告（Books Printed for Ralph Smith） | 不收 | 不是本书内容 |

### 原书自己的版式特点（抽取器据此处理）

- **一段讲解前可连列几节经文**（`q > p > bibl`），每节一个节号。551 个讲解单元、
  21 章 879 节，节号逐章核对与和合本节数完全一致。
- **一节拆两半分讲时两半都印节号**：8:6、8:41、19:16、21:7。照印本显示；锚点只给
  前一半，否则 verse-nav 跳到重复 id。
- **13:4 后半不带号**续列在下一单元开头（`— and laid aside his garments…`）。照排，
  不出锚点。
- **7:5 的经文原书漏排**，讲解里有 `From verse 5. Learn`。依据：书末勘误表自己说
  `mistakes in printing the verses of the Text Ex. gr. ch. 7. v 2, 3, 4. with which
  the fifth verse should also be printed`。照印本不补，勘误表原样在书末。
- 作者勘误表（*Courteous Reader…*）与 Perkins 同理**不擅自改进正文**，原样作为
  书末一页。

## 缺字

TCP 标出的缺口 838 处：读不出的字母 946 个（`•`）、整词 35（`〈◊〉`）、一截 4
（`〈…〉`）、希腊文 3（`〈Greek〉`，都在卷首 Calamy 序）、认不清的标点 21（`▪`）。
14 页缩微胶片重拍页（`reason="duplicate"`）丢。

### 第 ② 层：1841 年他版证人（2026-10-16 补做）

| | |
|---|---|
| 证人 | *An Exposition of the Gospel … According to John. Reprinted from the Edition of 1657*，London: T. Ward & Co.，439 页 |
| 来源 | Google Books `PXRjAAAAcAAJ`（大英图书馆藏本，2015 年数字化，公版全文） |
| 取法 | PDF 下载被人机验证拦；改走阅读器的签名页图接口（`jscmd=click3` → `src`），438/439 页取到（缺 PA3 卷首） |

1841 本是**重排、拼写现代化**的翻印（beleevers → believers、经文出处改罗马数字章号、
偶有改写如 `regrate [reflection]`），所以只当证人不当底本：

1. 两套 tesseract（原图 psm4 / 2× Otsu psm6）各出词流，两侧上下文三词组投票定位；
2. 每处裁出 1841 页图那几行，**逐条看图判读**（`scripts/hutcheson_review.py` 落
   `gap_review_1841.tsv`）。judge 的自动读数只当预填值，不直接落盘；
3. 拼写落 **1657 的写法**：1841 读数只负责在本书语料的候选里挑一个
   （`Men's` → `Mens`、`improve` → `emprove` 的那一类以本书频次为准）；
4. 1841 本在该处改写、读不出 1657 原词的，判 `?` 不补（如 `regrate`、`•an` 处 1841 作
   `cometh`）。

结果：第二轮定位（同篇前后已定位缺字夹页、单侧兜底）后再看一遍判读图，1841 复核共 517 条、
判出 488 条。

### 上下文判定（gap_review_ctx.tsv）

1841 本改写、或根本没收（卡拉米序、书末勘误表都不在 1841 本里）的，按**上下文 / 引文出处 /
本书用词**判定，证据逐条写明，共 26 条。例：`A•` 后句 "So it is the duty" → As（As…So 句式）；
`b• •••th` → beareth（一词拆两截）；1 Sam `•0.6.` → 30.6（论抵挡忧愁）；`〈◊〉 for attaining`
→ `(`（后文有闭括号）；卡拉米序 1 Cor. 12.7 的希腊文 → πρὸς τὸ συμφέρον（他自注的出处原文）；
勘误表 `v 58, 5•` → 59（节号递增）。

### 编者推补（gap_review_conj.tsv + manual_errata.tsv，2026-10-16 用户决定）

上面三档都定不了的最后 29 个记号，用户决定按上下文补齐、并在书首页说明。处理口径：
- 推补部分在表里写成 `⟦…⟧`，发布时渲染为 `.hc-conj`（方括号、另色、鼠标提示「编者据上下文推补，
  非原书原文」）。页面上共 22 处。
- 4 处「认不清的标点」1841 本无标点，按 1841 删；1 处疑衍文单字删。不留痕迹，但都在表里。
- 卡拉米序第二处希腊文无任何依据，只写 `[Greek word illegible]`，不臆造希腊词。
- 有两处推补跨过了非缺字的 TCP 文字（`lest in de•mably` → `[lost irredeemably]`、
  `a King. ••e,` → `a [Kingdome],`），走 manual_errata.tsv。
- 每条依据写在表的证据列（格式「把握｜依据」）；书首页 `/hutcheson/john/` 由 publish 脚本
  **从这三张表直接生成**逐条说明表（位置链接、录入本原样、现在作、把握、依据），表改了首页跟着变。
- 逐条复查时又在 1841 本里找到 4 处：`budding•`→buddings、9:41 `▪`→—（与残字吻合，移入 1841 判出、
  不加括号）；`ba•k` 原推补 [back] **错**，1841 作 bulk；`fu••••e` 原推补 [figure] **错**，1841 作 further。
  教训：推补之前要用前后文的其他词再搜一遍 1841 词流，第一轮定位失败不等于 1841 本没有这句。
- **中译时**：⟦…⟧ 要原样带过去，译文里同样标为推补。

`manual_fixes.tsv` 共 804 条 + `manual_errata.tsv` 2 条，**缺字记号归零**。

### 找过但用不了的

- **EarlyPrint**（Northwestern / WashU，bitbucket `eads004/A45` 里的 A45241.xml，2026-10-16 查）：
  在 TCP 文本上补了约 320 处缺字，但**不是对照影像校的**——与本书看过 1841 影像的 137 处
  对比，24 处不合且错得离谱（`•wful`→awful〔影像 lawful〕、`•utable`→mutable〔sutable〕、
  `ang•ed`→angled〔angered〕、`I• ••ay`→Ilklay〔If I say〕），是按字母模式自动猜的。
  **不可作证据**，剩余 29 处它给的 suffer / for / Mediatours 等读数也不采。XML 里不标来源。
- Amazon 上的 ProQuest「EEBO Editions」按需印本（ISBN 9781171258599）：翻印的是 TCP
  所用的同一份缩微胶片，不多出信息。

- IA 的 EEBO 影像集未收此书；IA 1971 Sovereign Grace / 1972 Banner of Truth 重印本借阅限制，
  全文与书内检索 403。

## 文件

| 文件 | 内容 |
|---|---|
| `src/A45241.xml` | TCP 原件（入库） |
| `en_chapters/*.md` | `scripts/extract_hutcheson.py` 产物 |
| `gap_sites.json` | 缺字清单（抽取时写出） |
| `gap_decisions.tsv` | 每处缺字词的判读记录（`?` = 不判）与证据 |
| `manual_fixes.tsv` | 语料自证 + 1841 复核导出的按位落盘表，`hutcheson_common.py` 自检 |
| `gap_review_1841.tsv` | 1841 他版逐条看图复核（`?` = 看过判不了） |
| `gap_review_ctx.tsv` | 无影像可核的按上下文 / 出处判定，证据逐条写明 |
| `witness_locs.json` / `gap_decisions_witness.tsv` | 定位结果 / 自动读数（预填值） |
| `witness_1841/` | 页图、OCR、判读图（不入库，`hutcheson_witness.py fetch/ocr` 重建） |
| `en_pages/*.md` | 按讲解段切的英文页（翻译底本，translate_hutcheson.py 读它）。网站英文版 2026-12-03 起整章一页 `hutcheson/john/<章>.md`；中文版仍按段分页 |
| `en_meta.json` | 每页发布时刻（重跑不改已有值） |
| `pages.json` / `pages_en.json` | 印本页码表 / 发布页表 |

## 重跑

```
python3 scripts/extract_hutcheson.py --apply
python3 scripts/hutcheson_witness.py fetch && … ocr && … build && … match && … judge   # 他版证人（只有重做判读时才需要）
python3 scripts/hutcheson_gapfill.py --apply      # 语料自证 + 并入 gap_review_1841.tsv
python3 scripts/hutcheson_common.py          # 自检：每条都要落得下
python3 scripts/publish_hutcheson_en.py --apply
python3 scripts/build_commentaries_index.py
```
