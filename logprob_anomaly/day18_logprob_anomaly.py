
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

THRESHOLD = -1.0
SUPPORTED_FORMATS = {".wav", ".mp3", ".m4a", ".flac", ".ogg"}

load_dotenv()
api_key = os.getenv("GROQ_API_KEY")


def get_valid_audio_path():
    """Keep asking until a valid audio file path is entered."""
    while True:
        audio_path = input(
            "\nEnter the audio file path (or type 'exit' to quit): "
        ).strip().strip('"')

        if audio_path.lower() == "exit":
            print("Program closed.")
            return None

        if not audio_path:
            print("[ERROR] Path cannot be empty. Please try again.")
            continue

        path = Path(audio_path)

        if not path.exists():
            print("[ERROR] File not found. Enter the correct path.")
            continue

        if not path.is_file():
            print("[ERROR] The path is not a file. Try again.")
            continue

        if path.suffix.lower() not in SUPPORTED_FORMATS:
            print("[ERROR] Unsupported audio format. Use WAV, MP3, M4A, FLAC, or OGG.")
            continue

        return path


def analyze_segments(segments):
    flagged_count = 0
    analyzed_count = 0

    if not segments:
        print("[ERROR] No segment metadata returned by Whisper.")
        return

    for segment in segments:
        start = segment.get("start", 0)
        end = segment.get("end", 0)
        text = segment.get("text", "").strip()
        avg_logprob = segment.get("avg_logprob")

        if avg_logprob is None:
            print(f"[WARNING] Log probability unavailable: {start}s-{end}s")
            continue

        try:
            avg_logprob = float(avg_logprob)
        except (TypeError, ValueError):
            print(f"[WARNING] Invalid log probability: {start}s-{end}s")
            continue

        analyzed_count += 1

        print(f"\nTimestamp: {start}s-{end}s")
        print(f"Text: {text}")
        print(f"Average log probability: {avg_logprob}")

        if avg_logprob < THRESHOLD:
            flagged_count += 1
            print("[ANOMALY] Low-confidence segment detected.")
            print("Action: Review or re-process this audio segment.")
        else:
            print("[OK] Segment is above the configured threshold.")

    print("\n========== ANALYSIS SUMMARY ==========")
    print(f"Threshold: {THRESHOLD}")
    print(f"Segments analyzed: {analyzed_count}")
    print(f"Segments flagged: {flagged_count}")


def main():
    if not api_key:
        print("[ERROR] GROQ_API_KEY is missing from your .env file.")
        return

    client = Groq(api_key=api_key)

    while True:
        audio_path = get_valid_audio_path()

        if audio_path is None:
            break

        try:
            print("\nTranscribing audio. Please wait...")

            with audio_path.open("rb") as audio_file:
                result = client.audio.transcriptions.create(
                    file=audio_file,
                    model="whisper-large-v3-turbo",
                    response_format="verbose_json",
                )

            analyze_segments(result.segments)

        except Exception as error:
            print(f"[ERROR] Transcription failed: {error}")
            print("Please check the audio file and try again.")
            continue

        break


if __name__ == "__main__":
    main()
