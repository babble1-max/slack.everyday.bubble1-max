#!/bin/bash
# cronジョブのセットアップ・確認・削除スクリプト

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="$(which python3)"
SCRIPT="$SCRIPT_DIR/slack_daily.py"
LOG="$SCRIPT_DIR/slack_daily.log"

# config.yaml から送信時刻を読み取る
SCHEDULE_TIME=$(python3 -c "
import yaml, sys
try:
    with open('$SCRIPT_DIR/config.yaml', encoding='utf-8') as f:
        c = yaml.safe_load(f)
    print(c.get('schedule', {}).get('time', '09:00'))
except Exception as e:
    print('09:00')
")

HOUR=$(echo "$SCHEDULE_TIME" | cut -d: -f1)
MINUTE=$(echo "$SCHEDULE_TIME" | cut -d: -f2)
CRON_JOB="$MINUTE $HOUR * * * $PYTHON $SCRIPT >> $LOG 2>&1"

echo "=============================="
echo "  Slack 毎日送信 cron セットアップ"
echo "=============================="
echo ""
echo "設定ファイル : $SCRIPT_DIR/config.yaml"
echo "送信時刻     : 毎日 $SCHEDULE_TIME"
echo "ログファイル : $LOG"
echo ""
echo "追加するcronジョブ:"
echo "  $CRON_JOB"
echo ""

echo "操作を選んでください:"
echo "  1) cronジョブを追加する"
echo "  2) 現在のcronジョブを確認する"
echo "  3) このスクリプトのcronジョブを削除する"
echo "  4) キャンセル"
echo ""
read -rp "番号を入力してください (1-4): " choice

case "$choice" in
  1)
    # 既存の同じジョブを削除してから追加
    (crontab -l 2>/dev/null | grep -v "slack_daily.py"; echo "$CRON_JOB") | crontab -
    echo ""
    echo "✓ cronジョブを設定しました！"
    echo "  毎日 $SCHEDULE_TIME に自動送信されます"
    echo ""
    echo "確認コマンド: crontab -l"
    echo "ログ確認    : tail -f $LOG"
    ;;
  2)
    echo ""
    echo "現在のcronジョブ:"
    crontab -l 2>/dev/null || echo "(cronジョブが設定されていません)"
    ;;
  3)
    crontab -l 2>/dev/null | grep -v "slack_daily.py" | crontab -
    echo "✓ cronジョブを削除しました"
    ;;
  4)
    echo "キャンセルしました"
    ;;
  *)
    echo "無効な選択です"
    ;;
esac
