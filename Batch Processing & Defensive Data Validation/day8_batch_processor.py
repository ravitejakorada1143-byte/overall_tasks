import os
import json
import re
import requests
from dotenv import load_dotenv

load_dotenv()

openrouter_key = os.getenv("OPENROUTER_API_KEY")
sheetdb_url = os.getenv("SHEETDB_API_URL")

candidate_profiles = [
    """
    Ravi Teja is a GenAI Engineer.
    Email: raviteja@example.com
    Skills: Python, Java, Generative AI
    """,

    """
    Sai Ram is a Python Developer.
    Email: sairam@example.com
    Skills: Python, Django, SQL
    """,

    """
    Priya is a Data Analyst.
    Email: priya@example.com
    Skills: Excel, SQL, Power BI
    """
]

def extract_candidate(profile_text):
    prompt = f"""
    Extract candidate information from the profile below.

    Return only a valid JSON object with these fields:
    Name
    Email
    Role

    Do not include explanations or markdown.

    Profile:
    {profile_text}
    """

    headers = {
        "Authorization": f"Bearer {openrouter_key}",
        "Content-Type": "application/json"
    }

    request_body = {
        "model": "openrouter/free",
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0
    }

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers=headers,
        json=request_body,
        timeout=30
    )

    if response.status_code != 200:
        print("OpenRouter request failed.")
        return None

    response_data = response.json()

    choices = response_data.get("choices", [])
    if not choices:
        return None

    message = choices[0].get("message", {})
    llm_output = message.get("content", "")

    try:
        return json.loads(llm_output)
    except json.JSONDecodeError:
        return None

def validate_candidate(candidate):
    if not candidate:
        return False, "Empty candidate data"

    name = candidate.get("Name", "").strip()
    email = candidate.get("Email", "").strip()

    if not name:
        return False, "Name is missing"

    email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"

    if not re.match(email_pattern, email):
        return False, "Invalid email"

    return True, "Valid"

valid_candidates = []

for profile in candidate_profiles:
    candidate = extract_candidate(profile)

    is_valid, reason = validate_candidate(candidate)

    if is_valid:
        valid_candidates.append(candidate)
        print("Valid candidate:", candidate)
    else:
        print("Candidate rejected:", reason)

if valid_candidates:
    payload = {
        "data": valid_candidates
    }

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

        print("SheetDB Status Code:", response.status_code)

        if response.status_code == 201:
            print("Batch inserted successfully.")
            print(response.json())
        else:
            print("Batch insertion failed.")
            print(response.text)

    except requests.exceptions.RequestException as error:
        print("SheetDB API Error:", error)
else:
    print("No valid candidates to insert.")