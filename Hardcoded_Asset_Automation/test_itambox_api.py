
import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("ITAMBOX_BASE_URL")
API_TOKEN = os.getenv("ITAMBOX_TOKEN")

if not BASE_URL or not API_TOKEN:
    raise SystemExit("Missing ITAMbox URL or token in .env")

url = f"{BASE_URL.rstrip('/')}/api/assets/assets/"

headers = {
    "Authorization": f"Token {API_TOKEN}",
    "Accept": "application/json"
}

all_assets = []

try:
    while url:
        response = requests.get(
            url,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

        all_assets.extend(data.get("results", []))

        # Continue to the next page, if one exists
        url = data.get("next")

    print("ITAMbox API connection successful!")
    print("Total assets retrieved:", len(all_assets))
    print("\nAsset details:")

    for asset in all_assets:
        print(
            f"Name: {asset.get('name')} | "
            f"Asset Tag: {asset.get('asset_tag')}"
        )

except requests.exceptions.RequestException as error:
    print("API request failed:", error)

except ValueError:
    print("The API returned an invalid JSON response.")
