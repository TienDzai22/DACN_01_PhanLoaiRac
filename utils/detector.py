"""
Core YOLOv8 Detection Module
Handles model loading and inference for garbage detection
"""

import cv2
import numpy as np
from pathlib import Path
from ultralytics import YOLO
import time


class GarbageDetector:
    """Garbage detection using YOLOv8 model"""
    
    # Color palette for different classes
    COLORS = [
        (0, 255, 0),    # Green
        (255, 0, 0),    # Blue
        (0, 0, 255),    # Red
        (255, 255, 0),  # Cyan
        (255, 0, 255),  # Magenta
        (0, 255, 255),  # Yellow
        (128, 0, 255),  # Purple
        (255, 128, 0),  # Orange
    ]
    
    def __init__(self, model_path: str = "best.pt", confidence: float = 0.5):
        """
        Initialize the detector
        
        Args:
            model_path: Path to YOLOv8 model weights
            confidence: Minimum confidence threshold
        """
        self.model_path = Path(model_path)
        self.confidence = confidence
        self.model = None
        self.class_names = []
        self._load_model()
    
    def _load_model(self):
        """Load YOLOv8 model"""
        if not self.model_path.exists():
            raise FileNotFoundError(f"Model not found: {self.model_path}")
        
        print(f"[INFO] Loading model from {self.model_path}...")
        self.model = YOLO(str(self.model_path))
        self.class_names = list(self.model.names.values())
        print(f"[INFO] Model loaded successfully!")
        print(f"[INFO] Classes: {self.class_names}")
    
    def get_color(self, class_id: int) -> tuple:
        """Get color for a specific class"""
        return self.COLORS[class_id % len(self.COLORS)]
    
    def detect(self, image: np.ndarray) -> list:
        """
        Run detection on an image
        
        Args:
            image: Input image (BGR format)
            
        Returns:
            List of detections with bbox, class, confidence
        """
        results = self.model(image, conf=self.confidence, verbose=False)
        detections = []
        
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                    conf = float(box.conf[0].cpu().numpy())
                    cls_id = int(box.cls[0].cpu().numpy())
                    cls_name = self.class_names[cls_id] if cls_id < len(self.class_names) else f"class_{cls_id}"
                    
                    detections.append({
                        "bbox": [int(x1), int(y1), int(x2), int(y2)],
                        "confidence": round(conf, 3),
                        "class_id": cls_id,
                        "class_name": cls_name
                    })
        
        return detections
    
    def draw_detections(self, image: np.ndarray, detections: list) -> np.ndarray:
        """
        Draw bounding boxes and labels on image

        Args:
            image: Input image
            detections: List of detections

        Returns:
            Annotated image
        """
        annotated = image.copy()

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            conf = det["confidence"]
            cls_name = det["class_name"]
            cls_id = det["class_id"]
            color = self.get_color(cls_id)

            # Draw bounding box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)

            # Create label
            label = f"{cls_name}: {conf * 100:.1f}%"

            font_scale = 0.6
            thickness = 2

            (label_w, label_h), baseline = cv2.getTextSize(
                label,
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                thickness
            )

            # Prevent label from going outside image
            label_y1 = max(y1 - label_h - 10, 0)
            label_y2 = max(y1, label_h + 10)
            text_y = max(y1 - 5, label_h + 5)

            cv2.rectangle(
                annotated,
                (x1, label_y1),
                (x1 + label_w + 6, label_y2),
                color,
                -1
            )

            cv2.putText(
                annotated,
                label,
                (x1 + 3, text_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                (255, 255, 255),
                thickness
            )

        return annotated
    
    def detect_and_draw(self, image: np.ndarray) -> tuple:
        """
        Detect objects and draw annotations
        
        Args:
            image: Input image
            
        Returns:
            Tuple of (annotated_image, detections)
        """
        detections = self.detect(image)
        annotated = self.draw_detections(image, detections)
        return annotated, detections

    def detect_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Detect objects on realtime webcam frame

        Args:
            frame: Webcam frame

        Returns:
            Annotated frame
        """

        detections = self.detect(frame)

        annotated_frame = self.draw_detections(
        frame,
        detections
    )

        return annotated_frame

class FPSCounter:
    """FPS counter for real-time detection"""
    
    def __init__(self, avg_frames: int = 30):
        self.avg_frames = avg_frames
        self.frame_times = []
        self.last_time = time.time()
    
    def update(self) -> float:
        """Update and return current FPS"""
        current_time = time.time()
        self.frame_times.append(current_time - self.last_time)
        self.last_time = current_time
        
        if len(self.frame_times) > self.avg_frames:
            self.frame_times.pop(0)
        
        avg_time = sum(self.frame_times) / len(self.frame_times)
        fps = 1.0 / avg_time if avg_time > 0 else 0
        return fps
    
    def reset(self):
        """Reset the FPS counter"""
        self.frame_times = []
        self.last_time = time.time()

    