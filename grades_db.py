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


def insert_grade(conn, student_id, subject_id, score, overwrite=False):
    last_score = conn.execute(
        """
        SELECT score FROM grades
        WHERE student_id = ? AND subject_id = ?
    """,
        (student_id, subject_id),
    ).fetchone()
    if last_score:
        last_score = last_score[0]
        if last_score == score:
            return "unchanged"

        elif overwrite == False and last_score != score:
            return "conflict"

    try:
        conn.execute(
            """
            INSERT INTO grades(student_id, subject_id, score)
            VALUES(?, ?, ?)
        """,
            (student_id, subject_id, score),
        )
        return "inserted"

    except sqlite3.IntegrityError as e:
        if e.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK":
            return "invalid"

        elif overwrite == True and e.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
            conn.execute(
                """
                    UPDATE grades
                    SET score = ?
                    WHERE student_id = ? AND subject_id = ?
                """,
                (score, student_id, subject_id),
            )
            return "updated"
        else:
            raise


def parse_score(text):
    try:
        text = str(text).strip()
        text = text.replace("٫", ".").replace(",", ".")
        return float(text)
    except (ValueError, TypeError):
        return None


def validate_score(score):
    return 0 <= score <= 20


def record_grade(conn, name, class_name, title, score, overwrite=False):
    score = parse_score(score)

    if score is None or not validate_score(score):
        return "invalid"

    student_id = get_or_create_student(conn, name, class_name)
    subject_id = get_or_create_subject(conn, title)

    return insert_grade(conn, student_id, subject_id, score, overwrite=overwrite)
