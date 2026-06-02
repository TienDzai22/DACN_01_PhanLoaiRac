import sqlite3

DB_NAME = "database.db"


def init_db():

    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS detections (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            class_name TEXT,

            confidence REAL,

            bin_type TEXT,

            recyclable TEXT,

            garbage_level TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()

    conn.close()


def save_detection(
    class_name,
    confidence,
    bin_type,
    recyclable,
    garbage_level
):

    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        INSERT INTO detections (
            class_name,
            confidence,
            bin_type,
            recyclable,
            garbage_level
        )

        VALUES (?, ?, ?, ?, ?)
    """, (
        class_name,
        confidence,
        bin_type,
        recyclable,
        garbage_level
    ))

    conn.commit()

    conn.close()