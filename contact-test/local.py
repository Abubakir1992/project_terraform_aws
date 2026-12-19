"""Local fixture-only HTTP server, never deploy."""
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4
from core import PATH, ROLES, dispatch

TOKENS = {"Bearer local-fixture-reader": ROLES["GET"], "Bearer local-fixture-writer": ROLES["POST"]}

class Memory:
    def __init__(self):
        self.rows = []

    def insert(self, record):
        ident = str(uuid4())
        self.rows.insert(0, dict(record, id=ident, createdAt=datetime.now(timezone.utc).isoformat()))
        del self.rows[100:]
        return ident

    def list(self):
        return self.rows

def make_server(port=8765, origins=None):
    allowed = set(origins or ("http://127.0.0.1:8766",))
    store = Memory()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def respond(self, code, body, content_type="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Vary", "Origin")
            if self.headers.get("Origin") in allowed:
                self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
                self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.end_headers()
            self.wfile.write(body)

        def handle_route(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                return self.respond(403, b'{"error":"host"}')
            origin = self.headers.get("Origin")
            if origin and origin not in allowed:
                return self.respond(403, b'{"error":"origin"}')
            if self.command == "GET" and self.path == "/":
                html = Path(__file__).with_name("form.html").read_bytes()
                return self.respond(200, html, "text/html; charset=utf-8")
            if self.command == "OPTIONS":
                return self.respond(204 if self.path == PATH else 404, b"")
            try:
                size = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self.respond(400, b'{"error":"invalid_length"}')
            if not 0 <= size <= 2048:
                return self.respond(413, b'{"error":"too_large"}')
            role = TOKENS.get(self.headers.get("Authorization", ""))
            code, obj = dispatch(self.command, self.path, role, self.rfile.read(size), store)
            self.respond(code, json.dumps(obj).encode())

        do_GET = do_POST = do_OPTIONS = handle_route

    server = HTTPServer(("127.0.0.1", port), Handler)
    allowed.add(f"http://127.0.0.1:{server.server_port}")
    return server

if __name__ == "__main__":
    make_server().serve_forever()
