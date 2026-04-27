"""Flask backend: serves React UI and REST API for the gesture pong project."""
import json
import os
from pathlib import Path

from flask import Flask, jsonify, make_response, send_from_directory
from flask_cors import CORS

app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)


def _load_techniques() -> list:
    p = Path(__file__).resolve().parent / "techniques.json"
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return json.load(f)


TECHNIQUES = _load_techniques()


@app.get("/api/health")
def health():
    return jsonify(
        status="ok",
        game="gesture-pong",
        hint="Run python gesture_pong.py for the live webcam + Pygame game.",
    )


@app.get("/api/techniques")
def techniques():
    return jsonify(project="Gesture Ping-Pong", techniques=TECHNIQUES)


@app.get("/")
def index():
    resp = make_response(send_from_directory(app.static_folder, "index.html"))
    resp.headers["Cache-Control"] = "no-store, max-age=0"
    return resp


if __name__ == "__main__":
    os.makedirs(app.static_folder, exist_ok=True)
    port = int(os.environ.get("PORT", "5050"))
    # Cloud hosts (Render, Railway, Fly) need 0.0.0.0; local dev uses 127.0.0.1 by default.
    default_host = "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1"
    host = os.environ.get("HOST", default_host)
    print(
        f"\n  Gesture Pong - web portal\n  Open: http://127.0.0.1:{port}/ (or your host URL)\n  API: /api/health  /api/techniques\n  Leave this window open while you browse.\n"
    )
    app.run(host=host, port=port, debug=False, use_reloader=False)
