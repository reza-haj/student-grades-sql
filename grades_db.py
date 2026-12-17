import sqlite3


def connect(path):
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students(
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            UNIQUE(name, class_name)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS subjects(
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL UNIQUE
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS grades(
            id INTEGER PRIMARY KEY,
            student_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL,
            score REAL NOT NULL CHECK(score >= 0 AND score <= 20),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (subject_id) REFERENCES subjects(id),
            UNIQUE(student_id, subject_id)
        )
    """)


def get_or_create_student(conn, name, class_name):

    row = conn.execute(
        """
        SELECT id FROM students
        WHERE name = ? AND class_name = ?
    """,
        (name, class_name),
    ).fetchone()

    if row:
        return row[0]

    cursor = conn.execute(
        """
        INSERT INTO students(name, class_name)
        VALUES(?, ?)
    """,
        (name, class_name),
    )

    return cursor.lastrowid


def get_or_create_subject(conn, title):

    row = conn.execute(
        """
        SELECT id FROM subjects
        WHERE title = ?
    """,
        (title,),
    ).fetchone()

    if row:
        return row[0]

    cursor = conn.execute(
        """
        INSERT INTO subjects(title)
        VALUES(?)
    """,
        (title,),
    )

    return cursor.lastrowid


def insert_grade(conn, student_id, subject_id, score):

    try:
        conn.execute(
            """
            INSERT INTO grades(student_id, subject_id, score)
            VALUES(?, ?, ?)
        """,
            (student_id, subject_id, score),
        )

    except sqlite3.IntegrityError as e:
        if e.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK":
            print(f"نمره نامعتبر: {score}")

        elif e.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
            print("این نمره قبلاً ثبت شده؛ در حال به‌روزرسانی...")

            conn.execute(
                """
                UPDATE grades
                SET score = ?
                WHERE student_id = ? AND subject_id = ?
            """,
                (score, student_id, subject_id),
            )

        else:
            raise
