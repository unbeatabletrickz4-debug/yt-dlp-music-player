# yt-dlp Music Player

A small web music player powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp).
Paste a link (YouTube, SoundCloud, and most sites yt-dlp supports), or search
YouTube, and play the audio in your browser. Your queue is saved in your
browser's local storage.

> For personal use with content you have the right to play. Some sites may
> require sign-in cookies in some regions — see "Cookies" below.

## Run it locally

```bash
pip install -r requirements.txt
python server.py
```

Open http://localhost:8000

Custom port: `PORT=9000 python server.py`

## Put it on GitHub

1. Create a new empty repository on GitHub (no README).
2. In this folder:

```bash
git init
git add .
git commit -m "yt-dlp music player"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

Or upload the zip version through GitHub's web upload if you don't use git.

## Deploy it online (a server must run yt-dlp — GitHub Pages can't)

GitHub Pages only serves static files, so it cannot run this backend.
Use any host that runs Python/Docker:

- **Render / Railway / Fly.io:** connect the GitHub repo, use the included
  `Dockerfile` (or `render.yaml` on Render), and it will be online at an
  https URL.
- **GitHub Codespaces:** open the repo in Codespaces, run the commands under
  "Run it locally", and use the forwarded port 8000 URL for a private,
  temporary online version.

## Cookies (only if a site says "sign in to confirm")

Export cookies for that site from your browser into a `cookies.txt`
(Netscape format, keep it private — never commit it; it's in `.gitignore`),
then run:

```bash
YTDLP_COOKIES=/path/to/cookies.txt python server.py
```

## How it works

- `server.py` — stdlib-only Python server. `/api/info` and `/api/search`
  use yt-dlp to get metadata, `/api/stream` proxies the best-audio stream
  with Range support so seeking works.
- `index.html` — the player (queue, search, play/pause, seek, volume).
