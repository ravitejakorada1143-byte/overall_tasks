import json
import logging
import os
import re
import time

from datetime import datetime, timedelta
from pathlib import Path

import firebase_admin
import requests
import schedule

from dotenv import load_dotenv
from firebase_admin import credentials, firestore


PROJECT_DIR = Path(__file__).resolve().parent

FALLBACK_FILE = PROJECT_DIR / "focus_fallback.jsonl"
LOG_FILE = PROJECT_DIR / "focus_sync.log"

COLLECTION_NAME = "dev_focus_metrics"
ACTIVITYWATCH_URL = "http://localhost:5600/api/0"

load_dotenv(PROJECT_DIR / ".env")

CREDENTIALS_PATH = os.getenv("FIREBASE_CREDENTIALS_PATH")

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


def connect_firebase():
    if not CREDENTIALS_PATH:
        raise ValueError(
            "FIREBASE_CREDENTIALS_PATH is missing from the .env file."
        )

    credentials_file = Path(CREDENTIALS_PATH)

    if not credentials_file.is_absolute():
        credentials_file = PROJECT_DIR / credentials_file

    if not credentials_file.exists():
        raise FileNotFoundError(
            f"Firebase credentials file not found: {credentials_file}"
        )

    if not firebase_admin._apps:
        firebase_credentials = credentials.Certificate(
            str(credentials_file)
        )

        firebase_admin.initialize_app(firebase_credentials)

    return firestore.client()


db = connect_firebase()


def get_buckets():
    response = requests.get(
        f"{ACTIVITYWATCH_URL}/buckets/",
        timeout=15,
    )

    response.raise_for_status()

    return response.json()


def get_events_from_buckets(bucket_ids, start_time, end_time):
    all_events = []

    for bucket_id in bucket_ids:
        response = requests.get(
            f"{ACTIVITYWATCH_URL}/buckets/{bucket_id}/events",
            params={
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
            },
            timeout=30,
        )

        response.raise_for_status()

        events = response.json()

        for event in events:
            event["bucket_id"] = bucket_id
            all_events.append(event)

    return all_events


def get_window_events(start_time, end_time):
    buckets = get_buckets()

    window_bucket_ids = [
        bucket_id
        for bucket_id, bucket in buckets.items()
        if bucket.get("type") == "currentwindow"
    ]

    if not window_bucket_ids:
        logging.warning("No current-window ActivityWatch bucket found.")
        return []

    return get_events_from_buckets(
        window_bucket_ids,
        start_time,
        end_time,
    )


def get_afk_events(start_time, end_time):
    buckets = get_buckets()

    afk_bucket_ids = [
        bucket_id
        for bucket_id, bucket in buckets.items()
        if bucket.get("type") == "afkstatus"
    ]

    if not afk_bucket_ids:
        logging.warning("No AFK ActivityWatch bucket found.")
        return []

    return get_events_from_buckets(
        afk_bucket_ids,
        start_time,
        end_time,
    )


def parse_timestamp(value, timezone):
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone)
        else:
            parsed = parsed.astimezone(timezone)

        return parsed

    except (ValueError, TypeError, AttributeError):
        logging.warning("Invalid timestamp encountered: %s", value)
        return None


def event_interval(event, timezone):
    event_start = parse_timestamp(
        event.get("timestamp"),
        timezone,
    )

    if event_start is None:
        return None

    try:
        duration = float(event.get("duration", 0))
    except (ValueError, TypeError):
        return None

    if duration <= 0:
        return None

    event_end = event_start + timedelta(seconds=duration)

    return event_start, event_end


def merge_intervals(intervals):
    if not intervals:
        return []

    intervals = sorted(intervals, key=lambda item: item[0])

    merged = [list(intervals[0])]

    for interval_start, interval_end in intervals[1:]:
        previous_end = merged[-1][1]

        if interval_start <= previous_end:
            merged[-1][1] = max(
                previous_end,
                interval_end,
            )
        else:
            merged.append([interval_start, interval_end])

    return [
        (interval_start, interval_end)
        for interval_start, interval_end in merged
    ]


def subtract_intervals(base_start, base_end, excluded_intervals):
    remaining = [(base_start, base_end)]

    for excluded_start, excluded_end in excluded_intervals:
        updated = []

        for current_start, current_end in remaining:
            if (
                excluded_end <= current_start
                or excluded_start >= current_end
            ):
                updated.append((current_start, current_end))
                continue

            if current_start < excluded_start:
                updated.append(
                    (current_start, excluded_start)
                )

            if excluded_end < current_end:
                updated.append(
                    (excluded_end, current_end)
                )

        remaining = updated

        if not remaining:
            break

    return remaining


def calculate_hourly_focus(start_time, end_time):
    query_start = start_time - timedelta(minutes=5)

    window_events = get_window_events(
        query_start,
        end_time,
    )

    afk_events = get_afk_events(
        query_start,
        end_time,
    )

    timezone = start_time.tzinfo

    afk_intervals = []

    for event in afk_events:
        interval = event_interval(event, timezone)

        if interval is None:
            continue

        event_start, event_end = interval

        data = event.get("data", {})
        status = str(data.get("status", "")).strip().lower()

        is_afk = status in ("afk", "1", "true")

        if not is_afk:
            continue

        clipped_start = max(event_start, start_time)
        clipped_end = min(event_end, end_time)

        if clipped_start < clipped_end:
            afk_intervals.append(
                (clipped_start, clipped_end)
            )

    merged_afk_intervals = merge_intervals(afk_intervals)

    app_intervals = {}

    for event in window_events:
        interval = event_interval(event, timezone)

        if interval is None:
            continue

        event_start, event_end = interval

        clipped_start = max(event_start, start_time)
        clipped_end = min(event_end, end_time)

        if clipped_start >= clipped_end:
            continue

        data = event.get("data", {})

        app_name = (
            data.get("app")
            or data.get("application")
            or "Unknown"
        )

        app_intervals.setdefault(app_name, []).append(
            (clipped_start, clipped_end)
        )

    focused_seconds_by_app = {}

    for app_name, intervals in app_intervals.items():
        merged_app_intervals = merge_intervals(intervals)

        total_focused_seconds = 0.0

        for app_start, app_end in merged_app_intervals:
            remaining_intervals = subtract_intervals(
                app_start,
                app_end,
                merged_afk_intervals,
            )

            for remaining_start, remaining_end in remaining_intervals:
                total_focused_seconds += (
                    remaining_end - remaining_start
                ).total_seconds()

        if total_focused_seconds > 0:
            focused_seconds_by_app[app_name] = total_focused_seconds

    focused_minutes_by_app = {
        app_name: round(seconds / 60, 2)
        for app_name, seconds in focused_seconds_by_app.items()
        if seconds > 0
    }

    return {
        "focused_minutes_by_application": focused_minutes_by_app,
        "window_events_fetched": len(window_events),
        "afk_events_fetched": len(afk_events),
    }


def save_fallback(record, error_message):
    fallback_record = {
        "record": record,
        "error": str(error_message),
        "saved_at": datetime.now().astimezone().isoformat(),
    }

    try:
        with open(
            FALLBACK_FILE,
            "a",
            encoding="utf-8",
        ) as file:
            file.write(
                json.dumps(fallback_record) + "\n"
            )

        logging.error(
            "Failed Firebase record saved to local fallback file."
        )

    except OSError:
        logging.exception("Could not write the local fallback record.")
        raise


def upload_record(record, max_attempts=5):
    safe_app_name = re.sub(
        r"[/\\]",
        "_",
        record["app"],
    )

    document_id = (
        f"{record['date']}_"
        f"{record['hour']:02d}_"
        f"{safe_app_name}"
    )

    for attempt in range(max_attempts):
        try:
            (
                db.collection(COLLECTION_NAME)
                .document(document_id)
                .set(record)
            )

            logging.info(
                "Uploaded %s: %.2f minutes",
                record["app"],
                record["duration_minutes"],
            )

            print(
                f"Uploaded {record['app']}: "
                f"{record['duration_minutes']} minutes"
            )

            return True

        except Exception as error:
            logging.exception(
                "Firebase upload attempt %s failed.",
                attempt + 1,
            )

            if attempt < max_attempts - 1:
                delay = 2 ** attempt

                print(
                    f"Upload failed. Retrying in {delay} seconds..."
                )

                time.sleep(delay)

            else:
                try:
                    save_fallback(record, error)

                    print(
                        f"Upload failed after {max_attempts} attempts. "
                        "Record saved locally."
                    )

                except OSError:
                    print(
                        "Firebase upload failed, and the local "
                        "fallback file could not be written."
                    )

    return False


def sync_focus_metrics():
    print("\nStarting hourly focus metrics sync...")

    now = datetime.now().astimezone()

    end_time = now.replace(
        minute=0,
        second=0,
        microsecond=0,
    )

    start_time = end_time - timedelta(hours=1)

    try:
        results = calculate_hourly_focus(
            start_time,
            end_time,
        )

        metrics = results["focused_minutes_by_application"]

        if not metrics:
            print("No application focus metrics found for this hour.")

            logging.info(
                "No application focus metrics found for %s to %s.",
                start_time.isoformat(),
                end_time.isoformat(),
            )

            return

        print(
            f"Processing period: {start_time.isoformat()} "
            f"to {end_time.isoformat()}"
        )

        for app_name, duration_minutes in metrics.items():
            record = {
                "date": start_time.date().isoformat(),
                "hour": start_time.hour,
                "app": app_name,
                "duration_minutes": duration_minutes,
                "source_period_start": start_time.isoformat(),
                "source_period_end": end_time.isoformat(),
                "uploaded_at": datetime.now().astimezone().isoformat(),
                "window_events_fetched": results[
                    "window_events_fetched"
                ],
                "afk_events_fetched": results[
                    "afk_events_fetched"
                ],
            }

            upload_record(record)

        print("Hourly focus metrics sync finished.")

    except Exception as error:
        logging.exception("Focus metrics sync failed.")

        print("Focus metrics sync failed:", error)


if __name__ == "__main__":
    print("Day 13 Hourly Focus Metrics Sync")
    print("Connecting to ActivityWatch and Firebase...")

    try:
        sync_focus_metrics()

        schedule.every(1).hour.do(sync_focus_metrics)

        print("\nHourly scheduler is running.")
        print("Keep this terminal open to continue syncing.")
        print("Press Ctrl+C to stop.")

        while True:
            schedule.run_pending()
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nScheduler stopped.")
        logging.info("Scheduler stopped by user.")

    except Exception:
        logging.exception("The scheduler stopped unexpectedly.")
        raise