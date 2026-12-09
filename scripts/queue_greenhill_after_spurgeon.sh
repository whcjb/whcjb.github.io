#!/bin/zsh
# 司布真《大卫的宝库》全书译完后，自动开跑格林希尔《以西结书释义》中译（scripts/translate_greenhill.py）。
#
# 每 10 分钟查一次，满足下列全部条件才开跑（zh-translate-ops：只跑 1 路；出过 ⛔ 不许接着开下一本书）：
#   1. 没有任何 translate_ 进程在跑（司布真的手动批次、05:00 定时批次都算）；
#   2. 司布真没有停止标记 logs/spurgeon_translate.STOP；
#   3. 司布真全书译完：干跑统计各篇「待调用」合计为 0（被 ⛔ / 额度 / 到点暂停打断的，都不算完，继续等它的定时任务续译）；
#   4. 格林希尔没有停止标记 logs/greenhill_translate.STOP；.git/index.lock 不存在。
# 开跑后本脚本等它结束即退出：exit 0 全书译完；42 额度用尽（不落标记，人工择时 --resume 续）；
# 其余非 0（⛔ 被拦 3、发布失败 43、块数不等 44、异常）落 logs/greenhill_translate.STOP，按铁律先处理再续。
# CLI 调用由 translate_greenhill → claude_usage.call_cli 统一带 --safe-mode --strict-mcp-config --disallowedTools '*' + --system-prompt。
#
# 用法：nohup scripts/queue_greenhill_after_spurgeon.sh >> logs/greenhill_queue.log 2>&1 & disown
# 撤销：pkill -f queue_greenhill_after_spurgeon
export LANG=en_US.UTF-8
ROOT=/Users/yanpeifa/Documents/whcjb.github.io
cd "$ROOT" || exit 1
SP_STOP="$ROOT/logs/spurgeon_translate.STOP"
GH_STOP="$ROOT/logs/greenhill_translate.STOP"
GH_LOG="$ROOT/logs/greenhill_zh.log"
DEADLINE=$(( $(date +%s) + 21 * 86400 ))   # 最多等三周，过期自己退出
ts() { date '+%Y-%m-%d %H:%M:%S'; }

echo "$(ts) 排队启动 pid=$$，等司布真全书译完后开跑格林希尔"
while (( $(date +%s) < DEADLINE )); do
  if pgrep -f "translate_" >/dev/null; then sleep 600; continue; fi
  if [[ -e "$SP_STOP" ]]; then echo "$(ts) 司布真有停止标记，等人处理：$(cat "$SP_STOP")"; sleep 1800; continue; fi
  left=$(python3 -u scripts/translate_spurgeon_psalms.py --dry-run --all 2>/dev/null \
         | grep -o '待调用 [0-9]*' | awk '{s += $2} END {print s + 0}')
  if [[ -z "$left" ]]; then echo "$(ts) 司布真干跑失败，稍后再查"; sleep 1800; continue; fi
  if (( left > 0 )); then echo "$(ts) 司布真还差 $left 段未译，继续等"; sleep 1800; continue; fi
  if [[ -e "$GH_STOP" ]]; then echo "$(ts) 格林希尔有停止标记，不开跑：$(cat "$GH_STOP")"; exit 0; fi
  if [[ -e .git/index.lock ]]; then echo "$(ts) .git/index.lock 存在，稍后再开"; sleep 300; continue; fi
  pgrep -f "translate_" >/dev/null && continue            # 干跑期间别的批次刚起来

  echo "$(ts) 司布真已全书译完，开跑格林希尔 → $GH_LOG"
  echo "===== $(ts) 开跑（由 queue_greenhill_after_spurgeon.sh 拉起）=====" >> "$GH_LOG"
  caffeinate -i python3 -u scripts/translate_greenhill.py --all --resume --jobs 1 >> "$GH_LOG" 2>&1
  rc=$?
  echo "===== $(ts) 结束 exit $rc =====" >> "$GH_LOG"
  case $rc in
    0)  echo "$(ts) 格林希尔全书译完" ;;
    42) echo "$(ts) ⛔ 额度用尽（exit 42），已译段都在缓存；择时 --resume 续" ;;
    *)  echo "$(ts) ⛔ 格林希尔 exit $rc，落停止标记；看 $GH_LOG 处理完再 rm $GH_STOP"
        echo "$(date '+%Y-%m-%d %H:%M') exit $rc，详见 $GH_LOG" > "$GH_STOP" ;;
  esac
  exit $rc
done
echo "$(ts) 等满三周司布真仍未译完，排队脚本退出"
