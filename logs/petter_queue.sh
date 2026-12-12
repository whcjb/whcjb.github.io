#!/bin/zsh
# 佩特中译排队：按章顺序跑 1–11 章（--resume 续跑已缓存部分）；任一章非 0 退出即停（⛔/额度）
cd /Users/yanpeifa/Documents/whcjb.github.io
for ch in 1 2 3 4 5 6 7 8 9 10 11; do
  echo "$(date '+%F %T') 开始第 $ch 章" >> logs/petter_queue.log
  python3 -u scripts/translate_petter.py --chapter $ch --resume >> logs/petter_translate_ch$ch.log 2>&1
  rc=$?
  echo "exit=$rc" >> logs/petter_translate_ch$ch.log
  echo "$(date '+%F %T') 第 $ch 章 exit=$rc" >> logs/petter_queue.log
  [ $rc -eq 0 ] || { echo "第 $ch 章非 0 退出，停止排队" >> logs/petter_queue.log; exit $rc; }
done
echo "$(date '+%F %T') 1–11 章全部完成" >> logs/petter_queue.log
