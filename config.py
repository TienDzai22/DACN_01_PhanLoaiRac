import os

# MySQL Configuration (XAMPP)
MYSQL_HOST = 'localhost'
MYSQL_USER = 'root'
MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'Woplaf22.')
MYSQL_DB = 'smart_waste_db'
MYSQL_PORT = 3306

# Flask Configuration
SECRET_KEY = os.environ.get('SECRET_KEY') or 'smart-waste-detection-secret-key-2024'

# Folder Configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'outputs')
STATIC_FOLDER = os.path.join(BASE_DIR, 'static')

# File Upload Configuration
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max file size
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'wmv'}

# Model Configuration
MODEL_PATH = os.path.join(BASE_DIR, 'best.pt')
CONFIDENCE_THRESHOLD = 0.5

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(os.path.join(STATIC_FOLDER, 'uploads'), exist_ok=True)