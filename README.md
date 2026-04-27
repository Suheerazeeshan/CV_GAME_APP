# CV Game App — Gesture Ping-Pong

A real-time **hand-controlled Ping-Pong** game for a computer-vision case study: your **webcam** tracks your hand, and the **bottom paddle** follows your hand horizontally. The top paddle is a simple **AI** opponent. The project also includes a **web portal** (Flask + React) and deploy configs for hosting that portal online (the full Pygame + camera game still runs on your own PC).

## Features

- **OpenCV** — webcam capture, frame resize, mirroring, configurable resolution.
- **Preprocessing** — bilateral filter, **LAB + CLAHE** contrast, **HSV skin segmentation** + morphology (with optional on-screen mask preview, key **V**).
- **MediaPipe** — Hand Landmarker (Tasks API) for hand position → paddle `x` (replaces older CVzone + `mp.solutions` on current Windows `mediapipe` builds).
- **NumPy** — smooth paddle follow toward the detected hand.
- **Pygame** — paddle vs paddle, ball movement, bounces, spin on hits, first to **5** points wins.
- **Flask** — serves the static React page and JSON APIs: `/api/health`, `/api/techniques`.
- **Deployment** — see [`DEPLOY.md`](DEPLOY.md) (Render, Railway, Netlify, Fly, Docker).

## Project layout

| Item | Role |
|------|------|
| `gesture_pong.py` | Main game: camera + OpenCV + MediaPipe + Pygame. |
| `app.py` | Web portal and REST API; reads `techniques.json`. |
| `static/index.html` | React (CDN) UI for the portal. |
| `techniques.json` | Shared list of “case-study” technique steps for the API. |
| `netlify/` | Serverless functions mirroring the Flask API for **Netlify** static deploy. |
| `hand_landmarker.task` | *Not* in git — downloaded on first run (~10 MB). |

## Quick start (local)

**1. Python 3.10+ and a webcam**

```bash
cd "path/to/HAND GESTURE GAME"
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

**2. Run the game**

```bash
python gesture_pong.py
```

- Move your hand **left/right** to control the **bottom** paddle.  
- **Space** — pause · **Esc** — quit · **R** — restart (after game over) · **V** — mask preview · **`[` / `]`** — adjust ball/AI speed.

**3. Run the web portal (separate terminal)**

```bash
python app.py
```

Open **http://127.0.0.1:5050/** (or the `PORT` you set). Leave this process running while you browse.

**4. (Optional) Production-style local server**

```bash
gunicorn --bind 127.0.0.1:5050 --workers 2 app:app
```

## Pushing to GitHub

`hand_landmarker.task` is **gitignored** (large binary). After clone, the game downloads it automatically the first time you run `gesture_pong.py` (network required once).

## Notes

- **In-browser** full CV play would need MediaPipe/TensorFlow in JS or a streaming stack; this assignment keeps the heavy pipeline in **Python** for latency and easy camera access.
- Case-study text sometimes mentions **OpenCV** + **Flask** + **React** + **Pygame**; this repository matches that split: desktop game + optional hosted portal.

## License

Use and modify for your course / portfolio as needed. No warranty.
