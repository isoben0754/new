"""
都内不動産価格予測モジュール
SARIMA・線形回帰・Random Forest を組み合わせたアンサンブル予測
"""

from __future__ import annotations

import warnings
import logging
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_percentage_error

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)


def _create_features(series: pd.Series, lags: int = 8) -> pd.DataFrame:
    """
    時系列データから特徴量を生成する。
    - ラグ特徴量 (lag_1 〜 lag_n)
    - 移動平均 (ma_4, ma_8)
    - 季節性（月・四半期）
    - トレンド（連番インデックス）
    """
    df = pd.DataFrame({"price": series})
    df.index = pd.to_datetime(df.index)

    for lag in range(1, lags + 1):
        df[f"lag_{lag}"] = df["price"].shift(lag)

    df["ma_4"]  = df["price"].shift(1).rolling(4).mean()
    df["ma_8"]  = df["price"].shift(1).rolling(8).mean()
    df["std_4"] = df["price"].shift(1).rolling(4).std()

    df["month"]   = df.index.month
    df["quarter"] = df.index.quarter
    df["trend"]   = np.arange(len(df))
    df["sin_year"] = np.sin(2 * np.pi * df.index.month / 12)
    df["cos_year"] = np.cos(2 * np.pi * df.index.month / 12)

    return df.dropna()


def train_ml_model(
    series: pd.Series,
    model_type: str = "ensemble",
) -> dict:
    """
    機械学習モデルを学習して返す。

    Parameters
    ----------
    series     : 価格時系列（DatetimeIndex）
    model_type : 'rf' / 'gbm' / 'ridge' / 'ensemble'

    Returns
    -------
    dict: model, scaler, feature_cols, mape
    """
    feat_df = _create_features(series)
    feature_cols = [c for c in feat_df.columns if c != "price"]
    X = feat_df[feature_cols].values
    y = feat_df["price"].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    tscv = TimeSeriesSplit(n_splits=3)
    mapes = []

    if model_type == "rf":
        base_model = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
    elif model_type == "gbm":
        base_model = GradientBoostingRegressor(n_estimators=200, random_state=42)
    elif model_type == "ridge":
        base_model = Ridge(alpha=10.0)
    else:  # ensemble
        base_model = None

    if model_type == "ensemble":
        models = {
            "rf":    RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1),
            "gbm":   GradientBoostingRegressor(n_estimators=200, random_state=42),
            "ridge": Ridge(alpha=10.0),
        }
        for train_idx, test_idx in tscv.split(X_scaled):
            preds = []
            for m in models.values():
                m.fit(X_scaled[train_idx], y[train_idx])
                preds.append(m.predict(X_scaled[test_idx]))
            ensemble_pred = np.mean(preds, axis=0)
            mapes.append(mean_absolute_percentage_error(y[test_idx], ensemble_pred))

        for m in models.values():
            m.fit(X_scaled, y)

        return {
            "type": "ensemble",
            "models": models,
            "scaler": scaler,
            "feature_cols": feature_cols,
            "feat_df": feat_df,
            "series": series,
            "mape": float(np.mean(mapes)),
        }

    for train_idx, test_idx in tscv.split(X_scaled):
        base_model.fit(X_scaled[train_idx], y[train_idx])
        mapes.append(mean_absolute_percentage_error(
            y[test_idx], base_model.predict(X_scaled[test_idx])
        ))
    base_model.fit(X_scaled, y)

    return {
        "type": model_type,
        "model": base_model,
        "scaler": scaler,
        "feature_cols": feature_cols,
        "feat_df": feat_df,
        "series": series,
        "mape": float(np.mean(mapes)),
    }


def _predict_one_step(model_info: dict, history: pd.Series) -> float:
    """1ステップ先の予測値を返す（再帰予測用）。"""
    feat_df = _create_features(history)
    if feat_df.empty:
        return float(history.iloc[-1])

    feature_cols = model_info["feature_cols"]
    last_row = feat_df[feature_cols].iloc[[-1]].values
    X_scaled = model_info["scaler"].transform(last_row)

    if model_info["type"] == "ensemble":
        preds = [m.predict(X_scaled)[0] for m in model_info["models"].values()]
        return float(np.mean(preds))
    return float(model_info["model"].predict(X_scaled)[0])


def forecast_prices(
    model_info: dict,
    horizon: int = 8,
    sentiment_adjustment: float = 0.0,
) -> pd.DataFrame:
    """
    horizon 四半期先の価格を予測する。

    Parameters
    ----------
    model_info           : train_ml_model の返り値
    horizon              : 予測四半期数
    sentiment_adjustment : ニュースセンチメントによる調整 (-1〜+1)

    Returns
    -------
    pd.DataFrame: date, predicted_price, lower_95, upper_95
    """
    series = model_info["series"].copy()
    last_date = series.index[-1]
    future_dates = pd.date_range(start=last_date, periods=horizon + 1, freq="QS")[1:]

    predictions = []
    history = series.copy()

    mape = model_info["mape"]

    for i, future_date in enumerate(future_dates):
        pred = _predict_one_step(model_info, history)
        # センチメント補正（緩やかに反映）
        adj_factor = 1 + sentiment_adjustment * 0.01 * (i + 1)
        pred_adj = pred * adj_factor

        # 予測区間（MAPEベース）
        uncertainty = pred_adj * mape * (1 + 0.1 * i)  # 遠い将来ほど不確実
        predictions.append({
            "date":            future_date,
            "predicted_price": round(pred_adj),
            "lower_95":        round(pred_adj - 1.96 * uncertainty),
            "upper_95":        round(pred_adj + 1.96 * uncertainty),
        })

        # 再帰予測のため履歴に追加
        new_entry = pd.Series([pred_adj], index=[future_date])
        history = pd.concat([history, new_entry])

    return pd.DataFrame(predictions).set_index("date")


def generate_scenario_forecasts(
    model_info: dict,
    horizon: int = 8,
) -> dict[str, pd.DataFrame]:
    """
    強気・ベース・弱気の3シナリオ予測を生成する。

    Returns
    -------
    dict: {'楽観シナリオ': df, 'ベースシナリオ': df, '悲観シナリオ': df}
    """
    scenarios = {
        "楽観シナリオ（外国人投資継続・低金利）": +0.8,
        "ベースシナリオ（現状維持）":              0.0,
        "悲観シナリオ（金利上昇・景気後退）":      -0.8,
    }
    return {
        label: forecast_prices(model_info, horizon=horizon, sentiment_adjustment=adj)
        for label, adj in scenarios.items()
    }


def compute_feature_importance(model_info: dict) -> pd.Series:
    """Random Forest の特徴量重要度を返す（アンサンブルの場合）。"""
    feature_cols = model_info["feature_cols"]
    if model_info["type"] == "ensemble":
        rf_model = model_info["models"]["rf"]
        importance = rf_model.feature_importances_
    elif model_info["type"] == "rf":
        importance = model_info["model"].feature_importances_
    else:
        return pd.Series(dtype=float)

    return pd.Series(importance, index=feature_cols).sort_values(ascending=False)
