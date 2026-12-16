#!/usr/bin/env python3
"""贺智以弗所书英文页：经文段里 KJV 补字（原书排斜体）的位置表。

AGES 本把整节经文都排成斜体，分不出补字；1856 印本照 KJV 惯例只把补字排斜体（Grace *be* to you … and *from* the Lord，
pdf 27 影像印证）。补字取自 eBible 的 KJV USFM（foote_raw/luke/src/kjv/79-EPHeng-kjv2006.usfm 的 \\add…\\add*），
写 _data/hodge_eph_kjv_add.json：{章: {节: [[前一词, 补字], …]}}，前一词（小写、只留字母）用来在 AGES 经文里定位，
节首的补字前一词为空。_includes/hodge-print.html 并经文段时按此把补字包成 <i class="hp-add">；AGES 经文与 KJV
字句不同、找不到前一词的就不标。md 不动。

用法：python3 scripts/hodge_eph_kjv_add.py
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'foote_raw/luke/src/kjv/79-EPHeng-kjv2006.usfm'
OUT = ROOT / '_data/hodge_eph_kjv_add.json'


def main():
    t = SRC.read_text()
    t = re.sub(r'\\w\s+([^|\\]*?)\|[^\\]*?\\w\*', r'\1', t)      # \w word|strong="…"\w* → word
    res, ch = {}, None
    for line in t.splitlines():
        m = re.match(r'\\c\s+(\d+)', line)
        if m:
            ch = m.group(1); res[ch] = {}
            continue
        m = re.match(r'\\v\s+(\d+)\s+(.*)', line)
        if not m:
            continue
        v, body = m.groups()
        adds, pos = [], 0
        for a in re.finditer(r'\\add\s*(.*?)\\add\*', body):
            before = re.sub(r'\\add\*?', '', body[:a.start()])
            words = re.findall(r"[A-Za-z’']+", before)
            adds.append([re.sub(r"[^a-z]", '', words[-1].lower()) if words else '', a.group(1).strip()])
        if adds:
            res[ch][v] = adds
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1) + '\n')
    print(sum(len(x) for c in res.values() for x in c.values()), '处补字')


if __name__ == '__main__':
    main()
