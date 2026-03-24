import sqlite3
from config import DATABASE_PATH


# 🔹 Create database connection
def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# 🔹 Initialize database (create tables)
def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Create resumes table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            extracted_text TEXT,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create evaluations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER,
            selected_domain TEXT,
            semantic_score REAL,
            keyword_score REAL,
            hybrid_score REAL,
            decision TEXT,
            confidence TEXT,
            evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (resume_id) REFERENCES resumes (id)
        )
    """)

    conn.commit()
    conn.close()


# 🔹 Insert Resume
def insert_resume(filename, extracted_text):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO resumes (filename, extracted_text)
        VALUES (?, ?)
    """, (filename, extracted_text))

    resume_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return resume_id


# 🔹 Insert Evaluation
def insert_evaluation(resume_id, selected_domain,
                      semantic_score, keyword_score,
                      hybrid_score, decision, confidence):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO evaluations (
            resume_id,
            selected_domain,
            semantic_score,
            keyword_score,
            hybrid_score,
            decision,
            confidence
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        resume_id,
        selected_domain,
        semantic_score,
        keyword_score,
        hybrid_score,
        decision,
        confidence
    ))

    conn.commit()
    conn.close()