import numpy as np
import tensorflow as tf
from PIL import Image


class EfficientNetClassifier:
    def __init__(self, model_path, class_names_path, image_size=(224, 224)):
        self.model = tf.keras.models.load_model(model_path)
        self.image_size = image_size

        with open(class_names_path, "r", encoding="utf-8") as f:
            self.class_names = [line.strip() for line in f.readlines() if line.strip()]

        print("[INFO] Classes:", self.class_names)

    def preprocess_image(self, image_path):
        image = Image.open(image_path).convert("RGB")
        image = image.resize(self.image_size)

        img_array = np.array(image).astype("float32")

        # QUAN TRỌNG:
        # Model của m cần input 0-1, không phải 0-255
        img_array = img_array / 255.0

        img_array = np.expand_dims(img_array, axis=0)
        return img_array

    def predict(self, image_path):
        img_array = self.preprocess_image(image_path)
        preds = self.model.predict(img_array, verbose=0)[0]

        class_index = int(np.argmax(preds))
        confidence = float(preds[class_index])

        # In ra top 3 để dễ kiểm tra
        top_indices = np.argsort(preds)[::-1][:3]
        print("[PREDICT] Top 3:")
        for idx in top_indices:
            print(f"  {self.class_names[idx]}: {preds[idx] * 100:.2f}%")

        return {
            "class_id": class_index,
            "class_name": self.class_names[class_index],
            "confidence": confidence,
            "probabilities": preds.tolist()
        }