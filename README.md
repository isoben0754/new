# FRIENDS 英語表現マスター — 超高密度学習システム

Claude Opus 4.6 + Adaptive Thinking でフレンズ全話スクリプトを解析し、**9カテゴリ・超高密度**で重要表現を抽出するWebアプリ。

## 機能

| カテゴリ | 内容 |
|---------|------|
| 💡 イディオム | 定型表現・頻度・フォーマリティ・類似表現 |
| 🔗 句動詞 | 基本動詞+前置詞分解・例文2本 |
| 🎙 スラング | 口語表現・時代背景・レジスター |
| 📐 文法パターン | 構造図・追加例文 |
| 💬 会話表現 | 機能分類・応答パターン |
| 🇺🇸 文化背景 | ポップカルチャー・生活文化の解説 |
| 😂 ユーモア/皮肉 | sarcasm/irony/wordplay 分類 |
| 📖 重要語彙 | 品詞・CEFRレベル・コロケーション |
| 🔊 発音 | 標準形 vs. 口語短縮形 |
| 🎭 キャラ分析 | 各キャラの話法パターン |

## セットアップ

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-key"
python app.py
```

ブラウザで `http://localhost:5000` を開く。

## 使い方

1. 左サイドバーからエピソードを選択
2. **「解析開始」**ボタンをクリック
3. Claude Opus 4.6 が Adaptive Thinking でリアルタイム解析
4. 結果が9カテゴリで超高密度表示
5. カテゴリタブで絞り込み / 検索バーで横断検索
6. 独自スクリプトの貼り付け解析も可能

## アーキテクチャ

```
app.py          — Flask サーバー (SSE streaming)
analyzer.py     — Claude Opus 4.6 API (adaptive thinking + streaming)
data/
  sample_scripts.py — S1〜S10 代表エピソードスクリプト (8話収録)
templates/
  index.html    — 超高密度ダークUI (純JS、依存なし)
```

## 技術スタック

- **AI**: Claude Opus 4.6 (`claude-opus-4-6`) + Adaptive Thinking
- **Backend**: Python / Flask + SSE streaming
- **Frontend**: Vanilla JS + CSS Grid/Flexbox (依存ゼロ)
- **出力**: JSON 9カテゴリ × 各5〜15項目