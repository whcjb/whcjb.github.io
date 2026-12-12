#!/bin/zsh
# 琼斯约翰二书 → 三书中译，单路串行；二书非 0 退出（⛔/额度）按铁律不接三书。
cd /Users/yanpeifa/Documents/whcjb.github.io
echo "$(date '+%F %T') 开始约翰二书" >> logs/jones_queue.log
python3 -u scripts/translate_jones.py --book 2john --all --resume --jobs 1 >> logs/jones_translate.log 2>&1
rc=$?; echo "$(date '+%F %T') 约翰二书 exit=$rc" >> logs/jones_queue.log
[ $rc -ne 0 ] && exit $rc
python3 -u scripts/translate_jones.py --book 3john --all --resume --jobs 1 >> logs/jones_translate.log 2>&1
rc=$?; echo "$(date '+%F %T') 约翰三书 exit=$rc" >> logs/jones_queue.log
