import cv2

from utils.detector import GarbageDetector

detector = GarbageDetector("models/best.pt")

camera = cv2.VideoCapture(0)


def generate_frames():

    while True:

        success, frame = camera.read()

        if not success:
            break

        result_frame = detector.detect_frame(frame)

        ret, buffer = cv2.imencode(
            '.jpg',
            result_frame
        )

        frame_bytes = buffer.tobytes()

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            frame_bytes +
            b'\r\n'
        )