import sqlite3

import pytest

from grades_db import (
    average_by_student,
    average_by_subject,
    connect,
    create_schema,
    get_or_create_student,
    get_or_create_subject,
    import_csv,
    insert_grade,
    parse_score,
    record_grade,
)


@pytest.fixture
def conn():
    c = connect(":memory:")
    create_schema(c)
    yield c
    c.close()


def test_grade_for_missing_student_is_rejected(conn):
    subject_id = get_or_create_subject(conn, "ریاضی")
    with pytest.raises(sqlite3.IntegrityError) as excinfo:
        insert_grade(conn, 999, subject_id, 15)
    assert excinfo.value.sqlite_errorname == "SQLITE_CONSTRAINT_FOREIGNKEY"


def test_invalid_score_is_not_saved(conn):
    sid = get_or_create_student(conn, "سارا", "نهم")
    sub = get_or_create_subject(conn, "ریاضی")
    insert_grade(conn, sid, sub, 25)
    count = conn.execute("SELECT COUNT(*) FROM grades").fetchone()[0]
    assert count == 0


def test_grade_for_missing_subject_is_rejected(conn):
    student_id = get_or_create_student(conn, "رضا", "نهم")
    with pytest.raises(sqlite3.IntegrityError) as excinfo:
        insert_grade(conn, student_id, 999, 18)
    assert excinfo.value.sqlite_errorname == "SQLITE_CONSTRAINT_FOREIGNKEY"


def test_duplicate_grade_returns_conflict(conn):
    sid = get_or_create_student(conn, "رضا", "نهم")
    sub = get_or_create_subject(conn, "ریاضی")

    insert_grade(conn, sid, sub, 18, overwrite=False)
    status = insert_grade(conn, sid, sub, 17, overwrite=False)
    score = conn.execute(
        "SELECT score FROM grades WHERE student_id = ? AND subject_id = ?", (sid, sub)
    ).fetchone()[0]

    assert score == 18
    assert status == "conflict"


def test_duplicate_grade_returns_updated(conn):
    sid = get_or_create_student(conn, "رضا", "نهم")
    sub = get_or_create_subject(conn, "ریاضی")

    insert_grade(conn, sid, sub, 18, overwrite=True)
    status = insert_grade(conn, sid, sub, 17, overwrite=True)
    score = conn.execute(
        "SELECT score FROM grades WHERE student_id = ? AND subject_id = ?", (sid, sub)
    ).fetchone()[0]

    assert score == 17
    assert status == "updated"


def test_duplicate_grade_returns_unchanged(conn):
    sid = get_or_create_student(conn, "رضا", "نهم")
    sub = get_or_create_subject(conn, "ریاضی")

    insert_grade(conn, sid, sub, 18, overwrite=True)
    status = insert_grade(conn, sid, sub, 18, overwrite=True)
    score = conn.execute(
        "SELECT score FROM grades WHERE student_id = ? AND subject_id = ?", (sid, sub)
    ).fetchone()[0]

    assert score == 18
    assert status == "unchanged"


def test_invalid_grade_returns_invalid(conn):
    sid = get_or_create_student(conn, "رضا", "نهم")
    sub = get_or_create_subject(conn, "ریاضی")
    status = insert_grade(conn, sid, sub, 999, overwrite=True)
    assert status == "invalid"


def test_get_or_create_subject_returns_same_id(conn):
    first_id = get_or_create_subject(conn, "ریاضی")
    second_id = get_or_create_subject(conn, "ریاضی")
    assert first_id == second_id


def test_get_or_create_student_returns_same_id(conn):
    first_id = get_or_create_student(conn, "رضا", "هشتم")
    second_id = get_or_create_student(conn, "رضا", "هشتم")

    assert first_id == second_id


def test_same_name_in_different_classes_gets_different_ids(conn):
    first_id = get_or_create_student(conn, "رضا", "هشتم")
    second_id = get_or_create_student(conn, "رضا", "نهم")

    assert first_id != second_id


def test_record_invalid_student(conn):

    record_grade(conn, "رضا", "هفتم", "ریاضی", 999, overwrite=False)
    student_row = conn.execute("""
        SELECT COUNT(*) FROM students
    """).fetchone()[0]

    subject_row = conn.execute("""
            SELECT COUNT(*) FROM subjects
        """).fetchone()[0]

    assert student_row == 0
    assert subject_row == 0


def test_record_invalid_grade(conn):
    grade = record_grade(conn, "رضا", "هفتم", "ریاضی", "abc", overwrite=False)

    assert grade == "invalid"


def test_parse_persian_decimal():
    assert parse_score("18٫5") == 18.5
    assert parse_score("18,5") == 18.5
    assert parse_score("18.5") == 18.5


def test_import_csv_all_rows_right(conn, tmp_path):
    file = tmp_path / "students.csv"
    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,18\nسارا,هفتم,ریاضی,18\n",
        encoding="utf-8",
    )
    count = import_csv(conn, file)

    assert count == {
        "inserted": 2,
        "invalid_rows": [],
        "conflict_rows": [],
    }


def test_import_csv_duplicate_row(conn, tmp_path):
    file = tmp_path / "students.csv"
    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,18\nسارا,هفتم,ریاضی,18\n",
        encoding="utf-8",
    )
    import_csv(conn, file)
    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,18\nسارا,هفتم,ریاضی,18\n",
        encoding="utf-8",
    )
    count = import_csv(conn, file)

    assert count == {"unchanged": 2, "invalid_rows": [], "conflict_rows": []}


def test_import_csv_invalid_row(conn, tmp_path):
    file = tmp_path / "students.csv"

    file.write_text(
        "name,class_name,subject,score\n ,هشتم,ریاضی,19\nسارا, ,ریاضی,18\n",
        encoding="utf-8-sig",
    )

    count = import_csv(conn, file)

    assert count == {
        "invalid": 2,
        "invalid_rows": [2, 3],
        "conflict_rows": [],
    }


def test_import_csv_overwrite_false(conn, tmp_path):
    file = tmp_path / "students.csv"
    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,18\nسارا,هفتم,ریاضی,18\n",
        encoding="utf-8",
    )
    import_csv(conn, file, overwrite=False)
    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,13\nسارا,هفتم,ریاضی,12\n",
        encoding="utf-8",
    )
    count = import_csv(conn, file, overwrite=False)

    assert count == {
        "conflict": 2,
        "invalid_rows": [],
        "conflict_rows": [2, 3],
    }


def test_import_csv_overwrite_True(conn, tmp_path):
    file = tmp_path / "students.csv"
    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,18\nسارا,هفتم,ریاضی,18\n",
        encoding="utf-8",
    )
    import_csv(conn, file, overwrite=True)
    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,13\nسارا,هفتم,ریاضی,12\n",
        encoding="utf-8",
    )
    count = import_csv(conn, file, overwrite=True)

    assert count == {
        "updated": 2,
        "invalid_rows": [],
        "conflict_rows": [],
    }


def test_extra_row(conn, tmp_path):
    file = tmp_path / "students.csv"
    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,18,5\nسارا,هفتم,ریاضی,18\n",
        encoding="utf-8",
    )

    count = import_csv(conn, file)

    assert count == {
        "inserted": 1,
        "invalid": 1,
        "invalid_rows": [2],
        "conflict_rows": [],
    }


def test_import_csv_duplicate_names_with_whitespace(conn, tmp_path):
    file = tmp_path / "students.csv"
    file.write_text(
        "name,class_name,subject,score\nرضا  ,هفتم,ریاضی,18\n",
        encoding="utf-8",
    )

    import_csv(conn, file)

    file.write_text(
        "name,class_name,subject,score\nرضا,هفتم,ریاضی,18\n",
        encoding="utf-8",
    )

    count = import_csv(conn, file)

    assert count == {
        "unchanged": 1,
        "invalid_rows": [],
        "conflict_rows": [],
    }


def test_average_by_student(conn):
    sid = get_or_create_student(conn, "رضا", "نهم")
    sub1 = get_or_create_subject(conn, "ریاضی")
    sub2 = get_or_create_subject(conn, "علوم")

    insert_grade(conn, sid, sub1, 18)
    insert_grade(conn, sid, sub2, 16)

    assert average_by_student(conn) == [("رضا", 17.0)]


def test_average_by_student_duplicate_name(conn):
    sid1 = get_or_create_student(conn, "رضا", "نهم")
    sid2 = get_or_create_student(conn, "رضا", "دهم")
    sub = get_or_create_subject(conn, "ریاضی")

    insert_grade(conn, sid1, sub, 18)
    insert_grade(conn, sid2, sub, 16)

    assert average_by_student(conn) == [
        ("رضا", 18.0),
        ("رضا", 16.0),
    ]


def test_average_by_subject(conn):

    sid = get_or_create_student(conn, "رضا", "نهم")
    sub1 = get_or_create_subject(conn, "ریاضی")
    sub2 = get_or_create_subject(conn, "علوم")

    insert_grade(conn, sid, sub1, 18)
    insert_grade(conn, sid, sub2, 16)

    assert average_by_subject(conn) == [("ریاضی", 18.0), ("علوم", 16.0)]
