import os
import json
import cv2
import uuid
import base64
import numpy as np
from datetime import datetime
from io import BytesIO
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session, flash
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from werkzeug.utils import secure_filename
from PIL import Image
from config import SECRET_KEY, UPLOAD_FOLDER, OUTPUT_FOLDER, MAX_CONTENT_LENGTH
from utils.db import init_database, execute_query
from utils.auth import login_required, admin_required, get_current_user, check_user_exists, create_user, verify_user
from utils.efficientnet_classifier import EfficientNetClassifier
from utils.waste_classifier import classify_waste, summarize_classifications

# Initialize Flask app
app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

CORS(app)
bcrypt = Bcrypt(app)

# ============================================================
# SINGLE PORT CONFIGURATION
# The whole system runs on one Flask port.
# Role-based routing decides whether a logged-in account sees User or Admin pages.
# ============================================================
APP_MODE = 'single'
PORTAL_PORT = int(os.environ.get('PORT', '5000'))
app.config['SESSION_COOKIE_NAME'] = 'smartwaste_session'


@app.context_processor
def inject_app_context():
    """Make simple app metadata available in every template."""
    return {
        'app_mode': APP_MODE,
        'portal_name': 'Smart Waste',
    }


@app.before_request
def single_port_role_guard():
    """Keep one-port navigation clean and role-based.

    - Public pages: index, login, signup, logout and static/media files.
    - Admin routes require role=admin via @admin_required.
    - Admin accounts are redirected away from user-only features.
    - Normal users are redirected away from admin pages.
    """
    endpoint = request.endpoint or ''

    if endpoint.startswith('static') or endpoint in {'uploaded_file', 'output_file'}:
        return None

    public_routes = {'index', 'login', 'signup', 'logout'}
    if endpoint in public_routes:
        return None

    # User is not logged in: decorators will handle most routes, but this keeps behavior consistent.
    if not session.get('user_id'):
        return None

    role = session.get('role')

    if role != 'admin' and (endpoint.startswith('admin_') or endpoint == 'admin_home'):
        flash('Bạn không có quyền truy cập khu vực quản trị.', 'danger')
        return redirect(url_for('dashboard'))

    user_only_routes = {'dashboard', 'detect_image', 'stream', 'video_feed', 'history', 'submit_feedback'}
    if role == 'admin' and endpoint in user_only_routes:
        flash('Tài khoản admin chỉ sử dụng khu vực quản trị hệ thống.', 'warning')
        return redirect(url_for('admin_dashboard'))

    return None

# Initialize database
init_database()

def ensure_default_admin():
    """Create or repair the default admin account every time the app starts.

    This fixes cases where the SQL seed was imported with an old/wrong bcrypt hash,
    or the admin email already existed as a normal user.
    Default login: admin@smartwaste.com / admin123
    """
    admin_email = 'admin@smartwaste.com'
    admin_password = 'admin123'
    admin_name = 'Administrator'
    hashed_password = bcrypt.generate_password_hash(admin_password).decode('utf-8')

    admin = execute_query(
        "SELECT id, password, role FROM users WHERE LOWER(email) = LOWER(%s)",
        (admin_email,),
        fetch_one=True
    )

    if admin:
        password_ok = False
        try:
            password_ok = bcrypt.check_password_hash(admin['password'], admin_password)
        except Exception:
            password_ok = False

        if admin.get('role') != 'admin' or not password_ok:
            execute_query(
                """
                UPDATE users
                SET full_name = %s, password = %s, role = 'admin'
                WHERE id = %s
                """,
                (admin_name, hashed_password, admin['id']),
                commit=True
            )
            print('[INFO] Default admin account repaired successfully.')
    else:
        execute_query(
            """
            INSERT INTO users (full_name, email, password, role)
            VALUES (%s, %s, %s, 'admin')
            """,
            (admin_name, admin_email, hashed_password),
            commit=True
        )
        print('[INFO] Default admin account created successfully.')

ensure_default_admin()

# Load EfficientNetB0 model
print("[INFO] Loading EfficientNetB0 model...")

classifier = EfficientNetClassifier(
    model_path="models/EfficientNetB0_best.keras",
    class_names_path="models/classes.txt"
)

print("[INFO] EfficientNetB0 model loaded successfully!")
WEBCAM_MIN_CONFIDENCE = 40.0
WEBCAM_STABLE_FRAMES = 3
WEBCAM_SAVE_COOLDOWN_SECONDS = 10
# Helper functions
def allowed_file(filename, file_type='image'):
    """Check if file extension is allowed"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    if file_type == 'image':
        return ext in {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
    elif file_type == 'video':
        return ext in {'mp4', 'avi', 'mov', 'mkv', 'wmv'}
    return False

def generate_unique_filename(original_filename):
    """Generate unique filename with timestamp"""
    ext = original_filename.rsplit('.', 1)[1].lower()
    return f"{uuid.uuid4().hex}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"

def build_detected_items(detections):
    """Build detected items with waste classification metadata."""
    detected_items = []
    for det in detections:
        class_name = det.get("class_name", "Unknown")
        classification = classify_waste_from_db(class_name)
        item = {
            "class_name": class_name,
            "confidence": round(float(det.get("confidence", 0)) * 100, 1),
            "bbox": det.get("bbox", []),
            "classification": classification,
            "waste_type": classification.get("type"),
            "bin": classification.get("bin"),
            "bin_color": classification.get("color_vi"),
            "recyclable": classification.get("recyclable", False),
            "recommendation": classification.get("recommendation"),
        }
        detected_items.append(item)
    return detected_items

def build_detection_summary(detected_items):
    """Return database-ready classification summary from detected objects."""
    summary = summarize_classifications(detected_items)
    return {
        "detected_label": summary.get("detected_label"),
        "confidence": summary.get("confidence", 0),
        "total_objects": summary.get("total_objects", 0),
        "waste_type": summary.get("type"),
        "waste_bin": summary.get("bin"),
        "bin_color": summary.get("color_vi"),
        "is_recyclable": 1 if summary.get("recyclable") else 0,
        "risk_level": summary.get("risk_level"),
        "recommendation": summary.get("recommendation"),
        "summary_text": summary.get("summary_text"),
        "detected_items_json": json.dumps(detected_items, ensure_ascii=False),
    }


def classify_waste_from_db(class_name):
    """
    Lấy thông tin phân loại rác từ bảng waste_categories theo class của dataset/model.
    Khi admin sửa thông tin trong bảng waste_categories, kết quả detect sẽ dùng dữ liệu mới.
    Nếu không tìm thấy trong database thì fallback về utils.waste_classifier.classify_waste().
    """
    if not class_name:
        return classify_waste("unknown")

    normalized = str(class_name).strip().lower()

    category = execute_query(
        """
        SELECT *
        FROM waste_categories
        WHERE is_active = 1
          AND (
                LOWER(class_key) = LOWER(%s)
                OR LOWER(name) = LOWER(%s)
          )
        LIMIT 1
        """,
        (normalized, normalized),
        fetch_one=True
    )

    if not category:
        return classify_waste(class_name)

    return {
        "type": category.get("waste_type") or category.get("name") or class_name,
        "bin": category.get("waste_bin") or "Thùng rác còn lại",
        "color_vi": category.get("bin_color") or "Xám",
        "recyclable": bool(category.get("is_recyclable")),
        "risk_level": category.get("risk_level") or "Thấp",
        "recommendation": (
            category.get("recommendation")
            or category.get("recycle_guide")
            or "Hãy phân loại rác đúng quy định."
        ),
        "category_name": category.get("name"),
        "class_key": category.get("class_key"),
    }


def get_garbage_level(count):
    """Get garbage level based on count"""
    if count <= 3:
        return "LOW"
    elif count <= 7:
        return "MEDIUM"
    else:
        return "HIGH"


def get_rank_name(score):
    """Return gamification rank from green score."""
    score = int(score or 0)
    if score >= 500:
        return "Recycling Master"
    if score >= 250:
        return "Eco Hero"
    if score >= 100:
        return "Green Builder"
    return "Eco Beginner"


def calculate_green_points(summary):
    """Calculate points for a detection result."""
    points = 10
    if summary.get('is_recyclable'):
        points += 5
    if summary.get('risk_level') == 'Cao':
        points += 10
    if summary.get('waste_type') == 'Rác hữu cơ':
        points += 5
    return points


def add_green_score(user_id, points):
    """Add green score and update rank for a user."""
    user = execute_query("SELECT green_score FROM users WHERE id = %s", (user_id,), fetch_one=True)
    new_score = int((user or {}).get('green_score') or 0) + int(points or 0)
    new_rank = get_rank_name(new_score)
    execute_query(
        "UPDATE users SET green_score = %s, rank_name = %s WHERE id = %s",
        (new_score, new_rank, user_id),
        commit=True
    )
    return new_score, new_rank


def query_dashboard_charts(where_clause="", params=()):
    """
    Lấy dữ liệu cho dashboard chart.
    Lưu ý: Với PyMySQL, khi dùng params thì ký tự % trong LIKE phải viết thành %%.
    Ví dụ: LIKE '%%plastic%%' thay vì LIKE '%plastic%'.
    """
    suffix = f" WHERE {where_clause}" if where_clause else ""

    # 1. Biểu đồ loại rác
    waste_rows = execute_query(
        f"""
        SELECT 
            CASE
                WHEN waste_type IS NOT NULL AND waste_type != '' THEN waste_type
                WHEN detected_label IS NOT NULL AND detected_label != '' THEN detected_label
                ELSE 'Chưa phân loại'
            END AS label,
            COUNT(*) AS total
        FROM detections
        {suffix}
        GROUP BY 
            CASE
                WHEN waste_type IS NOT NULL AND waste_type != '' THEN waste_type
                WHEN detected_label IS NOT NULL AND detected_label != '' THEN detected_label
                ELSE 'Chưa phân loại'
            END
        ORDER BY total DESC
        LIMIT 8
        """,
        params,
        fetch_all=True
    ) or []

    # 2. Biểu đồ tái chế
    recycle_rows = execute_query(
        f"""
        SELECT 
            CASE
                WHEN is_recyclable = 1 THEN 'Có thể tái chế'
                WHEN is_recyclable = 0 THEN 'Không tái chế'

                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%plastic%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%paper%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%metal%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%glass%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%bottle%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%can%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%cardboard%%' THEN 'Có thể tái chế'

                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%battery%%' THEN 'Không nên tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%pin%%' THEN 'Không nên tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%hazard%%' THEN 'Không nên tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%medical%%' THEN 'Không nên tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%chemical%%' THEN 'Không nên tái chế'

                ELSE 'Chưa xác định'
            END AS label,
            COUNT(*) AS total
        FROM detections
        {suffix}
        GROUP BY 
            CASE
                WHEN is_recyclable = 1 THEN 'Có thể tái chế'
                WHEN is_recyclable = 0 THEN 'Không tái chế'

                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%plastic%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%paper%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%metal%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%glass%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%bottle%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%can%%' THEN 'Có thể tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%cardboard%%' THEN 'Có thể tái chế'

                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%battery%%' THEN 'Không nên tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%pin%%' THEN 'Không nên tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%hazard%%' THEN 'Không nên tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%medical%%' THEN 'Không nên tái chế'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%chemical%%' THEN 'Không nên tái chế'

                ELSE 'Chưa xác định'
            END
        """,
        params,
        fetch_all=True
    ) or []

    # 3. Biểu đồ 7 ngày gần nhất
    daily_rows = execute_query(
        f"""
        SELECT DATE(created_at) AS label, COUNT(*) AS total
        FROM detections
        {suffix}
        GROUP BY DATE(created_at)
        ORDER BY DATE(created_at) DESC
        LIMIT 7
        """,
        params,
        fetch_all=True
    ) or []

    daily_rows = list(reversed(daily_rows))

    # 4. Biểu đồ rủi ro
    risk_rows = execute_query(
        f"""
        SELECT 
            CASE
                WHEN risk_level IS NOT NULL AND risk_level != '' THEN risk_level

                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%battery%%' THEN 'Cao'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%pin%%' THEN 'Cao'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%hazard%%' THEN 'Cao'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%medical%%' THEN 'Cao'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%chemical%%' THEN 'Cao'

                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%glass%%' THEN 'Trung bình'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%metal%%' THEN 'Trung bình'

                ELSE 'Thấp'
            END AS label,
            COUNT(*) AS total
        FROM detections
        {suffix}
        GROUP BY 
            CASE
                WHEN risk_level IS NOT NULL AND risk_level != '' THEN risk_level

                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%battery%%' THEN 'Cao'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%pin%%' THEN 'Cao'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%hazard%%' THEN 'Cao'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%medical%%' THEN 'Cao'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%chemical%%' THEN 'Cao'

                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%glass%%' THEN 'Trung bình'
                WHEN LOWER(COALESCE(waste_type, detected_label, '')) LIKE '%%metal%%' THEN 'Trung bình'

                ELSE 'Thấp'
            END
        """,
        params,
        fetch_all=True
    ) or []

    return {
        "waste_labels": [str(r["label"]) for r in waste_rows],
        "waste_values": [int(r["total"]) for r in waste_rows],

        "recycle_labels": [str(r["label"]) for r in recycle_rows],
        "recycle_values": [int(r["total"]) for r in recycle_rows],

        "daily_labels": [str(r["label"]) for r in daily_rows],
        "daily_values": [int(r["total"]) for r in daily_rows],

        "risk_labels": [str(r["label"]) for r in risk_rows],
        "risk_values": [int(r["total"]) for r in risk_rows],
    }
# ==================== PUBLIC ROUTES ====================

@app.route('/')
def index():
    """Home page with role-based redirect after login."""
    if session.get('user_id'):
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        if not email or not password:
            flash('Please fill in all fields.', 'danger')
            return render_template('login.html')
        
        # Check user with plain password (since we hash on create)
        user = execute_query(
            "SELECT id, full_name, email, password, role FROM users WHERE email = %s",
            (email,),
            fetch_one=True
        )
        
        if user and bcrypt.check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['full_name'] = user['full_name']
            session['email'] = user['email']
            session['role'] = user['role']
            
            flash(f'Welcome back, {user["full_name"]}!', 'success')
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Signup page for normal users."""
    if session.get('user_id'):
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        if not full_name or not email or not password:
            flash('Please fill in all fields.', 'danger')
            return render_template('signup.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('signup.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('signup.html')
        
        if check_user_exists(email):
            flash('Email already registered.', 'danger')
            return render_template('signup.html')
        
        # Create user
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        user_id = create_user(full_name, email, hashed_password)
        
        if user_id:
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Registration failed. Please try again.', 'danger')
    
    return render_template('signup.html')

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# ==================== USER ROUTES ====================

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard"""
    user_id = session['user_id']
    
    # Get statistics
    total_detections = execute_query(
        "SELECT COUNT(*) as count FROM detections WHERE user_id = %s",
        (user_id,),
        fetch_one=True
    )['count']
    
    image_detections = execute_query(
        "SELECT COUNT(*) as count FROM detections WHERE user_id = %s AND input_type = 'image'",
        (user_id,),
        fetch_one=True
    )['count']
    
    webcam_detections = execute_query(
        "SELECT COUNT(*) as count FROM detections WHERE user_id = %s AND input_type = 'webcam'",
        (user_id,),
        fetch_one=True
    )['count']
    
    # Get recent detections
    recent_detections = execute_query(
        "SELECT * FROM detections WHERE user_id = %s ORDER BY created_at DESC LIMIT 5",
        (user_id,),
        fetch_all=True
    )
    
    chart_data = query_dashboard_charts('user_id = %s', (user_id,))
    user = get_current_user()

    return render_template('dashboard.html',
                         total_detections=total_detections,
                         image_detections=image_detections,
                         webcam_detections=webcam_detections,
                         recent_detections=recent_detections,
                         chart_data=chart_data,
                         user=user)

@app.route('/detect/image', methods=['GET', 'POST'])
@login_required
def detect_image():
    """Image detection page"""

    if request.method == 'POST':
        file = request.files.get('image')

        if not file or file.filename == '':
            flash('Please choose an image before detecting.', 'danger')
            return redirect(request.url)

        if not allowed_file(file.filename, 'image'):
            flash('Invalid image format. Allowed: JPG, JPEG, PNG, GIF, BMP, WEBP.', 'danger')
            return redirect(request.url)

        upload_path = None
        output_path = None

        try:
            # Keep the original extension so PIL/OpenCV can read every supported image type correctly.
            safe_original = secure_filename(file.filename)
            filename = generate_unique_filename(safe_original)
            upload_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(upload_path)

            # PIL handles JPG/PNG/WEBP/GIF/BMP more reliably than cv2.imread.
            with Image.open(upload_path) as pil_image:
                pil_image.verify()

            with Image.open(upload_path) as pil_image:
                pil_image = pil_image.convert('RGB')
                image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

            if image is None or image.size == 0:
                raise ValueError('Cannot read the uploaded image.')

            # Classify image with EfficientNetB0
            prediction = classifier.predict(upload_path)

            class_name = prediction["class_name"]
            confidence = prediction["confidence"]

            # Vì EfficientNetB0 là model phân loại ảnh, không vẽ bbox.
            # Ta lưu lại ảnh gốc thành ảnh kết quả.
            output_filename = f"classified_{Path(filename).stem}.jpg"
            output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

            if not cv2.imwrite(output_path, image):
                raise ValueError('Cannot save classification result image.')

            classification = classify_waste_from_db(class_name)

            detected_items = [{
                "class_name": class_name,
                "confidence": round(float(confidence) * 100, 1),
                "bbox": [],
                "classification": classification,
                "waste_type": classification.get("type"),
                "bin": classification.get("bin"),
                "bin_color": classification.get("color_vi"),
                "recyclable": classification.get("recyclable", False),
                "recommendation": classification.get("recommendation"),
            }]

            summary = build_detection_summary(detected_items)

            detection_id = execute_query(
                """
                INSERT INTO detections
                    (user_id, input_type, original_file, result_file, detected_label, confidence, total_objects,
                     waste_type, waste_bin, bin_color, is_recyclable, risk_level, recommendation, summary_text, detected_items_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    session['user_id'],
                    'image',
                    filename,
                    output_filename,
                    summary['detected_label'],
                    summary['confidence'],
                    summary['total_objects'],
                    summary['waste_type'],
                    summary['waste_bin'],
                    summary['bin_color'],
                    summary['is_recyclable'],
                    summary['risk_level'],
                    summary['recommendation'],
                    summary['summary_text'],
                    summary['detected_items_json']
                ),
                commit=True
            )

            points = calculate_green_points(summary)
            add_green_score(session['user_id'], points)

            flash(f'Image detection completed successfully! +{points} Green Score.', 'success')
            return redirect(url_for('result', id=detection_id))

        except Exception as e:
            print(f"[IMAGE_UPLOAD_ERROR] {e}")
            # Remove broken files so the uploads/outputs folders stay clean.
            for path in (upload_path, output_path):
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except OSError:
                        pass

            flash(f'Detection failed: {str(e)}', 'danger')
            return redirect(request.url)

    return render_template('detect_image.html')

@app.route('/stream')
@login_required
def stream():
    """Webcam stream page"""
    return render_template('stream.html')

@app.route('/video_feed', methods=['POST'])
@login_required
def video_feed():
    """
    Realtime camera classification with database saving.

    Logic lưu:
    1. Confidence >= WEBCAM_MIN_CONFIDENCE
    2. Cùng một nhãn xuất hiện liên tiếp >= WEBCAM_STABLE_FRAMES frame
    3. Cùng nhãn đó chưa được lưu trong WEBCAM_SAVE_COOLDOWN_SECONDS giây gần nhất

    Phân loại rác lấy từ bảng waste_categories, nên admin sửa category thì kết quả realtime cũng thay đổi.
    """
    temp_path = None
    original_path = None
    output_path = None

    try:
        data = request.get_json(silent=True)

        if not data or 'image' not in data:
            return jsonify({'error': 'No image data provided'}), 400

        image_data = data.get('image', '')

        if ',' in image_data:
            image_data = image_data.split(',', 1)[1]

        try:
            image_bytes = base64.b64decode(image_data)
        except Exception:
            return jsonify({'error': 'Invalid base64 image data'}), 400

        np_arr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({'error': 'Cannot decode camera frame'}), 400

        unique_id = uuid.uuid4().hex
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        temp_filename = f"temp_webcam_{unique_id}_{timestamp}.jpg"
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)

        if not cv2.imwrite(temp_path, frame):
            return jsonify({'error': 'Cannot save temporary webcam frame'}), 500

        prediction = classifier.predict(temp_path)

        class_name = prediction["class_name"]
        confidence = prediction["confidence"]
        confidence_percent = round(float(confidence) * 100, 1)

        classification = classify_waste_from_db(class_name)

        detected_items = [{
            "class_name": class_name,
            "confidence": confidence_percent,
            "bbox": [],
            "classification": classification,
            "waste_type": classification.get("type"),
            "bin": classification.get("bin"),
            "bin_color": classification.get("color_vi"),
            "recyclable": classification.get("recyclable", False),
            "recommendation": classification.get("recommendation"),
        }]

        summary = build_detection_summary(detected_items)

        detected_label = summary['detected_label']
        now = datetime.now()

        # 1. Confidence thấp thì chỉ hiển thị realtime, không lưu DB.
        if confidence_percent < WEBCAM_MIN_CONFIDENCE:
            session['webcam_candidate_label'] = None
            session['webcam_candidate_count'] = 0

            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
                temp_path = None

            return jsonify({
                'success': True,
                'saved': False,
                'status': 'low_confidence',
                'message': f'Độ tin cậy thấp ({confidence_percent}%). Chưa lưu vào lịch sử.',
                'detected_label': detected_label,
                'confidence': confidence_percent,
                'total_objects': summary['total_objects'],
                'waste_type': summary['waste_type'],
                'waste_bin': summary['waste_bin'],
                'bin_color': summary['bin_color'],
                'is_recyclable': bool(summary['is_recyclable']),
                'risk_level': summary['risk_level'],
                'recommendation': summary['recommendation'],
                'summary_text': summary['summary_text'],
                'detections': detected_items
            })

        # 2. Cần cùng nhãn ổn định nhiều frame liên tiếp mới lưu.
        candidate_label = session.get('webcam_candidate_label')
        candidate_count = int(session.get('webcam_candidate_count') or 0)

        if candidate_label == detected_label:
            candidate_count += 1
        else:
            candidate_label = detected_label
            candidate_count = 1

        session['webcam_candidate_label'] = candidate_label
        session['webcam_candidate_count'] = candidate_count

        if candidate_count < WEBCAM_STABLE_FRAMES:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
                temp_path = None

            return jsonify({
                'success': True,
                'saved': False,
                'status': 'waiting_stable',
                'message': f'Đang xác nhận kết quả: {candidate_count}/{WEBCAM_STABLE_FRAMES} frame.',
                'detected_label': detected_label,
                'confidence': confidence_percent,
                'stable_count': candidate_count,
                'stable_required': WEBCAM_STABLE_FRAMES,
                'total_objects': summary['total_objects'],
                'waste_type': summary['waste_type'],
                'waste_bin': summary['waste_bin'],
                'bin_color': summary['bin_color'],
                'is_recyclable': bool(summary['is_recyclable']),
                'risk_level': summary['risk_level'],
                'recommendation': summary['recommendation'],
                'summary_text': summary['summary_text'],
                'detections': detected_items
            })

        # 3. Cooldown chống lưu trùng cùng nhãn liên tục.
        last_saved_label = session.get('last_webcam_saved_label')
        last_saved_time_str = session.get('last_webcam_saved_time')

        if last_saved_label == detected_label and last_saved_time_str:
            try:
                last_saved_time = datetime.strptime(last_saved_time_str, '%Y-%m-%d %H:%M:%S')
                seconds_diff = (now - last_saved_time).total_seconds()

                if seconds_diff < WEBCAM_SAVE_COOLDOWN_SECONDS:
                    if temp_path and os.path.exists(temp_path):
                        os.remove(temp_path)
                        temp_path = None

                    return jsonify({
                        'success': True,
                        'saved': False,
                        'status': 'cooldown',
                        'message': f'Đã lưu {detected_label} gần đây. Còn {round(WEBCAM_SAVE_COOLDOWN_SECONDS - seconds_diff, 1)} giây để lưu lại.',
                        'detected_label': detected_label,
                        'confidence': confidence_percent,
                        'stable_count': candidate_count,
                        'cooldown_remaining': round(WEBCAM_SAVE_COOLDOWN_SECONDS - seconds_diff, 1),
                        'total_objects': summary['total_objects'],
                        'waste_type': summary['waste_type'],
                        'waste_bin': summary['waste_bin'],
                        'bin_color': summary['bin_color'],
                        'is_recyclable': bool(summary['is_recyclable']),
                        'risk_level': summary['risk_level'],
                        'recommendation': summary['recommendation'],
                        'summary_text': summary['summary_text'],
                        'detections': detected_items
                    })

            except Exception:
                pass

        # 4. Đủ điều kiện thì lưu ảnh gốc, ảnh kết quả và lưu DB.
        original_filename = f"webcam_{unique_id}_{timestamp}.jpg"
        output_filename = f"classified_webcam_{unique_id}_{timestamp}.jpg"

        original_path = os.path.join(app.config['UPLOAD_FOLDER'], original_filename)
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        os.replace(temp_path, original_path)
        temp_path = None

        result_frame = frame.copy()
        label_text = f"{detected_label} {confidence_percent}%"

        cv2.rectangle(result_frame, (10, 10), (520, 80), (0, 180, 80), -1)
        cv2.putText(
            result_frame,
            label_text,
            (25, 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (255, 255, 255),
            2,
            cv2.LINE_AA
        )

        if not cv2.imwrite(output_path, result_frame):
            raise ValueError('Cannot save webcam result image.')

        detection_id = execute_query(
            """
            INSERT INTO detections
                (
                    user_id,
                    input_type,
                    original_file,
                    result_file,
                    detected_label,
                    confidence,
                    total_objects,
                    waste_type,
                    waste_bin,
                    bin_color,
                    is_recyclable,
                    risk_level,
                    recommendation,
                    summary_text,
                    detected_items_json
                )
            VALUES
                (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                session['user_id'],
                'webcam',
                original_filename,
                output_filename,
                detected_label,
                confidence_percent,
                summary['total_objects'],
                summary['waste_type'],
                summary['waste_bin'],
                summary['bin_color'],
                summary['is_recyclable'],
                summary['risk_level'],
                summary['recommendation'],
                summary['summary_text'],
                summary['detected_items_json']
            ),
            commit=True
        )

        points = calculate_green_points(summary)
        add_green_score(session['user_id'], points)

        session['last_webcam_saved_label'] = detected_label
        session['last_webcam_saved_time'] = now.strftime('%Y-%m-%d %H:%M:%S')
        session['webcam_candidate_label'] = None
        session['webcam_candidate_count'] = 0

        return jsonify({
            'success': True,
            'saved': True,
            'status': 'saved',
            'message': f'Đã lưu kết quả {detected_label} vào lịch sử. +{points} Green Score.',
            'detection_id': detection_id,
            'detected_label': detected_label,
            'confidence': confidence_percent,
            'stable_count': candidate_count,
            'total_objects': summary['total_objects'],
            'waste_type': summary['waste_type'],
            'waste_bin': summary['waste_bin'],
            'bin_color': summary['bin_color'],
            'is_recyclable': bool(summary['is_recyclable']),
            'risk_level': summary['risk_level'],
            'recommendation': summary['recommendation'],
            'summary_text': summary['summary_text'],
            'original_file': original_filename,
            'result_file': output_filename,
            'detections': detected_items
        })

    except Exception as e:
        print(f"[WEBCAM_ERROR] {e}")

        for path in (temp_path, original_path, output_path):
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

        return jsonify({'error': str(e)}), 500

@app.route('/result/<int:id>')
@login_required
def result(id):
    if session.get('role') == 'admin':
        detection = execute_query(
            "SELECT * FROM detections WHERE id = %s",
            (id,),
            fetch_one=True
        )
    else:
        detection = execute_query(
            "SELECT * FROM detections WHERE id = %s AND user_id = %s",
            (id, session['user_id']),
            fetch_one=True
        )

    if not detection:
        flash('Detection not found.', 'danger')
        if session.get('role') == 'admin':
            return redirect(url_for('admin_detections'))
        return redirect(url_for('dashboard'))

    detected_items = []
    raw_items = detection.get('detected_items_json') if detection else None
    if raw_items:
        try:
            detected_items = json.loads(raw_items)
        except (TypeError, json.JSONDecodeError):
            detected_items = []

    return render_template('result.html', detection=detection, detected_items=detected_items)

@app.route('/feedback/<int:id>', methods=['POST'])
@login_required
def submit_feedback(id):
    """Save user correction for an AI result."""
    detection = execute_query(
        "SELECT * FROM detections WHERE id = %s AND (user_id = %s OR %s = 'admin')",
        (id, session['user_id'], session.get('role')),
        fetch_one=True
    )
    if not detection:
        flash('Detection not found for feedback.', 'danger')
        return redirect(url_for('dashboard'))

    is_correct = 1 if request.form.get('is_correct') == '1' else 0
    correct_label = request.form.get('correct_label', '').strip() or detection.get('detected_label')
    message = request.form.get('message', '').strip()

    execute_query(
        """
        INSERT INTO feedback (user_id, detection_id, predicted_label, correct_label, is_correct, message)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (session['user_id'], id, detection.get('detected_label'), correct_label, is_correct, message),
        commit=True
    )
    flash('Cảm ơn bạn! Phản hồi đã được lưu để cải thiện mô hình.', 'success')
    return redirect(url_for('result', id=id))


@app.route('/result/<int:id>/pdf')
@login_required
def result_pdf(id):
    """Export a clean PDF report for one detection."""
    if session.get('role') == 'admin':
        detection = execute_query("SELECT * FROM detections WHERE id = %s", (id,), fetch_one=True)
    else:
        detection = execute_query("SELECT * FROM detections WHERE id = %s AND user_id = %s", (id, session['user_id']), fetch_one=True)

    if not detection:
        flash('Detection not found.', 'danger')
        return redirect(url_for('dashboard'))

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        normal = styles['BodyText']
        title = styles['Title']

        story = []
        story.append(Paragraph('SMART WASTE - DETECTION REPORT', title))
        story.append(Spacer(1, 12))
        story.append(Paragraph('Bao cao ket qua nhan dien va phan loai rac thong minh.', normal))
        story.append(Spacer(1, 12))

        output_path = os.path.join(app.config['OUTPUT_FOLDER'], detection.get('result_file') or '')
        if output_path and os.path.exists(output_path) and detection.get('input_type') == 'image':
            try:
                story.append(RLImage(output_path, width=260, height=190))
                story.append(Spacer(1, 12))
            except Exception:
                pass

        data = [
            ['Detection ID', f"#{detection.get('id')}"] ,
            ['Nhan AI', detection.get('detected_label') or 'N/A'],
            ['Do tin cay', f"{detection.get('confidence') or 0}%"],
            ['Loai rac', detection.get('waste_type') or 'Chua xac dinh'],
            ['Thung de xuat', detection.get('waste_bin') or 'Thung rac vo co'],
            ['Mau thung', detection.get('bin_color') or 'Trang/Xam'],
            ['Tai che', 'Co the tai che' if detection.get('is_recyclable') else 'Khong nen tai che'],
            ['Muc rui ro', detection.get('risk_level') or 'Thap'],
            ['Thoi gian', str(detection.get('created_at'))],
        ]
        table = Table(data, colWidths=[150, 330])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#e8f5ef')),
            ('TEXTCOLOR', (0,0), (-1,-1), colors.HexColor('#111827')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#d1d5db')),
            ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
            ('PADDING', (0,0), (-1,-1), 8),
        ]))
        story.append(table)
        story.append(Spacer(1, 12))
        story.append(Paragraph('Khuyen nghi xu ly:', styles['Heading3']))
        story.append(Paragraph(str(detection.get('recommendation') or 'Hay kiem tra lai vat pham truoc khi bo rac.'), normal))
        story.append(Spacer(1, 8))
        story.append(Paragraph(str(detection.get('summary_text') or ''), normal))
        doc.build(story)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name=f'smart_waste_report_{id}.pdf', mimetype='application/pdf')
    except Exception as e:
        print(f"[PDF_ERROR] {e}")
        flash('Không thể xuất PDF. Vui lòng cài reportlab hoặc thử lại.', 'danger')
        return redirect(url_for('result', id=id))

@app.route('/history')
@login_required
def history():
    """View detection history"""
    detections = execute_query(
        "SELECT * FROM detections WHERE user_id = %s ORDER BY created_at DESC",
        (session['user_id'],),
        fetch_all=True
    )
    
    return render_template('history.html', detections=detections)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User/Admin profile page with update information and avatar upload."""
    user_id = session['user_id']

    user = execute_query(
        "SELECT * FROM users WHERE id = %s",
        (user_id,),
        fetch_one=True
    )

    if not user:
        session.clear()
        flash('Account not found. Please login again.', 'danger')
        return redirect(url_for('login'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        bio = request.form.get('bio', '').strip()

        if not full_name or not email:
            flash('Full name and email are required.', 'danger')
            return redirect(url_for('profile'))

        existing_email = execute_query(
            "SELECT id FROM users WHERE email = %s AND id != %s",
            (email, user_id),
            fetch_one=True
        )

        if existing_email:
            flash('This email is already used by another account.', 'danger')
            return redirect(url_for('profile'))

        avatar_filename = user.get('avatar')

        avatar_file = request.files.get('avatar')

        if avatar_file and avatar_file.filename:
            if not allowed_file(avatar_file.filename, 'image'):
                flash('Invalid avatar format. Please upload JPG, PNG, JPEG, WEBP, GIF or BMP.', 'danger')
                return redirect(url_for('profile'))

            safe_name = secure_filename(avatar_file.filename)
            ext = safe_name.rsplit('.', 1)[1].lower()
            avatar_filename = f"avatar_{user_id}_{uuid.uuid4().hex}.{ext}"
            avatar_path = os.path.join(app.config['UPLOAD_FOLDER'], avatar_filename)

            avatar_file.save(avatar_path)

            # Xóa avatar cũ nếu có
            old_avatar = user.get('avatar')
            if old_avatar:
                old_avatar_path = os.path.join(app.config['UPLOAD_FOLDER'], old_avatar)
                if os.path.exists(old_avatar_path):
                    try:
                        os.remove(old_avatar_path)
                    except OSError:
                        pass

        execute_query(
            """
            UPDATE users
            SET full_name = %s,
                email = %s,
                phone = %s,
                address = %s,
                bio = %s,
                avatar = %s
            WHERE id = %s
            """,
            (
                full_name,
                email,
                phone,
                address,
                bio,
                avatar_filename,
                user_id
            ),
            commit=True
        )

        session['full_name'] = full_name
        session['email'] = email

        flash('Profile updated successfully.', 'success')
        return redirect(url_for('profile'))

    total_detections = execute_query(
        "SELECT COUNT(*) as count FROM detections WHERE user_id = %s",
        (user_id,),
        fetch_one=True
    )['count']

    image_detections = execute_query(
        "SELECT COUNT(*) as count FROM detections WHERE user_id = %s AND input_type='image'",
        (user_id,),
        fetch_one=True
    )['count']

    webcam_detections = execute_query(
        "SELECT COUNT(*) as count FROM detections WHERE user_id = %s AND input_type='webcam'",
        (user_id,),
        fetch_one=True
    )['count']

    recent_detections = execute_query(
        "SELECT * FROM detections WHERE user_id = %s ORDER BY created_at DESC LIMIT 5",
        (user_id,),
        fetch_all=True
    )

    return render_template(
        'profile.html',
        user=user,
        total_detections=total_detections,
        image_detections=image_detections,
        webcam_detections=webcam_detections,
        recent_detections=recent_detections
    )
# ==================== ADMIN ROUTES ====================

@app.route('/admin')
@admin_required
def admin_home():
    """Shortcut route for the admin area."""
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Admin dashboard"""
    # Get statistics
    total_users = execute_query("SELECT COUNT(*) as count FROM users", fetch_one=True)['count']
    admin_users = execute_query("SELECT COUNT(*) as count FROM users WHERE role='admin'", fetch_one=True)['count']
    total_detections = execute_query("SELECT COUNT(*) as count FROM detections", fetch_one=True)['count']
    image_detections = execute_query("SELECT COUNT(*) as count FROM detections WHERE input_type='image'", fetch_one=True)['count']
    webcam_detections = execute_query("SELECT COUNT(*) as count FROM detections WHERE input_type='webcam'", fetch_one=True)['count']
    
    feedback_count = execute_query("SELECT COUNT(*) as count FROM feedback", fetch_one=True)['count']
    hazardous_count = execute_query("SELECT COUNT(*) as count FROM detections WHERE risk_level='Cao'", fetch_one=True)['count']
    chart_data = query_dashboard_charts()

    # Get recent users
    recent_users = execute_query("SELECT * FROM users ORDER BY created_at DESC LIMIT 5", fetch_all=True)
    
    # Get recent detections
    recent_detections = execute_query(
        """SELECT d.*, u.full_name 
           FROM detections d 
           JOIN users u ON d.user_id = u.id 
           ORDER BY d.created_at DESC LIMIT 5""",
        fetch_all=True
    )
    
    return render_template('admin/admin_dashboard.html',
                         total_users=total_users,
                         total_detections=total_detections,
                         image_detections=image_detections,
                         webcam_detections=webcam_detections,
                         recent_users=recent_users,
                         recent_detections=recent_detections,
                         admin_users=admin_users,
                         feedback_count=feedback_count,
                         hazardous_count=hazardous_count,
                         chart_data=chart_data)

@app.route('/admin/users')
@admin_required
def admin_users():
    """Admin users management"""
    users = execute_query("SELECT * FROM users ORDER BY created_at DESC", fetch_all=True)
    return render_template('admin/users.html', users=users)

@app.route('/admin/detections')
@admin_required
def admin_detections():
    """Admin detections management"""
    detections = execute_query(
        """SELECT d.*, u.full_name AS user_name 
           FROM detections d 
           JOIN users u ON d.user_id = u.id 
           ORDER BY d.created_at DESC""",
        fetch_all=True
    )
    return render_template('admin/detections.html', detections=detections)

@app.route('/admin/feedback')
@admin_required
def admin_feedback():
    """Admin feedback management."""
    feedbacks = execute_query(
        """SELECT f.*, u.full_name AS user_name, d.result_file, d.input_type, d.confidence
           FROM feedback f
           JOIN users u ON f.user_id = u.id
           LEFT JOIN detections d ON f.detection_id = d.id
           ORDER BY f.created_at DESC""",
        fetch_all=True
    )
    return render_template('admin/feedback.html', feedbacks=feedbacks)


@app.route('/admin/categories')
@admin_required
def admin_categories():
    """Admin waste category management."""
    categories = execute_query(
        """
        SELECT *
        FROM waste_categories
        ORDER BY id ASC
        """,
        fetch_all=True
    )

    return render_template('admin/categories.html', categories=categories)


@app.route('/admin/categories/create', methods=['POST'])
@admin_required
def admin_create_category():
    """Create new waste category."""
    class_key = request.form.get('class_key', '').strip().lower()
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    waste_type = request.form.get('waste_type', '').strip()
    waste_bin = request.form.get('waste_bin', '').strip()
    bin_color = request.form.get('bin_color', '').strip()
    is_recyclable = 1 if request.form.get('is_recyclable') == '1' else 0
    risk_level = request.form.get('risk_level', 'Thấp').strip()
    recycle_guide = request.form.get('recycle_guide', '').strip()
    recommendation = request.form.get('recommendation', '').strip()
    is_active = 1 if request.form.get('is_active') == '1' else 0

    if not class_key or not name:
        flash('Class key and name are required.', 'danger')
        return redirect(url_for('admin_categories'))

    exists = execute_query(
        "SELECT id FROM waste_categories WHERE class_key = %s",
        (class_key,),
        fetch_one=True
    )

    if exists:
        flash('Class key already exists. Please use another class key.', 'danger')
        return redirect(url_for('admin_categories'))

    execute_query(
        """
        INSERT INTO waste_categories
            (
                class_key,
                name,
                description,
                waste_type,
                waste_bin,
                bin_color,
                is_recyclable,
                risk_level,
                recycle_guide,
                recommendation,
                is_active
            )
        VALUES
            (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            class_key,
            name,
            description,
            waste_type,
            waste_bin,
            bin_color,
            is_recyclable,
            risk_level,
            recycle_guide,
            recommendation,
            is_active
        ),
        commit=True
    )

    flash('Waste category created successfully.', 'success')
    return redirect(url_for('admin_categories'))


@app.route('/admin/categories/update/<int:id>', methods=['POST'])
@admin_required
def admin_update_category(id):
    """Update waste category."""
    class_key = request.form.get('class_key', '').strip().lower()
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    waste_type = request.form.get('waste_type', '').strip()
    waste_bin = request.form.get('waste_bin', '').strip()
    bin_color = request.form.get('bin_color', '').strip()
    is_recyclable = 1 if request.form.get('is_recyclable') == '1' else 0
    risk_level = request.form.get('risk_level', 'Thấp').strip()
    recycle_guide = request.form.get('recycle_guide', '').strip()
    recommendation = request.form.get('recommendation', '').strip()
    is_active = 1 if request.form.get('is_active') == '1' else 0

    if not class_key or not name:
        flash('Class key and name are required.', 'danger')
        return redirect(url_for('admin_categories'))

    exists = execute_query(
        "SELECT id FROM waste_categories WHERE class_key = %s AND id != %s",
        (class_key, id),
        fetch_one=True
    )

    if exists:
        flash('Class key already exists. Please use another class key.', 'danger')
        return redirect(url_for('admin_categories'))

    execute_query(
        """
        UPDATE waste_categories
        SET
            class_key = %s,
            name = %s,
            description = %s,
            waste_type = %s,
            waste_bin = %s,
            bin_color = %s,
            is_recyclable = %s,
            risk_level = %s,
            recycle_guide = %s,
            recommendation = %s,
            is_active = %s
        WHERE id = %s
        """,
        (
            class_key,
            name,
            description,
            waste_type,
            waste_bin,
            bin_color,
            is_recyclable,
            risk_level,
            recycle_guide,
            recommendation,
            is_active,
            id
        ),
        commit=True
    )

    flash('Waste category updated successfully.', 'success')
    return redirect(url_for('admin_categories'))


@app.route('/admin/categories/delete/<int:id>', methods=['POST'])
@admin_required
def admin_delete_category(id):
    """Delete waste category."""
    category = execute_query(
        "SELECT id FROM waste_categories WHERE id = %s",
        (id,),
        fetch_one=True
    )

    if not category:
        flash('Waste category not found.', 'danger')
        return redirect(url_for('admin_categories'))

    execute_query(
        "DELETE FROM waste_categories WHERE id = %s",
        (id,),
        commit=True
    )

    flash('Waste category deleted successfully.', 'success')
    return redirect(url_for('admin_categories'))


@app.route('/admin/users/delete/<int:id>', methods=['POST'])
@admin_required
def admin_delete_user(id):
    """Delete user (admin only)"""
    if id == session['user_id']:
        flash('Cannot delete your own account.', 'danger')
        return redirect(url_for('admin_users'))
    
    execute_query("DELETE FROM users WHERE id = %s", (id,), commit=True)
    flash('User deleted successfully.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/detections/delete/<int:id>', methods=['POST'])
@admin_required
def admin_delete_detection(id):
    """Delete detection (admin only)"""
    execute_query("DELETE FROM detections WHERE id = %s", (id,), commit=True)
    flash('Detection deleted successfully.', 'success')
    return redirect(url_for('admin_detections'))

# ==================== STATIC FILES ====================

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files"""
    return send_file(os.path.join(app.config['UPLOAD_FOLDER'], filename))

@app.route('/outputs/<filename>')
def output_file(filename):
    """Serve output files"""
    return send_file(os.path.join(app.config['OUTPUT_FOLDER'], filename))

# ==================== RUN APP ====================

if __name__ == '__main__':
    print(f"[INFO] Starting Smart Waste on http://localhost:{PORTAL_PORT}")
    app.run(host='0.0.0.0', port=PORTAL_PORT, debug=True)