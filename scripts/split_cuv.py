#!/usr/bin/env python3
"""把 assets/cuv.json（整本和合本）拆成按卷文件 assets/cuv/v<VER>/<卷号>.json。

经文弹层（_includes/scripture-popup.html）只按卷取，不再下整本 3.3MB。
cuv.json 内容若有改动：VER 加一、重跑本脚本，并同步改弹层里的 CUV_VER，
否则读者本机 localStorage 里的旧卷不会失效。
"""
import json, os, shutil

VER = 1
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(ROOT, 'assets', 'cuv.json')
out = os.path.join(ROOT, 'assets', 'cuv', 'v%d' % VER)

cuv = json.load(open(src, encoding='utf-8'))
shutil.rmtree(out, ignore_errors=True)
os.makedirs(out)
for vol, book in cuv.items():
    with open(os.path.join(out, '%s.json' % vol), 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, separators=(',', ':'))
print('%d 卷 → %s' % (len(cuv), out))
