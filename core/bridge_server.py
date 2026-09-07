import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Callable, Optional, Dict, Any
from .config import config

class BridgeServerRequestHandler(BaseHTTPRequestHandler):
    """Handles HTTP requests from the browser extension."""

    on_new_url_callback: Optional[Callable[[Dict[str, Any]], None]] = None

    def _set_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def do_OPTIONS(self):
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self):
        if self.path == "/api/status" or self.path == "/":
            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            resp = {
                "status": "connected",
                "app": "YT-DLP Downloader",
                "version": "1.0.0",
                "auto_start": config.get("auto_start_from_extension", False)
            }
            self.wfile.write(json.dumps(resp).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/api/download" or self.path == "/api/queue":
            try:
                content_length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_length).decode("utf-8")
                data = json.loads(body) if body else {}

                url = data.get("url", "").strip()
                if not url:
                    self.send_response(400)
                    self._set_cors_headers()
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "URL is required"}).encode("utf-8"))
                    return

                if BridgeServerRequestHandler.on_new_url_callback:
                    BridgeServerRequestHandler.on_new_url_callback(data)

                self.send_response(200)
                self._set_cors_headers()
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True, "message": "URL received by Downloader"}).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self._set_cors_headers()
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        # Suppress noisy standard HTTP logs
        pass


class BridgeServer:
    """Manages the background HTTP bridge server for Browser extensions."""

    def __init__(self, port: int = 48922, on_new_url: Optional[Callable[[Dict[str, Any]], None]] = None):
        self.port = port
        self.on_new_url = on_new_url
        self.server: Optional[HTTPServer] = None
        self.thread: Optional[threading.Thread] = None
        self.is_running = False

    def start(self):
        if self.is_running:
            return

        BridgeServerRequestHandler.on_new_url_callback = self.on_new_url
        try:
            self.server = HTTPServer(("127.0.0.1", self.port), BridgeServerRequestHandler)
            self.is_running = True
            self.thread = threading.Thread(target=self._serve, daemon=True)
            self.thread.start()
            print(f"[Bridge] Server listening on http://127.0.0.1:{self.port}")
        except Exception as e:
            print(f"[Bridge] Could not start server on port {self.port}: {e}")
            self.is_running = False

    def _serve(self):
        if self.server:
            try:
                self.server.serve_forever()
            except Exception:
                pass

    def stop(self):
        if self.server and self.is_running:
            self.is_running = False
            try:
                self.server.shutdown()
                self.server.server_close()
            except Exception:
                pass
