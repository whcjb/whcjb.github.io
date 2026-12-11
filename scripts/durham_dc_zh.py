#!/usr/bin/env python3
"""img/durham/{song,rev}/dc-*-zh.png：达拉谟雅歌之钥、启示录注释中文页的木刻首字——去掉原书字母，汉字由 layout 压上去。

    python3 scripts/durham_dc_zh.py

英文页木刻（img/durham/song/dc-ch1/key/owen.png，透明底、墨色在 alpha）裁自 1669 伦敦本扫描。
- key（T）、owen（I）：字母很小，刻在木刻正中一块留白的框里——把框里的字母直接擦成空白，汉字放进框里。
- ch1（B）：字母占满整块——照 greenhill_dc_zh.py 的办法，用同一块木刻的阴线纹理（Criminisi 样本块）补满，汉字白字墨边压在上面。
"""
from pathlib import Path

import numpy as np
from PIL import Image

from greenhill_dc_zh import criminisi

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / 'img' / 'durham' / 'song'
ERASE = {'key': (.44, .35, .61, .58), 'owen': (.40, .33, .63, .56)}   # 擦成空白
FILL = {'ch1': (.20, .03, .94, .95)}                                  # 用纹理补满

# 启示录 1658 初版 22 章章首木刻（img/durham/rev/dc-<章>.png）：两类——
# 花框正中一块留白、里面一个小字母（F/A/W/B/T）→ 擦成空白；整块刻一个大 T / I → 纹理补满（矩形取 T 的横与竖、I 的竖与上下衬线）
REV_BOX = ['2', '4', '7', '8', '15', '17', '18', '19']
REV_T = ['3', '6', '9', '10', '11', '12', '13', '14', '20', '21', '22']
REV_I = ['1', '5', '16']
T_RECTS = [(.06, .03, .94, .24), (.36, .03, .66, .97)]
I_RECTS = [(.30, .02, .70, .16), (.36, .02, .64, .98), (.30, .84, .70, .98)]


def rev():
    R = ROOT / 'img' / 'durham' / 'rev'
    for c in REV_BOX + REV_T + REV_I:
        im = np.array(Image.open(R / f'dc-{c}.png'))
        h, w = im.shape[:2]
        a = im[..., 3].copy()
        if c in REV_BOX:
            a[int(.37 * h):int(.64 * h), int(.37 * w):int(.64 * w)] = 0
        else:
            m = np.zeros((h, w), bool)
            for x0, y0, x1, y1 in (T_RECTS if c in REV_T else I_RECTS):
                m[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = True
            a = 255 - criminisi(255 - a, m)
        im[..., 3] = a
        Image.fromarray(im, 'RGBA').save(R / f'dc-{c}-zh.png', optimize=True)
        print('rev', c, flush=True)


def main():
    for name in ['key', 'owen', 'ch1']:
        im = np.array(Image.open(D / f'dc-{name}.png'))
        h, w = im.shape[:2]
        a = im[..., 3].copy()
        x0, y0, x1, y1 = ERASE.get(name) or FILL[name]
        sl = (slice(int(y0 * h), int(y1 * h)), slice(int(x0 * w), int(x1 * w)))
        if name in ERASE:
            a[sl] = 0
        else:
            m = np.zeros((h, w), bool); m[sl] = True
            a = 255 - criminisi(255 - a, m)
        im[..., 3] = a
        Image.fromarray(im, 'RGBA').save(D / f'dc-{name}-zh.png', optimize=True)
        print(name)


if __name__ == '__main__':
    import sys
    rev() if sys.argv[1:] == ['rev'] else main()
