"""Try everything on your own computer, without accounts.

    python -m loopjespost.lokaal

Opens http://localhost:8000. Sign-ups go into lokaal/adresboek.db, and mails are not sent but
saved as files in lokaal/mails/ (open them with Mail or any mail program). Then try a send round:

    python -m loopjespost.verzend --nu 2026-12-31T19:05
"""
from __future__ import annotations

import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

from . import api
from .merk import ROOT
from .site import bouw

PORT = 8000


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "public"), **kwargs)

    def _api(self):
        url = urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        event = {
            "path": url.path,
            "httpMethod": self.command,
            "headers": dict(self.headers.items()),
            "queryStringParameters": dict(parse_qsl(url.query)),
            "body": self.rfile.read(length).decode("utf-8") if length else "",
        }
        resp = api.handle(event, None)
        self.send_response(resp["statusCode"])
        for key, value in (resp.get("headers") or {}).items():
            self.send_header(key, value)
        body = resp.get("body", "").encode("utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._api()
        return super().do_GET()

    def do_POST(self):
        return self._api()

    def do_OPTIONS(self):
        return self._api()


def main() -> int:
    os.chdir(ROOT)
    Path("lokaal").mkdir(exist_ok=True)
    Path("lokaal/.gitignore").write_text("# Testadressen: nooit in git\n*\n")
    os.environ.setdefault("API_URL", f"http://localhost:{PORT}/api")
    os.environ.setdefault("SITE_URL", f"http://localhost:{PORT}")
    os.environ.setdefault("POSTBODE", "map")
    os.environ.setdefault("LOOPJES_URL", str(ROOT / "public" / "loopjes.json"))
    bouw()
    print(f"Open http://localhost:{PORT}  (stoppen: Ctrl+C)\nMails komen in {ROOT / 'lokaal' / 'mails'}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
