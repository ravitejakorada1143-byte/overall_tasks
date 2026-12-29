
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

# Load environment variables from .env
load_dotenv()

# Initialize the Groq client
api_key = os.getenv("GROQ_API_KEY")
client = Groq(api_key=api_key) if api_key else None


def transcribe_audio_sample(audio_file_path):
    """Transcribe an audio file using the Groq Whisper API."""

    audio_path = Path(audio_file_path)

    # Check whether the file exists
    if not audio_path.is_file():
        print("[ERROR] File not found. Please try again.")
        return None

    # Check whether the API key is available
    if client is None:
        print("[ERROR] GROQ_API_KEY is missing from your .env file.")
        return None

    try:
        with audio_path.open("rb") as audio_file:
            print("\n[Processing] Sending audio to Groq Whisper...")

            transcription = client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=audio_file,
                response_format="verbose_json",
            )

        print("\n--- Transcription Text ---")
        print(transcription.text)

        return transcription

    except Exception as error:
        print(f"[ERROR] Transcription failed: {error}")
        return None


if __name__ == "__main__":
    print("Day 17 - Whisper Transcription Pipeline")

    while True:
        audio_path = input(
            "\nEnter the audio file path (or type 'exit' to quit): "
        ).strip().strip('"')

        # Exit the program when requested
        if audio_path.lower() == "exit":
            print("Exiting the program. Goodbye!")
            break

        # Ask again if the file does not exist
        if not Path(audio_path).is_file():
            print(
                "[ERROR] Invalid audio file path. "
                "Please enter the file path again."
            )
            continue

        # Attempt transcription
        result = transcribe_audio_sample(audio_path)

        if result is not None:
            print("\n[SUCCESS] Transcription completed.")
            break

        print("\nPlease try entering the audio file path again.")
