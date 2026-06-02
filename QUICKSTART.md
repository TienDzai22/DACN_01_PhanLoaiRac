# 🚀 Hướng dẫn chạy nhanh Smart Waste Detection

## ⚡ Cách nhanh nhất để chạy project

### 1️⃣ Bật XAMPP
```
Mở XAMPP Control Panel → Start Apache + MySQL
```

### 2️⃣ Tạo Database
```
Truy cập http://localhost/phpmyadmin
→ New → Tên: smart_waste_db → Create
→ Import → Chọn file database/smart_waste.sql → Go
```

### 3️⃣ Mở Terminal trong VS Code
```bash
# Tạo môi trường ảo
python -m venv venv

# Kích hoạt (Windows)
venv\Scripts\activate

# Nếu lỗi PowerShell thì dùng:
venv\Scripts\activate.bat

# Cài thư viện
pip install -r requirements.txt
```

### 4️⃣ Chạy App
```bash
python app.py
```

### 5️⃣ Mở Browser
```
http://127.0.0.1:5000
```

---

## 🔑 Tài khoản test

| Role  | Email                  | Password |
|-------|------------------------|----------|
| Admin | admin@smartwaste.com   | admin123 |
| User  | user@smartwaste.com    | user123  |

---

## 📂 Files đã tạo

✅ **Backend:**
- app.py (Main application)
- config.py (Configuration)
- utils/db.py (Database)
- utils/auth.py (Authentication)
- utils/detector.py (YOLOv8 detection)

✅ **Database:**
- database/smart_waste.sql

✅ **Frontend:**
- templates/base.html
- templates/index.html
- templates/login.html
- templates/signup.html
- templates/dashboard.html
- templates/detect_image.html
- templates/stream.html
- templates/result.html
- templates/history.html
- templates/profile.html
- templates/admin/admin_dashboard.html
- templates/admin/users.html
- templates/admin/detections.html
- static/css/style.css
- static/js/main.js

✅ **Config:**
- requirements.txt
- README.md

---

## ⚠️ Lưu ý quan trọng

1. **File best.pt** phải nằm trong thư mục gốc
2. **XAMPP** phải chạy cả Apache và MySQL
3. **Database** phải import đúng file SQL
4. **Webcam** cần cho tính năng realtime detection

---

## 🆘 Lỗi thường gặp

| Lỗi | Cách sửa |
|------|----------|
| Module not found | `pip install -r requirements.txt` |
| Model not found | Đảm bảo file best.pt có trong thư mục gốc |
| Database error | Kiểm tra XAMPP đã chạy MySQL chưa |
| Camera error | Kiểm tra webcam, đóng app khác dùng camera |
| PowerShell error | Dùng `activate.bat` thay vì `activate` |

---

## 📞 Hỗ trợ

Xem README.md để biết thêm chi tiết!