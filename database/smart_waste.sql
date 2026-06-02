-- Smart Waste Detection Database
-- Import this file into phpMyAdmin (XAMPP)

CREATE DATABASE IF NOT EXISTS smart_waste_db;
USE smart_waste_db;

-- Bảng users
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') DEFAULT 'user',
    avatar VARCHAR(255) NULL,
    phone VARCHAR(30) NULL,
    address VARCHAR(255) NULL,
    bio TEXT NULL,
    green_score INT DEFAULT 0,
    rank_name VARCHAR(100) DEFAULT 'Eco Beginner',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Bảng detections
CREATE TABLE IF NOT EXISTS detections (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    input_type ENUM('image', 'video', 'webcam') NOT NULL,
    original_file VARCHAR(255) NOT NULL,
    result_file VARCHAR(255) NOT NULL,
    detected_label VARCHAR(100) NULL,
    confidence FLOAT DEFAULT 0,
    total_objects INT DEFAULT 0,
    waste_type VARCHAR(100) NULL,
    waste_bin VARCHAR(150) NULL,
    bin_color VARCHAR(50) NULL,
    is_recyclable TINYINT(1) DEFAULT 0,
    risk_level VARCHAR(50) NULL,
    recommendation TEXT NULL,
    summary_text TEXT NULL,
    detected_items_json LONGTEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Bảng waste_categories
CREATE TABLE IF NOT EXISTS waste_categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NULL,
    recycle_guide TEXT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Bảng feedback
CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    detection_id INT NULL,
    predicted_label VARCHAR(100) NULL,
    correct_label VARCHAR(100) NULL,
    is_correct TINYINT(1) DEFAULT 1,
    message TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (detection_id) REFERENCES detections(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Insert admin default.
-- The Flask app will automatically repair this account on startup and set password to: admin123
INSERT INTO users (full_name, email, password, role) VALUES
('Administrator', 'admin@smartwaste.com', 'AUTO_REPAIRED_ON_APP_START', 'admin')
ON DUPLICATE KEY UPDATE
    full_name = VALUES(full_name),
    role = 'admin';

-- Insert sample waste categories
INSERT INTO waste_categories (name, description, recycle_guide) VALUES
('Plastic', 'Plastic bottles, containers, bags', 'Rinse and place in recycling bin'),
('Paper', 'Newspapers, cardboard, magazines', 'Keep dry and flatten boxes'),
('Glass', 'Glass bottles and jars', 'Rinse and remove caps'),
('Metal', 'Aluminum cans, tin cans', 'Rinse and crush if possible'),
('Organic', 'Food waste, garden waste', 'Compost or use green bin'),
('Electronic', 'Batteries, cables, devices', 'Take to e-waste collection point');