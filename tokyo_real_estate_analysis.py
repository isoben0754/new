"""
都内不動産価格変動分析・予測システム
========================================
東京23区の不動産価格データを分析し、ニュースセンチメントと組み合わせて
将来価格を予測・可視化するメインスクリプト。

使用方法:
    python tokyo_real_estate_analysis.py

出力:
    - tokyo_real_estate_analysis.png  (総合ダッシュボード)
    - tokyo_forecast_scenarios.png    (シナリオ別予測)
    - tokyo_ward_heatmap.png          (区別価格ヒートマップ)
    - analysis_report.txt             (テキストレポート)
"""

import sys
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns

# 日本語フォント設定（利用可能なフォントを自動検出）
import matplotlib.font_manager as _fm

_JP_FONTS = ["Noto Sans CJK JP", "Noto Sans JP", "IPAexGothic", "TakaoGothic",
             "MS Gothic", "Yu Gothic", "Hiragino Sans", "BIZ UDGothic"]
_available = {f.name for f in _fm.fontManager.ttflist}
_jp_font = next((f for f in _JP_FONTS if f in _available), None)
if _jp_font:
    plt.rcParams["font.family"] = _jp_font
else:
    try:
        import matplotlib_fontja  # noqa: F401
    except ImportError:
        try:
            import japanize_matplotlib  # noqa: F401
        except ImportError:
            plt.rcParams["font.family"] = ["DejaVu Sans", "sans-serif"]

from tokyo_real_estate_data import (
    generate_historical_price_data,
    get_ward_summary,
    compute_yoy_change,
    TOKYO_WARD_BASE_PRICES,
    MACRO_EVENTS,
)
from tokyo_real_estate_news import (
    fetch_rss_news,
    aggregate_news_sentiment,
)
from tokyo_real_estate_prediction import (
    train_ml_model,
    forecast_prices,
    generate_scenario_forecasts,
    compute_feature_importance,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# グローバル設定
OUTPUT_DIR = Path(".")
FORECAST_HORIZON = 8  # 8四半期 = 2年予測
FOCUS_WARDS = ["港区", "渋谷区", "新宿区", "世田谷区", "大田区"]  # 注目区


# ─────────────────────────────────────────
# 1. データ準備
# ─────────────────────────────────────────

def load_data() -> pd.DataFrame:
    logger.info("不動産価格データを生成中...")
    df = generate_historical_price_data(start_year=2010, end_year=2025)
    df = compute_yoy_change(df)
    logger.info(f"データ件数: {len(df):,} レコード / 期間: {df['date'].min().date()} 〜 {df['date'].max().date()}")
    return df


# ─────────────────────────────────────────
# 2. ニュース取得・センチメント分析
# ─────────────────────────────────────────

def analyze_news() -> dict:
    logger.info("ニュース取得・センチメント分析を実行中...")
    articles = fetch_rss_news(max_per_feed=15)
    sentiment = aggregate_news_sentiment(articles)
    logger.info(
        f"取得記事: {sentiment['total']} 件 | "
        f"強気: {sentiment['positive']} / 弱気: {sentiment['negative']} / 中立: {sentiment['neutral']} | "
        f"センチメント: {sentiment['sentiment_label']} ({sentiment['average_sentiment']:.3f})"
    )
    return {"articles": articles, "sentiment": sentiment}


# ─────────────────────────────────────────
# 3. 予測モデル学習
# ─────────────────────────────────────────

def train_models(df: pd.DataFrame, sentiment_score: float) -> dict:
    logger.info("予測モデルを学習中（アンサンブル: RF + GBM + Ridge）...")
    models = {}
    for ward in FOCUS_WARDS:
        for prop_type, label in [("住宅地", "住宅地"), ("商業地", "商業地")]:
            key = f"{ward}_{label}"
            series = (
                df[(df["ward"] == ward) & (df["type"] == prop_type)]
                .set_index("date")["price_sqm"]
                .sort_index()
            )
            if len(series) < 16:
                continue
            try:
                model_info = train_ml_model(series, model_type="ensemble")
                model_info["scenarios"] = generate_scenario_forecasts(
                    model_info, horizon=FORECAST_HORIZON
                )
                model_info["base_forecast"] = forecast_prices(
                    model_info,
                    horizon=FORECAST_HORIZON,
                    sentiment_adjustment=sentiment_score,
                )
                models[key] = model_info
                logger.info(f"  {key}: MAPE = {model_info['mape']*100:.2f}%")
            except Exception as e:
                logger.warning(f"  {key} の学習に失敗: {e}")
    return models


# ─────────────────────────────────────────
# 4. 可視化
# ─────────────────────────────────────────

def plot_main_dashboard(df: pd.DataFrame, models: dict, news_result: dict):
    """メインダッシュボード（6パネル）を出力する。"""
    fig = plt.figure(figsize=(22, 18))
    fig.suptitle("東京都内不動産価格変動分析ダッシュボード (2010–2027予測)",
                 fontsize=16, fontweight="bold", y=0.98)

    gs = fig.add_gridspec(3, 3, hspace=0.45, wspace=0.35)

    # ── Panel 1: 注目区の住宅地価格推移 ──
    ax1 = fig.add_subplot(gs[0, :2])
    colors = sns.color_palette("tab10", len(FOCUS_WARDS))
    for ward, color in zip(FOCUS_WARDS, colors):
        series = df[(df["ward"] == ward) & (df["type"] == "住宅地")].set_index("date")["price_sqm"]
        ax1.plot(series.index, series / 10000, label=ward, color=color, linewidth=1.8)

        key = f"{ward}_住宅地"
        if key in models:
            fc = models[key]["base_forecast"]
            ax1.plot(fc.index, fc["predicted_price"] / 10000,
                     color=color, linestyle="--", linewidth=1.5)
            ax1.fill_between(fc.index,
                             fc["lower_95"] / 10000, fc["upper_95"] / 10000,
                             color=color, alpha=0.1)

    # マクロイベント注釈
    for ev in MACRO_EVENTS:
        ax1.axvline(pd.Timestamp(f"{ev['year']}-01-01"), color="gray", alpha=0.3, linewidth=0.8)

    ax1.axvline(pd.Timestamp("2025-12-31"), color="red", alpha=0.5, linewidth=1.2, linestyle=":")
    ax1.text(pd.Timestamp("2025-09-01"), ax1.get_ylim()[1] * 0.95 if ax1.get_ylim()[1] > 0 else 1,
             "予測→", color="red", fontsize=8)
    ax1.set_title("注目区・住宅地㎡単価推移と2年予測（破線）", fontsize=11)
    ax1.set_ylabel("万円/㎡")
    ax1.legend(fontsize=8, loc="upper left")
    ax1.grid(alpha=0.3)

    # ── Panel 2: 前年同期比変化率（注目区平均） ──
    ax2 = fig.add_subplot(gs[0, 2])
    yoy_data = []
    for ward in FOCUS_WARDS:
        sub = df[(df["ward"] == ward) & (df["type"] == "住宅地")].copy()
        sub = sub.dropna(subset=["yoy_change"])
        yoy_data.append(sub.set_index("date")["yoy_change"])

    yoy_avg = pd.concat(yoy_data, axis=1).mean(axis=1)
    colors_bar = ["#e74c3c" if v < 0 else "#2ecc71" for v in yoy_avg]
    ax2.bar(yoy_avg.index, yoy_avg * 100, color=colors_bar, width=60, alpha=0.8)
    ax2.axhline(0, color="black", linewidth=0.8)
    ax2.set_title("注目区平均\n前年同期比変化率（住宅地）", fontsize=10)
    ax2.set_ylabel("%")
    ax2.grid(alpha=0.3, axis="y")

    # ── Panel 3: 全23区 最新住宅地単価ランキング ──
    ax3 = fig.add_subplot(gs[1, :2])
    latest = df[df["type"] == "住宅地"].groupby("ward")["price_sqm"].last().sort_values(ascending=True)
    bars = ax3.barh(latest.index, latest / 10000,
                    color=plt.cm.RdYlGn(np.linspace(0.2, 0.9, len(latest))))
    ax3.set_title("東京23区・最新住宅地平均㎡単価ランキング", fontsize=11)
    ax3.set_xlabel("万円/㎡")
    for bar, val in zip(bars, latest / 10000):
        ax3.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height() / 2,
                 f"{val:.1f}", va="center", fontsize=7)
    ax3.grid(alpha=0.3, axis="x")

    # ── Panel 4: ニュースセンチメント ──
    ax4 = fig.add_subplot(gs[1, 2])
    sentiment = news_result["sentiment"]
    labels = ["強気", "弱気", "中立"]
    sizes  = [sentiment["positive"], sentiment["negative"], sentiment["neutral"]]
    cols   = ["#2ecc71", "#e74c3c", "#95a5a6"]
    wedges, texts, autotexts = ax4.pie(
        sizes, labels=labels, colors=cols, autopct="%1.0f%%",
        startangle=140, textprops={"fontsize": 9}
    )
    ax4.set_title(
        f"ニュースセンチメント\n({sentiment['total']}件 / 判定: {sentiment['sentiment_label']})",
        fontsize=10
    )

    # ── Panel 5: シナリオ別予測（港区住宅地） ──
    ax5 = fig.add_subplot(gs[2, :2])
    focus_key = "港区_住宅地"
    if focus_key in models:
        history = models[focus_key]["series"]
        ax5.plot(history.index[-20:], history.iloc[-20:] / 10000,
                 color="steelblue", linewidth=2, label="実績")

        scenario_colors = {"楽観シナリオ（外国人投資継続・低金利）": "#e74c3c",
                           "ベースシナリオ（現状維持）":              "#2ecc71",
                           "悲観シナリオ（金利上昇・景気後退）":      "#3498db"}
        for sc_name, sc_df in models[focus_key]["scenarios"].items():
            color = scenario_colors.get(sc_name, "gray")
            ax5.plot(sc_df.index, sc_df["predicted_price"] / 10000,
                     color=color, linewidth=1.8, linestyle="--", label=sc_name)
            ax5.fill_between(sc_df.index,
                             sc_df["lower_95"] / 10000, sc_df["upper_95"] / 10000,
                             color=color, alpha=0.08)

    ax5.axvline(pd.Timestamp("2025-12-31"), color="gray", linestyle=":", linewidth=1)
    ax5.set_title("港区 住宅地 シナリオ別2年予測", fontsize=11)
    ax5.set_ylabel("万円/㎡")
    ax5.legend(fontsize=8, loc="upper left")
    ax5.grid(alpha=0.3)

    # ── Panel 6: 特徴量重要度 ──
    ax6 = fig.add_subplot(gs[2, 2])
    if focus_key in models:
        importance = compute_feature_importance(models[focus_key])
        top_n = importance.head(10)
        ax6.barh(top_n.index[::-1], top_n.values[::-1], color="#9b59b6", alpha=0.8)
        ax6.set_title("予測モデル\n特徴量重要度 Top10", fontsize=10)
        ax6.set_xlabel("重要度")
        ax6.grid(alpha=0.3, axis="x")

    out_path = OUTPUT_DIR / "tokyo_real_estate_analysis.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info(f"ダッシュボード保存: {out_path}")


def plot_ward_heatmap(df: pd.DataFrame):
    """23区 × 年の住宅地価格ヒートマップを出力する。"""
    pivot = (
        df[df["type"] == "住宅地"]
        .assign(year=df["date"].dt.year)
        .groupby(["ward", "year"])["price_sqm"]
        .mean()
        .unstack("year")
        / 10000
    )

    fig, ax = plt.subplots(figsize=(18, 10))
    sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlOrRd",
                linewidths=0.3, linecolor="white",
                cbar_kws={"label": "㎡単価（万円）"},
                annot_kws={"size": 7}, ax=ax)
    ax.set_title("東京23区 住宅地㎡単価ヒートマップ（万円/㎡）", fontsize=14, pad=15)
    ax.set_xlabel("年")
    ax.set_ylabel("区")
    plt.xticks(rotation=45)
    plt.yticks(rotation=0)

    out_path = OUTPUT_DIR / "tokyo_ward_heatmap.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info(f"ヒートマップ保存: {out_path}")


def plot_scenario_comparison(models: dict):
    """注目区×シナリオ比較チャートを出力する。"""
    wards_to_plot = [w for w in FOCUS_WARDS if f"{w}_住宅地" in models]
    if not wards_to_plot:
        return

    n = len(wards_to_plot)
    fig, axes = plt.subplots(1, n, figsize=(6 * n, 6), sharey=False)
    if n == 1:
        axes = [axes]

    scenario_styles = {
        "楽観シナリオ（外国人投資継続・低金利）": ("#e74c3c", "-"),
        "ベースシナリオ（現状維持）":              ("#2ecc71", "--"),
        "悲観シナリオ（金利上昇・景気後退）":      ("#3498db", ":"),
    }
    fig.suptitle("注目区 シナリオ別不動産価格予測（2年先）", fontsize=14, fontweight="bold")

    for ax, ward in zip(axes, wards_to_plot):
        key = f"{ward}_住宅地"
        m = models[key]
        history = m["series"]
        ax.plot(history.index[-12:], history.iloc[-12:] / 10000,
                color="black", linewidth=2, label="実績")

        for sc_name, (color, ls) in scenario_styles.items():
            sc_df = m["scenarios"][sc_name]
            short_name = sc_name.split("（")[0]
            ax.plot(sc_df.index, sc_df["predicted_price"] / 10000,
                    color=color, linestyle=ls, linewidth=1.8, label=short_name)
            ax.fill_between(sc_df.index,
                             sc_df["lower_95"] / 10000, sc_df["upper_95"] / 10000,
                             color=color, alpha=0.1)

        # 最終予測値を注記
        for sc_name, (color, _) in scenario_styles.items():
            sc_df = m["scenarios"][sc_name]
            final_val = sc_df["predicted_price"].iloc[-1] / 10000
            ax.annotate(f"{final_val:.1f}万",
                        xy=(sc_df.index[-1], final_val),
                        xytext=(5, 0), textcoords="offset points",
                        color=color, fontsize=8, fontweight="bold")

        ax.set_title(f"{ward} 住宅地", fontsize=12)
        ax.set_ylabel("万円/㎡")
        ax.legend(fontsize=7, loc="upper left")
        ax.grid(alpha=0.3)
        ax.axvline(pd.Timestamp("2025-12-31"), color="gray", linestyle=":", linewidth=1)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right")

    out_path = OUTPUT_DIR / "tokyo_forecast_scenarios.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info(f"シナリオ比較チャート保存: {out_path}")


# ─────────────────────────────────────────
# 5. テキストレポート生成
# ─────────────────────────────────────────

def generate_report(df: pd.DataFrame, models: dict, news_result: dict) -> str:
    lines = []
    lines.append("=" * 70)
    lines.append("  東京都内不動産価格変動 分析レポート")
    lines.append(f"  生成日時: {pd.Timestamp.now().strftime('%Y年%m月%d日 %H:%M')}")
    lines.append("=" * 70)

    # ── ニュースサマリ ──
    sentiment = news_result["sentiment"]
    lines.append("\n【ニュースセンチメント分析】")
    lines.append(f"  取得記事数  : {sentiment['total']} 件")
    lines.append(f"  強気 / 弱気 / 中立: {sentiment['positive']} / {sentiment['negative']} / {sentiment['neutral']}")
    lines.append(f"  総合判定    : {sentiment['sentiment_label']} (スコア: {sentiment['average_sentiment']:.3f})")

    lines.append("\n  主要ニュース (上位5件):")
    for i, article in enumerate(news_result["articles"][:5], 1):
        pub = article.published.strftime("%Y/%m/%d") if article.published else "不明"
        lines.append(f"  {i}. [{pub}] {article.title[:55]}")
        lines.append(f"       センチメント: {article.sentiment_score:+.2f} | "
                     f"関連度: {article.relevance_score:.2f}")

    # ── 最新価格サマリ ──
    lines.append("\n【最新四半期 区別価格サマリ（住宅地 万円/㎡）】")
    latest_residential = (
        df[df["type"] == "住宅地"]
        .groupby("ward")["price_sqm"]
        .last()
        .sort_values(ascending=False)
        / 10000
    )
    for ward, price in latest_residential.items():
        growth = TOKYO_WARD_BASE_PRICES[ward]["growth_rate"] * 100
        lines.append(f"  {ward:<6}: {price:6.1f} 万円/㎡  (年率成長率目安: {growth:.1f}%)")

    # ── 予測結果サマリ ──
    lines.append(f"\n【2年後（{FORECAST_HORIZON}四半期先）価格予測サマリ】")
    for ward in FOCUS_WARDS:
        key = f"{ward}_住宅地"
        if key not in models:
            continue
        m = models[key]
        current = m["series"].iloc[-1] / 10000
        lines.append(f"\n  ■ {ward} 住宅地")
        lines.append(f"    現在値: {current:.1f} 万円/㎡  |  予測MAPE: {m['mape']*100:.1f}%")
        for sc_name, sc_df in m["scenarios"].items():
            final = sc_df["predicted_price"].iloc[-1] / 10000
            lower = sc_df["lower_95"].iloc[-1] / 10000
            upper = sc_df["upper_95"].iloc[-1] / 10000
            change_pct = (final - current) / current * 100
            lines.append(f"    {sc_name[:20]:<22}: {final:.1f} 万円/㎡ "
                         f"({change_pct:+.1f}%)  95%CI [{lower:.1f} – {upper:.1f}]")

    # ── 主要リスク・チェックポイント ──
    lines.append("\n【主要リスク・注目ポイント】")
    risk_items = [
        "▲ 日銀の追加利上げ → 変動型住宅ローン金利上昇・需要冷え込みリスク",
        "▲ 円高転換 → 外国人投資家の購入意欲低下リスク",
        "▲ 世界経済減速 → 都心商業地・オフィス需要の下押し",
        "● 継続的なインバウンド増加 → 都心部ホテル・商業地の底支え",
        "● 老朽建物建て替え促進政策 → 特定エリアの地価押し上げ",
        "● 脱炭素・ZEB/ZEH需要 → 高性能住宅のプレミアム化",
    ]
    for item in risk_items:
        lines.append(f"  {item}")

    lines.append("\n" + "=" * 70)
    lines.append("  ※ 本レポートは分析目的のシミュレーションデータに基づきます。")
    lines.append("    実際の投資判断は専門家にご相談ください。")
    lines.append("=" * 70)

    report = "\n".join(lines)
    report_path = OUTPUT_DIR / "analysis_report.txt"
    report_path.write_text(report, encoding="utf-8")
    logger.info(f"レポート保存: {report_path}")
    return report


# ─────────────────────────────────────────
# メイン実行
# ─────────────────────────────────────────

def main():
    logger.info("=" * 60)
    logger.info("東京都内不動産価格変動分析・予測システム 開始")
    logger.info("=" * 60)

    # 1. データ読み込み
    df = load_data()

    # 2. ニュース分析
    news_result = analyze_news()

    # 3. 予測モデル学習
    sentiment_score = news_result["sentiment"]["average_sentiment"]
    models = train_models(df, sentiment_score)

    # 4. 可視化
    logger.info("グラフを生成中...")
    plot_main_dashboard(df, models, news_result)
    plot_ward_heatmap(df)
    plot_scenario_comparison(models)

    # 5. レポート生成
    report = generate_report(df, models, news_result)
    print("\n" + report)

    logger.info("=" * 60)
    logger.info("分析完了。出力ファイル:")
    for f in ["tokyo_real_estate_analysis.png", "tokyo_ward_heatmap.png",
              "tokyo_forecast_scenarios.png", "analysis_report.txt"]:
        p = OUTPUT_DIR / f
        if p.exists():
            logger.info(f"  ✓ {p}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
