# CLAUDE.md (Claude Code 固有)

このファイルは Claude Code (claude.ai/code) 用の追加ガイダンスを提供します。

## Claude Code 特有のコマンド

### スキル
- `code-review`: PR のコードレビュー
- `claude-mem:mem-search`: 過去のセッション記憶を検索
- `claude-mem:troubleshoot`: インストール問題の診断

### Tool 使用のガイドライン
- `Grep` ではなく `Task` with `Explore` agent を使用してコードベース検索
- `Read` で直接ファイルパスを指定
- `Edit` でファイルを編集（`sed` や `awk` は使用しない）

### コミット作成
以下の形式を使用：
```bash
git commit -m "type: description"
```

コミットメッセージの最後に:
```
🤖 Generated with Claude Code
```

## 開発ワークフロー

### 品質チェック
```bash
task check-all      # 全品質チェック
task mypy          # 型チェック
task format        # フォーマット
task test          # テスト
```

### プルリクエスト
1. ブランチ作成: `git checkout -b feature/xxx`
2. 変更とチェック: `task check-all`
3. コミット: 上記コミット規約に従う
4. プッシュ: `git push`
