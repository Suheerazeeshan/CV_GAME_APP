# CV Game App — Gesture Ping-Pong

**Real-time computer-vision game with natural hand input — no keyboard for the paddle.**

---

## Description

This project demonstrates **gesture-driven gaming**: instead of a keyboard or mouse, you control a **Ping-Pong paddle** by moving your **hand in front of a webcam**. A full **image-processing pipeline** (resize, denoising, contrast enhancement, skin-region segmentation) feeds a **MediaPipe** hand tracker. The horizontal position of your hand maps to the **player paddle** at the bottom of the screen; an **AI** controls the top paddle. The game is built with **Pygame** for smooth 2D graphics, scoring, and ball physics.

A small **Flask** backend and **React** front end (single-page portal) document the stack, expose **JSON APIs** (`/api/health`, `/api/techniques`) for demos and reports, and can be **deployed to the cloud** so others can open a public URL for the portal. The **live camera + Pygame experience** is meant to run **locally** for low latency and reliable access to the webcam; that’s a common split in CV coursework (desktop inference + optional web presentation layer).

**Typical use:** academic case studies, portfolios, or teaching **OpenCV**, **MediaPipe**, and **HCI** with a concrete, playable demo.

### What you get

| Layer | What it does |
|--------|----------------|
| **Perception** | Each frame: capture → preprocess → optional skin mask visualization → hand landmarks. |
| **Control** | Map hand **x** to paddle position with smoothing so play feels stable. |
| **Play** | Ball velocity, wall and paddle collisions, optional speed keys, first to 5 points. |
| **Web** | Same project can show a short “techniques” write-up in the browser and host it on Render/Netlify/etc. |

### Limitations (honest scope)

- The **game window** is not embedded in the browser in this repo; remote users see the **portal**, not your camera stream, unless you add streaming or rebuild the loop in JavaScript.
- **Lighting and background** affect hand detection; play in a reasonably lit room and keep your hand in frame.

---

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

Use the repository name **`CV_GAME_APP`** on GitHub (or your chosen name; match it in the URL below).

`hand_landmarker.task` is **gitignored** (large binary). After clone, the game downloads it automatically the first time you run `gesture_pong.py` (network required once).

```bash
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/CV_GAME_APP.git
git push -u origin main
```

If you already created the remote with another URL, run `git remote set-url origin https://github.com/YOUR_GITHUB_USERNAME/CV_GAME_APP.git` and push again.

If the GitHub repo was created **with** a default README, use `git pull origin main --allow-unrelated-histories` once, resolve if needed, then `git push`. Simplest: create the repo **empty** (no README) and push.

## Notes

- **In-browser** full CV play would need MediaPipe/TensorFlow in JS or a streaming stack; this assignment keeps the heavy pipeline in **Python** for latency and easy camera access.
- Case-study text sometimes mentions **OpenCV** + **Flask** + **React** + **Pygame**; this repository matches that split: desktop game + optional hosted portal.

## License

Use and modify for your course / portfolio as needed. No warranty.
