# ytinfo 技術スタック

## 🔧 技術選定

### 実行環境
- **言語**: Python 3.8+
- **パッケージ管理**: pip + virtualenv

### 主要ライブラリ

| ライブラリ | バージョン | 用途 |
|-----------|-----------|------|
| yt-dlp | latest | YouTube動画リスト取得（yt-dlp --flat-playlist） |
| click | 8.1+ | CLIフレームワーク（コマンド・オプション定義） |
| regex | 2024+ | 高度な正規表現（Unicode文字・全角数字対応） |

### 標準ライブラリ
- `json`: 状態ファイル永続化
- `pathlib`: クロスプラットフォームファイル操作
- `typing`: 型ヒント（型安全性向上）
- `datetime`: タイムスタンプ記録
- `re`: 基本正規表現

## 📁 ディレクトリ構成

```
ytinfo/
├── ytinfo/
│   ├── __init__.py
│   ├── __main__.py         # python -m ytinfo 対応
│   ├── cli.py              # Clickコマンド定義
│   ├── core/
│   │   ├── __init__.py
│   │   ├── scanner.py      # スキャンロジック
│   │   ├── storage.py      # 状態管理
│   │   └── utils.py        # ヘルパー関数
│   └── config/
│       ├── __init__.py
│       └── defaults.yaml   # デフォルト設定
├── tests/                  # 単体テスト
├── requirements.txt
├── requirements.dev.txt    # 開発用（pytest等）
├── setup.py / pyproject.toml  # パッケージ定義
└── README.md
```

## 🔧 初期設定

### 環境構築手順

```bash
# 1. プロジェクト作成
cd ytinfo
python3 -m venv venv
source venv/bin/activate

# 2. 依存インストール
pip install -U pip
pip install -r requirements.txt

# 3. yt-dlp更新
pip install -U yt-dlp
```

### requirements.txt
```
yt-dlp>=2024.1.1
click>=8.1.0
regex>=2024.1.10
```

## 🚀 開発指針

### CLI設計
```bash
# スキャン（yt-dlp実行 → 10-30秒）
ytinfo scan @MechanicalMarie --pattern "第\\d+話"

# 差分（yt-dlp再実行 → 比較）
ytinfo diff @MechanicalMarie --pattern "第\\d+話"

# リスト（即時表示）
ytinfo list @MechanicalMarie

# ヘルプ
ytinfo --help
```

### yt-dlpオプション
```bash
yt-dlp \
  --flat-playlist \
  --print "%(title)s %(upload_date)s %(id)s" \
  --extract-flat \
  --output "%(id)s"
```

### 考慮事項
- **レート制限**: 自動スリープ（yt-dlp内蔵）
- **パフォーマンス**: ターミナル出力はキャッシュ済みのstate.jsonから
- **エラーハンドリング**: yt-dlp実行失敗時のリトライ・フォールバック
- **設定ファイル**: デフォルトパターン・保存先のカスタマイズ
- **ログ出力**: `--verbose` フラグでyt-dlpログも表示

## 📝 コーディング規則

- **型ヒント**: 必須（`mypy`対応）
- **コメント**: docstrings採用（Googleスタイル）
- **フォーマッター**: black, isort
- **リンター**: flake8
- **テスト**: pytest（必要最低限）