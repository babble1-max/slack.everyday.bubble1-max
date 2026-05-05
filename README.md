# Slack 毎日定時送信スクリプト

指定した時刻にSlackへメッセージと画像を毎日自動送信します。

---

## セットアップ手順

### 1. 必要なライブラリをインストール

```bash
pip install -r requirements.txt
```

---

### 2. Slackの設定（2種類から選ぶ）

#### 【簡単】方法A: Incoming Webhook（テキスト + 画像URLのみ）

1. https://api.slack.com/apps を開く
2. **「Create New App」→「From scratch」**
3. 左メニュー **「Incoming Webhooks」** → 有効化
4. **「Add New Webhook to Workspace」** でチャンネルを選択
5. 表示された `https://hooks.slack.com/services/...` をコピー

#### 【画像ファイルも送りたい】方法B: Bot Token

1. https://api.slack.com/apps でアプリを作成
2. 左メニュー **「OAuth & Permissions」**
3. **Bot Token Scopes** に以下を追加:
   - `chat:write`
   - `files:write`
4. **「Install to Workspace」** → `xoxb-...` のトークンをコピー
5. Slackでそのボットをチャンネルに招待: `/invite @ボット名`

---

### 3. config.yaml を編集

```yaml
slack:
  webhook_url: "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
  # ↑ 方法Aの場合。方法Bの場合はコメントアウトして下の2行を使う
  # bot_token: "xoxb-YOUR-BOT-TOKEN"
  # channel: "#general"

schedule:
  time: "09:00"          # 送信時刻（HH:MM）
  timezone: "Asia/Tokyo"

message:
  text: |
    おはようございます！
    今日もよろしくお願いします :wave:
  image_path: ""   # ローカル画像ファイルのパス（方法B必要）
  image_url:  ""   # 画像のURL（方法A/B 両方OK）
```

---

### 4. テスト送信

```bash
python slack_daily.py
```

---

### 5. 毎日自動送信の設定（2種類から選ぶ）

#### 方法①: cron（推奨・サーバー・Mac/Linux）

```bash
chmod +x setup_cron.sh
./setup_cron.sh
```

メニューから `1` を選ぶと自動設定されます。

#### 方法②: Pythonデーモン（常駐プロセス）

```bash
python slack_daily.py --daemon
```

バックグラウンドで動かす場合:
```bash
nohup python slack_daily.py --daemon > slack_daily.log 2>&1 &
```

停止する場合:
```bash
kill $(pgrep -f "slack_daily.py --daemon")
```

---

## ファイル構成

```
.
├── config.yaml       # 設定ファイル（ここだけ編集すればOK）
├── slack_daily.py    # メインスクリプト
├── setup_cron.sh     # cronセットアップヘルパー
├── requirements.txt  # 依存ライブラリ
└── README.md         # このファイル
```

## ログの確認

```bash
tail -f slack_daily.log
```

## よくあるエラー

| エラー | 原因 | 対処 |
|--------|------|------|
| `not_in_channel` | ボットがチャンネルに未参加 | `/invite @ボット名` を実行 |
| `invalid_auth` | トークンが間違い | config.yaml を確認 |
| 画像が送れない | Webhookモードで image_path を設定 | bot_token に切り替え |
