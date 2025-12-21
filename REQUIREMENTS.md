# ytinfo 開発メモ

## 📝 要件定義

### プロダクト概要
YouTubeチャンネルの特定シリーズ動画を自動的に追跡するCLIツール

### 前提条件
- チャンネル名（`@handle`形式）を第一引数で指定
- 正規表現パターンでシリーズ動画を抽出
- メタ情報はJSON形式で永続化

### 必須機能

#### 1. スキャン機能 (scan)
- 引数: `ytinfo scan CHANNEL_NAME --pattern "REGEX"`
- 処理:
  1. 指定されたチャンネル動画リストをyt-dlpで取得
  2. タイトルを正規表現でフィルタリング
  3. メタ情報を状態ファイルに保存
  4. シリーズのタイトルとエピソード数を出力

#### 2. 差分表示 (diff)
- 引数: `ytinfo diff CHANNEL_NAME --pattern "REGEX"`
- 処理:
  1. チャンネル再スキャン
  2. 保存済み状態と比較
  3. 新規追加動画をハイライト表示

#### 3. リスト表示 (list)
- 引数: `ytinfo list CHANNEL_NAME`
- 処理:
  1. 状態ファイルから読み込み
  2. 動画リンクを一覧表示

### データモデル

#### 状態ファイル: `~/.config/ytinfo/state.json`
```json
{
  "channels": {
    "@MechanicalMarie": {
      "channel_id": "UCxxxxx",
      "last_scanned": "2025-12-21T10:00:00",
      "series": {
        "ミニアニメ": {
          "pattern": "第\\d+話",
          "videos": [
            {
              "title": "⚙ミニアニメ⚙ 第1話",
              "url": "https://youtube.com/watch?v=xxx",
              "episode": 1,
              "added_at": "2025-12-21T..."
            }
          ]
        }
      }
    }
  }
}
```

### ファイル構成
```
ytinfo/
├── main.py              # CLIエントリーポイント
├── core/
│   ├── scanner.py       # スキャン処理（yt-dlp連携）
│   ├── storage.py       # JSON状態管理
│   └── utils.py         # 汎用ユーティリティ
└── requirements.txt     # Python依存
```