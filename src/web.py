"""Stdlib HTTP server for the Lab 06 FET Bias & Q-Point Analyzer UI."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from src.analyzer import analyze_case
from src.cases import list_cases_public

STATIC_DIR = Path(__file__).resolve().parent / "static"

_STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
}


class AnalyzerHandler(BaseHTTPRequestHandler):
    server_version = "FetBiasAnalyzer/1.0"

    def log_message(self, format, *args):  # noqa: A002 - keep Stdlib signature
        # Keep the console readable while still showing useful request logs.
        print(f"[web] {self.address_string()} - {format % args}")

    def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, body, "application/json; charset=utf-8")

    def _serve_static(self, name: str) -> None:
        safe_name = Path(name).name
        if safe_name != name or not safe_name:
            self._send_json(404, {"error": "not found"})
            return
        target = (STATIC_DIR / safe_name).resolve()
        if target.parent != STATIC_DIR.resolve() or not target.is_file():
            self._send_json(404, {"error": "not found"})
            return
        content_type = _STATIC_TYPES.get(target.suffix.lower(), "application/octet-stream")
        self._send_bytes(200, target.read_bytes(), content_type)

    def do_GET(self):  # noqa: N802 - Stdlib naming
        path = urlparse(self.path).path
        try:
            if path in ("/", "/index.html"):
                self._serve_static("index.html")
            elif path in ("/styles.css", "/app.js"):
                self._serve_static(path.lstrip("/"))
            elif path.startswith("/static/"):
                self._serve_static(path[len("/static/"):])
            elif path == "/api/cases":
                self._send_json(200, {"cases": list_cases_public()})
            elif path == "/api/health":
                self._send_json(200, {"status": "ok"})
            elif path == "/favicon.ico":
                self._send_bytes(204, b"", "image/x-icon")
            else:
                self._send_json(404, {"error": "not found"})
        except OSError as exc:
            self._send_json(500, {"error": f"server error: {exc}"})

    def do_POST(self):  # noqa: N802 - Stdlib naming
        path = urlparse(self.path).path
        if path != "/api/analyze":
            self._send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "invalid Content-Length"})
            return
        if length <= 0 or length > 1_000_000:
            self._send_json(400, {"error": "request body is missing or too large"})
            return
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "invalid JSON body"})
            return
        if not isinstance(payload, dict):
            self._send_json(400, {"error": "JSON body must be an object"})
            return
        if "case" not in payload:
            self._send_json(400, {"error": "missing 'case' (EE01-EE09)"})
            return
        try:
            result = analyze_case(payload["case"], payload.get("params") or {})
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return
        except Exception as exc:  # keep unexpected failures as clean JSON
            self._send_json(500, {"error": f"analysis failed: {exc}"})
            return
        self._send_json(200, result)


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Create (but do not start) the analyzer HTTP server."""
    return ThreadingHTTPServer((host, port), AnalyzerHandler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Lab 06 — FET Bias & Q-Point Analyzer web app"
    )
    parser.add_argument("--host", default="127.0.0.1", help="bind address")
    parser.add_argument("--port", type=int, default=8000, help="TCP port")
    args = parser.parse_args(argv)
    server = create_server(args.host, args.port)
    host, port = server.server_address[:2]
    print(f"FET Bias & Q-Point Analyzer running at http://{host}:{port}/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
