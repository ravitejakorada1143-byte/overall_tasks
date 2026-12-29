
import os
import requests
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

API_TOKEN = os.getenv("SNIPEIT_API_TOKEN")
BASE_URL = os.getenv("SNIPEIT_BASE_URL")

if not API_TOKEN or not BASE_URL:
    print("Error: API token or base URL is missing in .env")
    raise SystemExit

# Snipe-IT API configuration
API_URL = f"{BASE_URL.rstrip('/')}/api/v1/hardware"

headers = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Accept": "application/json",
    "Content-Type": "application/json"
}

try:
    print("Connecting to Snipe-IT...")

    response = requests.get(
        API_URL,
        headers=headers,
        timeout=20
    )

    print("HTTP Status Code:", response.status_code)

    if response.status_code == 200:
        data = response.json()

        if data.get("status") == "error":
            print("API Error:", data.get("messages"))
        else:
            assets = data.get("rows", [])
            print("Connection successful!")
            print("Total assets returned:", len(assets))

            for asset in assets[:5]:
                print(
                    "Asset Tag:",
                    asset.get("asset_tag"),
                    "| Name:",
                    asset.get("name")
                )
    elif response.status_code == 401:
        print("Authentication failed. Check your API token.")
    elif response.status_code == 403:
        print("Access denied. Check your account permissions.")
    else:
        print("API response:", response.text[:500])

except requests.exceptions.RequestException as error:
    print("Connection error:", error)
except ValueError:
    print("The API returned an invalid JSON response.")
