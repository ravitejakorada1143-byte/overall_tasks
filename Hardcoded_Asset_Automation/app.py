
import os
import json
import re
import requests

from dotenv import load_dotenv
from urllib.parse import urlparse
from http.server import BaseHTTPRequestHandler, HTTPServer

# Configuration
load_dotenv()

BASE_URL = os.getenv("ITAMBOX_BASE_URL", "").rstrip("/")
API_TOKEN = os.getenv("ITAMBOX_TOKEN", "")
ASSET_ENDPOINT = f"{BASE_URL}/api/assets/assets/"
HEADERS = {
    "Authorization": f"Token {API_TOKEN}",
    "Accept": "application/json"
}
TIMEOUT = 30

tool_declarations = [
    {
        "name": "search_assets",
        "description": "Search ITAMbox assets by name or asset tag.",
        "parameters": {
            "asset_name": "string",
            "asset_tag": "string"
        }
    }
]


# Validate configuration
def validate_configuration():
    if not BASE_URL or not API_TOKEN:
        raise ValueError("ITAMbox URL or API token is missing in .env")

    if urlparse(BASE_URL).scheme != "https":
        raise ValueError("ITAMbox URL must use HTTPS")


# Extract asset values
def get_value(asset, fields):
    for field in fields:
        value = asset.get(field)

        if value is not None:
            if isinstance(value, dict):
                return (
                    value.get("name")
                    or value.get("display_name")
                    or value.get("username")
                    or json.dumps(value)
                )

            if isinstance(value, list):
                return ", ".join(str(item) for item in value)

            return value

    return "Not available"


# Format asset records
def normalize_asset(asset):
    return {
        "asset_tag": get_value(asset, ["asset_tag", "asset_number", "tag"]),
        "name": get_value(asset, ["name", "model_name", "display_name"]),
        "status": get_value(asset, ["status", "status_name", "state"]),
        "assigned_to": get_value(
            asset,
            ["assigned_to", "assigned_user", "assigned_user_name"]
        ),
        "location": get_value(asset, ["location", "location_name"])
    }


# Retrieve all ITAMbox assets
def fetch_all_assets():
    validate_configuration()

    assets = []
    next_url = ASSET_ENDPOINT

    with requests.Session() as session:
        session.headers.update(HEADERS)

        while next_url:
            if urlparse(next_url).netloc != urlparse(BASE_URL).netloc:
                raise ValueError("Unexpected pagination URL host")

            response = session.get(next_url, timeout=TIMEOUT)
            print("ITAMbox HTTP status:", response.status_code)
            response.raise_for_status()

            data = response.json()

            if isinstance(data, list):
                assets.extend(data)
                break

            if not isinstance(data, dict) or not isinstance(
                data.get("results"), list
            ):
                raise ValueError("Unexpected API response format")

            assets.extend(data["results"])
            next_url = data.get("next")

    print("Total ITAMbox assets retrieved:", len(assets))
    return [normalize_asset(asset) for asset in assets]


# Search assets
def search_assets(asset_name="", asset_tag=""):
    try:
        assets = fetch_all_assets()
        name = asset_name.strip().lower()
        tag = asset_tag.strip().lower()

        results = [
            asset for asset in assets
            if (not name or name in str(asset["name"]).lower())
            and (not tag or tag in str(asset["asset_tag"]).lower())
        ]

        return {
            "success": True,
            "message": f"Found {len(results)} asset(s)",
            "total": len(results),
            "assets": results
        }

    except requests.exceptions.HTTPError as error:
        response = error.response
        status = response.status_code if response is not None else 500
        details = response.text[:1000] if response is not None else str(error)

        print("ITAMbox HTTP Error:", status)
        print("Error details:", details)

        messages = {
            401: "Authentication failed. Check your API token.",
            403: "Access denied. Check API permissions.",
            429: "ITAMbox rate limit reached. Try again later."
        }

        return {
            "success": False,
            "message": messages.get(
                status,
                f"ITAMbox API returned HTTP {status}. Check terminal."
            ),
            "assets": []
        }

    except requests.exceptions.RequestException as error:
        print("ITAMbox connection error:", repr(error))
        return {
            "success": False,
            "message": "Could not connect to ITAMbox. Check terminal.",
            "assets": []
        }

    except (ValueError, KeyError) as error:
        print("ITAMbox data error:", repr(error))
        return {
            "success": False,
            "message": f"Unable to process API data: {error}",
            "assets": []
        }

    except Exception as error:
        print("Unexpected error:", repr(error))
        return {
            "success": False,
            "message": "An unexpected error occurred. Check terminal.",
            "assets": []
        }


# Select tool from user message
def select_tool(user_text):
    text = user_text.strip()

    if not text:
        return None

    tag = re.search(
        r"\b[A-Z]{2,}-[A-Z0-9-]+\b|\b[A-Z]{3}\d{3}\b",
        text,
        re.IGNORECASE
    )

    if tag:
        return {
            "name": "search_assets",
            "arguments": {"asset_name": "", "asset_tag": tag.group()}
        }

    search_words = [
        "search", "find", "show", "list", "display", "get", "view"
    ]

    term = text.lower()

    for word in search_words:
        term = re.sub(rf"\b{word}\b", "", term)

    term = re.sub(
        r"\b(assets?|please|all|the|for|in|from|me)\b",
        "",
        term
    )

    return {
        "name": "search_assets",
        "arguments": {
            "asset_name": " ".join(term.split()),
            "asset_tag": ""
        }
    }


# Execute selected tool
def execute_tool_call(tool_call):
    if not tool_call:
        return {
            "success": False,
            "message": "Please enter an asset name or asset tag.",
            "assets": []
        }

    return search_assets(**tool_call["arguments"])


# HTTP server
class AssetAgentHandler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        response = json.dumps(data, default=str).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def serve_file(self, filename, content_type):
        try:
            with open(filename, "rb") as file:
                content = file.read()

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        except FileNotFoundError:
            self.send_error(404, f"{filename} not found")

    def do_GET(self):
        files = {
            "/": ("index.html", "text/html"),
            "/style.css": ("style.css", "text/css"),
            "/script.js": ("script.js", "application/javascript")
        }

        if self.path in files:
            self.serve_file(*files[self.path])

        elif self.path == "/assets":
            result = search_assets()
            self.send_json(result, 200 if result["success"] else 502)

        else:
            self.send_error(404, "Page not found")

    def do_POST(self):
        if self.path != "/chat":
            self.send_error(404, "Endpoint not found")
            return

        try:
            length = int(self.headers.get("Content-Length", 0))

            if length <= 0 or length > 10000:
                self.send_json({"message": "Invalid request size"}, 400)
                return

            data = json.loads(self.rfile.read(length).decode("utf-8"))
            user_text = data.get("message", "")

            if not isinstance(user_text, str):
                self.send_json({"message": "Message must be text"}, 400)
                return

            print("\nUser request:", user_text)

            tool_call = select_tool(user_text.strip())
            print("Selected tool:", tool_call)

            result = execute_tool_call(tool_call)

            self.send_json({
                "tool_call": tool_call,
                "result": result,
                "assets": result.get("assets", [])
            }, 200 if result["success"] else 502)

        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json({"message": "Invalid JSON request"}, 400)

        except Exception as error:
            print("Internal server error:", repr(error))
            self.send_json({"message": "Internal server error"}, 500)

    def log_message(self, format, *args):
        print("[ITAMbox Agent]", format % args)


# Start application
if __name__ == "__main__":
    try:
        validate_configuration()

        server = HTTPServer(("127.0.0.1", 8001), AssetAgentHandler)

        print("=" * 45)
        print("Day 33 ITAMbox Asset Automation Agent")
        print("=" * 45)
        print("ITAMbox API:", BASE_URL)
        print("Server running at http://127.0.0.1:8001")
        print("Press CTRL+C to stop the server")

        server.serve_forever()

    except KeyboardInterrupt:
        print("\nServer stopped")

    except Exception as error:
        print("Application startup failed:", repr(error))
