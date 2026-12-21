
from http.server import HTTPServer, BaseHTTPRequestHandler
import json

class Handler(BaseHTTPRequestHandler):

    def do_GET(self):

        if self.path != "/health":
            self.send_error(404)
            return

        data = json.dumps({
            "service": "cineforge_sandbox",
            "status": "online",
            "mock_only": True,
            "generation_enabled": False
        }).encode()

        self.send_response(200)
        self.send_header(
            "Content-Type", "application/json"
        )
        self.send_header(
            "Content-Length", str(len(data))
        )
        self.end_headers()
        self.wfile.write(data)

HTTPServer(
    ("127.0.0.1", 8799), Handler
).serve_forever()
