"""
Image Garbage Detection
Detect garbage in a single image and save result
"""

import cv2
import sys
import argparse
from pathlib import Path
from utils.detector import GarbageDetector


def detect_image(image_path: str, output_dir: str = "outputs", confidence: float = 0.5):
    """
    Detect garbage in an image
    
    Args:
        image_path: Path to input image
        output_dir: Directory to save output
        confidence: Minimum confidence threshold
    """
    print("=" * 50)
    print("  Garbage Detection - Image")
    print("=" * 50)
    
    # Check if image exists
    img_path = Path(image_path)
    if not img_path.exists():
        print(f"[ERROR] Image not found: {image_path}")
        sys.exit(1)
    
    # Initialize detector
    print("[INFO] Initializing detector...")
    try:
        detector = GarbageDetector(model_path="models/best.pt", confidence=confidence)
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        print("[ERROR] Please place your model file at models/best.pt")
        sys.exit(1)
    
    # Read image
    print(f"[INFO] Reading image: {image_path}")
    image = cv2.imread(str(img_path))
    if image is None:
        print(f"[ERROR] Cannot read image: {image_path}")
        sys.exit(1)
    
    print(f"[INFO] Image size: {image.shape[1]}x{image.shape[0]}")
    
    # Run detection
    print("[INFO] Running detection...")
    annotated_image, detections = detector.detect_and_draw(image)
    
    # Print results
    print(f"\n[RESULTS] Found {len(detections)} objects:")
    for i, det in enumerate(detections, 1):
        print(f"  {i}. {det['class_name']} - Confidence: {det['confidence']:.2%}")
    
    # Save output
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    output_file = output_path / f"detected_{img_path.name}"
    cv2.imwrite(str(output_file), annotated_image)
    print(f"\n[INFO] Result saved to: {output_file}")
    
    # Show image
    print("[INFO] Press any key to close window")
    cv2.imshow("Detection Result", annotated_image)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    return detections, str(output_file)


def main():
    parser = argparse.ArgumentParser(description="Garbage Detection on Image")
    parser.add_argument("image", help="Path to input image")
    parser.add_argument("-o", "--output", default="outputs", help="Output directory")
    parser.add_argument("-c", "--confidence", type=float, default=0.5, help="Confidence threshold")
    
    args = parser.parse_args()
    detect_image(args.image, args.output, args.confidence)


if __name__ == "__main__":
    main()