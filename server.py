#!/usr/bin/env python3
"""yt-dlp Music Player - a tiny stdlib-only web server.

Run:
    pip install -r requirements.txt
    python server.py            # http://localhost:8000
    PORT=9000 python server.py  # custom port

Endpoints:
    GET /                       web player
    GET /api/health             {"ok": true, "yt_dlp": "<version or null>"}
    GET /api/info?url=<url>     track metadata as JSON
    GET /api/search?q=<query>   up to 5 YouTube search results as JSON
    GET /api/stream?url=<url>   proxies the best-audio stream (Range supported)
"""
import json
import os
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

ROOT = os.path.dirname(os.path.abspath(__file__))
ALLOWED_HOSTS_SUFFIX = ()  # any public URL yt-dlp supports is allowed

YDL_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "format": "bestaudio/best",
    # If YouTube asks for sign-in in your region, export cookies to a file
    # and set YTDLP_COOKIES=/path/to/cookies.txt (see README).
    **({"cookiefile": os.environ["YTDLP_COOKIES"]} if os.environ.get("YTDLP_COOKIES") else {}),
}


def extract_info(url):
    if yt_dlp is None:
        raise RuntimeError("yt-dlp is not installed. Run: pip install -r requirements.txt")
    with yt_dlp.YoutubeDL(YDL_OPTS) as ydl:
        return ydl.extract_info(url, download=False)


def public_info(info):
    return {
        "id": info.get("id"),
        "title": info.get("title") or "Unknown title",
        "uploader": info.get("uploader") or info.get("channel") or "",
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
        "webpage_url": info.get("webpage_url"),
    }


def best_audio_url(info):
    if info.get("url"):
        return info["url"], info.get("http_headers") or {}
    formats = [f for f in (info.get("formats") or []) if f.get("url")]
    audio = [f for f in formats if f.get("vcodec") in (None, "none")]
    chosen = (audio or formats)[-1] if (audio or formats) else None
    if not chosen:
        raise RuntimeError("No playable stream found for that URL")
    return chosen["url"], chosen.get("http_headers") or {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        try:
            if parsed.path == "/":
                return self.serve_file("index.html", "text/html; charset=utf-8")
            if parsed.path == "/api/health":
                return self.send_json({"ok": True, "yt_dlp": getattr(yt_dlp, "version", None).__version__ if yt_dlp else None})
            if parsed.path == "/api/info":
                url = (qs.get("url") or [""])[0]
                if not url:
                    return self.send_json({"error": "Missing url"}, 400)
                return self.send_json(public_info(extract_info(url)))
            if parsed.path == "/api/search":
                q = (qs.get("q") or [""])[0].strip()
                if not q:
                    return self.send_json({"error": "Missing q"}, 400)
                info = extract_info(f"ytsearch5:{q}")
                entries = [public_info(e) for e in (info.get("entries") or []) if e]
                return self.send_json({"results": entries})
            if parsed.path == "/api/stream":
                url = (qs.get("url") or [""])[0]
                if not url:
                    return self.send_json({"error": "Missing url"}, 400)
                return self.stream_audio(url)
            return self.send_json({"error": "Not found"}, 404)
        except Exception as e:  # yt-dlp raises many types; surface a clean message
            return self.send_json({"error": str(e)[:500]}, 502)

    def serve_file(self, name, content_type):
        path = os.path.join(ROOT, name)
        with open(path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def stream_audio(self, page_url):
        stream_url, headers = best_audio_url(extract_info(page_url))
        req = urllib.request.Request(stream_url, headers={**headers, "User-Agent": headers.get("User-Agent", "Mozilla/5.0")})
        if self.headers.get("Range"):
            req.add_header("Range", self.headers["Range"])
        try:
            upstream = urllib.request.urlopen(req, timeout=30)
        except urllib.error.HTTPError as e:
            upstream = e
        self.send_response(upstream.status)
        for key in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges"):
            if upstream.headers.get(key):
                self.send_header(key, upstream.headers[key])
        self.end_headers()
        while True:
            chunk = upstream.read(64 * 1024)
            if not chunk:
                break
            self.wfile.write(chunk)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"yt-dlp Music Player on http://localhost:{port}  (yt-dlp: {'installed' if yt_dlp else 'MISSING - pip install -r requirements.txt'})")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
