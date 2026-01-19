#!/usr/bin/env python3
"""テストスクリプト: yt-dlpの高速動作確認"""
import subprocess
import regex as re

# 生成AIのためのヘルパーツール
# YouTubeチャンネルの動画一覧を素早く取得するテスト

try:
    cmd = [
        "yt-dlp",
        "--extract-flat",
        "--flat-playlist",
        "--quiet",
        "--no-warnings",
        "--print", "%(title)s\t%(id)s\t%(webpage_url)s",
        "-I", "1:5",  # 最初の5件
        "https://www.youtube.com/@MechanicalMarie/videos",
    ]
    result = subprocess.run(cmd, capture_output=True, timeout=30, text=True)
    print("yt-dlp実行完了")
    print("出力行数:", len(result.stdout.splitlines()))
    print("最初の3行:")
    for i, line in enumerate(result.stdout.strip().splitlines()[:3]):
        print(f"{i+1}. {line}")

    # ミニアニメのチェック
    videos = [line.split("\t") for line in result.stdout.strip().splitlines() if "\t" in line]
    matches = [v for v in videos if re.search(r'⚙ミニアニメ⚙ 第\d+話', v[0])]
    print(f"\nミニアニメマッチ数: {len(matches)}")
    for title, vid, url in matches[:3]:
        print(f"  {title}")

except Exception as e:
    print(f"エラー: {e}")