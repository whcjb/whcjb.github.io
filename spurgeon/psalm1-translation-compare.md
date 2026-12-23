---
layout: page
title: 诗篇第一、二篇：人工译本与机器译稿对照
date: 2026-12-09 14:01
---

就诗篇第一篇来看，**机器译稿比人工译本更准确**。人工译本有十几处误译，其中好几处把原意译反了。机器译稿在这些地方基本都译对了。不过人工译本也有机器译稿做不到的长处，下面分开说。

对照范围：人工译本扫描件第 11–29 页（诗篇第一篇全部，含释经、解说与隽语、讲章提示、参考书）；英文原文 `spurgeon_raw/psalms/src/archive/ps001.html`；机器译稿 `spurgeon_raw/psalms/zh_chapters/1.md`。

## 人工译本的误译（都已对过英文原文）

| 原文 | 人工译本 | 问题 | 机器译稿 |
|---|---|---|---|
| those who **quietly continue in their morality**, and neglect their God（第 4 节释经） | 暗中**道德鬆弛**、輕忽他的神之輩 | **意思反了**。原意是"守着道德却撇下神"的体面人，所以下一句才说"公然犯罪的人更不堪设想" | 安安静静守着自己的道德、却把神撇在一边的人 ✓ |
| **O for grace** to be thus separate from sinners. | 他乃是為要蒙恩，於是遠離罪人 | 原文是祈愿"愿我们得恩典这样分别"，被译成了陈述句，因果也反了 | 哦，愿我们得着恩典，也这样与罪人分别！✓ |
| a curse wrapped up in **the wicked man's mercies** | 咒詛是以**惡人的憐憫**為包裝 | mercies 在这里指恶人领受的恩惠，不是恶人的怜悯 | 恶人所得的恩惠里裹着咒诅 ✓ |
| when **sleep forsakes his eyelids** | 夜更交替之際，**剛睜開眼皮** | 原意是"睡不着的时候"，不是"刚醒" | 睡意离开他眼皮的时候 ✓ |
| poor, **bereaved**, and persecuted | 貧窮困苦、遭受**剝奪**壓迫 | bereaved 是丧亲 | 贫穷、丧亲、受逼迫 ✓ |
| Baker：he will **maintain a godly man against all comers**, to be the only Jason… | 不管別人如何，**他都要繼續作一個敬虔的人** | 原意是先知向一切挑战者断言"唯有敬虔人能得福"，不是说先知自己要继续做敬虔人 | 他要与一切来者相争，坚称唯有敬虔人能得福气 ✓ |
| Luther：to shine in the **external** show of works above all others（源文本误排作 eternal） | **終其一生**都炫耀自己的行為 | 照字面的 eternal 去译，于是出了"终其一生" | 在善行的外表上光彩胜过众人 ✓ |
| Adams：He that hopes for the inheritance, **will make much of the conveyance**. | 就有許多產權讓渡的**手續要處理** | 原意是盼望产业的人自然看重地契，比喻看重圣经 | 自然会看重那份地契 ✓ |
| Ahab will quarrel with **Micaiah** | 埋怨先知**亞該雅** | 人名错了，应为米该雅 | 米该雅 ✓ |
| The **Irish air** will sooner brook a toad, or a snake… | 意译作"清新的空氣"，译注说"愛爾蘭在十七世紀指蘇格蘭高地" | 译注有误。这里用的是"爱尔兰没有蛇"的典故 | 照字面译出，典故保留 ✓ |
| Trapp：they did but beat the bush, God hath here **put the bird into our hand** | 旁敲側擊……直搗黃龍，使我們滿載而歸 | 原文的意象丢了 | 拍打树丛，惊鸟而已……把那鸟儿直接放在我们手中 ✓ |
| what ill-treatment is given to this **angel from heaven** | 忽略善待這**天賜厚禮** | 比喻丢了 | 这位从天上来的使者 ✓ |

此外还有几处译得松，例如：
- known to the wicked themselves **by its putridness** 译成"只有惡人自己飽受其腥臭之苦"。
- Luther 的 to speak unto the people 译成"神也能透過他向眾人說話"，多加了"神"。
- 讲章提示里的 approving（嘉许的知道）译成"經過觀察和試驗的認識"。

## 人工译本做得更好的地方

1. **ungodly 的译名**。司布真在第 4 节专门强调："注意这里用的是 ungodly，它在第 1 节的递进里是最轻的一级。"人工译本把 ungodly、sinners、scornful 依次分作"不敬虔之人 / 罪人 / 亵慢人"，这个论证能读通。机器译稿跟着和合本用"恶人"，中文读者读到"恶人……在罪人当中还算是最不招人厌恶的"会觉得别扭。这是机器译稿在本篇最实在的缺陷。
2. **附加材料**。人工译本每节并排列出和合本和钦定本译文，补了不少经文出处（如创 42:36、王上 22:48），还有译注（金羊毛、埃涅阿斯等）。机器译稿没有这些。
3. 有几处措辞更顺，比如"如假包換的咒詛博士"。

## 机器译稿的小毛病

- he finds **no rest** in the atheist's scoffings 译成"叫他坐立不安"，意思偏了一点。
- a **rich sign** of inward grace 译成"确据"，语气说重了。
- 风格不统一：个别引文（如 Baker 论反面诫命那条）用了半文言，"盖若只说……今用此否定之辞"，和全篇语体不一致。
- 格式残留：比如 `*第*1*节*` 这种星号拆开的写法，以及"第 3 节"和"第3节"空格不统一。

## 结论

论对原文的忠实，机器译稿明显更准。人工译本的错，多半出在英文长句和古英语习语的理解上：祈愿句、mercies、conveyance、maintain against all comers 这些都看错了。机器译稿基本没有这类理解错误。它的主要问题是 ungodly 跟着和合本译成"恶人"，削弱了司布真在第 1、4 节的递进论证。

如果要改机器译稿，最值得做的一件事是：在释经和注解正文里，把 ungodly 和 wicked 分开译（比如 ungodly 用"不敬虔之人"），经文引文仍保留和合本。要不要我查一下这个问题在全书各篇里出现得有多普遍？

---

结论和第一篇一样：**诗篇第二篇也是机器译稿更准确**，而且差距比第一篇更大。

人工译本第二篇（扫描件第 31–54 页，从标题一直到参考书）共查出约 **30 处**理解错误或漏译。在这些地方，机器译稿都译对了。机器译稿本身没有译反或看错原文的地方，只有十来处措辞偏差和小添加。每一条都对过英文原文。其中最关键的几条，我又亲自核了英文原句和机器译文，确认无误。

## 人工译本：典型的误译

| 英文原文 | 人工译本 | 问题 | 机器译稿 |
|---|---|---|---|
| potters' vessels, easily dashed into **shivers**（第 8 节释经） | 易碎的瓦器……**嚇得渾身發抖** | shivers 是碎片，不是发抖 | 一摔就碎 ✓ |
| **So Jesus hath but to ask and have.** | **主耶穌應許我們**，只要求，就必得著 | 主语反了：原意是耶稣向父求就得着 | 耶稣只要求，就必得着 ✓ |
| Trapp：he will **have his pennyworths of them** | 祂都會**以他們為不值一文** | 原意是神必向他们讨还，译反了 | 他必要在他们身上讨足所欠 ✓ |
| Pitcairn：surely it was **that** which above everything else would preserve the mind of David calm | 保守大衛心平靜的**肯定是天上的事** | 原意是"正是这件事" | 必定也正是这件事 ✓ |
| Donne：feasts in his **lents** | 在祂的**豆莢**中遇見盛宴 | lents 是大斋期，被认成了扁豆 | 在他的禁食节期中寻得筵席 ✓ |
| Adams：judge of God's works until the **fifth act** | 直到**第五個行動** | 这是戏剧"第五幕"的比喻 | 非到第五幕 ✓ |
| Pitcairn：the great **antichristian** confederacy | **反對基督徒**的大聯盟 | 应为"敌基督的" | 敌基督的大联盟 ✓ |
| Dyer：**Well may he be** our King | **願祂為**我們的君王 | 原意是"理所当然"，被译成祈愿 | 理所当然 ✓ |
| Lowth：the two **senses** | 兩個……**感受** | 应为字面义和属灵义"两层意思" | 两层意思 ✓ |

同类错误还有一批，不一一列出：
- **词义看错**：gathering impudence（"越发大胆"）被译成"聚在一起"；cross（"挫败"）被译成"跨越"；untold（"说不尽"）被译成"未说明"；husks（外壳）被译成"豆荚"；merit（功劳）被译成"优点"；countenance（"赏脸扶持"）被译成"相貌堂堂"。
- **漏译**：irreverently、salvation 两个词漏了；一整段讲 KJV 斜体字的说明也删了。
- **改动或插入**：一处出处被擅自改掉；第 7 节后插入了一段亚当斯的故事，标了"編按"。

## 人工译本做得更好的地方

- **第 10 节 "Be wise"**：人工译本作"當有智慧"，和下文一路讲 wise 的论证接得上。机器译稿跟和合本译成"应当省悟"，前后脱节。这和第一篇 ungodly 被译成"恶人"是同一类问题，也是机器译稿在第二篇唯一实质性的缺点。
- **第 5 节的 "Yet"**：人工译本注明"和合本没有译出"，点出了司布真立论的根据。
- **出处**：人工译本改正了原书的两处出处错误。一处是 Donne 引的雅歌，应为 8:1；另一处是 Acts 4:25，原书说成保罗的话，人工译本改了说法，但没有标明是译者改的。机器译稿照抄了原书。
- **附加材料**：每节有和合本和钦定本对照，引诗都注了出处，还补了经文出处和编按。

## 机器译稿的小毛病

- 加了原文没有的话：spiritual David 后面加了"就是基督"；Zioners 加了"守望锡安的人"。
- 措辞小问题：four stanzas 译成"四章"，应为"段"；有一条引文用了半文言。
- 雅歌引文用的是 8:1 的文字，出处却还标着 7:1。
- `*第*1*节*` 这种星号拆开的格式残留依旧存在。

## 两篇合起来看

人工译本的错，集中在对英文长句、古英语和典故的理解上。第一篇查出约 12 处，第二篇约 30 处，其中有好几处把意思译反了。机器译稿在理解原文上基本没有错。它的系统性问题只有一个：跟着和合本用词（"恶人"、"省悟"），把司布真用 KJV 字眼展开的论证削弱了。

这份第二篇的对照，要不要也照上次那样写成 md 页面提交？
