#!/usr/bin/env python3
"""img/greenhill/dc/zh/<块>.png：格林希尔中文页章首花叶木刻——抠掉原书字母，用同一块木刻的花纹补满。

    python3 scripts/greenhill_dc_zh.py            # 全部
    python3 scripts/greenhill_dc_zh.py 4-1 30-1   # 指定几块

英文页的木刻（img/greenhill/dc/<块>.png）是证人扫描裁出的原件，字母 I/T/H/E/B 刻在花纹正中。
中文页不能把汉字压在字母上，也不要垫白格（用户 2026-12-08 定）：照原书「花纹围着字母」的样子，花纹直接围着汉字。
做法：LETTER 里按块记字母笔画所在的矩形（占木刻宽高的比例，I/T 取上横、竖、下横三条，H/E/B 整块框住），
四周再放宽 MX/MY 吃掉字母的墨线边；框里的像素用 Criminisi 样本块补全（从同一块木刻框外的完整 9×9 块里挑最像的逐块贴），
补出来的是这块木刻自己的花纹。汉字由 layout 用白字墨边压在正中（.gh-dc-w），跟原书字母的刻法一样。
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'img' / 'greenhill' / 'dc'
OUT = SRC / 'zh'

_I20 = [(.38, .12, .74, .24), (.46, .12, .64, .90), (.36, .78, .76, .90)]
_I27 = [(.40, .06, .76, .20), (.48, .06, .67, .94), (.40, .80, .78, .94)]
_T35 = [(.14, .07, .88, .22), (.45, .07, .65, .96), (.32, .83, .80, .96)]
LETTER = {
    '1-1': [(.06, .04, .36, .96), (.64, .04, .94, .96), (.30, .42, .70, .60)],   # H
    '3-1': [(.16, .06, .84, .24), (.44, .06, .66, .98), (.36, .88, .74, .99)],   # T
    '4-1': [(.30, 0, .72, .12), (.43, 0, .60, 1), (.30, .88, .72, 1)],           # I
    '14-1': [(.38, .04, .76, .17), (.47, .04, .66, .94), (.36, .80, .78, .94)],
    '15-1': [(.42, .02, .84, .15), (.44, .02, .74, .99), (.42, .85, .84, .99)],
    '18-1': [(.08, .02, .96, .17), (.38, .02, .60, .98), (.26, .86, .70, .99)],  # T
    '20-1': _I20, '21-1': _I20, '23-1': _I20,
    '22-1': [(.38, .16, .72, .28), (.45, .16, .63, .88), (.36, .76, .74, .88)],
    '26-1': [(.25, .16, .78, .84)],                                              # E
    '27-1': _I27, '28-1': _I27,
    '30-1': [(.10, .06, .90, .20), (.40, .06, .62, .95), (.28, .82, .76, .95)],  # T
    '31-1': [(.14, .08, .90, .22), (.46, .08, .66, .95), (.34, .84, .78, .95)],  # T
    '32-1': [(.34, .07, .80, .20), (.45, .07, .65, .96), (.32, .83, .80, .96)],
    '35-1': _T35, '36-1': _T35,                                                  # T
    '47-1': [(.36, .06, .70, .18), (.44, .06, .62, .96), (.34, .84, .72, .96)],
    '48-1': [(.24, .06, .90, .96)],                                              # B
    # 卷首 8 篇（2026-12-09，读图记录见会话；第二卷无胶片，不用木刻）
    'vol1-dedication': [(.22, .06, .78, .86)],                                   # S
    'vol1-well-willers': [(.12, .08, .56, .20), (.28, .08, .50, .92), (.12, .80, .56, .92)],   # I（左侧人物不动）
    'vol1-introduction': [(.20, .12, .88, .92)],                                 # A
    'prolegomena': [(.24, .08, .80, .88)],                                       # F
    'vol3-dedication': [(.02, .10, .96, .88)],                                   # W
    'vol4-dedication': [(.08, .00, .96, .88)],                                   # W
    'vol5-to-the-reader': [(.08, .08, .80, .25), (.32, .08, .54, .94)],          # T
}
MX, MY = .055, .025   # 框外再放宽，连字母的墨线边一起抠掉
P = 4                 # 样本块半径（9×9）


def letter_mask(h, w, rects):
    m = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in rects:
        x0, y0, x1, y1 = max(0, x0 - MX), max(0, y0 - MY), min(1, x1 + MX), min(1, y1 + MY)
        m[int(y0 * h):int(np.ceil(y1 * h)), int(x0 * w):int(np.ceil(x1 * w))] = True
    return m


def criminisi(img, mask):
    k = 2 * P + 1
    I = np.pad(img.astype(np.float32), P, mode='reflect')
    M = np.pad(mask, P, constant_values=True)
    C = np.pad((~mask).astype(np.float32), P)
    ys, xs = np.nonzero(~sliding_window_view(M, (k, k)).any(axis=(2, 3)))
    src = np.stack([I[y:y + k, x:x + k] for y, x in zip(ys, xs)])   # 框外完整块
    one = np.ones((3, 3), np.uint8)
    while M[P:-P, P:-P].any():
        mm = M[P:-P, P:-P]
        fy, fx = np.nonzero(mm & (cv2.dilate((~mm).astype(np.uint8), one) > 0))   # 补洞前沿
        known = np.where(M, 0, I)
        grad = np.hypot(cv2.Sobel(known, cv2.CV_32F, 1, 0), cv2.Sobel(known, cv2.CV_32F, 0, 1))
        grad[cv2.dilate(M.astype(np.uint8), one) > 0] = 0
        conf = np.array([C[y:y + k, x:x + k].mean() for y, x in zip(fy, fx)])
        data = np.array([grad[y:y + k, x:x + k].max() for y, x in zip(fy, fx)]) / 255 + 1e-3
        j = np.argmax(conf * data)
        cy, cx = fy[j], fx[j]
        hole = M[cy:cy + k, cx:cx + k].copy()
        best = src[np.argmin((((src - I[cy:cy + k, cx:cx + k]) ** 2) * ~hole).sum(axis=(1, 2)))]
        I[cy:cy + k, cx:cx + k][hole] = best[hole]
        C[cy:cy + k, cx:cx + k][hole] = conf[j]
        M[cy:cy + k, cx:cx + k] = False
    return I[P:-P, P:-P].clip(0, 255).astype(np.uint8)


def main(names):
    OUT.mkdir(exist_ok=True)
    for name in names or sorted(LETTER):
        g = cv2.imread(str(SRC / f'{name}.png'), cv2.IMREAD_GRAYSCALE)
        cv2.imwrite(str(OUT / f'{name}.png'), criminisi(g, letter_mask(*g.shape, LETTER[name])))
        print(name, flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
