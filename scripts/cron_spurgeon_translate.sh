#!/bin/zsh
# 每天 05:00 由 launchd（~/Library/LaunchAgents/io.whcjb.spurgeon-translate.plist）拉起，
# 续译司布真《大卫的宝库》到 08:00：--max-minutes 按距 08:00 的分钟数给，到点在两段之间停（exit 10），
# 已译段都在缓存里，次日 --resume 接着跑。译完一篇由脚本自动发布 + commit + push。
#   ⛔ 被拦 / 额度用尽（exit 42）/ 发布失败（43）/ 开跑前英文源与已译中文块数不等（44）脚本自己停；按 zh-translate-ops 铁律，第二天照样会再拉起——
#   出过 ⛔ 的（额度用尽 42 除外，那是暂时的）自动落停止标记 $STOP_FILE，此后每天拉起都直接跳过、不花额度；
#   看日志处理完、确认能跑，再 rm 掉标记让它继续。
# 用法：scripts/cron_spurgeon_translate.sh          定时任务调用
#       scripts/cron_spurgeon_translate.sh --check  只检查 launchd 环境下 claude / git / python 能否用
export PATH="$HOME/.nvm/versions/node/v22.18.0/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export LANG=en_US.UTF-8
export CLAUDE_CLI_CWD="$HOME/Library/Caches/whcjb-claude-cwd"   # claude 在 launchd 下读不了 ~/Documents，换个目录启动
mkdir -p "$CLAUDE_CLI_CWD"
ROOT=/Users/yanpeifa/Documents/whcjb.github.io
cd "$ROOT" || exit 1
STOP_HH=8   # 08:00 收工
STOP_FILE="$ROOT/logs/spurgeon_translate.STOP"   # 出过 ⛔ 的停止标记（内容是哪天、什么原因）
echo "===== $(date '+%Y-%m-%d %H:%M:%S') ====="

if [[ "$1" == "--check" ]]; then
  which claude python3 git; claude --version; python3 --version
  git ls-remote origin HEAD >/dev/null && echo "git ssh ok" || echo "git ssh FAILED"
  echo "claude 调用：$(cd "$CLAUDE_CLI_CWD" && claude -p '只回复两个字：正常' --safe-mode --strict-mcp-config --disallowedTools '*' 2>&1 | tail -1)"
  python3 -u scripts/translate_spurgeon_psalms.py --dry-run --section 65 2>&1 | tail -2
  python3 -c "import sys; sys.path.insert(0,'scripts'); import claude_usage as c; print('call_cli：', c.call_cli([], '只回复两个字：正常', timeout=120)[:20])" 2>&1 | grep -m1 'call_cli'
  echo "check done"
  exit 0
fi

# 机器睡着错过 05:00，launchd 会在醒来时补跑：只在 05:00–07:50 之间开工
now_min=$(( 10#$(date +%H) * 60 + 10#$(date +%M) ))
left=$(( STOP_HH * 60 - now_min - 3 ))   # 留 3 分钟给最后一段收尾、发布
if (( now_min < 5 * 60 || left < 10 )); then
  echo "不在 05:00–08:00 窗口内，跳过"; exit 0
fi
if [[ -e "$STOP_FILE" ]]; then
  echo "⛔ 上次停下的问题还没处理（$STOP_FILE），不开跑："; cat "$STOP_FILE"; exit 0
fi
# 只跑 1 路：已有翻译进程或 git 锁就不开
if pgrep -f "translate_" >/dev/null; then
  echo "已有翻译进程在跑，跳过："; pgrep -fl "translate_"; exit 0
fi
if [[ -e .git/index.lock ]]; then
  echo ".git/index.lock 存在，跳过"; exit 0
fi

echo "开跑，--max-minutes $left"
caffeinate -i python3 -u scripts/translate_spurgeon_psalms.py --all --resume --jobs 1 --max-minutes "$left"
rc=$?
case $rc in
  0)  echo "全书译完（exit 0）" ;;
  10) echo "到点暂停（exit 10），明天续" ;;
  42) echo "⛔ 额度用尽（exit 42）" ;;
  43) echo "⛔ 译完一篇发布失败，批次已停（exit 43）；查发布报错，处理完再继续" ;;
  44) echo "⛔ 开跑前检查不过：英文源与已译中文块数不等，一段未译（exit 44）；查英文源为什么变了" ;;
  *)  echo "⛔ 异常退出 exit $rc，查上面的日志；按铁律先处理再继续" ;;
esac
# 铁律：出过 ⛔ 先停。额度用尽（42）明天自然恢复，不落标记；其余 ⛔ 落标记，人处理完再 rm
if (( rc != 0 && rc != 10 && rc != 42 )); then
  echo "$(date '+%Y-%m-%d %H:%M') exit $rc，详见 ~/Library/Logs/whcjb-spurgeon-translate.log" > "$STOP_FILE"
  echo "已落停止标记 $STOP_FILE"
fi
echo "===== 结束 $(date '+%Y-%m-%d %H:%M:%S') ====="
exit $rc
