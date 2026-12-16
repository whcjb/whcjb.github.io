#!/usr/bin/env python3
"""人名（专名）括注原名，每篇只留第一次（各书中文发布脚本共用）。

用户屡次交代：「人名括号英文，每章只需要一个」。翻译按段送译，模型看不到前文，
提示词怎么写都只能做到「每段首次」，所以发布时整页去重。认两种写法：
  奥古斯丁（Augustine）            —— 全角括注
  奥古斯丁<span class="xx-orig">[Aug.]</span>  —— 灰色小字括注
括注紧跟在汉字后面才算（书名、年份、引文出处的括号不动）。front matter 不动。

同一人算重复（且前面中文译名末两字相同——译名不统一的，如 廷姆 / 蒂姆，括注是唯一的对照线索，保留）：
原名相同（不计大小写、尾点）；或只写姓而这姓已括注过（Karl Barth → Barth）；
或缩写与已括注的写法互为前缀（Aug. / August. / Augustine），且前面中文译名末两字相同
（奥古斯丁 / 奥古斯都 就分得开；缩写至少 3 个字母，C.、V. 之类不配）。

用法：python3 scripts/name_gloss.py <目录或文件>...   （不带参数 = 全站历代解经中文页）
      python3 scripts/name_gloss.py --staged          （供 pre-commit 调用：只处理本次暂存的页面，改了就重新 git add）
发布脚本各写各的，旧脚本重发会把重复括注带回来；发布后跑一次本脚本即可。
"""
import re, subprocess, sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
GLOSS = re.compile(r'(?<=[一-鿿·])(?:（([A-Z][A-Za-z .\'’-]{0,60})）'
                   r'|<span class="[\w-]+">\[([A-Z][^\]<]{0,60})\]</span>)')
SKIP = ('_site/', 'logs/', 'node_modules/', 'vendor/', '_posts/', 'commentaries/', 'murray/', 'murray-lock/')


def _norm(en):
    return en.strip().rstrip('.').lower()


def dedup(text):
    """返回 (去重后的文本, 删掉的括注数)。幂等。"""
    body_at = 0
    if text.startswith('---\n'):
        end = text.find('\n---', 4)
        body_at = end + 4 if end > 0 else 0
    seen, stems, n = {}, [], 0   # seen: 原名 → 已括注过的中文末两字

    def sub(m):
        nonlocal n
        raw = (m.group(1) or m.group(2)).strip()
        key = _norm(raw)
        sur = key.split()[-1]
        abbr = raw.endswith('.') and ' ' not in key
        zh = m.string[max(0, m.start() - 2):m.start()]
        dup = zh in seen.get(key, ()) or (' ' not in key and (key, zh) in {(s, z) for s, _, z in stems})
        if not dup and len(sur) >= 3:
            for s, s_abbr, s_zh in stems:
                if len(s) >= 3 and s_zh == zh and ((abbr and s.startswith(sur)) or (s_abbr and sur.startswith(s))):
                    dup = True
                    break
        if dup:
            n += 1
            return ''
        seen.setdefault(key, set()).add(zh)
        stems.append((sur, abbr, zh))
        return m.group(0)
    return text[:body_at] + GLOSS.sub(sub, text[body_at:]), n


def apply(*paths):
    """对目录（递归 .md/.html）或文件就地去重，返回删掉的括注总数。"""
    total = 0
    for p in map(Path, paths):
        for f in (sorted(p.rglob('*')) if p.is_dir() else [p]):
            if f.suffix not in ('.md', '.html') or '_raw' in f.as_posix():
                continue
            t = f.read_text(encoding='utf-8')
            new, n = dedup(t)
            if n:
                f.write_text(new, encoding='utf-8')
                total += n
    return total


def _pages(names):
    return [f for f in names if f.endswith(('.md', '.html')) and '_raw' not in f
            and not f.startswith(SKIP) and f.count('/') >= 2]


def site_files():
    out = subprocess.check_output(['git', 'ls-files', '-z', '*.md', '*.html'], cwd=SITE, text=True)
    return [SITE / f for f in _pages(out.split('\0'))]


def staged():
    out = subprocess.check_output(['git', 'diff', '--cached', '--name-only', '-z', '--diff-filter=AM'],
                                  cwd=SITE, text=True)
    for f in _pages(out.split('\0')):
        if apply(SITE / f):
            subprocess.run(['git', 'add', '--', f], cwd=SITE, check=True)
            print(f'  [hook] 人名括注每篇只留第一次：{f}')


if __name__ == '__main__':
    if sys.argv[1:] == ['--staged']:
        staged()
    else:
        print(f'删去重复括注 {apply(*(sys.argv[1:] or site_files()))} 处')
