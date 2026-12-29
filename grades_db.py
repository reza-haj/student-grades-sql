import csv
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

    name = (name or "").strip()
    class_name = (class_name or "").strip()
    title = (title or "").strip()

    if not name or not class_name or not title:
        return "invalid"

    score = parse_score(score)

    if score is None or not validate_score(score):
        return "invalid"

    student_id = get_or_create_student(conn, name, class_name)
    subject_id = get_or_create_subject(conn, title)

    return insert_grade(conn, student_id, subject_id, score, overwrite=overwrite)


def import_csv(conn, path, overwrite=False):

    with open(path, "r", encoding="utf-8-sig", newline="") as csvfile:
        count_records = {
            "invalid_rows": [],
            "conflict_rows": [],
        }

        reader = csv.DictReader(csvfile)

        required_columns = ("name", "class_name", "subject", "score")

        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no header.")

        missing_columns = [
            column for column in required_columns if column not in reader.fieldnames
        ]

        if missing_columns:
            raise ValueError(f"Missing columns in CSV: {missing_columns}")

        for row in reader:
            if None in row:
                status = "invalid"
            else:
                name = row["name"]
                class_name = row["class_name"]
                subject = row["subject"]
                score = row["score"]

                status = record_grade(
                    conn, name, class_name, subject, score, overwrite=overwrite
                )

            count_records[status] = count_records.get(status, 0) + 1

            if status == "invalid":
                count_records["invalid_rows"].append(reader.line_num)

            elif status == "conflict":
                count_records["conflict_rows"].append(reader.line_num)

        return count_records


def average_by_student(conn):
    rows = conn.execute("""
        SELECT students.name, AVG(grades.score)
        FROM grades
        JOIN students ON grades.student_id = students.id
        GROUP BY students.id
        ORDER BY AVG(grades.score) DESC
    """).fetchall()

    return rows


def average_by_subject(conn):
    rows = conn.execute("""
        SELECT subjects.title, AVG(grades.score)
        FROM grades
        JOIN subjects ON grades.subject_id = subjects.id
        GROUP BY subjects.id
        ORDER BY AVG(grades.score) DESC
    """).fetchall()

    return rows
