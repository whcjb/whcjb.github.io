#!/usr/bin/env python3
"""OpenTimestamps 内容存证。

每次运行：
  1. 对 timestamps/ 下尚未确认的 .ots 执行 upgrade（补全比特币区块证明）；
  2. 按 HEAD（已提交内容，不看工作区）算出每个文件的 SHA-256，组成清单；
  3. 清单不入库（22 万行太大），只把「commit + 清单 SHA-256」写进
     timestamps/YYYY-MM-DD.txt，并对它执行 ots stamp。

清单格式固定（改了就没法复核旧戳）：按 `git ls-tree -r -z HEAD` 的顺序，
每个文件一行 "<sha256>  <path>\n"，UTF-8。

复核某天的戳：
  python3 scripts/ots_stamp.py --manifest <commit> > m.txt
  shasum -a 256 m.txt        # 应等于 timestamps/<日期>.txt 里的 manifest-sha256
  ots verify timestamps/<日期>.txt.ots   # 或拖到 opentimestamps.org

用法：
  python3 scripts/ots_stamp.py              # upgrade + 打今天的戳
  python3 scripts/ots_stamp.py --manifest REV   # 只输出 REV 的清单到 stdout
"""
import datetime
import glob
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TS_DIR = os.path.join(ROOT, "timestamps")
OTS = os.path.expanduser("~/Library/Python/3.9/bin/ots")
if not os.path.exists(OTS):
    OTS = "ots"


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], check=True,
                          capture_output=True).stdout


def iter_manifest(rev):
    """逐行产出清单（bytes）。用 cat-file --batch 读 blob，不碰工作区。"""
    entries = []
    for rec in git("ls-tree", "-r", "-z", rev).split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, typ, oid = meta.split()
        if typ != b"blob":          # 跳过 submodule（commit 类型）
            continue
        entries.append((oid, path))
    proc = subprocess.Popen(["git", "-C", ROOT, "cat-file", "--batch"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for oid, path in entries:
        proc.stdin.write(oid + b"\n")
        proc.stdin.flush()
        header = proc.stdout.readline().split()
        size = int(header[2])
        data = proc.stdout.read(size)
        proc.stdout.read(1)          # 结尾换行
        yield hashlib.sha256(data).hexdigest().encode() + b"  " + path + b"\n"
    proc.stdin.close()
    proc.wait()


def upgrade_pending():
    for ots in sorted(glob.glob(os.path.join(TS_DIR, "*.ots"))):
        r = subprocess.run([OTS, "upgrade", ots], capture_output=True, text=True)
        msg = (r.stdout + r.stderr).strip().splitlines()
        print(f"upgrade {os.path.basename(ots)}: {msg[-1] if msg else 'ok'}")
    for bak in glob.glob(os.path.join(TS_DIR, "*.ots.bak")):
        os.remove(bak)


def stamp_today():
    commit = git("rev-parse", "HEAD").decode().strip()
    cdate = git("show", "-s", "--format=%ci", commit).decode().strip()
    h = hashlib.sha256()
    n = 0
    for line in iter_manifest(commit):
        h.update(line)
        n += 1
    today = datetime.date.today().isoformat()
    path = os.path.join(TS_DIR, f"{today}.txt")
    if os.path.exists(path + ".ots"):
        print(f"{today} 已经打过戳，跳过")
        return
    os.makedirs(TS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("whcjb.github.io 内容存证\n"
                f"commit {commit}\n"
                f"commit-date {cdate}\n"
                f"files {n}\n"
                f"manifest-sha256 {h.hexdigest()}\n"
                "manifest-format 按 git ls-tree -r HEAD 顺序，每行 \"<sha256>  <path>\"；"
                "用 scripts/ots_stamp.py --manifest <commit> 重算\n")
    subprocess.run([OTS, "stamp", path], check=True)
    print(f"已打戳：{os.path.relpath(path, ROOT)}（{n} 个文件）")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--manifest":
        out = sys.stdout.buffer
        for line in iter_manifest(sys.argv[2]):
            out.write(line)
        return
    upgrade_pending()
    stamp_today()


if __name__ == "__main__":
    main()
