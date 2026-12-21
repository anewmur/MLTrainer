"""Only the trainer's packaged service and consumer are run by the Compose workshop."""

import json, sys, os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.request import urlopen
from time import sleep


def fetch(url):
    with urlopen(url, timeout=3) as r:
        return json.load(r)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/health", "/values"):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ready":true}' if self.path == "/health" else b"[2,4,9]")


if __name__ == "__main__":
    role = sys.argv[1]
    if role == "serve":
        sleep(1)
        HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
    elif role == "health":
        assert fetch("http://127.0.0.1:8000/health")["ready"]
    elif role == "train":
        values = fetch(os.environ["DATA_URL"])
        mean = sum(values) / len(values)
        target = Path("/results/mean.json")
        if target.parent.exists():
            target.write_text(json.dumps(mean))
        print("MEAN=" + str(mean))
    elif role == "read":
        print("SAVED=" + Path("/results/mean.json").read_text())
