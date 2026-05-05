#!/usr/bin/env python3
"""Slack 毎日定時送信スクリプト"""

import sys
import time
import argparse
from pathlib import Path
from datetime import datetime

try:
    import yaml
except ImportError:
    print("エラー: pyyaml が必要です。pip install -r requirements.txt を実行してください")
    sys.exit(1)

try:
    import requests
except ImportError:
    print("エラー: requests が必要です。pip install -r requirements.txt を実行してください")
    sys.exit(1)

CONFIG_FILE = Path(__file__).parent / "config.yaml"


def load_config():
    if not CONFIG_FILE.exists():
        print(f"エラー: {CONFIG_FILE} が見つかりません")
        sys.exit(1)
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_now(tz_name):
    try:
        from zoneinfo import ZoneInfo  # Python 3.9+
        return datetime.now(ZoneInfo(tz_name))
    except ImportError:
        try:
            import pytz
            return datetime.now(pytz.timezone(tz_name))
        except ImportError:
            print(f"警告: タイムゾーンライブラリが見つかりません。ローカル時刻を使用します")
            return datetime.now()


def send_via_webhook(webhook_url, text, image_url=None):
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": text}}]
    if image_url:
        blocks.append({"type": "image", "image_url": image_url, "alt_text": "image"})

    resp = requests.post(webhook_url, json={"blocks": blocks}, timeout=30)
    resp.raise_for_status()
    print("✓ 送信完了 (Webhook)")


def upload_image_to_slack(token, channel, image_path):
    """Slack Files API v2 でローカル画像をアップロード"""
    headers = {"Authorization": f"Bearer {token}"}
    path = Path(image_path)

    # Step 1: アップロードURL取得
    resp = requests.get(
        "https://slack.com/api/files.getUploadURLExternal",
        headers=headers,
        params={"filename": path.name, "length": path.stat().st_size},
        timeout=30,
    )
    data = resp.json()
    if not data.get("ok"):
        raise Exception(f"アップロードURL取得失敗: {data.get('error')}")

    upload_url = data["upload_url"]
    file_id = data["file_id"]

    # Step 2: ファイル本体をアップロード
    with open(path, "rb") as f:
        requests.post(upload_url, data=f, timeout=60).raise_for_status()

    # Step 3: アップロード完了・チャンネルに投稿
    resp = requests.post(
        "https://slack.com/api/files.completeUploadExternal",
        headers=headers,
        json={"files": [{"id": file_id}], "channel_id": channel},
        timeout=30,
    )
    result = resp.json()
    if not result.get("ok"):
        raise Exception(f"アップロード完了失敗: {result.get('error')}")
    print("✓ 画像を送信しました")


def send_message(config):
    slack = config.get("slack", {})
    message = config.get("message", {})

    text = str(message.get("text", "")).strip()
    image_path = str(message.get("image_path", "")).strip()
    image_url = str(message.get("image_url", "")).strip()

    webhook_url = str(slack.get("webhook_url", "")).strip()
    bot_token = str(slack.get("bot_token", "")).strip()
    channel = str(slack.get("channel", "")).strip()

    # --- Webhook モード ---
    if webhook_url and not webhook_url.startswith("https://hooks.slack.com/services/YOUR"):
        send_via_webhook(webhook_url, text, image_url or None)
        if image_path:
            print("⚠ Webhookモードではローカル画像は送れません。bot_token を設定してください")
        return

    # --- Bot Token モード ---
    if bot_token and not bot_token.startswith("xoxb-YOUR") and channel:
        headers = {"Authorization": f"Bearer {bot_token}"}

        # テキスト送信
        resp = requests.post(
            "https://slack.com/api/chat.postMessage",
            headers=headers,
            json={"channel": channel, "text": text},
            timeout=30,
        )
        data = resp.json()
        if not data.get("ok"):
            raise Exception(f"メッセージ送信失敗: {data.get('error')}")
        print("✓ テキストを送信しました")

        # ローカル画像
        if image_path and Path(image_path).exists():
            upload_image_to_slack(bot_token, channel, image_path)
        elif image_path:
            print(f"⚠ 画像ファイルが見つかりません: {image_path}")

        # 画像URL
        if image_url:
            resp = requests.post(
                "https://slack.com/api/chat.postMessage",
                headers=headers,
                json={
                    "channel": channel,
                    "blocks": [{"type": "image", "image_url": image_url, "alt_text": "image"}],
                },
                timeout=30,
            )
            if resp.json().get("ok"):
                print("✓ 画像URLを送信しました")
        return

    # --- 設定が見つからない ---
    print("エラー: config.yaml の slack 設定を確認してください")
    print("  webhook_url または bot_token + channel を設定してください")
    sys.exit(1)


def run_daemon(config):
    schedule_conf = config.get("schedule", {})
    schedule_time = str(schedule_conf.get("time", "09:00"))
    tz_name = str(schedule_conf.get("timezone", "Asia/Tokyo"))

    hour, minute = map(int, schedule_time.split(":"))
    print(f"デーモン起動: 毎日 {schedule_time} ({tz_name}) に送信します")
    print("停止するには Ctrl+C を押してください\n")

    sent_today = None

    while True:
        try:
            now = get_now(tz_name)
            today = now.date()

            if now.hour == hour and now.minute == minute and sent_today != today:
                print(f"[{now.strftime('%Y-%m-%d %H:%M')}] 送信中...")
                config = load_config()  # 毎回リロードして設定変更を反映
                send_message(config)
                sent_today = today

            time.sleep(30)

        except KeyboardInterrupt:
            print("\nデーモンを停止しました")
            break
        except Exception as e:
            print(f"エラー: {e}")
            time.sleep(60)


def main():
    parser = argparse.ArgumentParser(
        description="Slack 毎日定時送信スクリプト",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使い方:
  python slack_daily.py           # 今すぐ送信（テスト）
  python slack_daily.py --daemon  # デーモンモード（毎日指定時刻に送信）
  python slack_daily.py --help    # ヘルプ表示
        """,
    )
    parser.add_argument("--daemon", action="store_true", help="デーモンモードで起動（毎日定時送信）")
    args = parser.parse_args()

    config = load_config()

    if args.daemon:
        run_daemon(config)
    else:
        print("テスト送信を実行します...")
        send_message(config)


if __name__ == "__main__":
    main()
