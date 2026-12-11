---
layout: mhenry-preface
book_id: 1thessalonians
book_name: 帖撒罗尼迦前书
header-img: nt-hero-1thessalonians-preface.jpg
date: 2026-05-20 10:38
---

<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Klee+One:wght@400;600&family=Ma+Shan+Zheng&display=swap" media="print" onload="this.media='all'">
<style>

/* ── 1thessalonians 水晶透明风 ──────────────────────────── */

/* 容器：冷蓝晶体渐变 */
#mhenry-col {
    background: linear-gradient(160deg,
        #D6F1F8 0%, #C8E7EF 30%,
        #D8F1F8 60%, #CCE8F0 100%) !important;
    min-height: 100vh;
    padding-bottom: 40px !important;
}

/* 全局文字色 */
#mhenry-col { color: #0D272E; }

/* 顶部导航栏：玻璃面板 */
.mh-nav-bar {
    background: rgba(255,255,255,0.30) !important;
    backdrop-filter: blur(10px) !important;
    -webkit-backdrop-filter: blur(10px) !important;
    border-bottom: 1px solid rgba(255,255,255,0.60) !important;
    border-radius: 0 !important;
    margin-bottom: 0 !important;
    padding-top: 10px !important;
    padding-bottom: 10px !important;
}
.mh-nav-bar a {
    color: #0D4150 !important;
    font-size: 13px;
    text-decoration: none;
}
.mh-nav-bar a:hover { text-decoration: underline; }

/* 章节标题 */
#mhenry-col > h2 {
    padding: 36px 20px 10px;
    margin: 0;
    font-size: 1.55em;
    font-weight: 800;
    color: #0D272E;
    letter-spacing: 0.16em;
    text-align: center;
    background: transparent;
    border-bottom: none;
    text-shadow:
        0 1px 0 rgba(255,255,255,0.95),
        0 2px 12px rgba(80,198,230,0.25);
}
#mhenry-col > h2::after {
    content: '◆';
    display: block;
    font-size: 0.38em;
    color: rgba(80,190,220,0.45);
    margin: 12px auto 0;
    letter-spacing: 0;
    text-shadow: 0 0 10px rgba(100,221,255,0.55);
}

/* 章节综述：水晶玻璃卡 */
.mh-overview {
    margin: 2px 0 32px;
    padding: 24px 20px;
    background: rgba(255,255,255,0.22) !important;
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border: 1px solid rgba(255,255,255,0.72) !important;
    border-top: none !important;
    border-radius: 0 0 18px 18px !important;
    box-shadow:
        inset 1px 0 0 rgba(255,255,255,0.80),
        inset -1px 0 0 rgba(100,178,200,0.12),
        inset 0 -1px 0 rgba(100,178,200,0.15),
        0 12px 40px rgba(30,132,160,0.12);
    color: #1A596A !important;
    line-height: 2;
    font-family: "Ma Shan Zheng", "STKaiti", "KaiTi", "楷体", cursive !important;
    font-size: 0.96em;
    text-align: justify;
    letter-spacing: 0.02em;
}
#mhenry-col .mh-overview::before {
    content: '◆  本章综述  ◆' !important;
    display: block !important;
    color: rgba(40,150,180,0.55) !important;
    font-size: 10px !important;
    letter-spacing: 0.35em;
    font-weight: 700;
    margin-bottom: 14px;
}

/* 日期标题：flex 两侧水晶分隔线 */
.mh-date-heading {
    display: flex !important;
    align-items: center;
    gap: 14px;
    margin: 44px 0 16px;
    padding: 6px 0;
    background: rgba(255,255,255,0.22) !important;
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    color: #0A323D !important;
    font-size: 0.9em;
    font-weight: 800;
    letter-spacing: 0.12em;
    line-height: 1.4;
    white-space: nowrap;
    text-shadow: 0 1px 0 rgba(255,255,255,0.7);
}
.mh-date-heading::before,
.mh-date-heading::after {
    content: '';
    flex: 1;
    height: 1px;
    background: linear-gradient(to right,
        rgba(100,194,220,0.3) 0%,
        rgba(255,255,255,0.9) 100%);
}
.mh-date-heading::after {
    background: linear-gradient(to left,
        rgba(100,194,220,0.3) 0%,
        rgba(255,255,255,0.9) 100%);
}

/* 经节卡片：水晶棱面效果 */
.mh-unit {
    margin: 0 0 24px;
    border: 1px solid rgba(255,255,255,0.72);
    border-top: 2px solid rgba(120,226,255,0.55);
    border-radius: 16px;
    box-shadow:
        inset 1px 1px 0 rgba(255,255,255,0.90),
        inset -1px -1px 0 rgba(100,178,200,0.12),
        0 10px 36px rgba(30,132,160,0.13),
        0 2px 8px rgba(30,132,160,0.07);
    overflow: clip;
    backdrop-filter: blur(2px);
    -webkit-backdrop-filter: blur(2px);
}

/* 经文块：水晶透明 */
.mh-unit > .mh-verse {
    padding: 18px 20px;
    padding-right: calc(5% + 22px);
    background: rgba(255,255,255,0.22) !important;
    backdrop-filter: blur(6px);
    -webkit-backdrop-filter: blur(6px);
    border-left: none !important;
    border-bottom: 1px solid rgba(255,255,255,0.45);
    border-radius: 0;
    line-height: 2.1;
    color: #1B5A6B;
    font-size: 1.05em;
    font-family: "LXGW WenKai", "STKaiti", "KaiTi", "楷体", serif !important;
    font-weight: 400;
    letter-spacing: 0.05em;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.55);
}

/* 注释块：磨砂水晶 */
.mh-unit-body {
    padding: 22px 0 20px !important;
    background: rgba(255,255,255,0.28);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    line-height: 2.05;
    color: #0D272E;
    font-size: 0.97em;
    font-family: "Klee One", "STKaiti", "KaiTi", "楷体", serif !important;
    border-radius: 0 0 15px 15px;
    border-left: none !important;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.60);
}
.mh-unit-body > p {
    margin: 0 0 0.9em;
    text-align: justify;
    text-indent: 2em;
    font-size: 0.96em;
    letter-spacing: 0.02em;
}
.mh-unit-body > p:last-child { margin-bottom: 0; }
.mh-unit-body > p b,
.mh-unit-body > p strong {
    color: #0D4150;
    font-weight: 700;
}
.mh-unit-body .mh-l1 > p,
.mh-unit-body .mh-l2 > p,
.mh-unit-body .mh-l3 > p { text-indent: 0; }

/* I. II. 大纲（一级） */
#mhenry-col .mh-l1 {
    margin: 26px 0 12px;
    padding: 12px 0;
    background: rgba(255,255,255,0.18) !important;
    border: none !important;
    border-left: 3px solid rgba(80,205,240,0.55) !important;
    border-radius: 0 12px 12px 0 !important;
    border-bottom: none !important;
    line-height: 1.95;
    text-align: justify;
    letter-spacing: 0.02em;
}
#mhenry-col .mh-l1 > .mh-label {
    background: rgba(30,163,200,0.20) !important;
    backdrop-filter: blur(8px) !important;
    color: #0D4150 !important;
    font-weight: 800 !important;
    font-size: 0.88em !important;
    padding: 1px 11px !important;
    border-radius: 20px !important;
    border: 1px solid rgba(120,226,255,0.55) !important;
    margin-right: 8px !important;
    box-shadow: 0 1px 6px rgba(30,132,160,0.12) !important;
    vertical-align: middle;
}

/* 1. 2. 3. 次级（二级） */
#mhenry-col .mh-l2 {
    margin: 10px 0 6px 0;
    padding: 8px 0;
    background: rgba(255,255,255,0.14) !important;
    border: none !important;
    border-left: 2px solid rgba(120,226,255,0.40) !important;
    border-radius: 0 8px 8px 0 !important;
    line-height: 1.95;
    text-align: justify;
    letter-spacing: 0.02em;
}
#mhenry-col .mh-l2 > .mh-label {
    color: #1A6A80 !important;
    font-weight: 700 !important;
    margin-right: 6px;
}

/* （1）（2）三级 */
#mhenry-col .mh-l3 {
    margin: 6px 0 4px 0;
    padding: 4px 0;
    border: none !important;
    border-left: 1px dashed rgba(100,210,240,0.40) !important;
    line-height: 1.9;
    text-align: justify;
}
#mhenry-col .mh-l3 > .mh-label {
    color: #2A7A90 !important;
    font-weight: 600;
    margin-right: 4px;
}

/* 展开按钮 */
#mhenry-col .mh-expand-tab,
#mhenry-col .mh-unit > .mh-verse .mh-expand-tab {
    background: rgba(30,163,200,0.85) !important;
    backdrop-filter: blur(8px);
    border-left: 1px solid rgba(255,255,255,0.30) !important;
    color: #E8FAFF !important;
}
#mhenry-col .mh-expand-tab:hover {
    background: rgba(30,163,200,0.95) !important;
}
#mhenry-col .mh-unit.mh-expanded .mh-expand-tab {
    background: rgba(20,145,180,0.30) !important;
}

/* 脚注 */
.mhenry-footnotes {
    background: rgba(255,255,255,0.25);
    backdrop-filter: blur(12px);
    border-radius: 12px;
    padding: 14px 16px;
    border: 1px solid rgba(255,255,255,0.50);
    color: #1A596A;
}

/* ── 顶部导航：水晶蓝主题 ── */
.font-size-ctrl {
    border: 1px solid rgba(100,210,240,0.60) !important;
    border-radius: 8px !important;
}
.font-size-ctrl button {
    background: rgba(255,255,255,0.40) !important;
    border-right: 1px solid rgba(100,210,240,0.40) !important;
    color: #0D4150 !important;
}
.font-size-ctrl button:hover {
    background: rgba(30,163,200,0.30) !important;
    color: #E8FAFF !important;
}
button[onclick="toggleCalvinCompare()"] {
    background: rgba(255,255,255,0.35) !important;
    border: 1px solid rgba(100,210,240,0.60) !important;
    color: #0D4150 !important;
    border-radius: 8px !important;
}
button[onclick="toggleCalvinCompare()"]:hover {
    background: rgba(30,163,200,0.30) !important;
}

/* ── TTS 朗读栏：水晶蓝主题 ── */
.tts-bar {
    background: rgba(200,243,255,0.20) !important;
    border: 1px solid rgba(180,239,255,0.45) !important;
    border-radius: 10px !important;
    backdrop-filter: blur(8px) !important;
    -webkit-backdrop-filter: blur(8px) !important;
}
.tts-btn {
    background: rgba(30,163,200,0.40) !important;
    color: #E8FAFF !important;
    border-radius: 6px !important;
}
.tts-btn:hover { background: rgba(30,163,200,0.60) !important; }
.tts-speed { color: #1A596A !important; }
.tts-speed input[type="range"] { accent-color: #4ABAD9 !important; }
.tts-progress { background: rgba(180,239,255,0.35) !important; }
.tts-progress-fill { background: rgba(30,163,200,0.55) !important; }
.tts-highlight { background: rgba(30,163,200,0.14) !important; }

/* ── 页脚：水晶蓝主题 ── */
.mh-footer hr {
    border-color: rgba(100,210,240,0.35) !important;
    border-top: 1px solid rgba(100,210,240,0.35) !important;
    margin-top: 0;
}
.mh-footer > div:first-child {
    color: rgba(60,185,220,0.55) !important;
    text-shadow: 0 0 12px rgba(80,217,255,0.40);
}
.mh-footer a[href$="/1thessalonians/"] {
    background: rgba(30,163,200,0.30) !important;
    border: 1px solid rgba(180,239,255,0.60) !important;
    color: #E8FAFF !important;
    border-radius: 8px !important;
    box-shadow:
        inset 1px 1px 0 rgba(255,255,255,0.50),
        0 2px 10px rgba(30,132,160,0.20) !important;
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    transition: background 0.15s;
}
.mh-footer a[href$="/1thessalonians/"]:hover {
    background: rgba(30,163,200,0.50) !important;
}
.mh-footer a:not([href$="/1thessalonians/"]) {
    background: rgba(255,255,255,0.35) !important;
    border: 1px solid rgba(180,239,255,0.70) !important;
    color: #0D4150 !important;
    border-radius: 8px !important;
    box-shadow:
        inset 1px 1px 0 rgba(255,255,255,0.80),
        0 2px 8px rgba(30,132,160,0.12) !important;
    backdrop-filter: blur(6px);
    -webkit-backdrop-filter: blur(6px);
    transition: background 0.15s, box-shadow 0.15s;
}
.mh-footer a:not([href$="/1thessalonians/"]):hover {
    background: rgba(255,255,255,0.55) !important;
    box-shadow:
        inset 1px 1px 0 rgba(255,255,255,0.90),
        0 4px 14px rgba(30,132,160,0.18) !important;
}
.mh-footer p {
    color: rgba(40,150,180,0.60) !important;
}
.mh-footer > div:last-child {
    border-top: 1px dashed rgba(100,210,240,0.30) !important;
}
</style>

<div class="preface-wrap">

<div class="preface-emblem">✠</div>

<div class="preface-title-block">
  <div class="preface-label">书信简介</div>
  <div class="preface-book-name">帖撒罗尼迦前书</div>
  <div class="preface-sub">马太亨利注释 · 书卷导言</div>
</div>

<div class="preface-divider"><span>◇</span></div>

<div class="preface-body">
<p><strong>帖撒罗尼迦从前乃是马其顿之首府</strong>，如今称为萨罗尼卡（Salonichi），是黎凡特地区人口最多、贸易最兴盛之城之一。<strong>保罗使徒本欲进入亚洲各省——狭义之亚洲——却被拦阻</strong>，<strong>又以异常之法被指引前往马其顿传福音</strong>（使徒行传 16:9、10），<strong>就顺从神之呼召，从特罗亚往撒摩特喇，又到尼亚坡里，再到腓立比</strong>——在那里他的服事大有果效，<strong>却遭遇苦待，与他同行同劳的西拉一同被下入监牢</strong>；后来奇妙地得释，他们安慰那里的弟兄，就离开。</p>

<p><strong>他们经过暗妃波里与亚波罗尼亚，来到帖撒罗尼迦</strong>——使徒在此栽起一所教会，其中有一些相信的犹太人与许多归正的外邦人（使徒行传 17:1-4）。<strong>但因不信之犹太人与市中匪类煽动、城中起了骚乱</strong>，<strong>保罗与西拉为其安全，趁夜被送到庇哩亚</strong>；后来保罗被带至雅典，把西拉与提摩太留在后，却传令要他们尽快到他那里。他们来时，提摩太又被差回帖撒罗尼迦，去查问他们之光景、又坚固他们的信心（帖撒罗尼迦前书 3:2）。他在保罗仍住雅典时回到保罗那里，又与西拉一同被差再去看马其顿各教会。</p>

<p>因此，<strong>保罗被独留于雅典</strong>（帖撒罗尼迦前书 3:1），<strong>又从那里往哥林多去，在那里住了一年半</strong>；在此期间，西拉与提摩太从马其顿回到他那里（使徒行传 18:5）。<strong>那时他就写此书信给帖撒罗尼迦之基督之教会</strong>。<strong>此书信虽在正典中排在此使徒其他书信之后，却被认作保罗一切书信中最早之一封</strong>，<strong>约写于主后 51 年</strong>。</p>

<p><strong>本书信之主要目的乃是</strong>：<strong>使徒对他所传福音在他们中所得之好成果表达感谢</strong>，<strong>又坚固他们的信心，并劝他们过圣洁之生活</strong>。</p>
</div>

<div class="preface-closing">
  ✠  &ensp; ◇  &ensp; ✠
  <span class="preface-closing-verse">「要常常喜乐，不住地祷告，凡事谢恩。」</span>
  <span class="preface-closing-verse-ref">— 帖撒罗尼迦前书 5:16-18 —</span>
</div>

</div>
