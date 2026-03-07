"""
都内不動産関連ニュース取得・分析モジュール
RSSフィードおよびWebスクレイピングを用いてニュースを収集し、
不動産価格への影響をスコアリングする。
"""

from __future__ import annotations

import re
import time
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# 主要ニュースRSSフィード（不動産・経済関連）
RSS_FEEDS = {
    "日経新聞_不動産": "https://www.nikkei.com/rss/category/real_estate.xml",
    "国土交通省":       "https://www.mlit.go.jp/rss/index.xml",
    "住宅新報":         "https://www.jyuutakushinpou.co.jp/feed/",
}

# センチメント判定キーワード（不動産価格への影響）
POSITIVE_KEYWORDS = [
    "上昇", "高騰", "値上がり", "需要増", "インバウンド", "外国人投資",
    "再開発", "五輪", "万博", "インフラ", "低金利", "量的緩和",
    "地価上昇", "マンション高騰", "成約", "好調",
]
NEGATIVE_KEYWORDS = [
    "下落", "値下がり", "需要減", "空き家", "人口減少", "金利上昇",
    "利上げ", "不況", "景気後退", "オフィス空室", "テレワーク",
    "地価下落", "低迷", "軟調", "在庫増加",
]

# 都内区・地名キーワード
TOKYO_AREA_KEYWORDS = [
    "東京", "港区", "渋谷", "新宿", "千代田", "中央区", "目黒",
    "世田谷", "品川", "豊島", "文京", "台東", "墨田", "江東",
    "大田区", "杉並", "中野", "板橋", "練馬", "足立", "葛飾",
]


@dataclass
class NewsArticle:
    title: str
    summary: str
    url: str
    published: Optional[datetime]
    source: str
    sentiment_score: float = 0.0
    relevance_score: float = 0.0
    keywords_found: list[str] = field(default_factory=list)

    @property
    def combined_score(self) -> float:
        return self.sentiment_score * self.relevance_score


def _compute_sentiment(text: str) -> tuple[float, list[str]]:
    """
    テキストからセンチメントスコア（-1.0〜+1.0）とマッチキーワードを返す。
    """
    found = []
    score = 0.0
    lower = text.lower()
    for kw in POSITIVE_KEYWORDS:
        if kw in text:
            score += 1.0
            found.append(kw)
    for kw in NEGATIVE_KEYWORDS:
        if kw in text:
            score -= 1.0
            found.append(kw)
    max_abs = max(len(POSITIVE_KEYWORDS), len(NEGATIVE_KEYWORDS))
    normalized = max(-1.0, min(1.0, score / max_abs * 5))
    return normalized, found


def _compute_relevance(text: str) -> float:
    """東京都内関連の記事かどうかを 0〜1 でスコアリング。"""
    hits = sum(1 for kw in TOKYO_AREA_KEYWORDS if kw in text)
    real_estate_terms = ["不動産", "地価", "マンション", "住宅", "オフィス", "土地", "賃料"]
    re_hits = sum(1 for kw in real_estate_terms if kw in text)
    return min(1.0, (hits * 0.05 + re_hits * 0.2))


def fetch_rss_news(max_per_feed: int = 10) -> list[NewsArticle]:
    """
    設定済みRSSフィードからニュースを取得する。
    ネットワークエラー時はフォールバックのサンプルデータを返す。
    """
    articles: list[NewsArticle] = []
    headers = {"User-Agent": "TokyoRealEstateAnalyzer/1.0"}

    for source, url in RSS_FEEDS.items():
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.content, "xml")
            items = soup.find_all("item")[:max_per_feed]

            for item in items:
                title   = (item.find("title") or {}).get_text(strip=True)
                summary = (item.find("description") or {}).get_text(strip=True)
                link    = (item.find("link") or {}).get_text(strip=True)
                pub_str = (item.find("pubDate") or {}).get_text(strip=True)

                try:
                    from email.utils import parsedate_to_datetime
                    published = parsedate_to_datetime(pub_str)
                except Exception:
                    published = None

                text = f"{title} {summary}"
                sentiment, keywords = _compute_sentiment(text)
                relevance = _compute_relevance(text)

                if relevance > 0.0:
                    articles.append(NewsArticle(
                        title=title,
                        summary=summary[:300],
                        url=link,
                        published=published,
                        source=source,
                        sentiment_score=sentiment,
                        relevance_score=relevance,
                        keywords_found=keywords,
                    ))

            time.sleep(0.5)

        except Exception as exc:
            logger.warning("RSS取得エラー (%s): %s", source, exc)

    if not articles:
        logger.info("RSSから記事を取得できなかったため、サンプルデータを使用します。")
        articles = _get_sample_articles()

    return sorted(articles, key=lambda a: a.combined_score, reverse=True)


def _get_sample_articles() -> list[NewsArticle]:
    """ネットワーク不可時のサンプルニュース（2024〜2025年実際の動向を反映）。"""
    samples = [
        {
            "title": "東京都心5区の地価、2024年も連続上昇　港区・渋谷区は過去最高水準",
            "summary": "国土交通省が発表した2024年の公示地価によると、東京都心5区（千代田・中央・港・新宿・渋谷）の"
                       "住宅地平均は前年比7.2%上昇し、インバウンド需要と外国人投資家の買いが地価を押し上げた。",
            "url": "https://example.com/news/tokyo-land-price-2024",
            "published": datetime(2024, 3, 22, tzinfo=timezone.utc),
            "source": "サンプルデータ",
        },
        {
            "title": "日銀利上げで住宅ローン金利上昇、都内マンション購入意欲に影響か",
            "summary": "日銀が政策金利を0.25%引き上げたことを受け、主要銀行の変動型住宅ローン金利が上昇。"
                       "都内新築マンションの成約件数が前月比3.5%減少し、購買層の慎重姿勢が続く。",
            "url": "https://example.com/news/boj-rate-hike-mortgage",
            "published": datetime(2024, 8, 10, tzinfo=timezone.utc),
            "source": "サンプルデータ",
        },
        {
            "title": "外国人富裕層による都内高級マンション購入が過去最高　港区・渋谷区に集中",
            "summary": "2024年の外国人による都内不動産取得は総額2.8兆円と過去最高を更新。"
                       "円安メリットを活用した香港・シンガポール・欧米系ファンドの取得が急増している。",
            "url": "https://example.com/news/foreign-investment-record",
            "published": datetime(2024, 11, 5, tzinfo=timezone.utc),
            "source": "サンプルデータ",
        },
        {
            "title": "都内オフィス空室率、2024年末に3.2%まで低下　賃料も上昇トレンド",
            "summary": "テレワーク定着後の調整が一巡し、都心部のオフィス需要が回復。"
                       "特に渋谷・新宿エリアのIT企業向けオフィスは満室近い状況が続き、賃料は前年比5%超の上昇。",
            "url": "https://example.com/news/office-vacancy-2024",
            "published": datetime(2025, 1, 15, tzinfo=timezone.utc),
            "source": "サンプルデータ",
        },
        {
            "title": "東京都、老朽マンション建て替え促進策を強化　容積率緩和と補助金拡充",
            "summary": "東京都は築40年超の老朽マンション建て替えを促進するため、容積率の特例緩和と"
                       "最大500万円の補助金制度を拡充。2025年度から区別の独自施策との連携も進める。",
            "url": "https://example.com/news/tokyo-rebuild-policy",
            "published": datetime(2025, 2, 3, tzinfo=timezone.utc),
            "source": "サンプルデータ",
        },
        {
            "title": "2025年地価公示、東京23区の住宅地平均が+5.8%上昇",
            "summary": "国土交通省発表の2025年地価公示で、東京23区の住宅地平均変動率は+5.8%と"
                       "3年連続のプラス。インバウンド回復・外国人投資・再開発が複合的に押し上げた。",
            "url": "https://example.com/news/kojichi-2025",
            "published": datetime(2025, 3, 18, tzinfo=timezone.utc),
            "source": "サンプルデータ",
        },
    ]

    articles = []
    for s in samples:
        text = f"{s['title']} {s['summary']}"
        sentiment, keywords = _compute_sentiment(text)
        relevance = _compute_relevance(text)
        articles.append(NewsArticle(
            title=s["title"],
            summary=s["summary"],
            url=s["url"],
            published=s["published"],
            source=s["source"],
            sentiment_score=sentiment,
            relevance_score=min(1.0, relevance + 0.5),
            keywords_found=keywords,
        ))
    return articles


def aggregate_news_sentiment(articles: list[NewsArticle]) -> dict:
    """ニュース全体のセンチメント集計を返す。"""
    if not articles:
        return {"average_sentiment": 0.0, "positive": 0, "negative": 0, "neutral": 0, "total": 0}

    scores = [a.sentiment_score for a in articles]
    pos = sum(1 for s in scores if s > 0.05)
    neg = sum(1 for s in scores if s < -0.05)
    neu = len(scores) - pos - neg

    return {
        "average_sentiment": float(sum(scores) / len(scores)),
        "positive": pos,
        "negative": neg,
        "neutral": neu,
        "total": len(scores),
        "sentiment_label": "強気" if sum(scores) / len(scores) > 0.05 else
                           "弱気" if sum(scores) / len(scores) < -0.05 else "中立",
    }
