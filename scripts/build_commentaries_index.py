#!/usr/bin/env python3
"""扫描各注释家目录，生成「历代解经」版面的数据文件 _data/commentaries.yml。

版面按**书卷**组织：每卷列出有哪几位注释家注过，点胶囊跳到该注释家现有的
页面。现有的 calvin/ mhenry/ bridges/ owen/ 各自的页面一概不动，这里只做
入口聚合。

新增注释家：往 AUTHORS 加一条，注明目录前缀与目录命名规则即可。
新增书卷：BOOKS 是和合本 66 卷全表，一般不用动。

分卷与合参的处理：
- 一位注释家把一卷书拆成多册（如加尔文的 isaiah-1/2、jeremiah-1/2、
  psalms-1/2），聚合成同一卷下的一个入口，链到第一册；
- 合参类（harmony-1/2/3 共观福音、harmony-law-1..4 摩西五经）不对应单一
  书卷，单列成「合参」组；
- *-en 是英文版目录，跳过；*-index 是索引页，不是正文。

用法: python3 scripts/build_commentaries_index.py
"""
import re
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 注释家：生卒年皆为确凿史实，勿凭印象改
# short 是卡片色块里的简称：一卷若有三位注释家，每格只剩 50 余像素，
# 全名放不下会被截断
# work_cn 用站内既有的称呼（各家自己首页的 title）；
# work_en 用**该著作的真实书名**，不是站内导航文案：
#   毕列志   An Exposition of the Book of Proverbs（1846）
#   马太亨利 An Exposition of the Old and New Testaments（1708–1710）
#   约翰欧文 An Exposition of the Epistle to the Hebrews
#   加尔文   各卷独立，站内英文页用的是 AGES 版书名 "Calvin on <卷>"，
#            那是本站所据版本的实际书名，故按卷生成（work_en 留空表示按卷取）
# 曾误用首页资源卡片的副标题（"Charles Bridges · Proverbs"）——那是导航
# 文案不是书名，被用户指出。
# 「历代解经」只收录**加尔文与马太亨利之外**的注释家。那两位各有自己的书卷
# 主页（/calvin/ 与 /mhenry/），在这里再列一遍等于把 100 多个重复入口铺满
# 整版，真正新增的信息（还有谁注过这卷）反而被淹掉。
# 目前符合的只有两条：毕列志·箴言、欧文·希伯来书。其余书卷在版面上画成虚线
# 框——那是「尚无别家注释」，不是「无人注过」。
EXCLUDED_AUTHORS = {'calvin', 'mhenry'}

AUTHORS = OrderedDict([
    ('calvin',  dict(name='约翰·加尔文', short='加尔文',  en='John Calvin',     years='1509–1564', dir='calvin',
                     work_cn='加尔文圣经注释',        work_en='')),
    ('owen',    dict(name='约翰·欧文',   short='欧文',    en='John Owen',       years='1616–1683', dir='owen',
                     work_cn='约翰欧文·希伯来书注释',
                     work_en='An Exposition of the Epistle to the Hebrews')),
    ('mhenry',  dict(name='马太·亨利',   short='亨利',    en='Matthew Henry',   years='1662–1714', dir='mhenry',
                     work_cn='马太亨利圣经注释',
                     work_en='An Exposition of the Old and New Testaments')),
    ('bridges', dict(name='查理·毕列志', short='毕列志',  en='Charles Bridges', years='1794–1869', dir='bridges',
                     work_cn='箴言书注释',
                     work_en='An Exposition of the Book of Proverbs')),
    # 贺智：1857 与 1859 各自成册，不是合订本，所以 work_* 只作「本页收录」
    # 那一栏的集合名，逐卷书名走下面的 BOOK_TITLES。
    ('hodge',   dict(name='查尔斯·贺智', short='贺智',    en='Charles Hodge',   years='1797–1878', dir='hodge',
                     work_cn='罗马书、哥林多前后书注释',
                     work_en='')),
    # 曼顿：威斯敏斯特会议三书记之一。雅各书注释 1657 年成书，
    # 站内所据为 Nichol 版《曼顿全集》第四卷（1870–75）的 CCEL 转写本。
    ('manton',  dict(name='托马斯·曼顿', short='曼顿',    en='Thomas Manton',   years='1620–1677', dir='manton',
                     work_cn='雅各书注释',
                     work_en='A Practical Commentary on the Epistle of James')),
    # 达文南特：1627 剑桥拉丁文初版，本站据 Allport 英译（London 1831，两卷）
    ('davenant', dict(name='约翰·达文南特', short='达文南特', en='John Davenant',
                      years='1572–1641', dir='davenant',
                      work_cn='歌罗西书注释',
                      work_en='An Exposition of the Epistle of St. Paul to the Colossians')),
    # 亚历山大：老普林斯顿语文学一系，1850 年三卷本初版，
    # 本站据 1864 年 Scribner 单卷修订版的扫描件
    # 亚历山大：两部书名不同，work_* 只作「本页收录」那一栏的集合名，
    # 逐卷书名走 BOOK_TITLES
    # 司布真：伦敦大都会会幕牧师。本书《天国的福音》是他临终前最后一部作品，
    # 卷首 INTRODUCTORY NOTE 署 S. S.、落款 January, 1893。
    ('spurgeon', dict(name='查尔斯·司布真', short='司布真', en='Charles Haddon Spurgeon',
                      years='1834–1892', dir='spurgeon',
                      work_cn='马太福音注释',
                      work_en='The Gospel of the Kingdom')),
    # 达拉谟：苏格兰盟约派，格拉斯哥牧师，与威斯敏斯特会议同期。
    # 《启示录注释》1658 年初版，由生前讲章整理，22 章 94 讲。
    ('durham',  dict(name='詹姆斯·达拉谟', short='达拉谟', en='James Durham',
                     years='1622–1658', dir='durham',
                     work_cn='启示录注释',
                     work_en='A Commentary upon the Book of the Revelation')),
    # 约翰斯通：苏格兰联合长老会（United Presbyterian Church）神学院教授，
    # 1876 年接替以迪（John Eadie）任新约文学与释经讲席。
    # **生卒年查不到可靠出处**（DNB、UP 教会名录、Wikipedia 均无此人条目，
    # 同名者甚多易混），所以 years 留空——宁可不写，不编（feedback_no_fabrication）。
    ('johnstone', dict(name='罗伯特·约翰斯通', short='约翰斯通', en='Robert Johnstone',
                       years='', dir='johnstone',
                       work_cn='腓立比书讲疏',
                       work_en='Lectures Exegetical and Practical on the Epistle '
                               'of Paul to the Philippians')),
    # 珀金斯：生卒年取 TCP 编目（Perkins, William, 1558-1602）。第 6 章与结语是
    # Ralph Cudworth 续写，书卷卡片仍挂珀金斯名下（原书扉页即以珀金斯署名）。
    ('perkins', dict(name='威廉·珀金斯', short='珀金斯', en='William Perkins',
                     years='1558–1602', dir='perkins',
                     work_cn='加拉太书注释',
                     work_en='A Commentarie or Exposition vpon the Fiue First '
                             'Chapters of the Epistle to the Galatians')),
    # 赫奇森：苏格兰盟约派，爱丁堡牧师。生卒年取 TCP 编目（Hutcheson, George,
    # 1615-1674）。约翰福音 1657 年伦敦初版（卷首有 Edmund Calamy 的序）；
    # 约伯记 1669 年伦敦版（316 篇讲章）。两部书名不同，逐卷书名走 BOOK_TITLES。
    ('hutcheson', dict(name='乔治·赫奇森', short='赫奇森', en='George Hutcheson',
                       years='1615–1674', dir='hutcheson',
                       work_cn='约伯记、约翰福音注释',
                       work_en='')),
    # 雷登：格拉斯哥大主教，生卒年取 DNB（Leighton, Robert (1611-1684)）与 TCP 编目一致。
    # 《彼得前书实用注释》身后分两卷出版：卷一 1693 约克，卷二 1694 伦敦。
    ('leighton', dict(name='罗伯特·雷登', short='雷登', en='Robert Leighton',
                      years='1611–1684', dir='leighton',
                      work_cn='彼得前书实用注释',
                      work_en='A Practical Commentary upon the First Epistle General of St. Peter')),
    # 亚当斯：生卒取 DLB（Baker 1995）：约 1583 生，1652 年 11 月 26 日下葬。
    # 《彼得后书注释》1633 伦敦两卷对开本（STC 108；DNB 误作 1638）。
    ('adams', dict(name='托马斯·亚当斯', short='亚当斯', en='Thomas Adams',
                   years='1583–1652', dir='adams',
                   work_cn='彼得后书注释',
                   work_en='A Commentary or, Exposition vpon the Diuine Second Epistle Generall, '
                           'written by the Blessed Apostle St. Peter')),
    # 罗洛克：爱丁堡大学首任校长。生卒年取 DNB vol.49（Rollock, Robert (1555?–1599)），
    # 1599 年 2 月 8 日卒（旧历 1598）；TCP 编目同（Rollock, Robert, 1555?-1599）。
    # 《帖撒罗尼迦前后书讲章》1606 爱丁堡一册印行，帖前、帖后在本站分两卷登记。
    ('rollock', dict(name='罗伯特·罗洛克', short='罗洛克', en='Robert Rollock',
                     years='1555?–1599', dir='rollock',
                     work_cn='帖撒罗尼迦前后书讲章',
                     work_en='Lectures vpon the First and Second Epistles of Paul to the Thessalonians')),
    # 詹金：生卒取 DNB vol.29（Jenkyn, William (1613–1685)）：1613 年 12 月受洗，1685 年 1 月 19 日卒于新门监狱；
    # TCP 编目同（Jenkyn, William, 1613-1685）。《犹大书讲解》两部分 1652、1654 伦敦四开本。
    ('jenkyn', dict(name='威廉·詹金', short='詹金', en='William Jenkyn',
                    years='1613–1685', dir='jenkyn',
                    work_cn='犹大书讲解',
                    work_en='An Exposition of the Epistle of Jude')),
    # 坎德利什：生卒取 DNB vol.8（Candlish, Robert Smith, D.D. (1806–1873)，W. G. Blaikie 撰）：1806 年生于爱丁堡，
    # 1873 年 10 月 19 日卒。《约翰一书讲解》1866 初版；第二版经作者修订（序作于 1869，IA 所见印本 1870 爱丁堡 A. & C. Black）。
    ('candlish', dict(name='罗伯特·坎德利什', short='坎德利什', en='Robert S. Candlish',
                      years='1806–1873', dir='candlish',
                      work_cn='约翰一书讲解',
                      work_en='The First Epistle of John, Expounded in a Series of Lectures')),
    # 费尔贝恩：生卒取 DNB vol.18（Fairbairn, Patrick, D.D. (1805–1874)，W. G. Blaikie 撰）：1805 年 1 月 28 日
    # 生于贝里克郡格林洛堂区 Hallyburton，1874 年 8 月 6 日夜猝逝。《教牧书信》1874 爱丁堡 T. & T. Clark 一册，
    # 提前、提多、提后在本站分三卷登记。
    ('fairbairn', dict(name='帕特里克·费尔贝恩', short='费尔贝恩', en='Patrick Fairbairn',
                       years='1805–1874', dir='fairbairn',
                       work_cn='教牧书信注释',
                       work_en='The Pastoral Epistles')),
    # 泰勒：生卒取 DNB vol.55（Taylor, Thomas (1576–1633)，Charlotte Fell Smith 撰）：1576 年生于约克郡里士满，
    # 1632/3 年 1 月或 2 月卒于艾尔沃思（旧历 1632，故 TCP 编目作 1576-1632）。
    # 《提多书注释》1612 剑桥初版（STC 23825），本站据此版；1619 年再版。
    ('taylor', dict(name='托马斯·泰勒', short='泰勒', en='Thomas Taylor',
                    years='1576–1633', dir='taylor',
                    work_cn='提多书注释、诗篇 32 篇注释',
                    work_en='')),
    # 霍尔：生卒取 DNB vol.24（Hall, Thomas (1610–1665)，Alexander Gordon 撰）：1610 年 7 月 22 日前后生于伍斯特，
    # 1665 年 4 月 13 日卒，葬金斯诺顿。《提摩太后书第三、四章注释》1658 伦敦对开本（Wing H436），本站据此版。
    ('hall', dict(name='托马斯·霍尔', short='霍尔', en='Thomas Hall',
                  years='1610–1665', dir='hall',
                  work_cn='提摩太后书第三、四章注释',
                  work_en='A Practical and Polemical Commentary upon the Third and Fourth Chapters '
                          'of the Latter Epistle of Saint Paul to Timothy')),
    # 巴洛：生年取 TCP 编目「b. 1580 or 81」（Wood《牛津名人录》：1600 年入哈特学堂，时年十九或稍长）；
    # 卒年未见可靠记载（Wood 本人也说不准），留问号，勿补。
    # 《提摩太后书第一章讲解》1625 伦敦四开本（STC 1434），本站据此版；1632 年对开本增讲第二章。
    ('barlow', dict(name='约翰·巴洛', short='巴洛', en='John Barlow',
                    years='1580/81–?', dir='barlow',
                    work_cn='提摩太后书第一章讲解',
                    work_en='An Exposition of the Second Epistle of the Apostle Paul to Timothy, the First Chapter')),
    # 阿特索尔：生年不详；卒年取 DNB vol.2（Attersoll, William (d. 1640)，A. B. Grosart 撰）：伊斯菲尔德堂区
    # 登记簿记 1640 年 5 月 30 日下葬。《腓利门书注释》1612 伦敦初版（STC 890），本站据此版；1633 年修订增补再版。
    ('attersoll', dict(name='威廉·阿特索尔', short='阿特索尔', en='William Attersoll',
                       years='?–1640', dir='attersoll',
                       work_cn='腓利门书注释',
                       work_en='A Commentarie vpon the Epistle of Saint Paule to Philemon')),
    # 迪克森：生卒取 DNB vol.15（Dickson, David (1583?–1663)，T. F. Henderson 撰）：约 1583 年生于格拉斯哥，
    # 1663 年初卒（ODNB 作 1662，Wikisource 编者注）。《马太福音简释》1647 格拉斯哥初版（Wing D1398），
    # 本站据 1651 伦敦第三版（Wing D1400，EEBO-TCP A35949）。
    ('dickson', dict(name='大卫·迪克森', short='迪克森', en='David Dickson',
                     years='1583?–1663', dir='dickson',
                     work_cn='马太福音简释',
                     work_en='A Brief Exposition of the Evangel of Jesus Christ according to Matthew')),
    # 佩特：无 DNB 条目。生平取《马可福音注释》卷首其弟约翰·佩特序（1661）与 Venn《剑桥校友录》：
    # 1602 入剑桥三一学院，1609 文学硕士；任萨塞克斯布雷德牧职 44 年，卒年 67 岁；遗嘱 1654 年 P.C.C. 认证。
    # 生年无确据（由入学年龄推只是约数），故作「?–1654」。本站据 1661 伦敦版（Wing P1888，EEBO-TCP A54583）。
    ('petter', dict(name='乔治·佩特', short='佩特', en='George Petter',
                    years='?–1654', dir='petter',
                    work_cn='马可福音注释',
                    work_en='A Learned, Pious, and Practical Commentary upon the Gospel according to St. Mark')),
    # 福特：苏格兰阿伯丁 East Church 牧师，1843 年随自由教会出走，任 Free East Church 牧师。
    # 生卒未核到可靠来源（Logos 简介与另一同名者 1781–1856 混淆待辨），按约翰斯通先例留空。
    # 本站据第 2 版三卷（爱丁堡 John Johnstone；卷一序署 1838 年 8 月），见 foote_raw/luke/PROVENANCE.md。
    ('foote', dict(name='詹姆斯·福特', short='福特', en='James Foote',
                   years='', dir='foote',
                   work_cn='路加福音讲义',
                   work_en='Lectures on the Gospel according to Luke')),
    # 琼斯：生卒取 DNB vol.30（Jones, William (1561–1636)，W. A. J. Archbold 撰，原文存 jones_raw/dnb_jones.txt）：
    # 1561 年生，1636 年 12 月 12 日卒于萨福克东伯格霍尔特（1592 年起在此牧会四十四年）。
    # 约翰二书、三书的讲解附在《腓利门书、希伯来书注释》卷末，1635 伦敦对开本（STC 14739.5，EEBO-TCP A04619）。
    ('jones', dict(name='威廉·琼斯', short='琼斯', en='William Jones',
                   years='1561–1636', dir='jones',
                   work_cn='约翰二书、三书简释',
                   work_en='A Compendious Explication of the Second and Third Epistles of Saint Iohn')),
    # 诺克斯：生年说法不一（约 1514），卒于 1572-11-24 爱丁堡。本站只收《苦难者的堡垒：诗篇第六篇讲解》（1554），
    # 据 AGES 所收 1845 年苏格兰自由教会版《诺克斯实用著作选》——单篇专书，见 MONOGRAPHS。
    ('knox', dict(name='约翰·诺克斯', short='诺克斯', en='John Knox',
                  years='约1514–1572', dir='knox',
                  work_cn='苦难者的堡垒：诗篇第六篇讲解',
                  work_en='A Fort for the Afflicted, in an Exposition upon the Sixth Psalm')),
    # 希尔德沙姆：1563-10-06 生于剑桥郡斯特谢尔，1632-03-04 卒于阿什比-德拉祖什（DNB）。本站只收《诗篇 51 篇讲义 152 讲》
    # （1635，EEBO-TCP A03343）——单篇专书，见 MONOGRAPHS。
    ('hildersham', dict(name='亚瑟·希尔德沙姆', short='希尔德沙姆', en='Arthur Hildersham',
                        years='1563–1632', dir='hildersham',
                        work_cn='诗篇 51 篇讲义 152 讲',
                        work_en='CLII Lectures upon Psalme LI')),
    # 卡里尔：1602 年 11 月生于伦敦（DNB、Wikipedia），1673 年 2 月卒于伦敦（旧历 1672/3）。卒日 DNB 作 3 月 10 日，
    # 但同年单张讽刺挽诗（EEBO-TCP A43792）记其葬礼在 1672/3 年 2 月 25 日，3 月之说不能成立，故只写到年。
    # 《约伯记讲解》12 部 1643–1666（各部扉页），本站据 EEBO-TCP 所录 8 部，见 caryl_raw/job/PROVENANCE.md。
    ('caryl', dict(name='约瑟·卡里尔', short='卡里尔', en='Joseph Caryl',
                   years='1602–1673', dir='caryl',
                   work_cn='约伯记讲解',
                   work_en='An Exposition with Practical Observations upon the Book of Job')),
    # 格林希尔：1591 年生于牛津（DNB），1671-09-27 卒于斯特普尼。威斯敏斯特会议成员（独立派）。
    # 《以西结书释义》五卷 1645–1662（各卷扉页），本站据 EEBO-TCP 五卷全录本，见 scripts/extract_greenhill.py。
    ('greenhill', dict(name='威廉·格林希尔', short='格林希尔', en='William Greenhill',
                       years='1591–1671', dir='greenhill',
                       work_cn='以西结书释义',
                       work_en='An Exposition of the Prophet Ezekiel, with Useful Observations thereupon')),
    # 巴罗夫：1599 年生（DNB），1646-11-14 卒于伦敦。威斯敏斯特会议成员（独立派）。
    # 《何西阿书讲解》四卷 1650–1652（第 1–3 章为 1652 合订第二版），本站据 EEBO-TCP 四卷录入本，见 scripts/extract_burroughs.py。
    ('burroughs', dict(name='耶利米·巴罗夫', short='巴罗夫', en='Jeremiah Burroughs',
                       years='1599–1646', dir='burroughs',
                       work_cn='何西阿书讲解',
                       work_en='An Exposition of the Prophesie of Hosea')),
    # 雷诺兹：1599 年 11 月生于南安普敦，1676-07-28 卒于诺里奇（主教任上）。本站只收《诗篇 110 篇释义》（1632，EEBO-TCP A10650）——单篇专书，见 MONOGRAPHS。
    ('reynolds', dict(name='爱德华·雷诺兹', short='雷诺兹', en='Edward Reynolds',
                  years='1599–1676', dir='reynolds',
                  work_cn='诗篇 110 篇释义',
                  work_en='An Explication of the Hundred and Tenth Psalm')),
    # 考珀（加洛韦主教，不是诗人柯珀）：1568 年生于爱丁堡，1619-02-15 卒于爱丁堡。本站只收《锡安学子的圣字母表》（1613，EEBO-TCP A19498）——单篇专书，见 MONOGRAPHS。
    ('cowper', dict(name='威廉·考珀', short='考珀', en='William Cowper',
                  years='1568–1619', dir='cowper',
                  work_cn='锡安学子的圣字母表（诗篇 119 篇注释）',
                  work_en='A Holy Alphabet for Sion\'s Scholars')),
    # 塞缪尔·史密斯：DNB 作约 1584 年生于达德利附近、约 1662 年卒；图书馆规范档作 1588–1665，故两头都写「约」。1615 年起任埃塞克斯郡普里特尔韦尔圣职。本站收《大卫的悔改》（1614 第二版，EEBO-TCP A12516）与《摩西的祷告》（1656，A93404）两本单篇专书，见 MONOGRAPHS / MONO_TITLES。
    ('smith', dict(name='塞缪尔·史密斯', short='史密斯', en='Samuel Smith',
                  years='约1584–约1665', dir='smith',
                  work_cn='诗篇 1 篇、51 篇、90 篇讲解',
                  work_en='Dauids Blessed Man (Psalm 1); Dauids Repentance (Psalm 51); Moses his Prayer (Psalm 90)')),
    # 古治：1575-11-01 生于米德尔塞克斯郡鲍镇，1653-12-12 卒于伦敦；1608 年起任黑衣修士区圣安妮堂牧师至终，威斯敏斯特会议成员。本站只收《圣徒的祭》（1632）——TCP 本错配残缺，据 1868 年 Nichol 本 OCR，见 publish_gouge_psalm116.py。
    ('gouge', dict(name='威廉·古治', short='古治', en='William Gouge',
                  years='1575–1653', dir='gouge',
                  work_cn='圣徒的祭：诗篇 116 篇注释',
                  work_en='The Saints\' Sacrifice: A Commentary on Psalm CXVI')),
    # 皮尔森：约 1570 年生于柴郡韦弗汉姆，1633 年卒于赫里福德郡布兰普顿-布赖恩（1612 年起任该地教区长）。诗 27 据 TCP A54870，诗 84、85、87 据 1868 年 Nichol 本 OCR——四本单篇专书，见 MONOGRAPHS / MONO_TITLES。
    ('pierson', dict(name='托马斯·皮尔森', short='皮尔森', en='Thomas Pierson',
                  years='约1570–1633', dir='pierson',
                  work_cn='苦难中的大鼓励：诗篇 27、84、85、87 篇讲解',
                  work_en='Excellent Encouragements against Afflictions')),
    ('alexander', dict(name='约瑟·亚历山大', short='亚历山大', en='Joseph Addison Alexander',
                       years='1809–1860', dir='alexander',
                       work_cn='诗篇、以赛亚书、马太福音、使徒行传注释',
                       work_en='')),
    # 霍志恒：生卒据英文维基（引 Olinger 2018、Dennison）：1862-03-14 生于荷兰弗里斯兰 Heerenveen，
    # 1949-08-13 卒于密歇根大急流城。本站只收单篇论文 Eschatology of the Psalter（PTR 18, 1920），
    # 不是逐章注释——见下面的 ESSAY_ENTRIES / PICK_BOOKS。
    # 霍尔丹：生卒据英文维基（引 1852 年兄弟合传、1911 年大英百科）：1764-02-28 生于伦敦，1842-12-12 卒于爱丁堡。
    # 救恩论加尔文主义，教会实践行浸礼、各堂自治（受格拉斯、桑德曼影响），不是长老会——写介绍时照此表述。
    # 底本 StudyLight / BibleSupport 录入本（第 1–16 章），见 haldane_raw/romans/PROVENANCE.md。
    ('haldane', dict(name='罗伯特·霍尔丹', short='霍尔丹', en='Robert Haldane',
                     years='1764–1842', dir='haldane',
                     work_cn='罗马书释义',
                     work_en='Exposition of the Epistle to the Romans')),
    # 博纳尔：Andrew Alexander Bonar，苏格兰自由教会牧师，生卒 1810–1892（英文维基）。
    # 底本 Monergism 录入本 + 1859 伦敦初版补脚注，见 bonar_raw/psalms/index_note.md。
    ('bonar', dict(name='安德鲁·博纳尔', short='博纳尔', en='Andrew A. Bonar',
                   years='1810–1892', dir='bonar',
                   work_cn='诗篇中的基督与教会',
                   work_en='Christ and His Church in the Book of Psalms')),
    ('vos', dict(name='霍志恒', short='霍志恒', en='Geerhardus Vos',
                 years='1862–1949', dir='vos',
                 work_cn='诗篇的末世论',
                 work_en='Eschatology of the Psalter')),
    # 佚名：用户 2026-11-13 令以赛亚书再加一本，作者写「佚名」；目前只有书首页与 66 章占位页（只写第几章），
    # 没有生平页（历代解经「本页收录」与选择页的生平链接都跳过 NO_BIO 里的作者）。
    ('anon', dict(name='佚名', short='佚名', en='Anonymous',
                  years='', dir='anon',
                  work_cn='以赛亚书注释',
                  work_en='')),
])

# 没有生平页的作者：commentaries/index.html「本页收录」与 commentary-pick.html 的生平链接都跳过
NO_BIO = {'anon', 'calvin'}   # 加尔文没有 commentaries/authors/ 生平页
# 只有占位页、还没有正文的作者：不进对比抽屉（点过去只有「第 N 章」）
NO_COMPARE = {'anon'}

# ── 主题色 ─────────────────────────────────────────────────────
# **按注释家一色**：同一位注释家的所有书卷共用（用户 2026-08-31 指定）。
# 曾按卷分色（贺智前书靛蓝 / 后书酒红），已撤回——一人一色才看得出「这是谁
# 的注释」，逐卷分色会把作者这层信息打散。
# 选色按 CIELAB 量过，两两之间与既有色的 ΔE 都够大：
#   欧文绿 #1f5a4b · 毕列志棕 #96613F · 贺智靛蓝 #1f3a5f
#   贺智靛蓝 vs 欧文绿 ΔE 39.7，vs 毕列志棕 59.4，vs 加尔文蓝 33.2。
# 每项是 (深, 浅) 两端，页面按 135° 渐变，与首页资源卡片一致。
AUTHOR_COLORS = {
    # 加尔文酒红：全站加尔文主色（COMPARE_ACCENT 同值），各家选色时都已避开；只用在诗篇选择页（PICK_EXTRA）
    'calvin':  ('#5a0000', '#800000'),
    'owen':    ('#14382f', '#1f5a4b'),
    'bridges': ('#5B3A29', '#96613F'),
    'hodge':   ('#152840', '#2b5080'),
    # 曼顿桑葚紫：与既有四色的 ΔE 依次为 贺智靛蓝 27.3 / 毕列志棕 41.7 /
    # 欧文绿 49.2 / 加尔文酒红 51.8，最近的靛蓝仍明显可分。
    # 同批算过的 #4a2d52(19.4) / #3f2b56(16.6) / #2f4858(15.6) 都离靛蓝太近，弃用。
    'manton':  ('#4a2540', '#5b2f4a'),
    # 达文南特橄榄绿：与既有六色的 ΔE 最小 29.0（最近的是欧文绿 #1f5a4b）。
    # 同批算过的 #12525c(16.6) / #2f6b6b(12.2) / #3d5a3d(11.9) 都离欧文绿
    # 太近，弃用。
    'davenant': ('#3f5122', '#556b2f'),
    # 亚历山大石榴石：与既有七色的 ΔE 最小 26.9（毕列志棕 27 / 曼顿梅 28），
    # 那两支一偏黄一偏紫，与这支正红分得开。同批算过的 #3f3a7a 离贺智靛蓝
    # 只有 23，弃用。
    # 司布真古铜：与既有八色的 ΔE 最小 27.2（最近的是毕列志棕 #96613F），
    # 深端 #3a3018 的最小 ΔE 30.9。同批算过的 #10708c 离站点 Hux 蓝只有 8.9、
    # #5a4828 离毕列志棕只有 21.5，都弃用。
    'spurgeon': ('#3a3018', '#4a3b22'),
    # 达拉谟深紫：与既有九色的 ΔE 最小 27.4（曼顿梅 27.4 / 贺智靛蓝 27.7），
    # 与站上先例同档（曼顿 27.3 / 亚历山大 26.9 / 达文南特 29.0）。
    # 同批算过的 #543878(24.7) / #7c437f(22.0) 都离曼顿梅太近，弃用。
    'durham':  ('#4a3566', '#674c8e'),
    'alexander': ('#5f2323', '#7d2f2f'),
    # 约翰斯通钴蓝：与既有十色的 ΔE 最小 26.8（达拉谟紫 26.8 / 贺智靛蓝 27.9），
    # 与先例同档。同批算过的 #4f6d8a(22.2) / #1a5f9e(21.4) 都离贺智靛蓝太近。
    'johnstone': ('#0d5690', '#106ab2'),
    # 珀金斯暗酒红：与既有十一色的 ΔE 最小 27.1（亚历山大石榴石 #7d2f2f），
    # 次近 28.2（曼顿梅 #5b2f4a），与先例同档。
    'perkins': ('#7a2249', '#9b2d5f'),
    # 赫奇森苏格兰绿：与既有十二色及加尔文酒红、马太亨利金、站点 Hux 蓝的
    # ΔE 最小 27.4（达文南特橄榄绿 #556b2f），次近欧文绿 39.3，与先例同档。
    # 同批算过的 #2e7d4f(21.2) / #2b7a45(20.1) 离达文南特太近，弃用。
    'hutcheson': ('#24753a', '#2f8f46'),
    # 雷登靛紫：与既有十三色及加尔文酒红、马太亨利金、站点 Hux 蓝的 ΔE 最小 30.5（达拉谟紫）。
    'leighton': ('#22226e', '#2d2d99'),
    # 亚当斯石板灰：中高彩度候选都离既有十四色太近（最好的也只有 ΔE 20 上下），
    # 低彩度一档 #66666c 与既有各色及加尔文酒红、马太亨利金、站点 Hux 蓝最小 ΔE 26.9，与先例同档。
    'adams': ('#48484e', '#66666c'),
    # 罗洛克赭金：限定低中彩度（C 25–50）后与既有十五色及加尔文酒红、马太亨利金、站点 Hux 蓝
    # 最小 ΔE 26.8，与先例同档。同批 #9c6070(23.7) / #986084(22.4) 离曼顿梅、珀金斯太近，弃用。
    'rollock': ('#584600', '#786000'),
    # 詹金赤陶：低中彩度一档已无空位，放宽到 L 25–55、C 20–60 后与既有十七色及加尔文酒红、马太亨利金、
    # 站点 Hux 蓝最小 ΔE 28.4（毕列志棕），次近加尔文酒红 29.2，与先例同档。
    'jenkyn': ('#9a4425', '#cd5f37'),
    # 坎德利什灰玫瑰：L 28–55、C 20–60 网格里与既有十八色及加尔文酒红、马太亨利金、站点 Hux 蓝
    # 最小 ΔE 28.4（珀金斯暗酒红），次近曼顿梅 28.1 档，与先例同档。
    'candlish': ('#8a5462', '#b07080'),
    # 费尔贝恩桑葚紫：L 28–55、C 20–60 网格里与既有十九色及加尔文酒红、马太亨利金、站点 Hux 蓝
    # 最小 ΔE 30.5 的是 #c55db5（太艳）；退一档取 C 50 的 #bc65ac，最小 ΔE 26.5，与先例同档
    # （约翰斯通 26.8 / 亚历山大 26.9）。低彩度一档（C ≤ 40）最好的也只有 25.5。
    'fairbairn': ('#8e3f82', '#bc65ac'),
    # 泰勒长春花蓝：L 28–55、C 20–60 网格里与既有二十色及加尔文酒红、马太亨利金、站点 Hux 蓝
    # 最小 ΔE 26.4（约翰斯通钴蓝 #106ab2），次近达拉谟紫 27.2，与先例同档（费尔贝恩 26.5）。
    # 网格首选 #771071(28.0) 与费尔贝恩同属紫红一系、#cb3e53 一档与詹金赤陶/珀金斯同属红系，弃用。
    'taylor': ('#4050b3', '#6f77e0'),
    # 霍尔橄榄绿：LCh 网格 (56, 60, 115°)，与既有各色及加尔文酒红、马太亨利金、站点 Hux 蓝最小 ΔE 28.2。
    'hall': ('#536513', '#769019'),
    # 巴洛青绿：LCh 网格 (58, 35, 180°)，加上霍尔之后最小 ΔE 26.6（达拉谟深绿 #1f5a4b），与先例同档。
    'barlow': ('#007162', '#2b9b8a'),
    # 阿特索尔灰紫：LCh 网格 (60, 28, 295°)，与既有各色及加尔文酒红、马太亨利金、站点 Hux 蓝最小 ΔE 27.0
    # （约翰斯通钴蓝），次近达拉谟紫 27.2。红系一档 ΔE 29 但与页内标红的缺字记号撞色，弃用。
    'attersoll': ('#565582', '#8e8cbd'),
    # 迪克森紫：LCh 网格 (36, 71, 324°)，与既有各色（含深端）及加尔文酒红、马太亨利金、站点 Hux 蓝最小 ΔE 29.0
    # （CIE76，雷登靛紫 #2d2d99）。低中彩度一档全部 < 26.5（色板已挤），粉红高彩一档 ΔE 36 但太跳，弃用。
    'dickson': ('#661b6f', '#8b2499'),
    # 佩特叶绿：LCh 网格 (60, 77, 135°)，与既有各色（含深端）及加尔文酒红、马太亨利金、站点 Hux 蓝、缺字红
    # 最小 ΔE 27.0（CIE76，赫奇森绿 #2f8f46）。色板深端一侧已挤（L≤48 一档最好只有 22.3），只能取亮端；
    # 深端 #2a7d16 与赫奇森两端 ΔE 15–20，卡片靠亮端区分。
    'petter': ('#2a7d16', '#38a622'),
    # 福特覃红：L 28–55、C 20–60 网格里与既有二十五色及站点 Hux 蓝最小 ΔE 27.3（詹金赤陶 #cd5f37），
    # 与先例同档；非红系（H 45–300）候选最好的只有 22.7（毕列志棕），弃用。
    'foote': ('#a13140', '#d14457'),
    # 琼斯橄榄褐：LCh 网格 (60, 24, 95°)，亮端与既有各色及加尔文酒红、马太亨利金、站点 Hux 蓝、缺字红
    # 最小 ΔE 24.5（CIE76）。色板已挤，两端同时 ≥ 20 的找不到，同佩特先例只比亮端；粉红一档 25.4 太跳，弃用。
    'jones': ('#685e37', '#9c9066'),
    # 霍志恒紫：原丁香紫 #b455d4/#d171ee 用户嫌太亮（2026-11-10），同色相（314°）压到其他卡片的明度/彩度区间
    # （LCh 40→52, 58→63），与全部作者色、加尔文酒红、马太亨利金、站点蓝、缺字红、两卷合列色最小 ΔE 17.2（达拉谟紫，新约区）。
    # 更早试的梅紫 #6a4c6b 与曼顿只差 12.9，弃用。
    'vos': ('#7b46a3', '#9e61ca'),
    # 霍尔丹灰紫：卡片明度彩度区间内与全部既有色最小 ΔE 15.3（曼顿、费尔贝恩）；色板已挤。罗马书是合列卡片，
    # 作者色只在选择页（与贺智深蓝并排）与生平页出现。
    'haldane': ('#774e76', '#9b6899'),
    # 佚名钢蓝：LCh (48→60, 25→30, 260°)，卡片明度彩度区间内与全部既有色最小 ΔE 16.1；只在以赛亚选择页上与亚历山大石榴石并排。
    'anon': ('#4a769b', '#5e96c4'),
    # 博纳尔砖红：LCh (48→60, 35→40, 30°)，两端与既有各色及加尔文酒红、马太亨利金、站点 Hux 蓝
    # 最小 ΔE 16.6（CIE76）；色板已挤，与霍尔丹 15.3、霍志恒 17.2 同档。只在诗篇选择页出现。
    'bonar': ('#a95c56', '#d2776f'),
    # 诺克斯青蓝：亮端与既有各色及加尔文酒红、马太亨利金最小 ΔE 23.0（CIE76，亚当斯灰）；同批试的
    # 石板灰蓝 14.2、赭黄 14.3、锈褐 15.0 都更近，弃用。只在诗篇选择页与生平页出现。
    'knox': ('#0f4c5c', '#16697d'),
    # 希尔德沙姆梅紫：HLS 网格里与既有各色及加尔文酒红、马太亨利金最小 ΔE 19.7（CIE76，费尔贝恩）；色板已挤，与先例同档。
    'hildersham': ('#5f2357', '#85327a'),
    # 卡里尔灰玫（「尘土和炉灰」，伯 42:6）：LCh (50, 20, 39°)，与既有各色及加尔文酒红、马太亨利金、Hux 蓝最小 ΔE 15.8（CIE76）。
    # 色板已挤，ΔE 30 以上的空位只剩高彩艳粉，不合本书，取此色。
    'caryl': ('#6e4a41', '#986d62'),
    # 格林希尔琥珀铜（以西结书 1:4「光耀的精金」）：HLS 网格里与既有各色及加尔文酒红、马太亨利金、Hux 蓝、缺字红最小 ΔE 16.1
    # （CIE76，#786000）；色板已挤，柔和一档最好只有 14.0，取中彩度同档最远者。
    'greenhill': ('#6e4513', '#935d1a'),
    # 巴罗夫灰绿（2026-11-26 英文版上线时取，与既有各色最小 ΔE 14.7）
    'burroughs': ('#3d5046', '#546c60'),
    # 雷诺兹松绿：HLS 网格里与既有各色及加尔文酒红、马太亨利金最小 ΔE 19.6（CIE76，达文南特橄榄）；色板已挤，与先例同档。
    'reynolds': ('#23503a', '#34794f'),
    # 考珀芥黄：HLS 网格里与既有各色及加尔文酒红、马太亨利金最小 ΔE 20.2（CIE76，琼斯橄榄褐）；色板已挤，与先例同档。
    'cowper': ('#6b6128', '#a49746'),
    # 史密斯青：HLS 网格里与既有各色及加尔文酒红、马太亨利金最小 ΔE 19.8（CIE76，巴洛青绿）；色板已挤，与先例同档。
    'smith': ('#27707a', '#3aa0af'),
    # 古治紫：HLS 网格里与既有各色及加尔文酒红、马太亨利金最小 ΔE 17.9（CIE76，达拉谟紫）；色板已挤，与先例同档。
    'gouge': ('#3d1d5a', '#592b82'),
    # 皮尔森宝蓝：HLS 网格里与既有各色及加尔文酒红、马太亨利金最小 ΔE 17.7（CIE76，达拉谟紫）；色板已挤，与先例同档。
    'pierson': ('#1f3a7a', '#354aa0'),
}

# 书卷卡片的入口注释家：历代解经版面每卷只显示 links 的第一条（commentaries/index.html
# `b.links | first`），默认按 AUTHORS 次序。这里指定的排到第一位，其余照常列在后面
# （注释家生平页「本站收录」照列，对照抽屉照常可选）。
# 提多书：用户 2026-10-28 指定入口用泰勒；费尔贝恩《教牧书信》的提多书部分保留。
# 提摩太后书：用户 2026-10-28 要入口不再是费尔贝恩；巴洛讲第 1 章、霍尔讲第 3–4 章，入口取从第 1 章起的巴洛，
# 霍尔与费尔贝恩照常列在后面。
LEAD_AUTHOR = {'titus': 'taylor', '2timothy': 'barlow'}

# 一张卡片并列几家：卡片按斜线分成几条色带，各填一家的主题色、各链到一家，交界处做颜料交融的边缘
# （commentaries/index.html 的 .cx-book-btn--duo）。links 前 n 条按这里的次序排；yml 里写 duo: true、
# duo_n，以及 duo_seams（每道交界的位置与混色）、duo_bands（每条色带的点击区与作者名位置），模板只管循环。
# 马太福音：用户 2026-11-03 指定司布真与迪克森合用一张卡片；2026-11-04 加上亚历山大，三家合一。
# 2026-11-10 用户令马太福音也改成 PICK_BOOKS 方案（独立书卷色 + 选择页），这里清空；模板里的色带分支保留备用。
DUO_BOOKS = {}

# 一张卡片写几家名字、点进去是选择页（/commentaries/<书>/，每家一张卡片、各用各的主题色）。
# 与 DUO_BOOKS 不同：那边卡片分色带、各带直接链到各家；这里整张卡片只链到选择页。
# 诗篇：用户 2026-11-10 指定亚历山大与霍志恒合列，点进去再选；同日马太福音（原 DUO_BOOKS 三家色带）也改用此方案。
# 2026-11-17 博纳尔上线，诗篇三家合列。
PICK_BOOKS = {'psalms': ('alexander', 'spurgeon', 'vos', 'bonar', 'owen', 'manton', 'bridges', 'knox', 'hildersham', 'reynolds', 'cowper', 'smith', 'taylor', 'gouge', 'pierson'), 'matthew': ('spurgeon', 'dickson', 'alexander'),
              'romans': ('hodge', 'haldane'),   # 2026-11-10 霍尔丹上线，罗马书两家合列
              'isaiah': ('alexander', 'anon'),  # 2026-11-13 用户令以赛亚书加一本佚名注释，两家合列
              'job': ('hutcheson', 'caryl')}    # 2026-11-24 卡里尔上线，约伯记两家合列
# 合列卡片用书卷自己的独立色，不用任何一家的作者色（用户 2026-11-10：「专门为诗篇挑选」；同日「颜色不能太相近」）。
# 全站作者色已占满色板，与全部颜色都 ≥25 的只剩一族艳粉，挑不出两种；改按**同区可见**比：
# 诗篇与旧约区卡片（亚历山大、毕列志、赫奇森）、马太福音与新约区全部卡片、各自选择页上的作者卡片，
# 外加加尔文酒红、马太亨利金、站点 Hux 蓝、缺字红、历代解经墨绿；两卷之间另要 ΔE ≥ 45。
#   诗篇深靛蓝   LCh (20→32, 40, 300°)  同区最小 ΔE 45.6
#   马太福音古铜琥珀 LCh (33→45, 47→52, 66°)  与全页所有卡片最小 ΔE 17.8（詹金赤陶，新约末行，离得远）
# 先试过的诗篇覆盆子红 #aa0679、马太深靛紫 #673996 与邻色只差 19–22，被用户指出太近；
# 马太洋红 #d51296（ΔE 30.9）用户嫌太亮——合列卡片色要落在现有卡片的明度/彩度区间里
# （c0 明度中位 31、c1 中位 43，c1 彩度中位 38），在此区间内取离全页最远的；赭铜 #7d4e34 与毕列志棕只差 4.9，弃用。
# 罗马书深紫 LCh (24→36, 55→60, 319°)：与新约区卡片、马太合列色、毕列志棕最小 ΔE 17.8；
# 铜棕一档（19.3）与马太古铜琥珀同族同一行，弃用。
PICK_COLORS = {'psalms': ('#2c2864', '#4a4382'), 'matthew': ('#764000', '#9b5b15'),
               'romans': ('#591c70', '#7b3695'),
               # 以赛亚灰绿 LCh (48→60, 25→30, 145°)：与全部既有色（含三张合列卡片色）最小 ΔE 17.2，网格里最远的一档
               'isaiah': ('#567b59', '#6d9c71'),
               # 约伯记深绯 LCh (31→43, 49, 0°)：与旧约区各卡片、各合列色、加尔文酒红、马太亨利金、Hux 蓝、缺字红、历代解经墨绿、
               # 卡里尔灰玫最小 ΔE 23.4；绿一档 18.3 与赫奇森绿同族，弃用。
               'job': ('#8a1a4b', '#ac3d67')}

PICK_PAGE = '''---
layout: default
title: {cn} · 历代解经
description: 「历代解经」{cn}条目：{names}，选择进入。
---
{{%- comment -%}} 由 scripts/build_commentaries_index.py 生成（PICK_BOOKS），勿手改。 {{%- endcomment -%}}
{{% include commentary-pick.html book="{bid}" %}}
'''

# 单篇论文（没有逐章页面）：has_content 认不出来，在这里登记 {作者: {书卷: 入口}}。
# 不进对比抽屉（compare_sources 只收有章节的目录）。
# 单篇专书：目录名不是书卷名，归到某卷名下（2026-11-17 用户令收欧文、曼顿、布里奇斯论单篇诗篇）。
# 对比抽屉只在它讲的那一篇出现（目录名末尾的数字），点开是该书目录页——整本书讲一篇，没有逐章对应
# （2026-11-19 用户问「第 130 篇为什么没有约翰欧文」后接入）。
MONOGRAPHS = {('owen', 'psalm130'): 'psalms', ('manton', 'psalm119'): 'psalms', ('bridges', 'psalm119'): 'psalms',
              ('knox', 'psalm6'): 'psalms', ('hildersham', 'psalm51'): 'psalms', ('reynolds', 'psalm110'): 'psalms', ('cowper', 'psalm119'): 'psalms', ('smith', 'psalm51'): 'psalms', ('smith', 'psalm90'): 'psalms', ('taylor', 'psalm32'): 'psalms', ('smith', 'psalm1'): 'psalms', ('gouge', 'psalm116'): 'psalms', ('pierson', 'psalm27'): 'psalms', ('pierson', 'psalm84'): 'psalms', ('pierson', 'psalm85'): 'psalms', ('pierson', 'psalm87'): 'psalms'}
# 同一作者在同一卷书下有几本单篇专书时（史密斯：诗篇 51、90 篇），逐本出条目，书名按目录查此表；
# 只有一本的照旧用 BOOK_TITLES[(作者, 书卷)]。
MONO_TITLES = {('pierson', 'psalm27'): ('大卫在患难中的得胜（诗篇 27 篇）', "Davids Triumph over Distresse"),
               ('pierson', 'psalm84'): ('大卫心中的渴慕（诗篇 84 篇）', "David's Heart's Desire"),
               ('pierson', 'psalm85'): ('教会在苦难中的操练（诗篇 85 篇）', "The Church's Exercise under Affliction"),
               ('pierson', 'psalm87'): ('教会的大宪章（诗篇 87 篇）', 'The Great Charter of the Church'),
               ('smith', 'psalm1'): ('大卫的有福之人（诗篇 1 篇）', 'Dauids Blessed Man'),
               ('smith', 'psalm51'): ('大卫的悔改（诗篇 51 篇）', 'Dauids Repentance'),
               ('smith', 'psalm90'): ('摩西的祷告（诗篇 90 篇）', 'Moses his Prayer')}
# 专书主目录的语种与该作者别的书不同时在此注明（布里奇斯箴言主目录是中译，诗篇 119 只有英文）
MONOGRAPH_LANG = {('bridges', 'psalm119'): 'en'}
# 选择页上补列被 EXCLUDED_AUTHORS 排除的作者的专书（加尔文整体不进历代解经，单列一本）：
# {书卷: [(作者, 入口, 中文书名, 英文书名)]}，排在该卷选择页卡片末尾。
# 2026-11-20 用户令诗篇选择页加加尔文《诗篇 119 篇讲章》，链到该书首页。
PICK_EXTRA = {'psalms': [('calvin', '/calvin/psalm119-sermons/', '诗篇 119 篇讲章',
                          'Two and Twenty Sermons upon the Hundredth and Nineteenth Psalm')]}
ESSAY_ENTRIES = {'vos': {'psalms': '/vos/psalter/zh/'}}   # 入口一律指中文版（用户 2026-11-11）
# 交界斜度：顶边比底边右移 2×DUO_SLANT 个百分点。原先 20 个百分点，三家时最左一带底边太窄放不下作者名，收到 8。
DUO_SLANT = 4


def duo_geometry(n, colors):
    """n 家 → (seams, bands)。第 i 道交界（i=1..n-1）在渐变上的位置 t=i/n，经过卡片中线上的 (100t%, 50%)，
    顶边 x = 100t+DUO_SLANT %，底边 x = 100t−DUO_SLANT %。混色：左边一家亮端与右边一家暗端逐通道均值压暗 40%，
    模拟颜料减色混合。colors = [(c0, c1), …]。"""
    seams = []
    for i in range(1, n):
        t = i / n
        a, b = colors[i - 1][1], colors[i][0]
        mix = '#' + ''.join(f'{round((int(a[k:k + 2], 16) + int(b[k:k + 2], 16)) / 2 * .6):02x}' for k in (1, 3, 5))
        seams.append(dict(t=round(t, 4), top=round(100 * t + DUO_SLANT, 2), bot=round(100 * t - DUO_SLANT, 2),
                          mix=mix))
    edges = [dict(top=0, bot=0)] + seams + [dict(top=100, bot=100)]
    bands = []
    for k in range(n):
        l, r = edges[k], edges[k + 1]
        clip = f'polygon({l["top"]}% 0, {r["top"]}% 0, {r["bot"]}% 100%, {l["bot"]}% 100%)'
        bands.append(dict(clip=clip, label=round((l['bot'] + r['bot']) / 2, 2)))
    return seams, bands

# 逐卷书名（同一注释家的不同分册书名不同时用）。取各卷扉页的实际书名。
BOOK_TITLES = {
    ('manton', 'psalms'):      ('诗篇 119 篇讲章',
                                'One Hundred and Ninety Sermons on the Hundred and Nineteenth Psalm'),
    ('bridges', 'psalms'):     ('诗篇 119 篇讲解',
                                'An Exposition of Psalm CXIX'),
    ('bridges', 'ecclesiastes'): ('传道书释义',
                                'An Exposition of the Book of Ecclesiastes'),
    ('hildersham', 'psalms'):  ('诗篇 51 篇讲义 152 讲',
                                'CLII Lectures upon Psalme LI'),
    ('caryl', 'job'):          ('约伯记讲解',
                                'An Exposition with Practical Observations upon the Book of Job'),
    ('greenhill', 'ezekiel'):  ('以西结书释义',
                                'An Exposition of the Prophet Ezekiel, with Useful Observations thereupon'),
    ('burroughs', 'hosea'):    ('何西阿书讲解',
                                'An Exposition of the Prophesie of Hosea'),
    ('reynolds', 'psalms'): ('诗篇 110 篇释义',
                                'An Explication of the Hundreth and Tenth Psalme'),
    ('cowper', 'psalms'): ('锡安学子的圣字母表',
                                'A Holy Alphabet for Sion\'s Scholars'),
    ('smith', 'psalms'): ('大卫的悔改',
                                'Dauids Repentance'),
    ('taylor', 'psalms'): ('大卫的学问（诗篇 32 篇注释）',
                                'Dauids Learning, or The Way to True Happinesse'),
    ('gouge', 'psalms'): ('圣徒的祭：诗篇 116 篇注释',
                                'The Saints\' Sacrifice: A Commentarie on the CXVI. Psalme'),
    ('pierson', 'psalms'): ('大卫在患难中的得胜（诗篇 27 篇）',
                                'Davids Triumph over Distresse'),
    ('knox', 'psalms'):        ('诗篇第 6 篇讲解',
                                'A Fort for the Afflicted, in an Exposition upon the Sixth Psalm'),
    ('owen', 'psalms'):        ('诗篇 130 篇实践讲解',
                                'A Practical Exposition upon Psalm CXXX'),
    ('bonar', 'psalms'):       ('诗篇中的基督与教会',
                                'Christ and His Church in the Book of Psalms'),
    ('haldane', 'romans'):     ('罗马书释义',
                                'Exposition of the Epistle to the Romans'),
    ('hodge', 'romans'):       ('罗马书注释',
                                'Commentary on the Epistle to the Romans'),
    ('hodge', '1corinthians'): ('哥林多前书注释',
                                'An Exposition of the First Epistle to the Corinthians'),
    ('hodge', '2corinthians'): ('哥林多后书注释',
                                'An Exposition of the Second Epistle to the Corinthians'),
    ('hodge', 'ephesians'):    ('以弗所书注释',
                                'An Exposition of Ephesians'),
    ('spurgeon', 'matthew'):   ('马太福音注释',
                                'The Gospel of the Kingdom'),
    ('spurgeon', 'psalms'):    ('大卫的宝库',
                                'The Treasury of David'),
    ('durham', 'revelation'):  ('启示录注释',
                                'A Commentary upon the Book of the Revelation'),
    ('durham', 'songofsolomon'): ('雅歌之钥',
                                  'Clavis Cantici, or An Exposition of the Song of Solomon'),
    ('vos', 'psalms'):         ('诗篇的末世论',
                                'Eschatology of the Psalter'),
    ('alexander', 'psalms'):   ('诗篇注释',
                                'The Psalms Translated and Explained'),
    ('alexander', 'isaiah'):   ('以赛亚书注释',
                                'The Earlier and Later Prophecies of Isaiah'),
    ('alexander', 'matthew'):  ('马太福音释义',
                                'The Gospel according to Matthew Explained'),
    ('alexander', 'acts'):     ('使徒行传注释',
                                'The Acts of the Apostles Explained'),
    ('johnstone', 'philippians'): ('腓立比书讲疏',
                                  'Lectures Exegetical and Practical on the '
                                  'Epistle of Paul to the Philippians'),
    ('perkins', 'galatians'):  ('加拉太书注释',
                                'A Commentarie or Exposition vpon the Fiue First '
                                'Chapters of the Epistle to the Galatians'),
    ('hutcheson', 'job'):      ('约伯记释义',
                                'An Exposition of the Book of Job'),
    ('hutcheson', 'john'):     ('约翰福音注释',
                                'An Exposition of the Gospel of Jesus Christ '
                                'according to John'),
    ('leighton', '1peter'):    ('彼得前书实用注释',
                                'A Practical Commentary upon the First Epistle '
                                'General of St. Peter'),
    ('adams', '2peter'):       ('彼得后书注释',
                                'A Commentary or, Exposition vpon the Diuine Second Epistle '
                                'Generall, written by the Blessed Apostle St. Peter'),
    ('rollock', '1thessalonians'): ('帖撒罗尼迦前书讲章',
                                    'Lectures vpon the First Epistle of Paul to the Thessalonians'),
    ('rollock', '2thessalonians'): ('帖撒罗尼迦后书讲章',
                                    'Lectures vpon the Second Epistle of the Apostle Paul to the Thessalonians'),
    ('jenkyn', 'jude'):        ('犹大书讲解',
                                'An Exposition of the Epistle of Jude'),
    ('candlish', '1john'):     ('约翰一书讲解',
                                'The First Epistle of John, Expounded in a Series of Lectures'),
    ('fairbairn', '1timothy'): ('提摩太前书注释',
                                'The Pastoral Epistles: The Greek Text and Translation, with Introduction, '
                                'Expository Notes, and Dissertations'),
    ('fairbairn', 'titus'):    ('提多书注释',
                                'The Pastoral Epistles: The Greek Text and Translation, with Introduction, '
                                'Expository Notes, and Dissertations'),
    ('fairbairn', '2timothy'): ('提摩太后书注释',
                                'The Pastoral Epistles: The Greek Text and Translation, with Introduction, '
                                'Expository Notes, and Dissertations'),
    ('taylor', 'titus'):       ('提多书注释',
                                'A Commentarie vpon the Epistle of S. Paul written to Titus'),
    ('attersoll', 'philemon'): ('腓利门书注释',
                                'A Commentarie vpon the Epistle of Saint Paule to Philemon'),
    ('dickson', 'matthew'):    ('马太福音简释',
                                'A Brief Exposition of the Evangel of Jesus Christ according to Matthew'),
    ('foote', 'luke'):         ('路加福音讲义',
                                'Lectures on the Gospel according to Luke'),
    ('jones', '2john'):        ('约翰二书简释',
                                'A Compendious Explication of the Second Epistle of Saint Iohn'),
    ('jones', '3john'):        ('约翰三书简释',
                                'A Compendious Explication of the Third Epistle of Saint Iohn'),
    ('petter', 'mark'):        ('马可福音注释',
                                'A Learned, Pious, and Practical Commentary upon the Gospel according to St. Mark'),
    ('manton', 'james'):       ('雅各书注释',
                                'A Practical Commentary, or an Exposition with Notes '
                                'on the Epistle of James'),
}



# ── 对比注释数据源（供 _includes/compare-commentary.html 用）──────────
# 「点击章顶空白 → 弹出对照其他注释」这个功能原先是每个 layout 各写一份
# （calvin-en 的隐形热区版、calvin-chapter 与 mhenry-chapter 的按钮版），
# 新增一位注释家就得再抄一遍。现改为：这里按**实际发布的目录**扫出所有
# 可对照的源，写进 _data/compare_sources.yml，layout 只需 include 一次。
#
# 为什么不用 books[].links：那份只收 5 个入口（加尔文与马太亨利覆盖全 66 卷、
# 被 EXCLUDED_AUTHORS 排除在「历代解经」版面之外），对比功能恰恰最需要它们。
#
# 分卷书（jeremiah-1 / jeremiah-2、psalms-1 / psalms-2）按**章号区间**分别
# 记一条，区间由目录里实际的 <N>.md 推出——否则第 30 章会去找 jeremiah-1。
COMPARE_ACCENT = {
    'calvin': '#800000', 'mhenry': '#C9922A', 'owen': '#1f5a4b',
    'bridges': '#96613F', 'hodge': '#1f3a5f', 'manton': '#5b2f4a',
    'davenant': '#556b2f', 'alexander': '#7d2f2f', 'spurgeon': '#4a3b22', 'durham': '#674c8e',
    'johnstone': '#106ab2', 'perkins': '#9b2d5f', 'hutcheson': '#2f8f46', 'leighton': '#2d2d99',
    'adams': '#66666c', 'rollock': '#786000', 'jenkyn': '#cd5f37',
    'candlish': '#b07080', 'fairbairn': '#bc65ac', 'taylor': '#6f77e0',
    'hall': '#769019', 'barlow': '#2b9b8a', 'attersoll': '#8e8cbd', 'dickson': '#8b2499',
    'petter': '#38a622', 'foote': '#d14457', 'jones': '#9c9066', 'haldane': '#9b6899',
    'bonar': '#d2776f', 'knox': '#16697d', 'hildersham': '#85327a', 'reynolds': '#34794f', 'cowper': '#a49746', 'smith': '#3aa0af', 'gouge': '#592b82', 'pierson': '#354aa0', 'caryl': '#986d62', 'greenhill': '#935d1a', 'burroughs': '#546c60',
}
COMPARE_LABEL = {
    'calvin': '加尔文注释', 'mhenry': '马太亨利注释', 'owen': '约翰欧文注释',
    'bridges': '毕列志注释', 'hodge': '贺智注释', 'manton': '曼顿注释',
    'davenant': '达文南特注释', 'alexander': '亚历山大注释',
    'spurgeon': '司布真注释', 'durham': '达拉谟注释', 'johnstone': '约翰斯通讲疏',
    'perkins': '珀金斯注释', 'hutcheson': '赫奇森注释', 'leighton': '雷登注释',
    'adams': '亚当斯注释', 'rollock': '罗洛克讲章', 'jenkyn': '詹金讲解',
    'candlish': '坎德利什讲解', 'fairbairn': '费尔贝恩注释', 'taylor': '泰勒注释',
    'hall': '霍尔注释', 'barlow': '巴洛讲解', 'attersoll': '阿特索尔注释', 'dickson': '迪克森简释',
    'petter': '佩特注释', 'foote': '福特讲义', 'jones': '琼斯简释', 'haldane': '霍尔丹释义',
    'bonar': '博纳尔讲论', 'knox': '诺克斯讲解', 'hildersham': '希尔德沙姆讲义', 'reynolds': '雷诺兹释义', 'cowper': '考珀注释', 'smith': '史密斯讲解', 'gouge': '古治注释', 'pierson': '皮尔森讲解', 'caryl': '卡里尔讲解', 'greenhill': '格林希尔释义', 'burroughs': '巴罗夫讲解',
}


def _chapter_set(d: Path):
    """目录里 <N>.md / <N>/ 的章号集合。"""
    return {int(m.group(1)) for p in d.iterdir() if (m := re.fullmatch(r'(\d{1,3})(?:\.md)?', p.name))} if d.is_dir() else set()


def _chapter_range(d: Path):
    """目录里 <N>.md / <N>/ 的章号区间。取不到返回 None。"""
    ns = []
    for p in d.iterdir():
        m = re.fullmatch(r'(\d{1,3})(?:\.md)?', p.name)
        if m:
            ns.append(int(m.group(1)))
    return (min(ns), max(ns)) if ns else None


# 各家的「原生语种」：加尔文 / 马太亨利 / 毕列志的主目录是中译，
# 欧文与贺智的主目录是英文原著（中译在子路径里）。
PRIMARY_LANG = {'calvin': 'zh', 'mhenry': 'zh', 'bridges': 'zh', 'haldane': 'en',
                'owen': 'en', 'hodge': 'en', 'manton': 'en', 'davenant': 'en',
                'alexander': 'en', 'spurgeon': 'en', 'durham': 'en',
                'johnstone': 'en', 'perkins': 'en', 'hutcheson': 'en', 'leighton': 'en',
                'adams': 'en', 'rollock': 'en', 'jenkyn': 'en',
                'candlish': 'en', 'fairbairn': 'en', 'taylor': 'en',
                'hall': 'en', 'barlow': 'en', 'attersoll': 'en', 'dickson': 'en', 'petter': 'en',
                'foote': 'en', 'jones': 'en', 'bonar': 'en', 'knox': 'en', 'hildersham': 'en', 'reynolds': 'en', 'cowper': 'en', 'smith': 'en', 'gouge': 'en', 'pierson': 'en', 'caryl': 'en', 'greenhill': 'en', 'burroughs': 'en'}


# 某卷主目录的语种与该作者的 PRIMARY_LANG 不同时在此注明（毕列志箴言是中译，传道书只有英文）
BOOK_LANG = {('bridges', 'ecclesiastes'): 'en'}


def _lang_variants(aid, d: Path, name: str):
    """一个书卷目录 → [(lang, url_tpl, (lo, hi) | None)]

    中译放哪儿三家各不相同，必须逐一识别，不能只认一种：
      calvin/mhenry  主目录即中译，英文另开 `<book>-en/`
      hodge          `/hodge/1corinthians/zh/<ch>/`      ← 书卷级 zh
      owen           `/owen/hebrews/<ch>/zh/`            ← 章级 zh
    只认章级那一种时，贺智中译整批取不到，中文页会去对比英文原著。

    占位符用 __CH__ 而非 {ch}：Liquid 的 replace: 参数里出现 `}` 会与 `}}`
    终止符冲突，整站构建报 Liquid syntax error（实测）。
    """
    dirn = AUTHORS[aid]['dir']
    if name.endswith('-en'):
        return [('en', f'/{dirn}/{name}/__CH__/', _chapter_range(d))]
    out = [(BOOK_LANG.get((aid, name), PRIMARY_LANG.get(aid, 'zh')), f'/{dirn}/{name}/__CH__/',
            _chapter_range(d))]
    if out[0][0] != 'zh':
        # 书卷级（贺智）判据必须是「zh/ 里**真的有章节**」，不能只看目录在不在：
        # 章级布局的书也可能有个 <book>/zh/ 目录，里面只放一张书卷级中文索引页
        # （曼顿就是这样，为了让「历代解经」入口落到中文版）。只看目录存在
        # 就会把它误判成书卷级，生成 /manton/james/zh/1/ 这种不存在的地址，
        # 对比抽屉点过去直接 404（踩过）。
        if (d / 'zh').is_dir() and _chapter_range(d / 'zh'):   # 书卷级（贺智）
            out.append(('zh', f'/{dirn}/{name}/zh/__CH__/',
                        _chapter_range(d / 'zh')))
        else:                                          # 章级（欧文）
            ns = [int(x.name) for x in d.iterdir()
                  if x.name.isdigit() and (x / 'zh').is_dir()]
            if ns:
                out.append(('zh', f'/{dirn}/{name}/__CH__/zh/',
                            (min(ns), max(ns))))
    return out


def build_compare_sources() -> str:
    """→ _data/compare_sources.yml 的内容。

    每条带 `lang`：**对照必须同语种**（用户 2026-09-04 指定）——中文页只列
    中译，英文页只列英文原著。跨语种要看同一注释的另一语种，走页面自己的
    「English → / 中文版 →」切换，不进这个对照抽屉。
    """
    from collections import defaultdict
    out = defaultdict(list)
    for aid, meta in AUTHORS.items():
        if aid in NO_COMPARE:
            continue
        base = ROOT / meta['dir']
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            if not d.is_dir() or d.name.endswith('-index') or not has_content(d):
                continue
            name = d.name
            if (aid, name) in MONOGRAPHS:
                ch = int(re.search(r'(\d+)$', name).group(1))
                variants = [(MONOGRAPH_LANG.get((aid, name), PRIMARY_LANG.get(aid, 'zh')), f'/{meta["dir"]}/{name}/')]
                if variants[0][0] != 'zh' and (d / 'zh' / 'index.html').exists():
                    variants.append(('zh', f'/{meta["dir"]}/{name}/zh/'))
                for lang, tpl in variants:
                    e = {'key': aid + ('-en' if lang == 'en' else ''), 'author': aid, 'lang': lang,
                         'label': COMPARE_LABEL.get(aid, aid) + ('（英文版）' if lang == 'en' else ''),
                         'url_tpl': tpl, 'accent': COMPARE_ACCENT.get(aid, '#555')}
                    if lang == 'en':
                        e['label_en'] = AUTHORS[aid]['en']
                    e['ch_from'] = e['ch_to'] = ch
                    out[MONOGRAPHS[(aid, name)]].append(e)
                continue
            core = name[:-3] if name.endswith('-en') else name
            if core.startswith('harmony'):
                continue
            m = re.match(r'^(.+)-(\d+)$', core)
            book = m.group(1) if m else core
            for lang, tpl, rng in _lang_variants(aid, d, name):
                key = aid + ('-en' if lang == 'en' else '')
                label = COMPARE_LABEL.get(aid, aid) + ('（英文版）' if lang == 'en' else '')
                e = {'key': key, 'author': aid, 'lang': lang, 'label': label,
                     'url_tpl': tpl, 'accent': COMPARE_ACCENT.get(aid, '#555')}
                if lang == 'en':
                    # 英文页的对照抽屉显示英文名（用户 2026-11-17：英文版界面按钮全是中文）
                    e['label_en'] = AUTHORS[aid]['en']
                if rng:
                    e['ch_from'], e['ch_to'] = rng
                    # 已译章不连续（司布真诗篇逐篇推进：1、2、3、23）时另给清单，抽屉只在这些章出现，
                    # 不然区间内未译的章点过去 404
                    if tpl.endswith('/__CH__/'):
                        got = _chapter_set(ROOT / tpl.split('__CH__')[0].strip('/'))
                        if got and len(got) != rng[1] - rng[0] + 1:
                            e['chs'] = sorted(got)
                out[book].append(e)
    lines = ['# 由 scripts/build_commentaries_index.py 生成，勿手改。',
             '# 对比注释的可选源：书卷 → 各注释家的章节 URL 模板（__CH__ 为章号占位）。',
             '# lang 决定它出现在中文页还是英文页——对照只在同语种之间进行。',
             '# 新增注释家：改脚本里的 AUTHORS / COMPARE_LABEL / COMPARE_ACCENT',
             '# 与 PRIMARY_LANG 后重跑，所有 layout 的对比功能会自动带上它。',
             '', 'sources:']
    for book in sorted(out):
        srcs = out[book]
        # 「有几家可对照」按语种各算各的：某卷只有一家中译时，中文页不该
        # 因为英文侧凑够两家就冒出一个空抽屉。
        keep = [e for e in srcs
                if sum(1 for x in srcs if x['lang'] == e['lang']) >= 2]
        if not keep:
            continue
        lines.append(f'  {book}:')
        for e in keep:
            rng = (f", ch_from: {e['ch_from']}, ch_to: {e['ch_to']}"
                   if 'ch_from' in e else '')
            if 'chs' in e:
                rng += ', chs: [' + ', '.join(map(str, e['chs'])) + ']'
            lines.append(f'    - {{key: {e["key"]}, author: {e["author"]}, '
                         f'lang: {e["lang"]}, '
                         f'label: {yaml_escape(e["label"])}, '
                         + (f'label_en: {yaml_escape(e["label_en"])}, ' if 'label_en' in e else '') +
                         f'url_tpl: {yaml_escape(e["url_tpl"])}, '
                         f'accent: {yaml_escape(e["accent"])}{rng}}}')
    return '\n'.join(lines) + '\n'

def theme_color(aid: str) -> tuple:
    return AUTHOR_COLORS.get(aid) or ('#2d4a3a', '#3f6a54')
# 和合本 66 卷：(目录 id, 中文名, 新旧约, 英文名)
# 英文名显示在卡片上（照加尔文主页的做法：中文名下缀一行英文）
BOOKS = [
    ('genesis','创世记','ot','Genesis'), ('exodus','出埃及记','ot','Exodus'), ('leviticus','利未记','ot','Leviticus'),
    ('numbers','民数记','ot','Numbers'), ('deuteronomy','申命记','ot','Deuteronomy'), ('joshua','约书亚记','ot','Joshua'),
    ('judges','士师记','ot','Judges'), ('ruth','路得记','ot','Ruth'), ('1samuel','撒母耳记上','ot','1 Samuel'),
    ('2samuel','撒母耳记下','ot','2 Samuel'), ('1kings','列王纪上','ot','1 Kings'), ('2kings','列王纪下','ot','2 Kings'),
    ('1chronicles','历代志上','ot','1 Chronicles'), ('2chronicles','历代志下','ot','2 Chronicles'), ('ezra','以斯拉记','ot','Ezra'),
    ('nehemiah','尼希米记','ot','Nehemiah'), ('esther','以斯帖记','ot','Esther'), ('job','约伯记','ot','Job'),
    ('psalms','诗篇','ot','Psalms'), ('proverbs','箴言','ot','Proverbs'), ('ecclesiastes','传道书','ot','Ecclesiastes'),
    ('songofsolomon','雅歌','ot','Song of Solomon'), ('isaiah','以赛亚书','ot','Isaiah'), ('jeremiah','耶利米书','ot','Jeremiah'),
    ('lamentations','耶利米哀歌','ot','Lamentations'), ('ezekiel','以西结书','ot','Ezekiel'), ('daniel','但以理书','ot','Daniel'),
    ('hosea','何西阿书','ot','Hosea'), ('joel','约珥书','ot','Joel'), ('amos','阿摩司书','ot','Amos'),
    ('obadiah','俄巴底亚书','ot','Obadiah'), ('jonah','约拿书','ot','Jonah'), ('micah','弥迦书','ot','Micah'),
    ('nahum','那鸿书','ot','Nahum'), ('habakkuk','哈巴谷书','ot','Habakkuk'), ('zephaniah','西番雅书','ot','Zephaniah'),
    ('haggai','哈该书','ot','Haggai'), ('zechariah','撒迦利亚书','ot','Zechariah'), ('malachi','玛拉基书','ot','Malachi'),
    ('matthew','马太福音','nt','Matthew'), ('mark','马可福音','nt','Mark'), ('luke','路加福音','nt','Luke'),
    ('john','约翰福音','nt','John'), ('acts','使徒行传','nt','Acts'), ('romans','罗马书','nt','Romans'),
    ('1corinthians','哥林多前书','nt','1 Corinthians'), ('2corinthians','哥林多后书','nt','2 Corinthians'),
    ('galatians','加拉太书','nt','Galatians'), ('ephesians','以弗所书','nt','Ephesians'), ('philippians','腓立比书','nt','Philippians'),
    ('colossians','歌罗西书','nt','Colossians'), ('1thessalonians','帖撒罗尼迦前书','nt','1 Thessalonians'),
    ('2thessalonians','帖撒罗尼迦后书','nt','2 Thessalonians'), ('1timothy','提摩太前书','nt','1 Timothy'),
    ('2timothy','提摩太后书','nt','2 Timothy'), ('titus','提多书','nt','Titus'), ('philemon','腓利门书','nt','Philemon'),
    ('hebrews','希伯来书','nt','Hebrews'), ('james','雅各书','nt','James'), ('1peter','彼得前书','nt','1 Peter'),
    ('2peter','彼得后书','nt','2 Peter'), ('1john','约翰一书','nt','1 John'), ('2john','约翰二书','nt','2 John'),
    ('3john','约翰三书','nt','3 John'), ('jude','犹大书','nt','Jude'), ('revelation','启示录','nt','Revelation'),
]

# 加尔文有两套合参，都不按单卷成书，所以相关书卷名下的加尔文入口一律指向
# 各自的合参索引页，由那里再进具体章节：
#   共观福音合参 → 马太／马可／路加
#   摩西五经合参 → 出／利／民／申（创世记他另有单独注释，不在此列）
# 英文书名照各自 AGES 版实际所题：共观那套带 Calvin，五经那套不带。
# ── 分卷 ────────────────────────────────────────────────────
# 加尔文有几部书拆成多册。以前只链到卷一、标一句「（全二卷）」，等于把卷二
# 藏了起来——用户要求逐卷罗列并写明各卷多少章。
#
# 下面每一项 = (目录, 中文卷名, 英文卷名, 首章, 末章)。
# 中文名取各册 index.html 的 book_name，英文名取对应 *-en 的 book_name
# （AGES 版实际书名，如 "Calvin on Psalms (Vol. 1)"），章号范围由目录下的
# N.md 实际编号统计，全部是查出来的，不要凭印象填。
#
# 注意两类分卷的章号含义不同：
#   诗篇/以赛亚/耶利米 —— N.md 就是该卷书的篇/章号，所以卷二从 79 / 38 / 24 起；
# 合参（共观福音、摩西五经合参）**不在此表**：它们的册是按合参体例编的，
# 与被注释书卷不对应，入口一律落在合参索引页，由那页按经文检索。
VOLUMES = {
    'psalms': [('psalms-1',  '诗篇注释（卷一）', 'Calvin on Psalms (Vol. 1)',  1,  78),
               ('psalms-2',  '诗篇注释（卷二）', 'Calvin on Psalms (Vol. 2)', 79, 150)],
    'isaiah': [('isaiah-1',  '以赛亚书注释（卷一）', 'Calvin on Isaiah (Vol. 1)',  1, 37),
               ('isaiah-2',  '以赛亚书注释（卷二）', 'Calvin on Isaiah (Vol. 2)', 38, 66)],
    'jeremiah': [('jeremiah-1', '耶利米书注释（卷一）', 'Calvin on Jeremiah (Vol. 1)',  1, 23),
                 ('jeremiah-2', '耶利米书注释（卷二）', 'Calvin on Jeremiah (Vol. 2)', 24, 52)],
}

# 合参覆盖的书卷 → (入口路径, 中文书名, 英文书名)
# 中文名取站内既有写法，勿另造：
#   calvin/harmony-index/index.html      title: 共观福音注释
#   calvin/harmony-law-index/index.html  title: 摩西五经合参
HARMONY_MAP = {
    'matthew':     ('/calvin/harmony-index/',     '共观福音注释', 'Calvin on the Harmony of the Evangelists'),
    'mark':        ('/calvin/harmony-index/',     '共观福音注释', 'Calvin on the Harmony of the Evangelists'),
    'luke':        ('/calvin/harmony-index/',     '共观福音注释', 'Calvin on the Harmony of the Evangelists'),
    'exodus':      ('/calvin/harmony-law-index/', '摩西五经合参', 'Harmony of the Law'),
    'leviticus':   ('/calvin/harmony-law-index/', '摩西五经合参', 'Harmony of the Law'),
    'numbers':     ('/calvin/harmony-law-index/', '摩西五经合参', 'Harmony of the Law'),
    'deuteronomy': ('/calvin/harmony-law-index/', '摩西五经合参', 'Harmony of the Law'),
}

# 合参组已无内容——两套合参都并进了对应书卷
HARMONY = []

SKIP = re.compile(r'-en$|-index$')

# 各卷章数：读 mhenry/<book>/index.html 的 front matter。
# 曾用 _data/calvin_books.yml，但那份表只覆盖加尔文注过的卷，且分卷写成
# isaiah-1/2、合参写成 harmony-law-N，66 卷里有 28 卷取不到（箴言就是其一）。
# 马太亨利 66 卷齐全、id 与本表一一对应，是站内唯一现成的全表。
def _load_chapters():
    out = {}
    base = ROOT / 'mhenry'
    if not base.is_dir():
        return out
    for idx in base.glob('*/index.html'):
        m = re.search(r'^chapters:\s*(\d+)', idx.read_text(encoding='utf-8'), re.M)
        if m:
            out[idx.parent.name] = int(m.group(1))
    return out

CHAPTERS = _load_chapters()


AUTHOR_OF = {meta['dir']: aid for aid, meta in AUTHORS.items()}


def has_content(d: Path) -> bool:
    """目录里得有实际章节，光有 index.html 的空壳不算。

    两种章节组织都要认：
      calvin / mhenry / bridges → 每章一个 .md（1.md、preface.md）
      owen                      → 每章一个子目录（owen/hebrews/1/）
    只认 .md 的话欧文会被判成空目录、整卷漏掉。
    """
    if not d.is_dir():
        return False
    if (AUTHOR_OF.get(d.parent.name), d.name) in MONOGRAPHS:   # 单篇专书按段并页，页名不是数字（欧文诗 130：psalm.md、v4-1.md…）
        return any(d.glob('*.md'))
    if any(p.stem.isdigit() or p.stem == 'preface' for p in d.glob('*.md')):
        return True
    return any(p.is_dir() and (p.name.isdigit() or p.name == 'preface')
               for p in d.iterdir())


def entry_path(author_id: str, dirname: str) -> str:
    """书卷入口路径。**有书卷级中文版就指中文**——历代解经是中文读者的入口，
    落在英文页上等于让人先自己找一次「中文版」按钮（用户 2026-09-02 指定）。
    中文页顶部本来就有「English →」，回英文一步可达。

    只认书卷级 `<book>/zh/index.html`。欧文是章级 `<ch>/zh/`（整卷没有中文
    索引页），这里不会误指过去。"""
    d = AUTHORS[author_id]['dir']
    zi = ROOT / d / dirname / 'zh' / 'index.html'
    # 贺智以弗所书的 zh/index.html 只是跳回书首页的 meta refresh 空壳（中文版就在书首页），
    # 指过去要多跳一次，按跳转壳处理。
    if zi.exists() and 'http-equiv="refresh"' not in zi.read_text(encoding='utf-8'):
        return f'/{d}/{dirname}/zh/'
    return f'/{d}/{dirname}/'


def chapter_url_tpl(author_id: str, dirname: str, path: str) -> str:
    """章节 URL 模板，`__CH__` 为章号占位。供 _includes/compare-commentary.html 用。

    三家的形态不一样，不能简单拼 path + 章号：
      calvin / hodge / mhenry  书卷级 zh → `/calvin/romans/{ch}/`
      owen                     **章级** zh → `/owen/hebrews/{ch}/zh/`
                               （整卷没有中文索引页，zh 在章号之后）
    判据：存在 `<book>/1/zh/` 就是章级 zh。
    """
    d = AUTHORS[author_id]['dir']
    book = ROOT / d / dirname
    if (book / '1' / 'zh').is_dir():
        return f'/{d}/{dirname}/__CH__/zh/'
    return path.rstrip('/') + '/__CH__/'


def scan(author_id: str) -> dict:
    """返回 {book_id: (入口路径, 册数)}。分卷聚合到第一册，册数用来标「全二卷」。"""
    base = ROOT / AUTHORS[author_id]['dir']
    if not base.is_dir():
        return {}
    if author_id in ESSAY_ENTRIES:
        return {b: (path, 1) for b, path in ESSAY_ENTRIES[author_id].items()
                if (ROOT / path.strip('/')).is_dir()}
    found = {}
    for d in sorted(base.iterdir()):
        if not d.is_dir() or SKIP.search(d.name) or not has_content(d):
            continue
        mono = MONOGRAPHS.get((author_id, d.name))
        # 分卷：isaiah-1 / psalms-2 → 归到 isaiah / psalms，取序号最小的那册
        m = re.match(r'^(.+)-(\d+)$', d.name)
        if mono:
            book, vol = mono, 0
        elif m and not d.name.startswith('harmony'):
            book, vol = m.group(1), int(m.group(2))
        else:
            book, vol = d.name, 0
        if book.startswith('harmony'):
            continue
        prev = found.get(book)
        n = (prev[2] if prev else 0) + 1
        if prev is None or vol < prev[0]:
            found[book] = (vol, entry_path(author_id, d.name), n)
        else:
            found[book] = (prev[0], prev[1], n)
    return {k: (v[1], v[2]) for k, v in found.items()}


def yaml_escape(s: str) -> str:
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def main():
    by_author = {a: scan(a) for a in AUTHORS}

    lines = ['# 由 scripts/build_commentaries_index.py 生成，勿手改。',
             '# 新增注释家改脚本里的 AUTHORS，新增书卷改 BOOKS，然后重跑。',
             '', 'authors:']
    for aid, a in AUTHORS.items():
        n = len(by_author[aid])
        lines += [f'  - id: {aid}',
                  f'    name: {yaml_escape(a["name"])}',
                  f'    short: {yaml_escape(a["short"])}',
                  f'    en: {yaml_escape(a["en"])}',
                  f'    years: {yaml_escape(a["years"])}',
                  # 原书名要输出到 yml：扉页那块「本页收录」按各家真实书名列一次，
                  # 索引行里就只出现注释家的名字，不必把同一个书名重复 116 遍。
                  f'    work_cn: {yaml_escape(a["work_cn"])}',
                  f'    work_en: {yaml_escape(a["work_en"])}',
                  f'    no_bio: {"true" if aid in NO_BIO else "false"}',
                  f'    books: {n}']
    lines += ['', 'books:']
    total_links = 0
    for bid, cn, testament, en in BOOKS:
        entries = [(aid, by_author[aid][bid][0], by_author[aid][bid][1])
                   for aid in AUTHORS
                   if bid in by_author[aid] and aid not in EXCLUDED_AUTHORS]
        if bid in LEAD_AUTHOR:
            entries.sort(key=lambda e: e[0] != LEAD_AUTHOR[bid])
        duo = DUO_BOOKS.get(bid)
        if duo:
            if not all(any(e[0] == a for e in entries) for a in duo):
                raise SystemExit(f'DUO_BOOKS {bid}: {duo} 不全在本卷条目里')
            entries.sort(key=lambda e: duo.index(e[0]) if e[0] in duo else len(duo))
        pick = PICK_BOOKS.get(bid)
        if pick:
            if not all(any(e[0] == a for e in entries) for a in pick):
                raise SystemExit(f'PICK_BOOKS {bid}: {pick} 不全在本卷条目里')
            entries.sort(key=lambda e: pick.index(e[0]) if e[0] in pick else len(pick))
        # 合参覆盖的书卷：加尔文没有分卷注释，补一条指向对应的合参索引页。
        # 放在最前，与其他卷「加尔文在先」的次序一致。
        if bid in HARMONY_MAP and 'calvin' not in EXCLUDED_AUTHORS:
            entries.insert(0, ('calvin', HARMONY_MAP[bid][0], 1))
        # 分卷逐册罗列：把加尔文那一条展开成 N 条，各带章数。
        # 以前只链到卷一、标一句「（全二卷）」，等于把卷二藏起来了。
        expanded = []
        for _aid, _path, _n in entries:
            monos = sorted((nm for (a, nm), b in MONOGRAPHS.items() if a == _aid and b == bid
                            and has_content(ROOT / AUTHORS[_aid]['dir'] / nm)),
                           key=lambda nm: int(re.search(r'(\d+)$', nm).group(1)))
            if _aid != 'calvin' and len(monos) > 1:     # 一位作者同卷几本专书：逐本出条目
                for nm in monos:
                    t_cn, t_en = MONO_TITLES[(_aid, nm)]
                    expanded.append((_aid, entry_path(_aid, nm), t_cn, t_en, None))
            elif _aid != 'calvin':
                expanded.append((_aid, _path, None, None, None))
            elif bid in VOLUMES:
                unit = '篇' if bid == 'psalms' else '章'
                for d, vcn, ven, lo, hi in VOLUMES[bid]:
                    expanded.append((_aid, f'/calvin/{d}/', vcn, ven,
                                     f'第 {lo}–{hi} {unit} · 共 {hi - lo + 1} {unit}'))
            elif bid in HARMONY_MAP:
                # 合参**不逐册罗列**：太可路／出利民申的入口一律落在合参索引页，
                # 由那一页按经文检索。合参各册是按合参体例编的，册与被注释书卷
                # 不对应（卷一未必就是马太前十章），列出来反而添乱。
                expanded.append((_aid, _path, HARMONY_MAP[bid][1], HARMONY_MAP[bid][2], None))
            else:
                expanded.append((_aid, _path, None, None, None))
        for _aid, _path, _cn, _en in (PICK_EXTRA.get(bid, []) if pick else []):
            expanded.append((_aid, _path, _cn, _en, None))
        entries = expanded
        # 不再 `if not entries: continue`——66 卷全部输出，没有条目的在版面上
        # 画成虚线框。少输出的话页面就得自己再拼一份书卷全表，两处容易不同步。
        total_links += len(entries)
        lines += [f'  - id: {bid}',
                  f'    name: {yaml_escape(cn)}',
                  f'    en: {yaml_escape(en)}',
                  f'    testament: {testament}',
                  f'    chapters: {CHAPTERS.get(bid, 0)}']
        if duo:
            seams, bands = duo_geometry(len(duo), [theme_color(a) for a in duo])
            lines += ['    duo: true', f'    duo_n: {len(duo)}', '    duo_seams:']
            lines += [f'      - {{t: {x["t"]}, top: {x["top"]}, bot: {x["bot"]}, mix: {yaml_escape(x["mix"])}}}'
                      for x in seams]
            lines += ['    duo_bands:']
            lines += [f'      - {{clip: {yaml_escape(x["clip"])}, label: {x["label"]}}}' for x in bands]
        if pick:
            pc0, pc1 = PICK_COLORS[bid]
            lines += ['    pick: true', f'    pick_n: {len(pick)}',
                      f'    pick_c0: {yaml_escape(pc0)}', f'    pick_c1: {yaml_escape(pc1)}']
        lines.append('    links:')
        for aid, path, ov_cn, ov_en, note in entries:
            # 中英书名都**按卷**生成，一一对应。曾经中文一律输出各家的总书名
            # （「加尔文圣经注释」），于是马可福音那一条中文写总名、英文写
            # Calvin on the Harmony of the Evangelists，两边对不上，且 41 卷
            # 中文完全相同，等于没有信息——被用户指出。
            #
            # 各家著作形态不同，命名方式因此也不同，不要强行统一：
            #   加尔文   逐卷独立成书 → 用该卷书名「创世记注释」；合参覆盖的
            #            四卷（太可路／出利民申）用合参书名，与英文一致
            #   马太亨利 全本圣经一部通注 → 「马太亨利圣经注释·马可福音」，
            #            点明是总注中的哪一卷，英文仍是那部书的真实书名
            #   欧文/毕列志 本就只注一卷，站内标题已经具体，照用
            if ov_cn:                    # 分卷／合参各册，书名已在 VOLUMES 里查定
                t_cn, t_en = ov_cn, ov_en
            elif aid == 'calvin':
                t_cn, t_en = cn + '注释', 'Calvin on ' + en
            elif aid == 'mhenry':
                t_cn = AUTHORS[aid]['work_cn'] + '·' + cn
                t_en = AUTHORS[aid]['work_en']
            elif (aid, bid) in BOOK_TITLES:
                t_cn, t_en = BOOK_TITLES[(aid, bid)]
            else:
                t_cn, t_en = AUTHORS[aid]['work_cn'], AUTHORS[aid]['work_en']
            note_f = f', note: {yaml_escape(note)}' if note else ''
            c0, c1 = theme_color(aid)
            _dir = path.strip('/').split('/')[1] if path.count('/') > 2 else bid
            tpl = chapter_url_tpl(aid, _dir, path)
            lines.append(f'      - {{author: {aid}, path: {yaml_escape(path)}, '
                         f'url_tpl: {yaml_escape(tpl)}, '
                         f'title_cn: {yaml_escape(t_cn)}, title_en: {yaml_escape(t_en)}'
                         f', c0: {yaml_escape(c0)}, c1: {yaml_escape(c1)}'
                         f'{note_f}}}')
    lines += ['', 'harmony:']
    for aid, dirname, cn in HARMONY:
        d = ROOT / AUTHORS[aid]['dir'] / dirname
        if not has_content(d):
            continue
        total_links += 1
        path = '/' + AUTHORS[aid]['dir'] + '/' + dirname + '/'
        lines += [f'  - name: {yaml_escape(cn)}',
                  f'    author: {aid}',
                  f'    title_cn: {yaml_escape(AUTHORS[aid]["work_cn"])}',
                  f'    path: {yaml_escape(path)}']

    out = ROOT / '_data' / 'commentaries.yml'
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    # 合列书卷的选择页入口
    for bid, aids in PICK_BOOKS.items():
        cn = next(c for b, c, _, _ in BOOKS if b == bid)
        names = '、'.join(AUTHORS[a]['name'] for a in aids + tuple(e[0] for e in PICK_EXTRA.get(bid, [])))
        pp = ROOT / 'commentaries' / bid / 'index.html'
        pp.parent.mkdir(parents=True, exist_ok=True)
        pp.write_text(PICK_PAGE.format(cn=cn, names=names, bid=bid), encoding='utf-8')

    # 对比注释数据源（见 build_compare_sources 上方说明）
    cs = ROOT / '_data' / 'compare_sources.yml'
    cs_text = build_compare_sources()
    cs.write_text(cs_text, encoding='utf-8')
    print(f'✓ {cs.relative_to(ROOT)}  '
          f'（{cs_text.count(chr(10) + "  ") - cs_text.count(chr(10) + "    ")} 卷可对照，'
          f'{cs_text.count(chr(10) + "    - ")} 个源）')
    covered = sum(1 for bid, _, _, _ in BOOKS if any(bid in by_author[a] for a in AUTHORS))
    print(f'✓ {out.relative_to(ROOT)}')
    for aid in AUTHORS:
        print(f'    {AUTHORS[aid]["name"]:<12} {len(by_author[aid]):>2} 卷')
    print(f'    覆盖 {covered}/66 卷，共 {total_links} 个入口')


if __name__ == '__main__':
    main()
