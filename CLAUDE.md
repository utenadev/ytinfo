# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## プロジェクト概要

**ytinfo** は YouTube チャンネルの動画シリーズを正規表現で追跡する CLI ツールです。主に日本のミニアニメや予告編など、エピソード形式のコンテンツ追跡に特化しており、全角数字対応など日本語コンテンツ向けの機能を備えています。

## 開発コマンド

### go-task の使用（推奨）

プロジェクトでは [go-task](https://taskfile.dev/) をタスクランナーとして使用しています。

```bash
# 利用可能なタスク一覧
task --list

# よく使うタスク
task test           # テスト実行
task lint           # 型チェック (mypy)
task format         # コードフォーマット (black + isort)
task check-all      # 全品質チェック
task clean          # キャッシュ削除
task install        # パッケージインストール

# CLI 操作
task scan -- @ChannelName --pattern 'PATTERN'
task diff -- @ChannelName --pattern 'PATTERN'
task list -- @ChannelName
```

### 手動実行

テスト実行:
```bash
python -m pytest tests/ -v
```

型チェック:
```bash
python -m mypy ytinfo/
```

コードフォーマット:
```bash
black ytinfo/ && isort ytinfo/
```

### 動作確認（CLI）
```bash
# チャンネルスキャン
python -m ytinfo scan @ChannelName --pattern '第\d+話'

# 新規エピソード確認
python -m ytinfo diff @ChannelName --pattern '第\d+話'

# 保存済み一覧
python -m ytinfo list @ChannelName
```

## アーキテクチャ

### データフロー
```
CLI (cli.py)
  ↓
YouTubeScanner (core/scanner.py) → yt-dlp で動画取得 → キャッシュ保存
  ↓
Storage (core/storage.py) → state.json に永続化
```

### コアコンポーネント

**`ytinfo/core/scanner.py`**
- `YouTubeScanner`: yt-dlp ライブラリモードでチャンネルをスキャン
- キャッシュはチャンネル単位（`~/.config/ytinfo/cache/@ChannelName.json`）
- キャッシュ有効期限はデフォルト 1 時間（TTL=3600秒）
- エピソード番号抽出は `_extract_episode_number()` で全角数字対応

**`ytinfo/core/storage.py`**
- `Storage`: state.json の読み書きを管理
- **アトミック書き込み**: 一時ファイル作成 → `os.replace()` で原子置換
- 破損時はタイムスタンプ付きバックアップ作成
- `save_videos()` は ID ベースのマージで既存データを保護

### データスキーマ

```python
State (channels)
  ├─ Channel (name, channel_id, last_scanned, series)
  │    └─ Series (name, pattern, last_updated, video_count, videos)
  │         └─ Video (id, title, url, episode, duration)
```

dataclass で定義されており、JSON シリアライズ用のヘルパー関数があります。

## 重要な設計上の注意点

### アトミック書き込み
**絶対に `open(file, "w")` で直接書き込まないでください。**

過去にファイルロック方式で実装されていましたが、`open("w")` 時点でファイルが空になるレースコンディションがありました。現在は一時ファイル + `os.replace()` 方式で実装されています（Phase EX-1）。

### エピソード番号抽出
日本語コンテンツに対応するため、以下のパターンをサポートしています：
- `第n話` - 全角数字（`第１話`）と半角数字の両方に対応
- `Episode n`, `No. n`, `#n`

全角→半角変換は `str.maketrans('０１２３４５６７８９', '0123456789')` で行っています。

### キャッシュ設計
キャッシュは**チャンネル単位**で保存されます。パターンごとのキャッシュではありません。これにより、同じチャンネルで複数パターンを管理する際の無駄な yt-dlp 実行を回避しています。

### 環境変数
`YTINFO_CONFIG_DIR` で設定ディレクトリを変更可能です。scanner.py と storage.py の両方でこの環境変数を確認しています。

## 開発方針

### 優先順位
1. **データの安全性**: アトミック書き込み、破損時のバックアップ
2. **日本語対応**: 全角数字、日本語エピソード形式
3. **パフォーマンス**: チャンネル単位キャッシュ、ライブラリモード使用

### コミット規約
```
<type>: <description>

- Detail point 1
- Detail point 2

Benefits: what this achieves
```

type は `feat`, `fix`, `test`, `docs` などを使用します。

## ファイル構成

```
ytinfo/
├── __main__.py       # エントリーポイント
├── cli.py            # Click ベースの CLI
└── core/
    ├── __init__.py   # エクスポート
    ├── scanner.py    # YouTubeScanner クラス
    └── storage.py    # Storage クラスとデータスキーマ

tests/
├── test_scanner_episode.py  # エピソード抽出テスト
└── test_storage.py           # Storage/マージロジックテスト
```

## 既知の未実装機能（将来的な改善）

- リッチ UI（rich ライブラリによるテーブルカラー表示）
- 並列処理（`concurrent.futures` による複数チャンネル同時スキャン）
- メタデータ強化（アップロード日時、カテゴリ等の追加）
- シリーズ名自動命名改善
