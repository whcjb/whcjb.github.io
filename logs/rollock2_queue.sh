#!/bin/zsh
# 罗洛克《帖撒罗尼迦后书讲章》中译：等佩特马可排队（pid 31135）退出后再开跑。
# 只在马可「1–11 章全部完成」时才开跑；马可非 0 退出（⛔/额度）按铁律不接下一本。
# 一路（translate_rollock.py 默认 --jobs 1）；CLI 走 claude_usage.call_cli 的 TRIM 通道。
cd /Users/yanpeifa/Documents/whcjb.github.io
echo "$(date '+%F %T') 等待佩特排队 pid 31135" >> logs/rollock2_queue.log
while kill -0 31135 2>/dev/null; do sleep 30; done
if ! tail -1 logs/petter_queue.log | grep -q "1–11 章全部完成"; then
  echo "$(date '+%F %T') 佩特未正常完成（$(tail -1 logs/petter_queue.log)），不开跑帖后" >> logs/rollock2_queue.log
  exit 1
fi
sleep 20
echo "$(date '+%F %T') 开始帖撒罗尼迦后书" >> logs/rollock2_queue.log
python3 -u scripts/translate_rollock.py --book 2thessalonians --all --resume --jobs 1 >> logs/rollock_translate_2thess.log 2>&1
rc=$?
echo "$(date '+%F %T') 帖撒罗尼迦后书 exit=$rc" >> logs/rollock2_queue.log
