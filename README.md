# Smart Waste Detection System

Hệ thống nhận diện và phân loại rác thông minh sử dụng AI. Phiên bản hiện tại dùng EfficientNetB0 để phân loại ảnh rác, kết hợp rule-based waste classification để gợi ý thùng rác, cảnh báo rác nguy hại, feedback và thống kê.

## 🌟 Tính năng

- **Nhận diện ảnh**: Upload ảnh để phát hiện và phân loại rác
- **Camera Realtime**: Phát hiện rác trực tiếp từ webcam
- **Lịch sử phát hiện**: Lưu trữ và xem lại lịch sử các lần phát hiện
- **Quản lý người dùng**: Đăng ký, đăng nhập, phân quyền User/Admin
- **Dashboard Admin**: Quản lý người dùng, lịch sử phát hiện, feedback và biểu đồ thống kê toàn hệ thống
- **Giao diện hiện đại**: Responsive, đẹp mắt với Bootstrap 5

## 🛠️ Công nghệ sử dụng

- **Backend**: Python Flask
- **Database**: MySQL (XAMPP)
- **AI Model**: EfficientNetB0 image classification; có file YOLOv8 phục vụ hướng mở rộng object detection
- **Frontend**: HTML, CSS, JavaScript, Bootstrap 5
- **Authentication**: Flask-Bcrypt (password hashing)
- **Image Processing**: OpenCV, Pillow

## 📋 Yêu cầu hệ thống

- Python 3.8+
- XAMPP (Apache + MySQL)
- Webcam (cho tính năng realtime detection)
- Windows 10/11

## 🚀 Hướng dẫn cài đặt và chạy

### Bước 1: Cài đặt XAMPP

1. Tải và cài đặt XAMPP từ https://www.apachefriends.org/
2. Mở XAMPP Control Panel
3. Start **Apache** và **MySQL**

### Bước 2: Tạo Database

1. Mở trình duyệt, truy cập http://localhost/phpmyadmin
2. Click "New" để tạo database mới
3. Nhập tên database: `smart_waste_db`
4. Click "Create"
5. Click vào database `smart_waste_db`
6. Chọn tab "Import"
7. Click "Choose File" và chọn file `database/smart_waste.sql`
8. Click "Go" để import

### Bước 3: Cài đặt Python Environment

1. Mở VS Code
2. Mở terminal (Ctrl + `)
3. Tạo môi trường ảo:
   ```bash
   python -m venv venv
   ```

4. Kích hoạt môi trường ảo:
   
   **Windows:**
   ```bash
   venv\Scripts\activate
   ```
   
   **Nếu gặp lỗi PowerShell:**
   ```bash
   venv\Scripts\activate.bat
   ```

5. Cài đặt các thư viện:
   ```bash
   pip install -r requirements.txt
   ```

### Bước 4: Chuẩn bị Model

Đảm bảo file `models/EfficientNetB0_best.keras` và `models/classes.txt` nằm đúng vị trí. File YOLO `best.pt` chỉ phục vụ hướng mở rộng nếu cần object detection.

Nếu chưa có model, bạn có thể:
- Sử dụng model YOLOv8 mặc định: `yolov8n.pt`
- Hoặc train model riêng với dataset rác

### Bước 5: Chạy ứng dụng

```bash
# Cách chạy cũ: full mode một port
python app.py

# Cách chạy tách 2 port khuyến nghị khi demo
python app.py          # Smart Waste single port: http://localhost:5000
```

### Bước 6: Truy cập ứng dụng

Mở trình duyệt và truy cập:

- Smart Waste: http://localhost:5000

## 👤 Tài khoản mặc định

**Admin:**
- Email: admin@smartwaste.com
- Password: admin123

**User mẫu:**
- Email: user@smartwaste.com
- Password: user123

## 📁 Cấu trúc thư mục

```
Website/
│── app.py                 # Main Flask application có chế độ user/admin/full
│── config.py              # Configuration file
│── requirements.txt       # Python dependencies
│── app.py                 # Chạy hệ thống 1 port
│── best.pt                # YOLOv8 weights cho hướng mở rộng
│
├── database/
│   └── smart_waste.sql   # Database schema
│
├── static/
│   ├── css/
│   │   └── style.css     # Main stylesheet
│   ├── js/
│   │   └── main.js       # JavaScript functions
│   ├── images/           # Static images
│   └── uploads/          # User uploaded files
│
├── templates/
│   ├── base.html         # Base template
│   ├── index.html        # Home page
│   ├── login.html        # Login page
│   ├── signup.html       # Signup page
│   ├── dashboard.html    # User dashboard
│   ├── detect_image.html # Image detection
│   ├── stream.html       # Webcam realtime
│   ├── result.html       # Detection result
│   ├── history.html      # Detection history
│   ├── profile.html      # User profile
│   └── admin/
│       ├── admin_dashboard.html
│       ├── users.html
│       └── detections.html
│
├── utils/
│   ├── db.py             # Database utilities
│   ├── auth.py           # Authentication utilities
│   └── detector.py       # YOLOv8 detection module
│
├── outputs/              # Detection output files
└── uploads/              # Uploaded files
```

## 🔐 Phân quyền

### User thường:
- Đăng ký/Đăng nhập
- Nhận diện ảnh, webcam
- Xem lịch sử phát hiện của mình
- Xem và chỉnh sửa profile

### Admin:
- Tất cả quyền của User
- Quản lý tất cả người dùng
- Xem tất cả lịch sử phát hiện
- Xóa người dùng và lịch sử
- Dashboard thống kê tổng quan

## 🎯 Cách sử dụng

### 1. Đăng ký tài khoản
- Truy cập trang chủ
- Click "Sign Up"
- Điền thông tin và đăng ký

### 2. Đăng nhập
- Click "Login"
- Nhập email và password
- Click "Sign In"

### 3. Nhận diện ảnh
- Vào Dashboard
- Click "Detect Image"
- Upload ảnh (jpg, jpeg, png)
- Click "Start Detection"
- Xem kết quả

### 4. Camera Realtime

- Vào Dashboard
- Click "Realtime Camera"
- Click "Start Camera"
- Hệ thống sẽ phát hiện rác trực tiếp

### 6. Xem lịch sử
- Vào Dashboard
- Click "View History"
- Xem danh sách các lần phát hiện
- Click "View" để xem chi tiết

## 🐛 Xử lý lỗi

### Lỗi "Module not found"
```bash
pip install -r requirements.txt
```

### Lỗi "Model not found"
Đảm bảo file `best.pt` nằm trong thư mục gốc.

### Lỗi "Database connection failed"
1. Kiểm tra XAMPP đã start MySQL chưa
2. Kiểm tra database `smart_waste_db` đã tồn tại chưa
3. Kiểm tra file `config.py` có đúng cấu hình MySQL không

### Lỗi "Camera not accessible"
1. Kiểm tra webcam có hoạt động không
2. Cho phép trình duyệt truy cập camera
3. Đóng ứng dụng khác đang dùng camera

### Lỗi PowerShell không chạy activate
```cmd
venv\Scripts\activate.bat
```

Hoặc sử dụng Command Prompt thay vì PowerShell.

## 📊 Database Schema

### Bảng users
- id, full_name, email, password, role, avatar, created_at

### Bảng detections
- id, user_id, input_type, original_file, result_file, detected_label, confidence, total_objects, created_at

### Bảng waste_categories
- id, name, description, recycle_guide

### Bảng feedback
- id, user_id, message, created_at

## 🔄 API Endpoints

### Public Routes
- `GET /` - Trang chủ
- `GET /login` - Trang đăng nhập
- `POST /login` - Xử lý đăng nhập
- `GET /signup` - Trang đăng ký
- `POST /signup` - Xử lý đăng ký
- `GET /logout` - Đăng xuất

### User Routes (cần đăng nhập)
- `GET /dashboard` - Dashboard người dùng
- `GET /detect/image` - Form upload ảnh
- `POST /detect/image` - Xử lý nhận diện ảnh
- `GET /detect/video` - Form upload video
- `POST /detect/video` - Xử lý nhận diện video
- `GET /stream` - Camera realtime
- `GET /result/<id>` - Xem kết quả
- `GET /history` - Lịch sử phát hiện
- `GET /profile` - Hồ sơ cá nhân

### Admin Routes (cần quyền admin)
- `GET /admin/dashboard` - Admin dashboard
- `GET /admin/users` - Quản lý users
- `GET /admin/detections` - Tất cả detections
- `POST /admin/users/delete/<id>` - Xóa user
- `POST /admin/detections/delete/<id>` - Xóa detection

## 📝 License

Đây là đồ án tốt nghiệp - Phát triển ứng dụng nhận diện rác thông minh.

## 👥 Tác giả

Smart Waste Detection Team

## 🙏 Cảm ơn

Cảm ơn bạn đã sử dụng hệ thống Smart Waste Detection!