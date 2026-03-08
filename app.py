import json
import re
from flask import Flask, render_template, request, jsonify, stream_with_context, Response
from flask_cors import CORS
from analyzer import analyze_episode, analyze_episode_streaming
from data.sample_scripts import get_all_episodes, get_episode_script

app = Flask(__name__)
CORS(app)


@app.route("/")
def index():
    episodes = get_all_episodes()
    return render_template("index.html", episodes=episodes)


@app.route("/api/episodes")
def api_episodes():
    return jsonify(get_all_episodes())


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data = request.json
    episode_key = data.get("episode_key")
    custom_script = data.get("custom_script", "").strip()
    season = data.get("season")
    episode_num = data.get("episode")

    if episode_key:
        ep = get_episode_script(episode_key)
        if not ep:
            return jsonify({"error": "Episode not found"}), 404
        script_text = ep["script"]
        season = ep["season"]
        episode_num = ep["episode"]
    elif custom_script:
        script_text = custom_script
    else:
        return jsonify({"error": "No script provided"}), 400

    try:
        result = analyze_episode(script_text, season, episode_num)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/analyze/stream", methods=["POST"])
def api_analyze_stream():
    data = request.json
    episode_key = data.get("episode_key")
    custom_script = data.get("custom_script", "").strip()
    season = data.get("season")
    episode_num = data.get("episode")

    if episode_key:
        ep = get_episode_script(episode_key)
        if not ep:
            return jsonify({"error": "Episode not found"}), 404
        script_text = ep["script"]
        season = ep["season"]
        episode_num = ep["episode"]
    elif custom_script:
        script_text = custom_script
    else:
        return jsonify({"error": "No script provided"}), 400

    def generate():
        full_text = ""
        for chunk in analyze_episode_streaming(script_text, season, episode_num):
            full_text += chunk
            yield f"data: {json.dumps({'chunk': chunk})}\n\n"

        # Try to extract and send the final JSON
        json_match = re.search(r'\{.*\}', full_text, re.DOTALL)
        if json_match:
            try:
                parsed = json.loads(json_match.group())
                yield f"data: {json.dumps({'done': True, 'result': parsed})}\n\n"
            except json.JSONDecodeError:
                json_str = json_match.group()
                json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
                try:
                    parsed = json.loads(json_str)
                    yield f"data: {json.dumps({'done': True, 'result': parsed})}\n\n"
                except Exception:
                    yield f"data: {json.dumps({'done': True, 'error': 'Parse failed'})}\n\n"
        else:
            yield f"data: {json.dumps({'done': True, 'error': 'No JSON found'})}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000, threaded=True)
