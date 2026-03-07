"""
東京都内不動産価格変動 分析ダッシュボード
Streamlit アプリ

起動方法:
    streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as _fm
import seaborn as sns

# ── 日本語フォント設定 ──────────────────────────────────────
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
    compute_yoy_change,
    TOKYO_WARD_BASE_PRICES,
    MACRO_EVENTS,
)
from tokyo_real_estate_news import fetch_rss_news, aggregate_news_sentiment
from tokyo_real_estate_prediction import (
    train_ml_model,
    forecast_prices,
    generate_scenario_forecasts,
    compute_feature_importance,
)

# ── ページ設定 ──────────────────────────────────────────────
st.set_page_config(
    page_title="東京都内不動産価格分析",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ALL_WARDS = list(TOKYO_WARD_BASE_PRICES.keys())

# ─────────────────────────────────────────────────────────────
# キャッシュ付きデータ読み込み
# ─────────────────────────────────────────────────────────────

@st.cache_data(show_spinner="価格データを生成中...")
def load_price_data():
    df = generate_historical_price_data(start_year=2010, end_year=2025)
    df = compute_yoy_change(df)
    return df


@st.cache_data(show_spinner="ニュースを取得・分析中...")
def load_news():
    articles = fetch_rss_news(max_per_feed=15)
    sentiment = aggregate_news_sentiment(articles)
    return articles, sentiment


@st.cache_data(show_spinner="予測モデルを学習中...")
def load_model(ward: str, prop_type: str):
    df = load_price_data()
    series = (
        df[(df["ward"] == ward) & (df["type"] == prop_type)]
        .set_index("date")["price_sqm"]
        .sort_index()
    )
    return train_ml_model(series, model_type="ensemble")


# ─────────────────────────────────────────────────────────────
# サイドバー（操作パネル）
# ─────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🏙️ 設定パネル")

    st.subheader("対象エリア")
    selected_wards = st.multiselect(
        "分析する区を選択",
        options=ALL_WARDS,
        default=["港区", "渋谷区", "新宿区", "世田谷区", "大田区"],
    )
    prop_type = st.radio("用途種別", ["住宅地", "商業地"], horizontal=True)

    st.subheader("予測設定")
    horizon = st.slider("予測期間（四半期）", min_value=4, max_value=16, value=8, step=2)
    sentiment_adj = st.slider(
        "ニュースセンチメント調整",
        min_value=-1.0, max_value=1.0, value=0.0, step=0.1,
        help="+1: 強気（外国人投資増・低金利）/ -1: 弱気（利上げ・景気後退）",
    )

    st.subheader("表示設定")
    show_ci = st.checkbox("95%信頼区間を表示", value=True)
    show_events = st.checkbox("マクロイベントを表示", value=True)

    st.divider()
    st.caption("データ出典: 国土交通省 地価公示（参考値ベースのシミュレーション）")

if not selected_wards:
    st.warning("サイドバーから区を1つ以上選択してください。")
    st.stop()

# ─────────────────────────────────────────────────────────────
# データ読み込み
# ─────────────────────────────────────────────────────────────

df = load_price_data()
articles, sentiment = load_news()

# ─────────────────────────────────────────────────────────────
# ヘッダー & KPI カード
# ─────────────────────────────────────────────────────────────

st.title("🏙️ 東京都内不動産価格変動 分析ダッシュボード")
st.caption(f"分析期間: 2010年〜2025年  |  予測: {horizon}四半期先  |  モデル: RF + GBM + Ridge アンサンブル")

# KPI 行
latest = df[df["type"] == prop_type].groupby("ward")["price_sqm"].last()
kpi_cols = st.columns(min(len(selected_wards), 5))
for col, ward in zip(kpi_cols, selected_wards[:5]):
    price = latest.get(ward, 0) / 10000
    growth = TOKYO_WARD_BASE_PRICES[ward]["growth_rate"] * 100
    col.metric(
        label=f"📍 {ward}",
        value=f"{price:.1f} 万円/㎡",
        delta=f"年率 +{growth:.1f}%",
    )

st.divider()

# ─────────────────────────────────────────────────────────────
# タブレイアウト
# ─────────────────────────────────────────────────────────────

tab_trend, tab_forecast, tab_heatmap, tab_news, tab_report = st.tabs([
    "📈 価格トレンド", "🔮 予測・シナリオ", "🗺️ 区別ヒートマップ", "📰 ニュース分析", "📋 レポート"
])

# ══════════════════════════════════════════════
# Tab 1: 価格トレンド
# ══════════════════════════════════════════════

with tab_trend:
    st.subheader(f"東京区別 {prop_type}㎡単価 推移")

    fig, (ax_main, ax_yoy) = plt.subplots(2, 1, figsize=(12, 8),
                                           gridspec_kw={"height_ratios": [3, 1]})
    colors = sns.color_palette("tab10", len(selected_wards))

    for ward, color in zip(selected_wards, colors):
        series = df[(df["ward"] == ward) & (df["type"] == prop_type)].set_index("date")["price_sqm"]
        ax_main.plot(series.index, series / 10000, label=ward, color=color, linewidth=2)

    if show_events:
        for ev in MACRO_EVENTS:
            ax_main.axvline(pd.Timestamp(f"{ev['year']}-01-01"),
                            color="gray", alpha=0.25, linewidth=0.8)
            ax_main.text(pd.Timestamp(f"{ev['year']}-01-01"),
                         ax_main.get_ylim()[1] if ax_main.get_ylim()[1] else 1,
                         f"  {ev['event'][:8]}", fontsize=6, color="gray",
                         rotation=90, va="top")

    ax_main.set_ylabel("万円/㎡")
    ax_main.legend(fontsize=9)
    ax_main.grid(alpha=0.3)
    ax_main.set_title(f"{prop_type} ㎡単価推移", fontsize=12)

    # 前年同期比
    for ward, color in zip(selected_wards, colors):
        yoy = (
            df[(df["ward"] == ward) & (df["type"] == prop_type)]
            .set_index("date")["yoy_change"]
            .dropna()
        )
        ax_yoy.plot(yoy.index, yoy * 100, label=ward, color=color, linewidth=1.2)
    ax_yoy.axhline(0, color="black", linewidth=0.8)
    ax_yoy.set_ylabel("%")
    ax_yoy.set_title("前年同期比変化率", fontsize=10)
    ax_yoy.grid(alpha=0.3)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # 最新価格テーブル
    st.subheader("最新四半期 価格サマリ")
    summary_rows = []
    for ward in selected_wards:
        sub = df[(df["ward"] == ward) & (df["type"] == prop_type)].set_index("date")
        latest_price = sub["price_sqm"].iloc[-1] / 10000
        yoy_val = sub["yoy_change"].dropna().iloc[-1] * 100 if sub["yoy_change"].dropna().shape[0] > 0 else 0
        summary_rows.append({
            "区": ward,
            "最新㎡単価（万円）": round(latest_price, 1),
            "前年同期比（%）": round(yoy_val, 2),
            "年率成長率目安（%）": round(TOKYO_WARD_BASE_PRICES[ward]["growth_rate"] * 100, 1),
        })
    summary_df = pd.DataFrame(summary_rows).set_index("区")
    st.dataframe(
        summary_df.style
            .format({"最新㎡単価（万円）": "{:.1f}", "前年同期比（%）": "{:+.2f}", "年率成長率目安（%）": "{:.1f}"})
            .background_gradient(subset=["最新㎡単価（万円）"], cmap="YlOrRd"),
        use_container_width=True,
    )

# ══════════════════════════════════════════════
# Tab 2: 予測・シナリオ
# ══════════════════════════════════════════════

with tab_forecast:
    st.subheader(f"🔮 {prop_type} 価格予測（{horizon}四半期先）")

    forecast_ward = st.selectbox("予測対象の区", selected_wards, key="forecast_ward")

    with st.spinner(f"{forecast_ward} のモデルを学習中..."):
        model_info = load_model(forecast_ward, prop_type)

    mape_pct = model_info["mape"] * 100
    st.info(f"モデル精度 — 平均絶対パーセント誤差 (MAPE): **{mape_pct:.2f}%**")

    scenarios = generate_scenario_forecasts(model_info, horizon=horizon)
    base_fc = forecast_prices(model_info, horizon=horizon, sentiment_adjustment=sentiment_adj)

    fig, ax = plt.subplots(figsize=(12, 5))
    history = model_info["series"]
    ax.plot(history.index[-20:], history.iloc[-20:] / 10000,
            color="steelblue", linewidth=2.5, label="実績", zorder=5)

    sc_styles = {
        "楽観シナリオ（外国人投資継続・低金利）": ("#e74c3c", "-"),
        "ベースシナリオ（現状維持）":              ("#27ae60", "--"),
        "悲観シナリオ（金利上昇・景気後退）":      ("#2980b9", ":"),
    }
    for sc_name, sc_df in scenarios.items():
        color, ls = sc_styles[sc_name]
        label = sc_name.split("（")[0]
        ax.plot(sc_df.index, sc_df["predicted_price"] / 10000,
                color=color, linestyle=ls, linewidth=1.8, label=label)
        if show_ci:
            ax.fill_between(sc_df.index,
                            sc_df["lower_95"] / 10000, sc_df["upper_95"] / 10000,
                            color=color, alpha=0.08)

    # センチメント調整あり予測
    if sentiment_adj != 0.0:
        ax.plot(base_fc.index, base_fc["predicted_price"] / 10000,
                color="purple", linewidth=2, linestyle="-.", label=f"センチメント調整済 ({sentiment_adj:+.1f})")

    ax.axvline(history.index[-1], color="gray", linestyle=":", linewidth=1)
    ax.text(history.index[-1], ax.get_ylim()[0], " ←実績 | 予測→ ",
            fontsize=8, color="gray", va="bottom")
    ax.set_ylabel("万円/㎡")
    ax.set_title(f"{forecast_ward} {prop_type} シナリオ別予測", fontsize=12)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # シナリオ数値テーブル
    st.subheader("シナリオ別 最終予測値")
    current_price = history.iloc[-1] / 10000
    sc_table = []
    for sc_name, sc_df in scenarios.items():
        final = sc_df["predicted_price"].iloc[-1] / 10000
        lower = sc_df["lower_95"].iloc[-1] / 10000
        upper = sc_df["upper_95"].iloc[-1] / 10000
        sc_table.append({
            "シナリオ": sc_name.split("（")[0],
            "詳細": sc_name.split("（")[1].rstrip("）") if "（" in sc_name else "",
            "予測㎡単価（万円）": round(final, 1),
            "変化率（%）": round((final - current_price) / current_price * 100, 1),
            "95%CI 下限": round(lower, 1),
            "95%CI 上限": round(upper, 1),
        })

    sc_df_display = pd.DataFrame(sc_table).set_index("シナリオ")
    st.dataframe(
        sc_df_display.style.format({
            "予測㎡単価（万円）": "{:.1f}",
            "変化率（%）": "{:+.1f}",
            "95%CI 下限": "{:.1f}",
            "95%CI 上限": "{:.1f}",
        }).background_gradient(subset=["変化率（%）"], cmap="RdYlGn", vmin=-15, vmax=15),
        use_container_width=True,
    )

    # 特徴量重要度
    with st.expander("📊 予測モデル 特徴量重要度"):
        importance = compute_feature_importance(model_info)
        if not importance.empty:
            fig2, ax2 = plt.subplots(figsize=(8, 4))
            top10 = importance.head(10)
            ax2.barh(top10.index[::-1], top10.values[::-1], color="#9b59b6", alpha=0.85)
            ax2.set_xlabel("重要度")
            ax2.set_title("Random Forest 特徴量重要度 Top10")
            ax2.grid(alpha=0.3, axis="x")
            plt.tight_layout()
            st.pyplot(fig2)
            plt.close(fig2)

# ══════════════════════════════════════════════
# Tab 3: ヒートマップ
# ══════════════════════════════════════════════

with tab_heatmap:
    st.subheader(f"🗺️ 東京23区 {prop_type} ㎡単価ヒートマップ（万円/㎡）")

    pivot = (
        df[df["type"] == prop_type]
        .assign(year=df["date"].dt.year)
        .groupby(["ward", "year"])["price_sqm"]
        .mean()
        .unstack("year")
        / 10000
    )

    fig, ax = plt.subplots(figsize=(16, 9))
    sns.heatmap(
        pivot, annot=True, fmt=".0f", cmap="YlOrRd",
        linewidths=0.3, linecolor="white",
        cbar_kws={"label": "㎡単価（万円）"},
        annot_kws={"size": 8}, ax=ax,
    )
    ax.set_title(f"東京23区 {prop_type} 年別㎡単価ヒートマップ", fontsize=14, pad=12)
    ax.set_xlabel("年")
    ax.set_ylabel("")
    plt.xticks(rotation=45)
    plt.yticks(rotation=0)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # 上昇率ランキング
    st.subheader("区別 価格上昇率ランキング（2010年比）")
    first_year = df[df["type"] == prop_type].groupby("ward")["price_sqm"].first()
    last_year  = df[df["type"] == prop_type].groupby("ward")["price_sqm"].last()
    growth_df = pd.DataFrame({
        "2010年㎡単価（万円）": (first_year / 10000).round(1),
        "2025年㎡単価（万円）": (last_year  / 10000).round(1),
        "上昇率（%）":         ((last_year - first_year) / first_year * 100).round(1),
    }).sort_values("上昇率（%）", ascending=False)
    growth_df.index.name = "区"

    st.dataframe(
        growth_df.style
            .format({"2010年㎡単価（万円）": "{:.1f}", "2025年㎡単価（万円）": "{:.1f}", "上昇率（%）": "{:+.1f}"})
            .background_gradient(subset=["上昇率（%）"], cmap="YlOrRd"),
        use_container_width=True,
    )

# ══════════════════════════════════════════════
# Tab 4: ニュース分析
# ══════════════════════════════════════════════

with tab_news:
    st.subheader("📰 都内不動産ニュース センチメント分析")

    # センチメントサマリ
    col_a, col_b, col_c, col_d = st.columns(4)
    col_a.metric("総記事数", sentiment["total"])
    col_b.metric("強気", sentiment["positive"], delta="ポジティブ")
    col_c.metric("弱気", sentiment["negative"], delta="ネガティブ", delta_color="inverse")
    col_d.metric("総合判定", sentiment["sentiment_label"],
                 delta=f"スコア: {sentiment['average_sentiment']:+.3f}")

    # パイチャート
    fig_pie, ax_pie = plt.subplots(figsize=(5, 4))
    labels = ["強気", "弱気", "中立"]
    sizes  = [sentiment["positive"], sentiment["negative"], sentiment["neutral"]]
    colors_pie = ["#2ecc71", "#e74c3c", "#95a5a6"]
    if sum(sizes) > 0:
        ax_pie.pie(sizes, labels=labels, colors=colors_pie, autopct="%1.0f%%",
                   startangle=140, textprops={"fontsize": 11})
    ax_pie.set_title("ニュースセンチメント分布")
    col_chart, col_articles = st.columns([1, 2])
    with col_chart:
        st.pyplot(fig_pie)
        plt.close(fig_pie)

    with col_articles:
        st.subheader("注目ニュース一覧")
        for i, art in enumerate(articles[:8], 1):
            pub_str = art.published.strftime("%Y/%m/%d") if art.published else "不明"
            score_color = "🟢" if art.sentiment_score > 0.05 else "🔴" if art.sentiment_score < -0.05 else "⚪"
            with st.expander(f"{score_color} [{pub_str}] {art.title[:50]}..."):
                st.write(art.summary)
                col1, col2, col3 = st.columns(3)
                col1.metric("センチメント", f"{art.sentiment_score:+.2f}")
                col2.metric("関連度", f"{art.relevance_score:.2f}")
                col3.metric("出典", art.source)
                if art.keywords_found:
                    st.caption("検出キーワード: " + "、".join(art.keywords_found[:8]))

# ══════════════════════════════════════════════
# Tab 5: レポート
# ══════════════════════════════════════════════

with tab_report:
    st.subheader("📋 分析サマリレポート")

    risk_items = {
        "リスク要因": [
            "日銀の追加利上げ → 変動型住宅ローン金利上昇・需要冷え込み",
            "円高転換 → 外国人投資家の購入意欲低下",
            "世界経済減速 → 都心商業地・オフィス需要の下押し",
        ],
        "追い風要因": [
            "継続的なインバウンド増加 → 都心部ホテル・商業地の底支え",
            "老朽建物建て替え促進政策 → 特定エリアの地価押し上げ",
            "脱炭素・ZEB/ZEH需要 → 高性能住宅のプレミアム化",
            "外国人富裕層の継続的な都心投資",
        ],
    }

    col_risk, col_tail = st.columns(2)
    with col_risk:
        st.error("⚠️ リスク要因")
        for item in risk_items["リスク要因"]:
            st.write(f"▲ {item}")
    with col_tail:
        st.success("✅ 追い風要因")
        for item in risk_items["追い風要因"]:
            st.write(f"● {item}")

    st.divider()
    st.subheader("選択区 2年後 予測サマリ")

    rows = []
    progress = st.progress(0, text="モデル学習中...")
    for i, ward in enumerate(selected_wards):
        progress.progress((i + 1) / len(selected_wards), text=f"{ward} を予測中...")
        try:
            m = load_model(ward, prop_type)
            scenarios_local = generate_scenario_forecasts(m, horizon=horizon)
            current = m["series"].iloc[-1] / 10000
            for sc_name, sc_df_local in scenarios_local.items():
                final = sc_df_local["predicted_price"].iloc[-1] / 10000
                rows.append({
                    "区": ward,
                    "シナリオ": sc_name.split("（")[0],
                    "現在値（万円/㎡）": round(current, 1),
                    "予測値（万円/㎡）": round(final, 1),
                    "変化率（%）": round((final - current) / current * 100, 1),
                })
        except Exception:
            pass
    progress.empty()

    if rows:
        report_df = pd.DataFrame(rows)
        pivot_report = report_df.pivot_table(
            index="区", columns="シナリオ", values="変化率（%）"
        )
        st.dataframe(
            pivot_report.style
                .format("{:+.1f}")
                .background_gradient(cmap="RdYlGn", vmin=-15, vmax=15),
            use_container_width=True,
        )
        st.caption("数値は現在値からの変化率（%）。緑=上昇・赤=下落")

    st.divider()
    st.caption("⚠️ 本ダッシュボードは分析・教育目的のシミュレーションデータに基づきます。実際の投資判断は専門家にご相談ください。")
