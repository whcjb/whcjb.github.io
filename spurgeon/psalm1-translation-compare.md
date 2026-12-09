---
layout: page
title: 诗篇第一篇：人工译本与机器译稿对照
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
