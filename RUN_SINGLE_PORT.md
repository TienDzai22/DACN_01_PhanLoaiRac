# Smart Waste - Chạy 1 port

Hệ thống đã được đưa về 1 port duy nhất.

## Cách chạy

```bash
python app.py
```

Mở trình duyệt:

```text
http://localhost:5000
```

## Luồng đăng nhập

- Tài khoản user thường → tự động vào `/dashboard`
- Tài khoản admin → tự động vào `/admin/dashboard`

## Tài khoản admin demo

```text
Email: admin@smartwaste.com
Password: admin123
```

## Luồng User

```text
Login → Dashboard → Detect Image / Realtime Camera → Result → Feedback / PDF → History / Profile
```

## Luồng Admin

```text
Login → Admin Dashboard → Manage Users → Manage Detections → Review Feedback
```
