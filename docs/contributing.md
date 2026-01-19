# Contributing to ytinfo

貢献してくれてありがとうございます！

## 開発環境セットアップ

### フォークとクローン

```bash
# リポジトリをフォーク（GitHub Web UIで）

# クローン
ghq get github.com/your-username/ytinfo
cd $(ghq root)/github.com/your-username/ytinfo

# 開発モードでインストール
pip install -e '.[dev]'
```

### 開発ツール

- **Python**: 3.9+
- **go-task**: タスクランナー
- **pytest**: テストフレームワーク
- **mypy**: 型チェッカー
- **black**: コードフォーマッタ
- **isort**: インポートソーター
- **pre-commit**: コミット前自動チェック

## 開発ワークフロー

### 1. ブランチを作成

```bash
git checkout -b feature/your-feature-name
```

### 2. pre-commit の設定（推奨）

```bash
# pre-commit のインストール
pip install pre-commit

# pre-commit フックの有効化
pre-commit install
```

これでコミット時に自動的にフォーマット、型チェック、テストが実行されます。

### 3. コード変更

### 4. 品質チェック

```bash
# 手動実行する場合
task check-all

# または個別実行
task mypy      # 型チェック
task format     # コードフォーマット
task test       # テスト実行
```

### 4. コミット

コミットメッセージ規約:
```
<type>: <description>

- Detail point 1
- Detail point 2

Benefits: what this achieves
```

type: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`

例:
```
feat: add support for full-width numbers

- Update _extract_episode_number to recognize full-width digits
- Add translation table for ０-９ → 0-9
- Add tests for full-width number patterns

Benefits: Better support for Japanese content

🤖 Generated with Claude Code
```

### 5. プッシュ & PR

```bash
git push origin feature/your-feature-name
# GitHub で Pull Request 作成
```

## コーディング規約

### Python スタイル
- PEP 8 準拠（black で自動フォーマット）
- 型ヒント必須（mypy でチェック）
- ドキュメンテーション文字列必須

### dataclass 使用
データスキーマには dataclass を使用:
```python
@dataclass
class Video:
    id: str
    title: str
    url: str
    episode: Optional[int] = None
    duration: Optional[int] = None
```

### アトミック書き込み
状態ファイルの書き込みにはアトミックパターンを使用:
```python
temp_file = Path(str(self.state_file) + ".tmp")
with open(temp_file, "w") as f:
    json.dump(data, f)
os.replace(temp_file, self.state_file)  # アトミック
```

## テスト

### テスト実行
```bash
# 全テスト
task test

# 特定のテストファイル
pytest tests/test_storage.py -v

# カバレッジ
task test-coverage
```

### テスト追加
新しい機能にはテストを追加してください：
- エピソード抽出テスト: `tests/test_scanner_episode.py`
- Storage テスト: `tests/test_storage.py`

## 既知の問題

### 型エラー
`scanner.scan_channel()` は `List[Dict]` を返しますが、`storage.get_videos()` は `List[Video]` (dataclass) を返します。混在に注意してください。

### 並列実行
並列プロセスでの状態ファイル更新はアトミック書き込みで保護されていますが、大量の同時実行では競合が発生する可能性があります。

## リリースプロセス

1. バージョン番号を更新 (`pyproject.toml`)
2. CHANGELOG.md を更新
3. タグを作成: `git tag v0.2.0`
4. プッシュ: `git push && git push --tags`
5. GitHub Release を作成

## 質問？

Issue を立てるか、Pull Request で相談してください。
