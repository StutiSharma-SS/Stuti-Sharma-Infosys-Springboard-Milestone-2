import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "resume_analyzer.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            candidate_name TEXT,
            skills TEXT,
            education TEXT,
            experience TEXT,
            summary TEXT,
            strengths TEXT,
            weaknesses TEXT,
            missing_skills TEXT,
            suggestions TEXT,
            score INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    conn.commit()
    conn.close()
    print("[DB] Database initialized successfully.")


def create_user(full_name, email, password_hash):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
            (full_name, email, password_hash)
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_user_by_email(email):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None


def get_user_by_id(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None


def save_analysis(user_id, filename, data):
    import json
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO analyses
        (user_id, filename, candidate_name, skills, education, experience,
         summary, strengths, weaknesses, missing_skills, suggestions, score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        filename,
        data.get("name", ""),
        json.dumps(data.get("skills", [])),
        data.get("education", ""),
        data.get("experience", ""),
        data.get("summary", ""),
        json.dumps(data.get("strengths", [])),
        json.dumps(data.get("weaknesses", [])),
        json.dumps(data.get("missing_skills", [])),
        json.dumps(data.get("suggestions", [])),
        int(data.get("score", 0))
    ))
    conn.commit()
    analysis_id = cursor.lastrowid
    conn.close()
    return analysis_id


def get_analysis_by_id(analysis_id):
    import json
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    result = dict(row)
    for field in ["skills", "strengths", "weaknesses", "missing_skills", "suggestions"]:
        try:
            result[field] = json.loads(result[field]) if result[field] else []
        except Exception:
            result[field] = []
    return result


def get_analyses_by_user(user_id):
    import json
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM analyses WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    results = []
    for row in rows:
        item = dict(row)
        for field in ["skills", "strengths", "weaknesses", "missing_skills", "suggestions"]:
            try:
                item[field] = json.loads(item[field]) if item[field] else []
            except Exception:
                item[field] = []
        results.append(item)
    return results
