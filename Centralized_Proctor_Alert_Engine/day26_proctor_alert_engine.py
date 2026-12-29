
import os
import json
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
from groq import Groq


# ==========================================
# 1. GROQ API CONFIGURATION
# ==========================================

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing. Check your .env file.")

client = Groq(api_key=GROQ_API_KEY)


# ==========================================
# 2. CANDIDATE INFORMATION
# ==========================================

candidate_id = "CAND_001"
session_id = "SESSION_001"

alert_records = []


# ==========================================
# 3. GROQ WHISPER AUDIO PROCESSING
# ==========================================

def transcribe_audio(audio_file_path):

    if not os.path.exists(audio_file_path):
        raise FileNotFoundError(
            f"Audio file not found: {audio_file_path}"
        )

    print("\nSending audio to Groq Whisper...")

    with open(audio_file_path, "rb") as audio_file:

        transcription = client.audio.transcriptions.create(
            file=audio_file,
            model="whisper-large-v3",
            response_format="verbose_json",
            language="en"
        )

    print("Transcription completed!")
    print("Transcript:", transcription.text)

    return transcription


# ==========================================
# 4. WHISPER ALERT DETECTION
# ==========================================

def check_whisper_alert(avg_logprob):

    if avg_logprob is not None and avg_logprob < -1.0:

        return {
            "triggered": True,
            "avg_logprob": avg_logprob,
            "flag_type": "BACKGROUND_WHISPER"
        }

    return {
        "triggered": False,
        "avg_logprob": avg_logprob,
        "flag_type": None
    }


# ==========================================
# 5. OPENCV GAZE ALERT DETECTION
# ==========================================

def check_gaze_alert(duration_seconds, vector_shift):

    if duration_seconds > 2.0:

        return {
            "triggered": True,
            "duration_seconds": duration_seconds,
            "vector_shift": vector_shift
        }

    return {
        "triggered": False,
        "duration_seconds": duration_seconds,
        "vector_shift": vector_shift
    }


# ==========================================
# 6. AZURE PRONUNCIATION ALERT DETECTION
# ==========================================

def check_azure_alert(
    pronunciation_score,
    fluency_score,
    threshold=60
):

    if (
        pronunciation_score < threshold
        or fluency_score < threshold
    ):

        return {
            "triggered": True,
            "pronunciation_score": pronunciation_score,
            "fluency_score": fluency_score
        }

    return {
        "triggered": False,
        "pronunciation_score": pronunciation_score,
        "fluency_score": fluency_score
    }


# ==========================================
# 7. CENTRALIZED PROCTOR ALERT ENGINE
# ==========================================

def generate_proctor_alert(
    whisper_alert,
    gaze_alert,
    azure_alert
):

    start_time = time.perf_counter()

    alerts = {
        "gaze_deviation": gaze_alert,
        "acoustic_anomaly": whisper_alert,
        "pronunciation_anomaly": azure_alert
    }

    triggered_count = sum(
        1 for alert in alerts.values()
        if alert["triggered"]
    )

    if triggered_count >= 2:
        severity = "CRITICAL"

    elif triggered_count == 1:
        severity = "WARNING"

    else:
        severity = "NORMAL"

    latency_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2
    )

    event = {
        "candidate_id": candidate_id,
        "session_id": session_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "alerts": alerts,
        "severity_level": severity,
        "latency_ms": latency_ms
    }

    alert_records.append(event)

    return event


# ==========================================
# 8. SEVERITY LEVEL TESTING
# ==========================================

def test_severity_levels():

    print("\n========== SEVERITY TESTING ==========")

    test_cases = [
        {
            "name": "NORMAL",
            "whisper": False,
            "gaze": False,
            "azure": False
        },
        {
            "name": "WARNING",
            "whisper": True,
            "gaze": False,
            "azure": False
        },
        {
            "name": "CRITICAL",
            "whisper": True,
            "gaze": True,
            "azure": False
        }
    ]

    for test in test_cases:

        whisper = {
            "triggered": test["whisper"]
        }

        gaze = {
            "triggered": test["gaze"]
        }

        azure = {
            "triggered": test["azure"]
        }

        result = generate_proctor_alert(
            whisper,
            gaze,
            azure
        )

        actual = result["severity_level"]

        status = (
            "PASSED"
            if actual == test["name"]
            else "FAILED"
        )

        print(
            f"Test: {test['name']} | "
            f"Actual: {actual} | "
            f"Status: {status}"
        )

    print("\nSeverity testing completed!")


# ==========================================
# 9. MAIN AUDIO PROCESSING
# ==========================================

def main():

    print("===================================")
    print(" DAY 26 - CENTRALIZED PROCTOR ALERT")
    print("===================================")

    audio_path = input(
        "\nEnter audio file path: "
    ).strip().strip('"')

    try:

        # Step 1: Groq Whisper transcription

        transcription = transcribe_audio(audio_path)

        # Step 2: Extract segment log probabilities

        segments = getattr(
            transcription,
            "segments",
            None
        ) or []

        logprob_values = [
            segment.get("avg_logprob")
            for segment in segments
            if segment.get("avg_logprob") is not None
        ]

        avg_logprob = (
            min(logprob_values)
            if logprob_values
            else None
        )

        print("\nWhisper avg_logprob:", avg_logprob)

        whisper_alert = check_whisper_alert(
            avg_logprob
        )

        # Step 3: Sample gaze inputs
        # Actual OpenCV integration will be added later.

        gaze_alert = check_gaze_alert(
            2.4,
            {
                "x": -0.35,
                "y": 0.12
            }
        )

        # Step 4: Sample Azure assessment inputs
        # Actual Azure integration will be added later.

        azure_alert = check_azure_alert(
            pronunciation_score=75,
            fluency_score=55
        )

        # Step 5: Generate centralized alert

        final_alert = generate_proctor_alert(
            whisper_alert,
            gaze_alert,
            azure_alert
        )

        print("\n========== FINAL PROCTOR ALERT ==========")

        print(
            json.dumps(
                final_alert,
                indent=4
            )
        )

        # Step 6: Save alert to JSON

        with open(
            "proctor_alerts.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                alert_records,
                file,
                indent=4
            )

        print("\nAlert saved to proctor_alerts.json")
        print("Day 26 audio processing completed!")

    except Exception as error:

        print("\nError:", error)


# ==========================================
# 10. PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":

    # First test all severity conditions
    test_severity_levels()

    # Then process actual audio
    main()
