"""Run the local demo or build the static GitHub Pages site."""
import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import copytree
from urllib.parse import urlsplit

from api.plans import get_plans

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "frontend"


def catalog():
    return json.dumps(get_plans(), ensure_ascii=False, indent=2).encode("utf-8")


def build(destination):
    copytree(WEB, destination, dirs_exist_ok=True)
    (destination / "api").mkdir(exist_ok=True)
    data = catalog()
    (destination / "api" / "plans.json").write_bytes(data)
    # Opening dist/index.html directly also works without a server.
    offline = data.decode("utf-8").replace("<", "\\u003c")
    index = destination / "index.html"
    index.write_text(index.read_text(encoding="utf-8").replace(
        "</body>", f'<script type="application/json" id="offline">{offline}</script></body>'
    ), encoding="utf-8")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def do_GET(self):
        if urlsplit(self.path).path != "/api/plans.json":
            return super().do_GET()
        data = catalog()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true", help="write dist/ for GitHub Pages")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.build:
        build(ROOT / "dist")
    else:
        with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
            print(f"Tariff Lab  http://127.0.0.1:{server.server_port}", flush=True)
            server.serve_forever()
