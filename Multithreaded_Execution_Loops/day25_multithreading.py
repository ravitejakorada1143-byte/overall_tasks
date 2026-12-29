
import cv2
import pyaudio
import threading
import time

stop_event = threading.Event()



def webcam_task():
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Error: Unable to access webcam")
        stop_event.set()
        return

    print("Webcam thread started")

    try:
        while not stop_event.is_set():
            success, frame = camera.read()

            if not success:
                print("Unable to capture webcam frame")
                break

            cv2.imshow("Day 25 - Webcam", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                stop_event.set()
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()
        print("Webcam thread stopped")



def microphone_task():
    audio = pyaudio.PyAudio()
    stream = None

    try:
        stream = audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=16000,
            input=True,
            frames_per_buffer=1024
        )

        print("Microphone thread started")

        chunk_count = 0

        while not stop_event.is_set():
            audio_data = stream.read(
                1024,
                exception_on_overflow=False
            )

            chunk_count += 1

            if chunk_count % 10 == 0:
                print("Audio chunks captured:", chunk_count)

    except Exception as error:
        print("Microphone error:", error)

    finally:
        if stream is not None:
            stream.stop_stream()
            stream.close()

        audio.terminate()
        print("Microphone thread stopped")



webcam_thread = threading.Thread(target=webcam_task)
microphone_thread = threading.Thread(target=microphone_task)

webcam_thread.start()
microphone_thread.start()

print("Both threads are running")

webcam_thread.join()
microphone_thread.join()

print("Day 25 execution completed")
