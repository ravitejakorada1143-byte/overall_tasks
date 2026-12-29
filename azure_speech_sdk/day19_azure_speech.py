
import os
import json
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
from groq import Groq


SUPPORTED_FORMATS = {
    ".m4a", ".mp3", ".wav", ".flac",
    ".mp4", ".mpeg", ".mpga", ".ogg", ".webm"
}

OUTPUT_FILE = Path("day19_output.json")


def initialize_groq():
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing from .env")

    return Groq(api_key=api_key)


def get_valid_audio_path():
    while True:
        audio_path = input(
            "\nEnter audio file path (or type 'exit' to quit): "
        ).strip().strip('"')

        if audio_path.lower() == "exit":
            return None

        if not audio_path:
            print("Error: Path cannot be empty. Try again.")
            continue

        path = Path(audio_path)

        if not path.is_file():
            print("Error: File not found. Please try again.")
            continue

        if path.suffix.lower() not in SUPPORTED_FORMATS:
            print("Error: Unsupported audio format. Try again.")
            continue

        return path


def transcribe_audio(client, audio_path):
    with audio_path.open("rb") as audio_file:
        result = client.audio.transcriptions.create(
            file=(audio_path.name, audio_file.read()),
            model="whisper-large-v3-turbo",
            response_format="json"
        )

    return result.text


def save_json(audio_path, transcript):
    data = {
        "task": "Day 19 - Groq Speech Processing",
        "status": "success",
        "audio_file": audio_path.name,
        "model": "whisper-large-v3-turbo",
        "transcription": transcript,
        "processed_at": datetime.now(timezone.utc).isoformat()
    }

    OUTPUT_FILE.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"\nJSON output saved to: {OUTPUT_FILE.resolve()}")


def main():
    try:
        client = initialize_groq()
        print("Groq client initialized successfully.")

        while True:
            audio_path = get_valid_audio_path()

            if audio_path is None:
                print("Program closed.")
                return

            try:
                print("\nProcessing audio...")
                transcript = transcribe_audio(client, audio_path)

                print("\n--- Transcription Result ---")
                print(transcript)

                save_json(audio_path, transcript)
                break

            except Exception as error:
                print(f"Processing failed: {error}")
                print("Please try again with an audio file.")

    except ValueError as error:
        print(f"Configuration error: {error}")

    except Exception as error:
        print(f"Initialization failed: {error}")


if __name__ == "__main__":
    main()
