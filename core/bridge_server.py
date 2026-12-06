import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Callable, Optional, Dict, Any
from .config import config
from .history import history


class BridgeServerRequestHandler(BaseHTTPRequestHandler):
    """Handles HTTP requests from the browser extension."""

    on_new_url_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    on_batch_urls_callback: Optional[Callable[[Dict[str, Any]], None]] = None

    def _set_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def _send_json(self, status_code: int, payload: Dict[str, Any]):
        self.send_response(status_code)
        self._set_cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self):
        if self.path in ("/api/status", "/"):
            recent = []
            for item in history.get_all()[:5]:
                recent.append({
                    "title": item.get("title", "Untitled"),
                    "status": item.get("status", "Completed"),
                    "format": item.get("format", "video"),
                    "quality": item.get("quality", ""),
                    "filesize_str": item.get("filesize_str", ""),
                })
            self._send_json(200, {
                "status": "connected",
                "app": "Viddown",
                "version": "2.0.0",
                "auto_start": config.get("auto_start_from_extension", False),
                "default_quality": config.get("video_quality", "Best (Auto)"),
                "default_format": config.get("video_format", "mp4"),
                "recent_downloads": recent,
            })
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            data = json.loads(body) if body else {}
        except Exception as e:
            self._send_json(400, {"error": f"Invalid JSON: {e}"})
            return

        if self.path in ("/api/download", "/api/queue"):
            url = data.get("url", "").strip()
            if not url:
                self._send_json(400, {"error": "URL is required"})
                return

            if BridgeServerRequestHandler.on_new_url_callback:
                BridgeServerRequestHandler.on_new_url_callback(data)

            self._send_json(200, {"success": True, "message": "URL received by Viddown"})

        elif self.path == "/api/batch":
            urls = data.get("urls", [])
            cleaned = [u.strip() for u in urls if isinstance(u, str) and u.strip()]
            if not cleaned:
                self._send_json(400, {"error": "At least one URL is required"})
                return

            data["urls"] = cleaned
            if BridgeServerRequestHandler.on_batch_urls_callback:
                BridgeServerRequestHandler.on_batch_urls_callback(data)

            self._send_json(200, {
                "success": True,
                "count": len(cleaned),
                "message": f"Queued {len(cleaned)} items in Viddown",
            })
        else:
            self._send_json(404, {"error": "Not found"})

    def log_message(self, format, *args):
        # Suppress noisy standard HTTP logs
        pass


class BridgeServer:
    """Manages the background HTTP bridge server for Browser extensions."""

    def __init__(
        self,
        port: int = 48922,
        on_new_url: Optional[Callable[[Dict[str, Any]], None]] = None,
        on_batch_urls: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        self.port = port
        self.on_new_url = on_new_url
        self.on_batch_urls = on_batch_urls
        self.server: Optional[HTTPServer] = None
        self.thread: Optional[threading.Thread] = None
        self.is_running = False

    def start(self):
        if self.is_running:
            return

        BridgeServerRequestHandler.on_new_url_callback = self.on_new_url
        BridgeServerRequestHandler.on_batch_urls_callback = self.on_batch_urls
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
