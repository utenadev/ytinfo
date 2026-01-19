# ytinfo

YouTube動画シリーズのエピソードを正規表現で追跡するCLIツール

## 機能

- **scan**: チャンネルをスキャンし、正規表現にマッチする動画を保存
- **diff**: スキャンして新規動画のみ表示
- **list**: 保存済み動画の一覧表示
- **全角数字対応**: `第１話`、`第１０話` などの全角数字を認識

## インストール

```bash
# リポジトリのクローン
ghq get github.com/utenadev/ytinfo
cd $(ghq root)/github.com/utenadev/ytinfo

# インストール
pip install -e .
```

## 使い方

### scan: チャンネルスキャン

初回スキャン（ミニアニメ全エピソード）:
```bash
ytinfo scan @MechanicalMarie --pattern '⚙ミニアニメ⚙ 第\d+話'
```

次回予告シリーズ:
```bash
ytinfo scan @MechanicalMarie --pattern '第\d+話「.*?」WEB次回予告'
```

### diff: 新規エピソード確認

前回スキャンからの差分を表示:
```bash
ytinfo diff @MechanicalMarie --pattern '⚙ミニアニメ⚙ 第\d+話'
```

### list: 保存済み一覧

全シリーズ一覧:
```bash
ytinfo list @MechanicalMarie
```

特定シリーズの動画一覧:
```bash
ytinfo list @MechanicalMarie --series '⚙ミニアニメ⚙_第n話'
```

URLリストとして出力（yt-dlpにパイプ可能）:
```bash
ytinfo list @MechanicalMarie --series '⚙ミニアニメ⚙_第n話' --format urls
```

## 状態ファイル

`~/.config/ytinfo/state.json` に保存されます。

書き込み権限のエラーが出る場合は、環境変数 `YTINFO_CONFIG_DIR` で変更可能:
```bash
export YTINFO_CONFIG_DIR=/custom/path
```

## 正規表現例

### ミニアニメ
```
⚙ミニアニメ⚙ 第\d+話
```

### 次回予告
```
第\d+話「.*?」WEB次回予告
```

### 一般的なエピソード番号
```
第\d+話
```

## 全角数字対応

日本語コンテンツに対応するため、全角数字も認識します：
- `第１話` → episode 1
- `第１０話` → episode 10
- `第０１話` → episode 1（ゼロ埋め対応）

## フィルターの動作

- ユーザーのチャンネルは `@handle` 形式で指定
- `scan` か `diff` 実行時のみ `yt-dlp --flat-playlist` を実行
- `list` コマンドはローカルの state.json を表示（高速）
- タイムアウト: スキャン最大3分

## 開発

### go-task の使用（推奨）

[go-task](https://taskfile.dev/) をインストールすると、開発タスクを簡単に実行できます：

```bash
# インストール
# macOS/Linux (Homebrew)
brew install go-task

# またはバイナリをダウンロード
curl -sL https://taskfile.dev/install.sh | sh

# 利用可能なタスク一覧
task --list

# タスク実行例
task test           # テスト実行
task mypy           # 型チェック
task lint           # 型チェック（mypyのエイリアス）
task format         # コードフォーマット
task check-all      # 全品質チェック（mypy + format-check + test）
task clean          # キャッシュ削除
task install        # パッケージインストール
```

### 手動実行

型チェック:
```bash
python -m mypy ytinfo/
```

コードフォーマット:
```bash
black ytinfo/ && isort ytinfo/
```

テスト実行:
```bash
python -m pytest tests/ -v
```

## ドキュメント

- [変更履歴](docs/changelog.md)
- [コントリビューションガイド](docs/contributing.md)
- [AIアシスタント向けガイド](docs/agents.md)

## ライセンス

MIT License

## リポジトリ

https://github.com/utenadev/ytinfo
