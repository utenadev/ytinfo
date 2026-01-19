#!/usr/bin/env python3
"""
動画メタ情報分析スクリプト
YouTubeチャンネルの動画をカテゴリ分類してパターン分析
"""

import regex as re
from collections import defaultdict
from typing import Dict, List, Tuple

# 取得したメタ情報
video_data = """NA	TVアニメ『機械じかけのマリー』第12話「さようならマリー」WEB次回予告映像	NA	31.0	t8cItH4BtWM
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第11話│TVアニメ放送＆配信開始中	NA	204.0	X5ipk86IKhw
NA	TVアニメ『機械じかけのマリー』第11話「忘れられたマリー」WEB次回予告映像	NA	31.0	wFCgugjrG6Y
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第10話│TVアニメ放送＆配信開始中	NA	191.0	odAogVQIDGw
NA	TVアニメ『機械じかけのマリー』第10話「諦めるマリー」WEB次回予告映像	NA	31.0	6v5h4QFmyJI
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第9話│TVアニメ放送＆配信開始中	NA	179.0	6zKBQTP5o6U
NA	TVアニメ『機械じかけのマリー』第9話「嘘と秘密がバレたマリー」WEB次回予告映像	NA	31.0	dJE_m-8MlAI
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第8話│TVアニメ放送＆配信開始中	NA	202.0	_Ucnhmk5MUc
NA	TVアニメ『機械じかけのマリー』第8話「南の島のマリー」WEB次回予告映像	NA	31.0	Xkuy7ckBCgo
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第7話│TVアニアメ放送＆配信開始中	NA	213.0	mkPBikSPS6k
NA	TVアニメ『機械じかけのマリー』エンディングテーマ「Cross heart〜偽りのない気持ち」視聴動画	NA	207.0	szm3u3vD_zw
NA	TVアニメ『機械じかけのマリー』第7話「闘うマリー」WEB次回予告映像	NA	31.0	-fZibuL_Z90
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第6話│TVアニメ放送＆配信開始中	NA	151.0	yuNsVbh6SBg
NA	TVアニメ『機械じかけのマリー』第6話「囚われのマリー」WEB次回予告映像	NA	31.0	OxNXnAi0t5k
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第5話│TVアニメ放送＆配信開始中	NA	145.0	nwTbFL5TEgA
NA	TVアニメ『機械じかけのマリー』第5話「嫉妬するマリー」WEB次回予告映像	NA	31.0	nbdS1VXyY_k
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第4話│TVアニメ放送＆配信開始中	NA	133.0	Z6EcLgop-1A
NA	TVアニメ『機械じかけのマリー』ノンクレジットエンディング映像　⚙ マリー（CV：東山奈央）＆マリー２（CV：小清水亜美）「Cross heart〜偽りのない気持ち（duet ver.）」⚙	NA	91.0	tuHILmwcr_Q
NA	TVアニメ『機械じかけのマリー』第4話「恋するマリー」WEB次回予告映像	NA	28.0	sWlo5f2oTTY
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第3話│TVアニメ放送＆配信開始中	NA	194.0	st5tszuktJU
NA	TVアニメ『機械じかけのマリー』第3話「見破られるマリー」WEB次回予告映像│10月5日（日）より放送＆配信中	NA	28.0	c_9pCdkxa0U
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第2話│TVアニメ放送＆配信開始中	NA	161.0	WxL0AmJAl9I
NA	TVアニメ『機械じかけのマリー』第2話「疑われるマリー」WEB次回予告映像	NA	28.0	IFoP7gkrJ8
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第1話│TVアニメ放送＆配信開始中	NA	193.0	Ad4oJ14IZg0
NA	TVアニメ『機械じかけのマリー』ノンクレジットエンディング映像　⚙ マリー（CV：東山奈央）「Cross heart〜偽りのない気持ち」⚙	NA	91.0	oNMMum8vY60
NA	TVアニメ『機械じかけのマリー』ノンクレジットオープニング映像　⚙ 春茶「ホントトウソ」⚙	NA	91.0	dFOpi6ZSzS4
NA	TVアニメ『機械じかけのマリー』第1話「嘘と秘密にまみれたマリー」WEB次回予告映像│10月5日（日）より放送&amp;配信	NA	28.0	im0XFa-X_fc
NA	TVアニメ『機械じかけのマリー』 ⚙ミニアニメ⚙ 第0話│10月5日（日）よりTVアニメ放送＆配信開始	NA	183.0	C4WVhl5jkOc
NA	Anime "Mechanical Marie" Streaming Worldwide from October 2025.	NA	110.0	X0um7anNddA
NA	TVアニメ『機械じかけのマリー』第1弾PV　⚙ 2025年10月よりTOKYO MX、読売テレビ、BSフジにて放送⚙	NA	95.0	ai2lFZTq9d0
NA	Anime "Mechanical Marie"  ⚙Coming Fall 2025⚙	NA	76.0	lFyvbZHVQK4"""

def categorize_video(title: str, duration: float) -> str:
    """動画タイトルからカテゴリを判定"""
    # ④ミニアニメ
    if 'ミニアニメ' in title:
        return 'ミニアニメ'

    # ③次回予告
    if 'WEB次回予告' in title or '次回予告' in title:
        return '次回予告'

    # ②OP/ED
    if 'ノンクレジット' in title and ('オープニング' in title or 'エンディング' in title):
        return 'OP/ED'

    # ②OP/ED 視聴動画
    if '視聴動画' in title or 'テーマ' in title:
        return 'OP/ED'

    # ⑤それ以外（告知）
    if any(keyword in title for keyword in ['PV', 'Promotion', 'CM', '告知', '配信']):
        return '告知・PR'

    return 'その他'

def parse_videos(data: str) -> List[Dict]:
    """メタ情報をパース"""
    videos = []
    for line in data.strip().split('\n'):
        parts = line.split('\t')
        if len(parts) >= 5:
            videos.append({
                'channel': parts[0],
                'title': parts[1],
                'upload_date': parts[2],
                'duration': float(parts[3]) if parts[3] != 'NA' else 0,
                'id': parts[4]
            })
    return videos

def analyze_videos(videos: List[Dict]) -> Dict[str, any]:
    """動画を分析"""
    categories = defaultdict(list)
    pattern_insights = defaultdict(lambda: defaultdict(list))

    for video in videos:
        category = categorize_video(video['title'], video['duration'])
        categories[category].append(video)

        # パターン分析
        if category == 'ミニアニメ':
            # エピソード番号抽出
            episode_match = re.search(r'第(\d+)話', video['title'])
            if episode_match:
                ep_num = int(episode_match.group(1))
                pattern_insights['ミニアニメ']['episodes'].append(ep_num)
                pattern_insights['ミニアニメ']['pattern'] = '⚙ミニアニメ⚙ 第\\d+話'

        elif category == '次回予告':
            # エピソード番号抽出
            episode_match = re.search(r'第(\d+)話', video['title'])
            if episode_match:
                ep_num = int(episode_match.group(1))
                pattern_insights['次回予告']['episodes'].append(ep_num)
                pattern_insights['次回予告']['pattern'] = '第\\d+話「.*?」WEB次回予告'

    return {
        'categories': dict(categories),
        'stats': {cat: len(vids) for cat, vids in categories.items()},
        'patterns': dict(pattern_insights)
    }

def print_analysis(result: Dict):
    """分析結果を表示"""
    print("=" * 80)
    print("📊 メタ情報分析結果 (@MechanicalMarie - 最新31件)")
    print("=" * 80)

    print("\n📈 カテゴリ別分布:")
    for category, count in sorted(result['stats'].items(), key=lambda x: x[1], reverse=True):
        bar = '█' * count
        print(f"  {category:10s} [{count:2d}] {bar}")

    print("\n" + "=" * 80)
    print("📝 カテゴリ詳細")
    print("=" * 80)

    for category, videos in sorted(result['categories'].items(), key=lambda x: len(x[1]), reverse=True):
        print(f"\n【{category}】 ({len(videos)}件)")
        for idx, video in enumerate(reversed(videos), 1):
            print(f"  {idx:2d}. {video['title']}")
            print(f"      length: {video['duration']:.0f}s | ID: {video['id']}")

    print("\n" + "=" * 80)
    print("🔍 抽出パターン提案")
    print("=" * 80)

    patterns = result['patterns']
    if 'ミニアニメ' in patterns:
        minianime = patterns['ミニアニメ']
        print("\n【ミニアニメ】")
        print(f"  パターン: {minianime['pattern']}")
        print(f"  エピソード数: {len(minianime['episodes'])}")
        print(f"  エピソード番号: {sorted(minianime['episodes'])}")

    if '次回予告' in patterns:
        preview = patterns['次回予告']
        print("\n【次回予告】")
        print(f"  パターン: {preview['pattern']}")
        print(f"  エピソード数: {len(preview['episodes'])}")
        print(f"  エピソード番号: {sorted(preview['episodes'])}")

    print("\n" + "=" * 80)
    print("💡 CLIツールでの抽出例")
    print("=" * 80)
    print("""
# ミニアニメ全話を抽出
ytinfo scan @MechanicalMarie --pattern "⚙ミニアニメ⚙ 第\\d+話"

# 次回予告のみ
ytinfo scan @MechanicalMarie --pattern "第\\d+話「.*?」WEB次回予告"

# OP/ED映像を抽出
ytinfo scan @MechanicalMarie --pattern "(?:オープニング|エンディング).*?(?:映像|視聴動画)"

# 単純なエピソード番号指定
ytinfo scan @MechanicalMarie --pattern "第\\d+話"

# 告知・PR動画は特定不要と判断
# （シリーズ物でないため、手動確認で十分）
""")

if __name__ == '__main__':
    videos = parse_videos(video_data)
    analysis = analyze_videos(videos)
    print_analysis(analysis)