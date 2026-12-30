"""llama-server の /v1/systemone で判断モデル Clef-2 を使うサンプル。

実行: uv run clef.py
接続先の変更: CLEF_URL=http://host:8000 uv run clef.py
"""

import base64
import json
import mimetypes
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BASE_URL = os.environ.get("CLEF_URL", "http://localhost:8000")


def decide(
    state: str | dict[str, Any] | list[Any],
    questions: dict[str, dict[str, Any]],
    images: list[Path] | None = None,
) -> dict[str, Any]:
    """state を読ませて questions に答えさせる。戻り値は質問 ID ごとの回答。"""
    body: dict[str, Any] = {"state": state, "questions": questions}
    if images:
        body["images"] = [to_data_url(path) for path in images]

    request = urllib.request.Request(
        f"{BASE_URL}/v1/systemone",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["answers"]
    except urllib.error.HTTPError as error:
        # 400 の理由はレスポンス本文に入っている
        raise RuntimeError(f"HTTP {error.code}: {error.read().decode()}") from error


def to_data_url(path: Path) -> str:
    """画像ファイルを data URL にする(サーバーは data URL だけを受け付ける)。"""
    mime, _ = mimetypes.guess_type(path)
    encoded = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime or 'image/jpeg'};base64,{encoded}"


def show(title: str, answers: dict[str, Any]) -> None:
    print(f"\n=== {title} ===")
    print(json.dumps(answers, ensure_ascii=False, indent=2))


def triage_example() -> None:
    """問い合わせの振り分け。3種類の質問タイプをまとめて投げる。"""
    answers = decide(
        state="先週の注文で二重に請求されました。何度も連絡しているのに返事がありません。",
        questions={
            # choice: 選択肢から1つ。criteria は {選択肢ID: 説明 または None}
            "department": {
                "type": "choice",
                "instructions": "この問い合わせはどの部署が対応すべきですか?",
                "criteria": {
                    "billing": "支払い・請求",
                    "shipping": "配送",
                    "technical": "不具合・障害",
                },
            },
            # score: 段階評価。criteria は低い順に2〜10個
            "urgency": {
                "type": "score",
                "instructions": "対応の緊急度はどれくらいですか?",
                "criteria": ["急がない", "今週中", "今日中", "今すぐ"],
            },
            # noul: はい/いいえ。返るのは「はい」の確率
            "angry": {
                "type": "noul",
                "instructions": "顧客は怒っていますか?",
            },
        },
    )
    show("問い合わせの振り分け", answers)

    # 回答は確率なので、しきい値でそのまま分岐できる
    department = answers["department"]
    if department["confidence"] < 0.5:
        print("-> 判断に迷っているので人間が確認")
    elif answers["angry"]["noul"] > 0.8:
        print(f"-> {department['choice']} の担当者へ優先エスカレーション")
    else:
        print(f"-> {department['choice']} の通常キューへ")


def tool_guard_example() -> None:
    """エージェントが実行しようとするコマンドを通すかどうか判定する。"""
    answers = decide(
        state={
            "user_request": "ビルドのキャッシュを消して",
            "tool": "bash",
            "command": "rm -rf ~/",
        },
        questions={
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
    )
    show("コマンド実行の可否", answers)


def image_example() -> None:
    """画像についての判定(mmproj が必要)。"""
    answers = decide(
        state="添付画像を確認してください。",
        images=[Path(__file__).resolve().parent.parent / "sample.jpg"],
        questions={
            "kind": {
                "type": "choice",
                "instructions": "この画像の種類は何ですか?",
                "criteria": {
                    "painting": "絵画",
                    "photo": "写真",
                    "document": "書類",
                    "screenshot": "スクリーンショット",
                },
            },
            "has_person": {"type": "noul", "instructions": "人物が写っていますか?"},
        },
    )
    show("画像の判定", answers)


if __name__ == "__main__":
    triage_example()
    tool_guard_example()
    image_example()
