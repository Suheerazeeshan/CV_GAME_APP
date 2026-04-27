# Deploy Gesture Ping-Pong (web portal)

The **desktop game** (`gesture_pong.py` with webcam + Pygame) only runs on a user’s PC. You can still deploy the **Flask + React portal** (and JSON APIs) to the internet so others see the project page and techniques list.

---

## Render (recommended free Python host)

1. Push this folder to **GitHub** (repo root = these files: `app.py`, `requirements.txt`, `static/`, `techniques.json`, etc.).
2. [render.com](https://render.com) → **New +** → **Web Service** → connect the repo.
3. **Build command:** `pip install -r requirements.txt`  
4. **Start command:** `gunicorn --bind 0.0.0.0:$PORT --workers 2 app:app`  
   (Or sync the included **`render.yaml`** as a Blueprint.)
5. Deploy. Open the URL Render gives you (e.g. `https://gesture-pong-portal.onrender.com`).

`render.yaml` in the repo matches the above.

---

## Railway

1. [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo**.
2. Pick this repository; **Nixpacks** will detect Python and use **`Procfile`**.
3. Railway sets **`PORT`** automatically; **Gunicorn** binds to `0.0.0.0:$PORT`.
4. Open the generated **public URL**.

---

## Fly.io (Docker)

1. Install the [Fly CLI](https://fly.io/docs/hands-on/install-flyctl/).
2. Edit **`fly.toml`**: set `app = "your-unique-app-name"` (or run `fly launch` and let it create the file).
3. From this directory:

   ```bash
   fly deploy
   ```

   The **`Dockerfile`** exposes **8080**; `fly.toml` `internal_port = 8080` must stay in sync.

---

## Netlify (static site + Functions)

No Flask on Netlify’s edge; this setup mirrors **`/api/health`** and **`/api/techniques`** with **serverless functions**.

1. Push the repo to GitHub.
2. [netlify.com](https://www.netlify.com) → **Add new site** → **Import an existing project**.
3. Build settings are read from **`netlify.toml`** (`publish = "static"`, `functions = "netlify/functions"`).
4. After deploy, open your **`*.netlify.app`** URL. The React page calls the same **`/api/*`** paths via redirects to functions.

If you change **`techniques.json`** at the repo root, the Netlify **build command** copies it into `netlify/functions/` so the techniques function stays up to date.

---

## Azure (container)

Create an **Azure Container App** or **Web App for Containers**, point it at this repo’s **`Dockerfile`**, set the public port to **8080**, and deploy.

---

## Local production-style run

```bash
pip install -r requirements.txt
set PORT=5050
gunicorn --bind 0.0.0.0:%PORT% --workers 2 app:app
```

(Linux/macOS: `export PORT=5050` then the same `gunicorn` command with `$PORT`.)

---

## Security note

Do not commit API keys. This portal has none. For any future keys, use the host’s **environment variables** UI.
