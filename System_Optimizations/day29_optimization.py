
import cv2
import pyaudio
import threading
import time
import wave
import os
import queue

# Configuration
WIDTH = 640
HEIGHT = 480
AUDIO_RATE = 16000
CHUNK = 512
DURATION = 30
VIDEO_FPS = 20

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

stop_event = threading.Event()
video_ready = threading.Event()

video_queue = queue.Queue(maxsize=20)

video_frames = 0
written_frames = 0
dropped_frames = 0
video_errors = 0
audio_chunks = 0
audio_read_times = []

video_info = {}
error_messages = []


def capture_video():
    global video_frames, dropped_frames, video_errors

    camera = None

    try:
        # Windows DirectShow camera backend
        camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

        if not camera.isOpened():
            raise RuntimeError("Webcam could not be opened")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

        camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        actual_width = int(camera.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(camera.get(cv2.CAP_PROP_FRAME_HEIGHT))

        video_info["width"] = actual_width
        video_info["height"] = actual_height

        print("Video resolution:", actual_width, "x", actual_height)

        video_ready.set()

        while not stop_event.is_set():
            success, frame = camera.read()

            if not success:
                video_errors += 1
                time.sleep(0.01)
                continue

            video_frames += 1

            # Keep only recent frames if writer is slower
            if video_queue.full():
                try:
                    video_queue.get_nowait()
                    dropped_frames += 1
                except queue.Empty:
                    pass

            try:
                video_queue.put_nowait(frame)
            except queue.Full:
                dropped_frames += 1

    except Exception as error:
        error_messages.append("Video capture: " + str(error))
        stop_event.set()
        video_ready.set()

    finally:
        if camera is not None:
            camera.release()


def write_video():
    global written_frames

    writer = None

    try:
        video_ready.wait()

        if "width" not in video_info:
            return

        width = video_info["width"]
        height = video_info["height"]

        fourcc = cv2.VideoWriter_fourcc(*"XVID")

        writer = cv2.VideoWriter(
            os.path.join(OUTPUT_DIR, "optimized_video.avi"),
            fourcc,
            VIDEO_FPS,
            (width, height)
        )

        if not writer.isOpened():
            raise RuntimeError("Video writer could not be opened")

        while not stop_event.is_set() or not video_queue.empty():

            try:
                frame = video_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            writer.write(frame)
            written_frames += 1

    except Exception as error:
        error_messages.append("Video writing: " + str(error))

    finally:
        if writer is not None:
            writer.release()


def capture_audio():
    global audio_chunks

    audio = pyaudio.PyAudio()
    stream = None

    try:
        stream = audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=AUDIO_RATE,
            input=True,
            frames_per_buffer=CHUNK
        )

        with wave.open(
            os.path.join(OUTPUT_DIR, "optimized_audio.wav"),
            "wb"
        ) as audio_file:

            audio_file.setnchannels(1)
            audio_file.setsampwidth(
                audio.get_sample_size(pyaudio.paInt16)
            )
            audio_file.setframerate(AUDIO_RATE)

            while not stop_event.is_set():

                start = time.perf_counter()

                data = stream.read(
                    CHUNK,
                    exception_on_overflow=False
                )

                read_time = (
                    time.perf_counter() - start
                ) * 1000

                audio_read_times.append(read_time)

                audio_file.writeframesraw(data)
                audio_chunks += 1

    except Exception as error:
        error_messages.append("Audio capture: " + str(error))

    finally:
        if stream is not None:
            stream.stop_stream()
            stream.close()

        audio.terminate()


# Create separate threads
video_capture_thread = threading.Thread(
    target=capture_video,
    name="VideoCapture"
)

video_writer_thread = threading.Thread(
    target=write_video,
    name="VideoWriter"
)

audio_thread = threading.Thread(
    target=capture_audio,
    name="AudioCapture"
)

print("Starting Day 29 optimized capture...")

start_time = time.perf_counter()

video_writer_thread.start()
video_capture_thread.start()
audio_thread.start()

try:
    deadline = start_time + DURATION

    while time.perf_counter() < deadline:
        if stop_event.wait(
            min(0.1, max(0, deadline - time.perf_counter()))
        ):
            break

finally:
    stop_event.set()

    video_capture_thread.join()
    audio_thread.join()

    # Allow writer to save remaining queued frames
    video_writer_thread.join()

elapsed = time.perf_counter() - start_time

average_fps = video_frames / elapsed if elapsed else 0

average_audio_read = (
    sum(audio_read_times) / len(audio_read_times)
    if audio_read_times else 0
)

maximum_audio_read = (
    max(audio_read_times)
    if audio_read_times else 0
)

print("\n--- DAY 29 OPTIMIZATION RESULTS ---")
print("Captured video frames:", video_frames)
print("Written video frames:", written_frames)
print("Dropped video frames:", dropped_frames)
print("Video read errors:", video_errors)
print("Elapsed time:", round(elapsed, 2), "seconds")
print("Average capture FPS:", round(average_fps, 2))
print("Audio chunks:", audio_chunks)
print("Average audio read time:", round(average_audio_read, 2), "ms")
print("Maximum audio read time:", round(maximum_audio_read, 2), "ms")
print("Audio buffer duration:", round(CHUNK / AUDIO_RATE * 1000, 2), "ms")

if error_messages:
    print("\n--- ERRORS ---")
    for message in error_messages:
        print(message)

print("\nOutput folder:", OUTPUT_DIR)
print("Day 29 test completed.")
