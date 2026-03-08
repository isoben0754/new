import anthropic
import json
import re

client = anthropic.Anthropic()

ANALYSIS_SYSTEM_PROMPT = """あなたはフレンズ(Friends)の英語表現を分析する超一流の英語教育専門家です。
与えられたエピソードのスクリプトから、英語学習者にとって重要・有益な表現を網羅的かつ超高密度に抽出・解説してください。

以下の形式でJSONを返してください（必ずJSONのみを返し、他のテキストは含めないこと）:

{
  "episode_info": {
    "season": シーズン番号(int),
    "episode": エピソード番号(int),
    "title": "エピソードタイトル",
    "summary_ja": "エピソードの簡潔な日本語サマリー(2文)"
  },
  "idioms": [
    {
      "expression": "表現そのもの",
      "reading": "読み方（発音カナ）",
      "meaning_ja": "日本語の意味",
      "context": "スクリプトからの引用（前後含む30語程度）",
      "speaker": "発言者名",
      "usage_note": "使い方・ニュアンスの補足",
      "frequency": "everyday/common/occasional",
      "formality": "casual/neutral/formal",
      "similar_expressions": ["類似表現1", "類似表現2"]
    }
  ],
  "phrasal_verbs": [
    {
      "expression": "句動詞",
      "base_verb": "基本動詞",
      "particle": "前置詞/副詞",
      "meaning_ja": "意味",
      "context": "引用",
      "speaker": "発言者名",
      "example_sentences": ["例文1(英)", "例文2(英)"],
      "similar_pv": ["類似句動詞"]
    }
  ],
  "slang_colloquialisms": [
    {
      "expression": "スラング/口語表現",
      "meaning_ja": "意味",
      "context": "引用",
      "speaker": "発言者名",
      "usage_note": "いつ・どんな場面で使うか",
      "decade": "1990s/timeless",
      "register": "very_casual/casual/neutral"
    }
  ],
  "grammar_patterns": [
    {
      "pattern": "文法パターン名",
      "structure": "構造（例: S + wish + S + 過去形）",
      "example_from_script": "スクリプトからの例文",
      "speaker": "発言者名",
      "explanation_ja": "日本語解説",
      "more_examples": ["追加例文1", "追加例文2"]
    }
  ],
  "conversational_expressions": [
    {
      "expression": "会話表現",
      "function": "機能（同意/驚き/否定/強調/etc）",
      "meaning_ja": "意味・用法",
      "context": "引用",
      "speaker": "発言者名",
      "response_patterns": ["典型的な応答パターン1", "応答パターン2"]
    }
  ],
  "cultural_references": [
    {
      "reference": "文化的参照",
      "type": "TV/食文化/スポーツ/ポップカルチャー/etc",
      "explanation_ja": "日本語での説明",
      "context": "引用",
      "relevance": "英語学習への関連性"
    }
  ],
  "humor_sarcasm": [
    {
      "expression": "ユーモア・皮肉表現",
      "type": "sarcasm/irony/wordplay/self-deprecation",
      "context": "引用",
      "speaker": "発言者名",
      "explanation_ja": "なぜ面白い/皮肉なのかの解説",
      "tone_note": "トーンに関する補足"
    }
  ],
  "key_vocabulary": [
    {
      "word": "単語",
      "pos": "品詞",
      "meaning_ja": "意味",
      "context": "引用",
      "collocations": ["コロケーション1", "コロケーション2"],
      "level": "B1/B2/C1/C2"
    }
  ],
  "pronunciation_points": [
    {
      "expression": "発音注意表現",
      "standard": "標準発音（カナ）",
      "colloquial": "口語的短縮形",
      "context": "引用",
      "note": "発音の特徴・注意点"
    }
  ],
  "character_speech_patterns": {
    "Ross": {"traits": ["特徴1", "特徴2"], "examples": ["引用1"]},
    "Rachel": {"traits": ["特徴1", "特徴2"], "examples": ["引用1"]},
    "Monica": {"traits": ["特徴1", "特徴2"], "examples": ["引用1"]},
    "Chandler": {"traits": ["特徴1", "特徴2"], "examples": ["引用1"]},
    "Joey": {"traits": ["特徴1", "特徴2"], "examples": ["引用1"]},
    "Phoebe": {"traits": ["特徴1", "特徴2"], "examples": ["引用1"]}
  },
  "summary_stats": {
    "total_expressions": 総表現数(int),
    "difficulty_breakdown": {"B1": 0, "B2": 0, "C1": 0, "C2": 0},
    "top_characters_by_expressions": ["キャラ名1", "キャラ名2", "キャラ名3"],
    "main_themes": ["テーマ1", "テーマ2", "テーマ3"]
  }
}

重要な指示:
- 各カテゴリで最低5〜15項目を抽出（スクリプトの長さに応じて）
- 文脈引用は必ずスクリプトの実際のセリフを使用
- 日本語解説は具体的・実践的に
- 使用頻度・フォーマリティを正確に判定
- キャラクターの個性が出る表現は特に注目
"""

def analyze_episode(script_text: str, season: int = None, episode: int = None) -> dict:
    """Analyze a Friends episode script and extract all important expressions."""

    user_content = f"""以下のフレンズのスクリプトを分析してください。

{'Season ' + str(season) + ', Episode ' + str(episode) if season and episode else ''}

=== SCRIPT ===
{script_text}
=== END SCRIPT ===

上記のスクリプトから全重要表現を網羅的に抽出し、指定されたJSONフォーマットで返してください。
表現の数を最大化し、超高密度な学習コンテンツを作成してください。"""

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=8000,
        thinking={"type": "adaptive"},
        system=ANALYSIS_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}]
    ) as stream:
        full_text = ""
        for text in stream.text_stream:
            full_text += text

    # Extract JSON from response
    json_match = re.search(r'\{.*\}', full_text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            # Try to fix common JSON issues
            json_str = json_match.group()
            # Remove trailing commas before } or ]
            json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
            return json.loads(json_str)

    return {"error": "Failed to parse analysis", "raw": full_text}


def analyze_episode_streaming(script_text: str, season: int = None, episode: int = None):
    """Stream the analysis for real-time display."""

    user_content = f"""以下のフレンズのスクリプトを分析してください。

{'Season ' + str(season) + ', Episode ' + str(episode) if season and episode else ''}

=== SCRIPT ===
{script_text}
=== END SCRIPT ===

上記のスクリプトから全重要表現を網羅的に抽出し、指定されたJSONフォーマットで返してください。
表現の数を最大化し、超高密度な学習コンテンツを作成してください。"""

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=8000,
        thinking={"type": "adaptive"},
        system=ANALYSIS_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}]
    ) as stream:
        for text in stream.text_stream:
            yield text
