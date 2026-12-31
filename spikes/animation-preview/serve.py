"""SPIKE. Local-only server for the animation preview. Usage: python3 serve.py"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent

class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def log_message(self, *args):
        pass

print("http://127.0.0.1:5178", flush=True)
ThreadingHTTPServer(("127.0.0.1", 5178), partial(Handler, directory=HERE)).serve_forever()
