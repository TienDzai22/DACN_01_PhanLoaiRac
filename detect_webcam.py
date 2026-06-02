"""
Real-time Webcam Garbage Detection
Press Q to exit
"""

import os
import cv2
import sys
from utils.detector import GarbageDetector, FPSCounter


def main():
    print("=" * 50)
    print("  Garbage Detection - Webcam Real-time")
    print("=" * 50)
    print("[INFO] Initializing detector...")

    # Get absolute model path
    base_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(base_dir, "models", "best.pt")

    if not os.path.exists(model_path):
        print(f"[ERROR] Model not found: {model_path}")
        print("[ERROR] Please place your model file at models/best.pt")
        sys.exit(1)

    # Initialize detector
    try:
        detector = GarbageDetector(model_path=model_path, confidence=0.5)
    except Exception as e:
        print(f"[ERROR] Cannot load detector: {e}")
        sys.exit(1)

    # Initialize FPS counter
    fps_counter = FPSCounter(avg_frames=30)

    # Open webcam
    print("[INFO] Opening webcam...")
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("[ERROR] Cannot open webcam")
        print("[TIP] Try changing cv2.VideoCapture(0) to cv2.VideoCapture(1)")
        sys.exit(1)

    # Set webcam resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    print(f"[INFO] Webcam resolution: {actual_width}x{actual_height}")
    print("[INFO] Press 'Q' to exit")
    print("=" * 50)

    window_name = "Garbage Detection - Press Q to exit"

    try:
        while True:
            ret, frame = cap.read()

            if not ret or frame is None:
                print("[WARNING] Failed to read frame")
                break

            # Run detection
            annotated_frame, detections = detector.detect_and_draw(frame)

            # Calculate FPS
            fps = fps_counter.update()

            # Draw FPS
            cv2.putText(
                annotated_frame,
                f"FPS: {fps:.1f}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            # Draw detection count
            cv2.putText(
                annotated_frame,
                f"Objects: {len(detections)}",
                (10, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            # Show frame
            cv2.imshow(window_name, annotated_frame)

            # Exit with Q
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == ord('Q'):
                print("\n[INFO] Exiting...")
                break

    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user")

    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("[INFO] Cleanup complete")


if __name__ == "__main__":
    main()