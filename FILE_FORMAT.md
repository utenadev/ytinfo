# 状態ファイルフォーマット

## 決定: JSON階層型

### state.json
```json
{
  "channels": {
    "@MechanicalMarie": {
      "channel_id": "UCiXT41KG_jxm1z-3T2ecyog",
      "last_scanned": "2025-12-21T10:00:00Z",
      "series": {
        "ミニアニメ": {
          "pattern": "⚙ミニアニメ⚙ 第\\d+話",
          "last_updated": "2025-12-21T10:00:00Z",
          "video_count": 12,
          "videos": [
            {
              "episode": 11,
              "title": "TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第11話│TVアニメ放送＆配信開始中",
              "url": "https://youtube.com/watch?v=X5ipk86IKhw",
              "id": "X5ipk86IKhw",
              "duration": 204.0,
              "added_at": "2025-12-21T10:00:00Z"
            }
          ]
        },
        "次回予告": {
          "pattern": "第\\d+話「.*?」WEB次回予告",
          "last_updated": "2025-12-21T10:05:00Z",
          "video_count": 12,
          "videos": [
            {
              "episode": 12,
              "title": "TVアニメ『機械じかけのマリー』第12話「さようならマリー」WEB次回予告映像",
              "url": "https://youtube.com/watch?v=t8cItH4BtWM",
              "id": "t8cItH4BtWM",
              "duration": 31.0,
              "added_at": "2025-12-21T10:05:00Z"
            }
          ]
        }
      }
    }
  }
}
```

### フィールド説明

#### ルート
- `channels`: チャンネル別データの連想配列

#### チャンネルオブジェクト
- `@handle`: チャンネル名（キーとして使用）
  - `channel_id`: YouTubeチャンネルID（UCxxxxx）
  - `last_scanned`: 最終スキャン日時（ISO 8601形式）
  - `series`: シリーズ別データ

#### シリーズオブジェクト
- `シリーズ名`: シリーズ名（キーとして使用）
  - `pattern`: このシリーズに使用された正規表現
  - `last_updated`: 最終更新日時
  - `video_count`: 現在の動画数
  - `videos`: 動画配列（エピソード番号順）

#### ビデオオブジェクト
- `episode`: エピソード番号（抽出に失敗した場合はnull）
- `title`: 完全なタイトル
- `url`: YouTubeの再生URL
- `id`: YouTube Video ID
- `duration`: 秒単位の再生時間
- `added_at`: state.jsonに追加された日時

### 利点
1. 構造が明確
2. エピソード番号でソート可能
3. 複数チャンネル・複数シリーズに対応
4. 正規表現パターンを保持（再スキャンの際に履歴として使用可能）

### 補足
- 日時はすべてUTC（ISO 8601形式）
- 動画配列はepisode昇順にソート
- エピソード番号抽出に失敗した場合: episode=null、last_updated末尾に追加