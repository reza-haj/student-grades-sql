# Student Grades Management

A simple student grades management project built with Python and SQLite.

## Features

- Create and manage students.
- Create and manage subjects.
- Prevent duplicate students in the same class.
- Prevent duplicate subject titles.
- Store student grades in a SQLite database.
- Validate grades between 0 and 20.
- Prevent duplicate grades for the same student and subject.
- Update an existing grade when a new grade is submitted.
- Enforce foreign key constraints.
- Test database functions using `pytest`.

## Database Structure

The database contains three tables:

### students

| Column | Description |
|---|---|
| `id` | Primary key |
| `name` | Student name |
| `class_name` | Student's class |

The combination of `name` and `class_name` must be unique.

### subjects

| Column | Description |
|---|---|
| `id` | Primary key |
| `title` | Subject title |

Subject titles must be unique.

### grades

| Column | Description |
|---|---|
| `id` | Primary key |
| `student_id` | Foreign key referencing students |
| `subject_id` | Foreign key referencing subjects |
| `score` | Student's grade (0–20) |

Each student can have only one grade for each subject.

## Project Structure

```text
student-grades-sql/
│
├── grades_db.py
├── test_grades_db.py
├── README.md
└── .gitignore
```

## Requirements

- Python 3.11+
- pytest

## Installation

Install pytest:

```bash
pip install pytest
```

## Run Tests

```bash
pytest -v
```

## Technologies

- Python
- SQLite
- pytest
- Git

## Notes

- SQLite is used for database storage.
- Foreign key constraints are enabled for each database connection.
- Parameterized SQL queries are used to prevent SQL injection.
- The database schema is created through Python functions.
