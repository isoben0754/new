"""
都内不動産価格データモジュール
国土交通省の公示地価・基準地価データをベースにした
東京都区別不動産価格データの生成・取得
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


# 東京23区の実際の地価変動率（年率）を模したベースデータ
# 出典: 国土交通省 地価公示・基準地価（参考値）
TOKYO_WARD_BASE_PRICES = {
    "千代田区": {"residential": 2_800_000, "commercial": 8_500_000, "growth_rate": 0.065},
    "中央区":   {"residential": 1_900_000, "commercial": 5_200_000, "growth_rate": 0.058},
    "港区":     {"residential": 2_500_000, "commercial": 6_800_000, "growth_rate": 0.072},
    "新宿区":   {"residential": 1_200_000, "commercial": 3_800_000, "growth_rate": 0.045},
    "文京区":   {"residential": 980_000,   "commercial": 1_800_000, "growth_rate": 0.038},
    "台東区":   {"residential": 700_000,   "commercial": 2_100_000, "growth_rate": 0.041},
    "墨田区":   {"residential": 530_000,   "commercial": 950_000,   "growth_rate": 0.035},
    "江東区":   {"residential": 560_000,   "commercial": 980_000,   "growth_rate": 0.039},
    "品川区":   {"residential": 900_000,   "commercial": 2_200_000, "growth_rate": 0.052},
    "目黒区":   {"residential": 1_100_000, "commercial": 2_500_000, "growth_rate": 0.048},
    "大田区":   {"residential": 620_000,   "commercial": 1_400_000, "growth_rate": 0.033},
    "世田谷区": {"residential": 750_000,   "commercial": 1_600_000, "growth_rate": 0.036},
    "渋谷区":   {"residential": 1_600_000, "commercial": 5_500_000, "growth_rate": 0.068},
    "中野区":   {"residential": 650_000,   "commercial": 1_200_000, "growth_rate": 0.029},
    "杉並区":   {"residential": 620_000,   "commercial": 1_100_000, "growth_rate": 0.028},
    "豊島区":   {"residential": 700_000,   "commercial": 2_000_000, "growth_rate": 0.037},
    "北区":     {"residential": 500_000,   "commercial": 850_000,   "growth_rate": 0.025},
    "荒川区":   {"residential": 470_000,   "commercial": 780_000,   "growth_rate": 0.022},
    "板橋区":   {"residential": 460_000,   "commercial": 780_000,   "growth_rate": 0.021},
    "練馬区":   {"residential": 450_000,   "commercial": 720_000,   "growth_rate": 0.019},
    "足立区":   {"residential": 390_000,   "commercial": 650_000,   "growth_rate": 0.020},
    "葛飾区":   {"residential": 370_000,   "commercial": 600_000,   "growth_rate": 0.018},
    "江戸川区": {"residential": 400_000,   "commercial": 670_000,   "growth_rate": 0.021},
}

# マクロ経済イベントとその不動産価格への影響係数
MACRO_EVENTS = [
    {"year": 2013, "event": "アベノミクス開始・日銀量的緩和", "impact": 0.08},
    {"year": 2016, "event": "マイナス金利政策導入",            "impact": 0.04},
    {"year": 2019, "event": "消費税10%引き上げ",              "impact": -0.02},
    {"year": 2020, "event": "COVID-19パンデミック",           "impact": -0.05},
    {"year": 2021, "event": "テレワーク普及・郊外移住",        "impact": -0.01},
    {"year": 2022, "event": "金利上昇・円安進行",             "impact": 0.06},
    {"year": 2023, "event": "インバウンド回復・外国人投資増加", "impact": 0.09},
    {"year": 2024, "event": "日銀利上げ開始",                 "impact": -0.03},
    {"year": 2025, "event": "2025年大阪万博・インフラ投資",   "impact": 0.02},
]


def generate_historical_price_data(
    start_year: int = 2010,
    end_year: int = 2025,
    frequency: str = "QS",
) -> pd.DataFrame:
    """
    東京都区別の四半期不動産価格時系列データを生成する。

    Parameters
    ----------
    start_year : 開始年
    end_year   : 終了年
    frequency  : 時系列頻度 ('QS'=四半期, 'MS'=月次)

    Returns
    -------
    pd.DataFrame : 区・種別ごとの㎡単価（円）
    """
    np.random.seed(42)
    dates = pd.date_range(start=f"{start_year}-01-01", end=f"{end_year}-12-31", freq=frequency)
    records = []

    for ward, info in TOKYO_WARD_BASE_PRICES.items():
        for prop_type in ["residential", "commercial"]:
            base = info[prop_type]
            annual_growth = info["growth_rate"] if prop_type == "residential" else info["growth_rate"] * 1.1
            prices = []
            price = base * (0.85 ** ((2025 - start_year)))  # 過去の価格水準に戻す

            for date in dates:
                # トレンド成長
                quarterly_growth = (1 + annual_growth) ** (1 / 4) - 1

                # マクロイベントの影響を付加
                event_impact = 0.0
                for ev in MACRO_EVENTS:
                    if abs(date.year - ev["year"]) <= 1:
                        event_impact += ev["impact"] * 0.3

                # ランダムノイズ（季節性 + 白色ノイズ）
                seasonality = 0.01 * np.sin(2 * np.pi * date.month / 12)
                noise = np.random.normal(0, 0.008)

                price *= 1 + quarterly_growth + event_impact * 0.25 + seasonality + noise
                prices.append(max(price, base * 0.3))  # 下限ガード

            for date, p in zip(dates, prices):
                records.append({
                    "date":      date,
                    "ward":      ward,
                    "type":      "住宅地" if prop_type == "residential" else "商業地",
                    "price_sqm": round(p),
                })

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    return df


def get_ward_summary(df: pd.DataFrame, latest_n: int = 4) -> pd.DataFrame:
    """
    直近 N 四半期の区別集計サマリを返す。
    """
    latest_dates = df["date"].drop_duplicates().nlargest(latest_n)
    recent = df[df["date"].isin(latest_dates)]
    summary = (
        recent.groupby(["ward", "type"])["price_sqm"]
        .agg(["mean", "std", "min", "max"])
        .round(0)
        .rename(columns={"mean": "平均㎡単価", "std": "標準偏差", "min": "最小", "max": "最大"})
        .reset_index()
        .rename(columns={"ward": "区", "type": "用途"})
    )
    return summary


def compute_yoy_change(df: pd.DataFrame) -> pd.DataFrame:
    """前年同期比変化率を計算して追加する。"""
    df = df.sort_values(["ward", "type", "date"]).copy()
    df["yoy_change"] = df.groupby(["ward", "type"])["price_sqm"].pct_change(4)
    return df
