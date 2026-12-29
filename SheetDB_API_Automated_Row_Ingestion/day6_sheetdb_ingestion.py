import os
import requests
from dotenv import load_dotenv

load_dotenv()

sheetdb_url = os.getenv("SHEETDB_API_URL")

candidate1 = {
    "Name": "Ravi Teja",
    "Email": "raviteja@example.com",
    "Role": "GenAI Engineer",
    "Status": "Verified"
}
candidate2 = {
    "Name": "Sai ram",
    "Email": "sairam@example.com",
    "Role" : "GenAI Engineer",
    "Status" : "Verified"
}

payload = {
    "data": [candidate1, candidate2]
}

print("SheetDB URL:", sheetdb_url)
print("Payload:")
print(payload)

headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}

try:
    response = requests.post(
        sheetdb_url,
        json=payload,
        headers=headers,
        timeout=10
    )

    print("HTTP Status Code:", response.status_code)

    if response.status_code == 201:
        print("Records appended successfully!")
        print(response.json())
    else:
        print("Failed to append record.")
        print(response.text)

except requests.exceptions.RequestException as error:
    print("API Error:", error)