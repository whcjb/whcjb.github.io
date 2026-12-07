#!/usr/bin/env python3
"""css/greenhill-han.css：格林希尔中文段落页的汉字合成字族「GH Han」。

    python3 scripts/greenhill_han_font.py

英文页是 IM Fell 一套铅字的正体＋斜体；中文页照此配两副印刷字：
- 正体 → 朱雀仿宋（1920 年代聚珍仿宋铅字的复刻，OFL）
- 斜体 → 文鼎 PL 中楷 UKai CN（文鼎 1999 年公开的印刷楷体，Arphic Public License）
两款都取中文网字计划 / xiao-xue-seng 的按字切片版（jsDelivr，按 unicode-range 只下用到的片）。
把两份 result.css 的 @font-face 改名成同一字族、分别标 font-style normal / italic，切片地址改成 jsDelivr 绝对地址。
layout 里 font-family 写 "IM Fell English", "GH Han", …：英文哪里是斜体，中文哪里就自动用楷体，斜体里的正体回仿宋。
朱雀仿宋缺「祂」等 12 字，正体处由 layout 字族链里下一个的霞鹜新致宋补；文鼎楷体覆盖正文全部用字。
"""
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'css' / 'greenhill-han.css'
FAMILY = 'GH Han'
SRC = [('normal', 'https://cdn.jsdelivr.net/npm/@chinese-fonts/zqfs@3.0.0/dist/ZhuqueFangsong-Regular/'),
       ('italic', 'https://cdn.jsdelivr.net/npm/@xiao-xue-seng/ar-pl-ukai@2.0.0/cn/')]


def faces(style, base):
    css = urllib.request.urlopen(base + 'result.css', timeout=60).read().decode('utf-8')
    out = []
    for f in re.findall(r'@font-face\s*\{[^}]*\}', css):
        f = re.sub(r'font-family:\s*"[^"]*"', f'font-family:"{FAMILY}"', f)
        f = re.sub(r'src:\s*local\("[^"]*"\),\s*', 'src:', f)                 # 不认本机同名字体，各处一致
        f = re.sub(r'url\("\./([^"]+)"\)', lambda m: f'url("{base}{m[1]}")', f)
        f = re.sub(r'font-style:\s*\w+', f'font-style:{style}', f) if 'font-style' in f else f.replace('{', '{font-style:' + style + ';', 1)
        out.append(f)
    if not out:
        raise SystemExit(f'{base} 没有 @font-face')
    return out


# 中文标点：文鼎楷体按台湾习惯排在字格正中，朱雀仿宋在左下；斜体处的标点也取朱雀仿宋，全页标点位置一致。
# 同字族里 unicode-range 重叠时后声明的先用，所以这批排在楷体之后。
PUNCT = set(range(0x3000, 0x3040)) | set(range(0xFF01, 0xFF66)) | {0x2014, 0x2026}


def ranges(f):
    m = re.search(r'unicode-range:([^;}]*)', f)
    cps = set()
    for part in m[1].split(','):
        part = part.strip().upper().replace('U+', '')
        a, _, b = part.partition('-')
        cps.update(range(int(a, 16), int(b or a, 16) + 1))
    return cps


def fmt(cps):
    cps, out, i = sorted(cps), [], 0
    while i < len(cps):
        j = i
        while j + 1 < len(cps) and cps[j + 1] == cps[j] + 1:
            j += 1
        out.append(f'U+{cps[i]:X}' + (f'-{cps[j]:X}' if j > i else ''))
        i = j + 1
    return ','.join(out)


def main():
    parts = [f'/* 由 scripts/greenhill_han_font.py 生成，勿手改。「{FAMILY}」正体＝朱雀仿宋，斜体＝文鼎 PL 中楷 UKai CN（中文标点仍取朱雀仿宋）。 */']
    for style, base in SRC:
        fs = faces(style, base)
        parts.append(f'/* {style}: {base} · {len(fs)} 片 */')
        parts += fs
    punct = []
    for f in faces('italic', SRC[0][1]):
        hit = ranges(f) & PUNCT
        if hit:
            punct.append(re.sub(r'unicode-range:[^;}]*', 'unicode-range:' + fmt(hit), f))
    parts.append(f'/* italic 的中文标点：朱雀仿宋 · {len(punct)} 片 */')
    parts += punct
    OUT.write_text('\n'.join(parts) + '\n', encoding='utf-8')
    print(f'{OUT.relative_to(ROOT)}：{sum(p.startswith("@font-face") for p in parts)} 个 @font-face')


if __name__ == '__main__':
    main()
