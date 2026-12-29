
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("CONTEXT_DEV_API_KEY")
API_URL = "https://api.context.dev/v1/web/crawl"


class DashboardHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        response = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def serve_file(self, filename, content_type):
        file_path = BASE_DIR / filename

        if not file_path.is_file():
            self.send_error(404, "File not found")
            return

        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        routes = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/script.js": ("script.js", "application/javascript; charset=utf-8"),
        }

        path = urlparse(self.path).path

        if path in routes:
            filename, content_type = routes[path]
            self.serve_file(filename, content_type)
        else:
            self.send_error(404, "Page not found")

    def do_POST(self):
        if urlparse(self.path).path != "/scrape":
            self.send_json(404, {"error": "Endpoint not found"})
            return

        if not API_KEY:
            self.send_json(500, {"error": "Context.dev API key is missing in .env"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", 0))
            request_data = json.loads(self.rfile.read(content_length))

            website_url = request_data.get("url", "").strip()
            parsed_url = urlparse(website_url)

            if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
                self.send_json(400, {"error": "Please enter a valid website URL."})
                return

            headers = {
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            }

            payload = {
                "url": website_url,
                "maxPages": 1,
                "maxDepth": 0
            }

            api_response = requests.post(
                API_URL,
                headers=headers,
                json=payload,
                timeout=60
            )

            try:
                result = api_response.json()
            except ValueError:
                result = {"error": "Context.dev returned an invalid response."}

            if not api_response.ok:
                self.send_json(api_response.status_code, {
                    "error": result.get("error", "Context.dev API request failed.")
                })
                return

            output_file = BASE_DIR / "scraped_data.json"
            output_file.write_text(
                json.dumps(result, indent=4),
                encoding="utf-8"
            )

            self.send_json(200, result)

        except requests.exceptions.Timeout:
            self.send_json(504, {"error": "The scraping request timed out."})

        except requests.exceptions.RequestException:
            self.send_json(502, {"error": "Could not connect to Context.dev."})

        except (ValueError, json.JSONDecodeError):
            self.send_json(400, {"error": "Invalid request data."})

        except Exception:
            self.send_json(500, {"error": "An unexpected server error occurred."})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), DashboardHandler)

    print("Context.dev Dashboard is running!")
    print("Open http://127.0.0.1:8000 in your browser")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()
