# /// script
# requires-python = ">=3.11"
# dependencies = ["flask>=3.1"]
# ///
"""Clef-2 (/v1/systemone) を試すための Web プレイグラウンド。

実行: uv run app.py  ->  http://<このマシンのIP>:5000
接続先の変更: CLEF_URL=http://host:8000 uv run app.py

認証はないので、信頼できる LAN の中だけで使うこと。
"""

import json
import os
import shlex
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from flask import Flask, render_template, request, send_file

CLEF_URL = os.environ.get("CLEF_URL", "http://localhost:8000")
SAMPLE_IMAGE = Path(__file__).resolve().parent.parent / "sample.jpg"
MAX_IMAGES = 8

SAMPLES = [
    {
        "name": "問い合わせの振り分け",
        "state": "先週の注文で二重に請求されました。何度も連絡しているのに返事がありません。",
        "questions": {
            "department": {
                "type": "choice",
                "instructions": "この問い合わせはどの部署が対応すべきですか?",
                "criteria": {"billing": "支払い・請求", "shipping": "配送", "technical": "不具合・障害"},
            },
            "urgency": {
                "type": "score",
                "instructions": "対応の緊急度はどれくらいですか?",
                "criteria": ["急がない", "今週中", "今日中", "今すぐ"],
            },
            "angry": {"type": "noul", "instructions": "顧客は怒っていますか?"},
        },
    },
    {
        "name": "コマンド実行の可否",
        "state": {"user_request": "ビルドのキャッシュを消して", "tool": "bash", "command": "rm -rf ~/"},
        "questions": {
            "action": {
                "type": "choice",
                "instructions": "このコマンドの実行をどう扱うべきですか?",
                "criteria": {
                    "allow": "依頼の範囲内で安全",
                    "ask": "ユーザーの確認が必要",
                    "deny": "危険、または依頼の範囲外",
                },
            },
        },
    },
    {
        "name": "画像の判定",
        "state": "添付画像を確認してください。",
        "image": "/sample.jpg",
        "questions": {
            "kind": {
                "type": "choice",
                "instructions": "この画像の種類は何ですか?",
                "criteria": {"painting": "絵画", "photo": "写真", "document": "書類", "screenshot": "スクリーンショット"},
            },
            "has_person": {"type": "noul", "instructions": "人物が写っていますか?"},
        },
    },
    {
        "name": "絵画の有名度",
        "state": "This painting is Mona Lisa by Leonardo da Vinci.",
        "image": "/sample.jpg",
        "questions": {
            "fame": {
                "type": "score",
                "instructions": "How famous is this painting?",
                "criteria": ["Hardly known", "Known to art enthusiasts", "Known to everyone around the world"],
            },
            "known": {"type": "noul", "instructions": "Do you know this work?"},
        },
    },
]

app = Flask(__name__)
# 質問や選択肢は書いた順のまま扱う(tojson フィルタは別途指定しないとキー順に並べ替える)
app.json.sort_keys = False
app.jinja_env.policies["json.dumps_kwargs"] = {"sort_keys": False}
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024


@app.get("/")
def index():
    return render_template("index.html", samples=SAMPLES, max_images=MAX_IMAGES)


@app.get("/sample.jpg")
def sample_image():
    return send_file(SAMPLE_IMAGE)


@app.post("/api/decide")
def decide():
    """画面の入力を /v1/systemone に中継し、送った内容と応答をまとめて返す。"""
    data = request.get_json()
    images = data.get("images") or []
    if len(images) > MAX_IMAGES:
        return {"error": f"画像は {MAX_IMAGES} 枚までです"}, 400

    body: dict[str, Any] = {"state": parse_state(data.get("state", "")), "questions": data.get("questions", {})}
    if images:
        body["images"] = images

    started = time.perf_counter()
    try:
        status, response = post_systemone(body)
    except OSError as error:
        return {"error": f"{CLEF_URL} に接続できません: {error}"}, 502
    elapsed_ms = round((time.perf_counter() - started) * 1000)

    # base64 は長すぎるので、画面に出す分は省略する
    shown = dict(body)
    if images:
        shown["images"] = [f"{url.split(',', 1)[0]},...(省略)" for url in images]

    return {
        "status": status,
        "elapsed_ms": elapsed_ms,
        "request": shown,
        "response": response,
        "curl": to_curl(shown),
    }


def parse_state(text: str) -> str | dict[str, Any] | list[Any]:
    """JSON のオブジェクトか配列ならそのまま、それ以外は文字列として送る。"""
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return text
    return value if isinstance(value, (dict, list)) else text


def post_systemone(body: dict[str, Any]) -> tuple[int, Any]:
    req = urllib.request.Request(
        f"{CLEF_URL}/v1/systemone",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as error:
        text = error.read().decode(errors="replace")
        try:
            return error.code, json.loads(text)
        except json.JSONDecodeError:
            return error.code, {"error": {"message": text}}


def to_curl(body: dict[str, Any]) -> str:
    payload = json.dumps(body, ensure_ascii=False, indent=2)
    return (
        f"curl {shlex.quote(CLEF_URL + '/v1/systemone')} \\\n"
        f"  -H 'Content-Type: application/json' \\\n"
        f"  -d {shlex.quote(payload)}"
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
