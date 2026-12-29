import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime, timezone
import re
import os
import requests
from dotenv import load_dotenv

load_dotenv()

sheetdb_url = os.getenv("SHEETDB_API_URL")

SERVICE_ACCOUNT_FILE = "recruitr-day10-firebase-adminsdk-fbsvc-8a4dfde649.json"

credential = credentials.Certificate(SERVICE_ACCOUNT_FILE)

firebase_admin.initialize_app(credential)

db = firestore.client()

print("Firebase connection successful")


def validate_pan(pan):
    pan_pattern = r"^[A-Z]{5}[0-9]{4}[A-Z]$"

    if re.fullmatch(pan_pattern, pan):
        return True, "PASS"

    return False, "INVALID_PAN"


def validate_dob(dob):
    try:
        datetime.strptime(dob, "%d-%m-%Y")
        return True, "PASS"
    except ValueError:
        return False, "INVALID_DOB"


def save_validation_log(
    candidate_id,
    source_field,
    validation_status,
    error_type,
    sheetdb_row_id
):
    validation_log = {
        "candidate_id": candidate_id,
        "source_field": source_field,
        "validation_status": validation_status,
        "error_type": error_type,
        "sheetdb_row_id": sheetdb_row_id,
        "timestamp": datetime.now(timezone.utc)
    }

    document = db.collection("validation_logs").add(validation_log)

    print("Validation log saved")
    print("Document ID:", document[1].id)


def append_to_sheetdb(candidate):
    payload = {
        "data": [candidate]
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
            print("SheetDB record added successfully")

            response_data = response.json()
            created = response_data.get("created", 0)

            return True, str(created)

        print("SheetDB insertion failed")
        return False, ""

    except requests.exceptions.RequestException as error:
        print("SheetDB API Error:", error)
        return False, ""


def process_candidate(candidate):
    candidate_id = candidate.get("candidate_id", "")
    pan = candidate.get("PAN", "")
    dob = candidate.get("DOB", "")

    pan_valid, pan_error = validate_pan(pan)
    dob_valid, dob_error = validate_dob(dob)

    if not pan_valid:
        print("PAN validation failed:", pan_error)

        save_validation_log(
            candidate_id,
            "PAN",
            "fail",
            pan_error,
            ""
        )

        return

    if not dob_valid:
        print("DOB validation failed:", dob_error)

        save_validation_log(
            candidate_id,
            "DOB",
            "fail",
            dob_error,
            ""
        )

        return

    print("PAN and DOB validation passed")

    sheetdb_success, sheetdb_row_id = append_to_sheetdb(candidate)

    if sheetdb_success:
        save_validation_log(
            candidate_id,
            "PAN/DOB",
            "pass",
            "",
            sheetdb_row_id
        )
    else:
        save_validation_log(
            candidate_id,
            "PAN/DOB",
            "fail",
            "SHEETDB_APPEND_FAILED",
            ""
        )


candidates = [
    {
        "candidate_id": "CAND001",
        "Name": "Ravi Teja",
        "Email": "ravi@example.com",
        "Role": "GenAI Engineer",
        "PAN": "ABCDE1234F",
        "DOB": "15-08-2000"
    },
    {
        "candidate_id": "CAND002",
        "Name": "Sai Kumar",
        "Email": "sai@example.com",
        "Role": "Python Developer",
        "PAN": "ABCDE123",
        "DOB": "12-05-1999"
    },
    {
        "candidate_id": "CAND003",
        "Name": "Priya Sharma",
        "Email": "priya@example.com",
        "Role": "Data Analyst",
        "PAN": "FGHIJ5678K",
        "DOB": "2000-15-08"
    },
    {
        "candidate_id": "CAND004",
        "Name": "Arun Kumar",
        "Email": "arun@example.com",
        "Role": "Java Developer",
        "PAN": "LMNOP4321Q",
        "DOB": "21-03-2001"
    },
    {
        "candidate_id": "CAND005",
        "Name": "Sneha Reddy",
        "Email": "sneha@example.com",
        "Role": "AI Engineer",
        "PAN": "INVALID123",
        "DOB": "10-11-2000"
    },
    {
        "candidate_id": "CAND006",
        "Name": "Rahul Verma",
        "Email": "rahul@example.com",
        "Role": "Backend Developer",
        "PAN": "QRSTU9876V",
        "DOB": "31-02-2000"
    },
    {
        "candidate_id": "CAND007",
        "Name": "Anjali Rao",
        "Email": "anjali@example.com",
        "Role": "ML Engineer",
        "PAN": "WXYZA1234B",
        "DOB": "05-07-2002"
    },
    {
        "candidate_id": "CAND008",
        "Name": "Kiran Kumar",
        "Email": "kiran@example.com",
        "Role": "Software Engineer",
        "PAN": "BADPAN123",
        "DOB": "25-12-1998"
    },
    {
        "candidate_id": "CAND009",
        "Name": "Neha Singh",
        "Email": "neha@example.com",
        "Role": "Cloud Engineer",
        "PAN": "CDEFG2468H",
        "DOB": "1999-20-05"
    },
    {
        "candidate_id": "CAND010",
        "Name": "Vijay Kumar",
        "Email": "vijay@example.com",
        "Role": "GenAI Developer",
        "PAN": "IJKLM1357N",
        "DOB": "18-09-2001"
    }
]

for candidate in candidates:
    print("\nProcessing:", candidate["candidate_id"])
    process_candidate(candidate)