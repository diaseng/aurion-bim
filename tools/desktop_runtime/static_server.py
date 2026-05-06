from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class AurionStaticHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, directory: str, **kwargs):
        self._aurion_directory = directory
        super().__init__(*args, directory=directory, **kwargs)

    def send_head(self):  # noqa: D401
        translated = Path(self.translate_path(self.path))
        if translated.exists() or Path(self.path).suffix:
            return super().send_head()
        self.path = "/index.html"
        return super().send_head()

    def log_message(self, fmt: str, *args) -> None:
        payload = {
            "timestamp": utc_now_iso(),
            "remote": self.address_string(),
            "method": getattr(self, "command", "GET"),
            "path": getattr(self, "path", "/"),
            "message": fmt % args,
        }
        print(json.dumps(payload, ensure_ascii=False), flush=True)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve Aurion frontend build in static desktop mode.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--directory", required=True)
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    directory = Path(args.directory).resolve()
    if not (directory / "index.html").exists():
      raise SystemExit(f"Static frontend not found in {directory}")

    handler = partial(AurionStaticHandler, directory=str(directory))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(
        json.dumps(
            {
                "timestamp": utc_now_iso(),
                "event": "static_server_ready",
                "host": args.host,
                "port": args.port,
                "directory": str(directory),
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
