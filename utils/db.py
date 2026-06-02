import pymysql
from config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB, MYSQL_PORT


def get_connection():
    """Get MySQL database connection"""
    return pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        port=MYSQL_PORT,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )


def execute_query(query, params=None, fetch_one=False, fetch_all=False, commit=False):
    """Execute a MySQL query"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            if commit:
                conn.commit()
                return cursor.lastrowid
            if fetch_one:
                return cursor.fetchone()
            if fetch_all:
                return cursor.fetchall()
            return None
    finally:
        conn.close()


def column_exists(cursor, table_name, column_name):
    """Check whether a MySQL table already has a column."""
    cursor.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE %s", (column_name,))
    return cursor.fetchone() is not None


def add_column_if_missing(cursor, table_name, column_name, definition):
    """Add a column safely for existing databases."""
    if not column_exists(cursor, table_name, column_name):
        cursor.execute(f"ALTER TABLE `{table_name}` ADD COLUMN `{column_name}` {definition}")


def init_database():
    """Initialize and migrate database tables if they do not exist."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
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
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            add_column_if_missing(cursor, 'users', 'avatar', 'VARCHAR(255) NULL')
            add_column_if_missing(cursor, 'users', 'phone', 'VARCHAR(30) NULL')
            add_column_if_missing(cursor, 'users', 'address', 'VARCHAR(255) NULL')
            add_column_if_missing(cursor, 'users', 'bio', 'TEXT NULL')
            add_column_if_missing(cursor, 'users', 'green_score', 'INT DEFAULT 0')
            add_column_if_missing(cursor, 'users', 'rank_name', "VARCHAR(100) DEFAULT 'Eco Beginner'")

            cursor.execute("""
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
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            add_column_if_missing(cursor, 'detections', 'waste_type', 'VARCHAR(100) NULL')
            add_column_if_missing(cursor, 'detections', 'waste_bin', 'VARCHAR(150) NULL')
            add_column_if_missing(cursor, 'detections', 'bin_color', 'VARCHAR(50) NULL')
            add_column_if_missing(cursor, 'detections', 'is_recyclable', 'TINYINT(1) DEFAULT 0')
            add_column_if_missing(cursor, 'detections', 'risk_level', 'VARCHAR(50) NULL')
            add_column_if_missing(cursor, 'detections', 'recommendation', 'TEXT NULL')
            add_column_if_missing(cursor, 'detections', 'summary_text', 'TEXT NULL')
            add_column_if_missing(cursor, 'detections', 'detected_items_json', 'LONGTEXT NULL')

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS waste_categories (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    description TEXT NULL,
                    recycle_guide TEXT NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)

            cursor.execute("""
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
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            add_column_if_missing(cursor, 'feedback', 'detection_id', 'INT NULL')
            add_column_if_missing(cursor, 'feedback', 'predicted_label', 'VARCHAR(100) NULL')
            add_column_if_missing(cursor, 'feedback', 'correct_label', 'VARCHAR(100) NULL')
            add_column_if_missing(cursor, 'feedback', 'is_correct', 'TINYINT(1) DEFAULT 1')

            conn.commit()
            print("[INFO] Database tables initialized successfully!")
    except Exception as e:
        print(f"[ERROR] Database initialization failed: {e}")
        conn.rollback()
    finally:
        conn.close()
