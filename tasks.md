# ytinfo 開発タスク

## Phase 1 完了済み（5dce00b）

- ✅ **データ消失バグ修正**
  - `storage.py:save_videos()` の既存動画上書き問題を修正
  - IDベースでのマージ処理を実装

- ✅ **環境変数サポート**
  - `YTINFO_CONFIG_DIR` 環境変数の実装
  - `storage.py` と `scanner.py` の両方で対応完了

  参考：コミット 5dce00b

---

## Phase 2 対応タスク

以下の10項目を順番に「実装→テスト→コミット」で進めます。

### 🔴 高優先度（Phase 2a）

#### 1. キャッシュ最適化 - チャンネル単位の単一キャッシュ
**目的：** パターンごとにキャッシュが作られる問題を修正し、同じチャンネルの複数パターンで効率化

**現状の問題：**
- 同一チャンネルでもパターンが違うと別キャッシュになる
- `@MechanicalMarie_⚙ミニアニメ⚙_第n話.json`, `@MechanicalMarie_次回予告.json`
- 無駄にyt-dlpが複数回実行される

**変更内容：**
- `scanner.py` の `_get_cache_path()` を変更：チャンネル名のみでファイル名生成
- `_load_cache()` `_save_cache()` でもパターンを含めない
- `scan_channel()` でキャッシュ読み込み後に正規表現フィルタリング
- キャッシュファイル名：`@MechanicalMarie.json`

**関連ファイル：**
- `ytinfo/core/scanner.py`

---

#### 2. エピソード番号抽出の強化（全角数字対応）
**目的：** タイトルの全角数字にも対応させる

**対象パターン：**
- `第1話` (半角) ✅ 対応済み
- `第１話` (全角) ❌ 未対応
- `第01話` (ゼロ埋め) ❌ 未対応

**変更内容：**
- `_extract_episode_number()` で全角数字対応
- パターン：`第([0-9０-９]+)話`
- 全角→半角変換：`str.maketrans('０１２３４５６７８９', '0123456789')`
- ゼロ埋め対応：`int(match.group(1))`

**関連ファイル：**
- `ytinfo/core/scanner.py`

---

#### 3. ファイルロック導入 - 並行書き込み防止
**目的：** 複数CLIインスタンス同時実行時のデータ破損・競合を防止

**方法：**
- `fcntl` (Unix/Linux) または `portalocker` (クロスプラットフォーム) を使用
- `storage.py:save()` でファイルロックを取得してから書き込み

**変更内容：**
- `Storage` クラスの `__init__` でロックファイルパス用意
- `save()` メソッドでロック取得・解放
- 例外時にも確実にロック解放（try-finally）

**関連ファイル：**
- `ytinfo/core/storage.py`
- `requirements.txt` (portalocker追加)

---

#### 4. テストスイートの構築
**目的：** 信頼性向上とリグレッション防止

**セットアップ：**
- `pytest` 導入（`pip install pytest`）
- `tests/` ディレクトリにテストファイル配置

**テスト内容：**

**4a. エピソード番号抽出テスト**
```python
# tests/test_scanner_episode.py
def test_extract_episode_half_width():
    assert YouTubeScanner._extract_episode_number("第1話") == 1

def test_extract_episode_full_width():
    assert YouTubeScanner._extract_episode_number("第１話") == 1

def test_extract_episode_zero_pad():
    assert YouTubeScanner._extract_episode_number("第01話") == 1
```

**4b. ストレージ整合性テスト**
```python
# tests/test_storage.py
def test_save_videos_merge():
    # IDベースで既存データとマージされることを確認
    pass

def test_file_lock():
    # 排他ロックが機能することを確認
    pass
```

**4c. キャッシュ動作テスト**
```python
# tests/test_scanner_cache.py
def test_cache_by_channel_only():
    # パターンが違っても同じチャンネルはキャッシュ共有される
    pass
```

**関連ファイル：**
- `ytinfo/core/storage.py`
- `requirements.txt` (pytest追加)

---

### 🟡 中優先度（Phase 2b）

#### 5. 正規表現ライブラリの統一
**目的：** `requirements.txt` の `regex` パッケージを実際に使用

**変更内容：**
- `import re` → `import regex as re` に統一
- メリット：Unicodeプロパティ、重複マッチなど高度な正規表現が使える

**関連ファイル：**
- `ytinfo/core/scanner.py`
- `video_analysis.py`
- `tests/*.py`

---

#### 6. パッケージング設定
**目的：** `pip install -e .` で開発インストール可能にする

**ファイル作成：**
- `pyproject.toml` - パッケージ情報、依存関係
- エントリーポイント：`[project.scripts]` で `ytinfo = "ytinfo.cli:main"`

**内容：**
```toml
[project]
name = "ytinfo"
version = "0.2.0"
description = "YouTube series tracking CLI tool"
dependencies = [
    "yt-dlp>=2025.12.8",
    "click>=8.1.0",
    "regex>=2024.1.10",
]

[project.scripts]
ytinfo = "ytinfo.cli:main"
```

**関連ファイル：**
- `pyproject.toml` （新規作成）

---

#### 7. リッチUI導入（オプション）
**目的：** コンソール出力の可読性向上

**オプション案：**
- `rich` ライブラリ導入
- カラー表示、テーブル表示、プログレスバー
- Phase 2ではスキップ可（Phase 3や将来対応でも良い）

---

### 🟢 低優先度（Phase 2c・将来）

#### 8. 並列処理機能
**目的：** 大規模チャンネルでのパフォーマンス向上

**候補（将来的な改善）：**
- `concurrent.futures` で複数パターンの同時スキャン
- 優先度低：現状でも十分高速

---

#### 9. メタデータ強化
**目的：** より高度なフィルタリングが可能に

**候補（将来的な改善）：**
- `upload_date` を保存
- `view_count`, `category` など
- フィルター機能：`list --upload-date 2025-01-01` など

---

#### 10. シリーズ名自動命名改善
**目的：** 複雑な正規表現でも適切なシリーズ名を生成

**現状の問題：**
- `pattern.replace("\d+", "n")` では括弧やフラグで破綻

**改善案（将来的に）：**
- よりスマートな命名ロジック
- ユーザー指定のシリーズ名を必須にしても良い

---

## 実装順序（Phase 2）

### Phase 2a: 高優先度タスク（完了 ✅）

1. **タスク1：キャッシュ最適化**
   - ✅ 実装完了 (コミット 616dad0)
   - ✅ テスト完了（手動）
   - ✅ 問題なし確認
   - ✅ コミット済み

2. **タスク2：エピソード番号抽出強化**
   - ✅ 実装完了 (コミット f245f47)
   - ✅ テスト完了（全角数字、ゼロ埋め、11件全部合格）
   - ✅ 問題なし確認
   - ✅ コミット済み

3. **タスク3：ファイルロック導入**
   - ✅ 実装完了 (コミット 11486c9)
   - ✅ テスト完了（portalocker動作確認）
   - ✅ 問題なし確認
   - ✅ コミット済み

4. **タスク4：テストスイート構築**
   - ✅ pytest導入 (コミット a6d92cb)
   - ✅ テスト実装（18件全部）
   - ✅ 全テスト合格（18/18 passing）
   - ✅ コミット済み
   - ✅ バグ修正：`Storage.save_videos()` が `self.save()` を呼び出していなかった問題を修正

**Phase 2a 総コミット**: 4コミット
```
a6d92cb test: add pytest test suite
11486c9 feat: add file locking for concurrent write protection
f245f47 feat: support full-width numbers in episode extraction
616dad0 feat: optimize cache to be channel-based instead of pattern-based
```

---

### Phase 2b: 中優先度タスク（未対応）

5. **タスク5：正規表現ライブラリ統一**
   - [ ] `import regex as re` に変更
   - [ ] 全ファイルで統一
   - [ ] テスト合格
   - [ ] コミット

6. **タスク6：パッケージング設定**
   - [ ] `pyproject.toml` 作成
   - [ ] `pip install -e .` をテスト
   - [ ] 動作確認
   - [ ] コミット

### Phase 2c: 低優先度・将来タスク（未対応）

7-10. リッチUI・並列処理・メタデータ・シリーズ名改善
  - 一旦Phase 2完了後に検討

---

## コードレビュー 2025-12-22（外部レビュー3件）

### レビュー概要

2025-12-22に実施された3件の独立したコードレビューの結果を以下にまとめる。いずれのレビューも**ファイルロック実装の致命的欠陥**を指摘している。

**レビューレポート：**
1. VibeDevstral2 - 総合的コード品質評価（好意的・建設的）
2. opencode+gemini3flash - 致命的欠陥重点指摘（批判的）
3. crush+gemini3flash - 深刻問題と設計欠陥指摘（批判的）

---

### ⚠️ 重大・致命的な問題（CRITICAL）

#### **CRITICAL-1: ファイルロックの致命的実装欠陥** 🚨

**`storage.py:53` の `save()` メソッド**

現在の実装（Phase 2aで導入済み `portalocker`）：
```python
with open(self.state_file, "w", encoding="utf-8") as f:
    # open("w") でファイルを開いた直後 = 既に空になっている
    portalocker.lock(f, portalocker.LOCK_EX)  # ロック取得はその後
    json.dump(self.state, f, indent=2, ensure_ascii=False)
```

**致命的問題：**
- **[重大]** `open(..., "w")` は**呼び出し時点で即座にファイルを空にする**（truncate）
- **[重大]** **ロック取得前にファイルが空になった瞬間**、別プロセスがそのファイルを読み込むと**データ消失が伝播**する
- **[結果]** 複数プロセス同時実行でデータ破損・消失の危険性

**指摘された根本原因：**
```
+---------+                    +---------+
| Process |  open("w")         | Process |
|    A    | -----------------> |    B    |
|         |  (ファイル空になる)  |         |
|         |                    |         |
|         |                    | 読み込み |
|         |  ロック取得 (後)    | (空データ)|
+---------+                    +---------+
```

**修正方針（3案）：**

**案1（推奨）：アトミックな書き込み（一時ファイル→リネーム）**
```python
def save(self):
    temp_file = self.state_file + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        portalocker.lock(f, portalocker.LOCK_EX)
        json.d
        portalocker.lock(f, portalocker.LOCK_EX)
        json.dump(self.state, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, self.state_file)  # アトミック操作
```

**案2：専用ロックファイル方式**
```python
lock_file = self.state_file + ".lock"
with open(lock_file, "w") as lock_f:
    portalocker.lock(lock_f, portalocker.LOCK_EX)
    try:
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=2, ensure_ascii=False)
    finally:
        portalocker.unlock(lock_f)
```

**案3：`"r+"` モードでの書き込み**
```python
with open(self.state_file, "r+", encoding="utf-8") as f:
    portalocker.lock(f, portalocker.LOCK_EX)
    f.seek(0)
    json.dump(self.state, f, indent=2, ensure_ascii=False)
    f.truncate()  # 書き込み後にサイズ調整
```

【結論】案1（アトミック書き込み）が最も安全で推奨される。

---

#### **CRITICAL-2: データ損失リスク（`load()` メソッド）**🚨

```python
# storage.py:46
except (json.JSONDecodeError, OSError):
    self.state = {"channels": {}}  # 無条件で全データ削除
```

**致命的問題：**
- **[重大]** JSON損傷時に**ユーザーに無断で全データ初期化**（データ消失）
- **[重大]** バックアップもエラーログもない
- **[結果]** 権限エラーでもデータ消失、破損ファイルの調査不能

**修正方針：**
```python
except (json.JSONDecodeError, OSError) as e:
    # 1. エラー詳細をログ出力
    logger.error(f"Failed to load state: {e}, file: {self.state_file}")

    # 2. 破損ファイルをバックアップとして隔離
    backup_file = self.state_file + f".backup.{int(time.time())}"
    if os.path.exists(self.state_file):
        shutil.copy(self.state_file, backup_file)

    # 3. ユーザーに修復を通知
    print(f"Warning: Could not load state file. See log for details.")
    print(f"A backup of the corrupt file is saved to: {backup_file}")
    print(f"Processing will continue with empty state.")

    self.state = {"channels": {}}
```

---

#### **CRITICAL-3: データ構造の脆弱性**

**現在の実装：**
```python
state["channels"][name]["series"][name]  # タイポで KeyError
```

**問題：**
- **[中]** 深いネスト辞書（タイポで `KeyError`）
- **[中]** `Dict[str, Any]` で**型の安全性ゼロ**（指摘："地雷原"）
- **[中]** ビジネスロジックとデータ構造が密結合

**修正方針（`dataclasses` 導入）：**
```python
@dataclass
class Video:
    id: str
    title: str
    url: str
    episode_number: Optional[int] = None

@dataclass
class Series:
    name: str
    videos: List[Video] = field(default_factory=list)

@dataclass
class Channel:
    name: str
    series: Dict[str, Series] = field(default_factory=dict)

@dataclass
class State:
    channels: Dict[str, Channel] = field(default_factory=dict)
```

---

### ⚠️ CRITICAL問題に対応する新しいPhase

**新しい優先順位：Phase 2優先順位を再検討**

#### **🔴 Phase EX: 重大障害修正（超最優先）**

**前提：** 既存Phase 2a（ファイルロック導入 コミット11486c9）で導入された `portalocker` ベースロッキングには上記の致命的欠陥がある。

**EX-1: ファイルロックの根本的修正** 🚨
- [ ] CRITICAL-1 の修正（アトミック書き込み採用）
- [ ] CRITICAL-2 の修正（エラー時のデータ保護）
- [ ] ロックファイル方式からアトミック書き込みに移行
- 参考：コミット11486c9の実装では**データ消失の危険性が残っている**

**EX-2: 実際の並列実行テスト**🚨
現在の `test_storage.py` の `test_concurrent_save`:
```python
def test_concurrent_save():
    storage1.save_videos(...)
    storage2.save_videos(...)
```
→ **実際には逐次実行であり、並列競合をテストできていない**

修正方針：
```python
import multiprocessing

def test_concurrent_save_real():
    def worker():
        # 別プロセスで保存
        Storage(...).save_videos(...)

    processes = [multiprocessing.Process(target=worker) for _ in range(5)]
    [p.start() for p in processes]
    [p.join() for p in processes]
    # データ整合性を検証
```

**EX-3: データ構造スキーマ化**
- [ ] CRITICAL-3 の修正（`dataclasses` 導入）
- [ ] ビジネスロジックとデータ構造分離
- [ ] `Dict[str, Any]` 排除

---

### 🟡 Phase 2b修正版：中優先度タスク

#### 4. **正規表現ライブラリの統一**（同左）
- [ ] `import regex as re` に変更（`scanner.py`, `video_analysis.py`, `tests/*.py`）
- [ ] 全ファイルで統一
- [ ] Unicodeプロパティ、重複マッチ活用

#### 5. **パッケージング設定**（同左）
- [ ] `pyproject.toml` 作成
- [ ] Python 3.8+ のバージョン指定
- [ ] エントリーポイント定義
- [ ] `pip install -e .` テスト

#### 6. **CI/CDパイプライン導入**（新規）
- [ ] `.github/workflows/` 作成
- [ ] テスト自動実行（push/PR時）
- [ ] コード品質チェック（mypy, black, isort）
- [ ] カバレッジレポート

---

### 🟢 Phase 2c:低優先度・将来タスク（更新）

#### 7. **エラーハンドリング改善**（新規）
```python
# cli.py の例外握りつぶし修正
try:
    # 処理
except Exception as e:
    logger.error(f"詳細エラー: {e}")
    raise click.ClickException(f"Error: {e}")  # スタックトレース表示
```

#### 8. **キャッシュ戦略最適化**（新規）
- [ ] エピソード番号抽出結果をキャッシュ
- [ ] TTLを設定可能に（`scanner.py`）

#### 9. **CLI冗長性解消**（新規）
```python
# cli_utils.py で共通処理抽出
def validate_channel_and_pattern(ctx, param, value):
    # scan / diff 共通バリデーション
    ...

def init_storage_and_scanner():
    # 共通初期化処理
    ...
```

#### 10. **リッチUI導入**（オプション・同左）
- [ ] `rich` ライブラリ導入（カラー出力、プログレスバー）
- Phase 3対応でも可

---

## 実装順序（新たに検討）

### ⚠️ Phase EX: 重大障害修正（最優先）
- [ ] **EX-1: ファイルロックの致命的欠陥修正**（アトミック書き込み）
- [ ] **EX-2: 並列実行テスト実装**（`multiprocessing` 使用）
- [ ] **EX-3: データ構造スキーマ化**（`dataclasses` 導入）

### 🟡 Phase 2b: 中優先度タスク
- [ ] タスク4: 正規表現ライブラリ統一
- [ ] タスク5: `pyproject.toml` 作成
- [ ] タスク6: GitHub Actions CI/CD

### 🟢 Phase 2c: 低優先度タスク
- [ ] タスク7: エラーハンドリング改善
- [ ] タスク8: キャッシュ戦略最適化
- [ ] タスク9: CLI冗長性解消
- [ ] タスク10: リッチUI導入（オプション）

---

## 重要な注意：Phase 2aの「完了」ステータスについて

⚠️ **注意：** Phase 2aのタスク3「ファイルロック導入」は「完了済み」だが、レビューで指摘された通り、その実装には**致命的欠陥**がある。

**コミット 11486c9** で導入された `portalocker` ロッキングは：
- ✅ `portalocker` を使ったファイルロック機構は正しく動作
- ❌ **しかし `open("w")` の使用によりデータ損失リスクが残る**
- ❌ `load()` エラー時のデータ保護対策が不十分

よって、Phase 2aの「完了」は、**機能としては一通り実装されたが、安全性の観点では不完全**と認識すべき。

---

## コミットメッセージ例（英語推奨） - 更新版

【重大障害修正用】
```bash
# ファイルロック修正（Critical Fix）
git commit -m "FIX: implement atomic file writes for state file safety

CRITICAL FIX: Replace portalocker-based locking with atomic write pattern
to prevent data corruption in concurrent scenarios.

Changes:
- Use temporary file + os.replace() for atomic writes
- Addresses race condition where file is truncated before lock acquired
- Add proper error handling and backup on load failure
- Add real multi-process concurrent save tests

Ref: Code review findings 2025-12-22"

# データ構造改善
git commit -m "feat: add schema-based state management using dataclasses

- Replace Dict[str, Any] with typed dataclasses (State, Channel, Series, Video)
- Improve type safety and reduce KeyError risk
- Separate business logic from data structure
- Add validation for required fields"
```

【通常機能用】
```bash
# CI/CD導入
git commit -m "ci: add GitHub Actions workflow for automated testing

- Add .github/workflows/test.yml
- Run pytest on push/PR to main branch
- Add mypy, black, isort code quality checks
- Generate test coverage report
- Badge added to README.md"
```

---

## 確認事項（更新版）

- [x] Phase 2a一通り完了（ただしファイルロックに致命的欠陥あり）
- [⚠️] **CRITICAL問題未対応**（ファイルロック、データ保護、並列テスト）
- [ ] Phase 2b未対応（正規表現、パッケージング、CI/CD）
- [ ] Phase 2c未対応（エラーハンドリング、キャッシュ最適化）
- [⚠️] **最も優先すべきは**：Phase EX（重大障害修正）

---

**作成・更新日：** 2025-12-22
**レビュー対応日：** 2025-12-22
**最新優先度：** **Phase EX（重大障害修正）** >> Phase 2b > Phase 2c