"""Serves frontend/ with the same security headers as vercel.json, plus localhost origins."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
LOCAL = "http://localhost:8000 http://localhost:54321"


def headers() -> list[tuple[str, str]]:
    out = []
    for h in json.loads((FRONTEND / "vercel.json").read_text())["headers"][0]["headers"]:
        value = h["value"]
        if h["key"] == "Content-Security-Policy":
            value = value.replace("connect-src 'self'", f"connect-src 'self' {LOCAL}")
            value = value.replace("img-src 'self'", f"img-src 'self' {LOCAL}")
        if h["key"] != "Strict-Transport-Security":
            out.append((h["key"], value))
    return out


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        for key, value in headers():
            self.send_header(key, value)
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 5500), partial(Handler, directory=str(FRONTEND))).serve_forever()
