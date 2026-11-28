
"""Unit and integration tests for import_csv.py."""

import csv
import sqlite3
from pathlib import Path

import pytest

from import_csv import (
    count_users,
    init_db,
    read_and_validate_csv,
    upsert_users,
)


# ---------------------------------------------------------
# 1. CSV Reading, Validation and Duplicate Tests
# ---------------------------------------------------------

def test_read_csv_validates_and_removes_duplicate_emails(tmp_path):
    csv_file = tmp_path / "users.csv"

    csv_file.write_text(
        "name,email\n"
        "Alice,alice@gmail.com\n"
        "Bob,bob@gmail.com\n"
        "Alice Duplicate,ALICE@gmail.com\n"
        ",missingname@gmail.com\n"
        "Charlie,invalid-email\n",
        encoding="utf-8",
    )

    users, skipped = read_and_validate_csv(csv_file)

    assert len(users) == 2
    assert users[0] == {
        "name": "Alice",
        "email": "alice@gmail.com",
    }
    assert users[1] == {
        "name": "Bob",
        "email": "bob@gmail.com",
    }
    assert skipped == 3


def test_read_csv_supports_excel_bom_and_normalized_headers(tmp_path):
    csv_file = tmp_path / "users_bom.csv"

    csv_file.write_text(
        " Name , EMAIL \n"
        "Priya,PRIYA@GMAIL.COM\n",
        encoding="utf-8-sig",
    )

    users, skipped = read_and_validate_csv(csv_file)

    assert len(users) == 1
    assert users[0]["name"] == "Priya"
    assert users[0]["email"] == "priya@gmail.com"
    assert skipped == 0


def test_read_csv_raises_for_missing_columns(tmp_path):
    csv_file = tmp_path / "invalid.csv"

    csv_file.write_text(
        "name,phone\n"
        "Aarav,9876543210\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="needs 'name' and 'email'"):
        read_and_validate_csv(csv_file)


def test_read_csv_raises_when_no_valid_users_exist(tmp_path):
    csv_file = tmp_path / "empty_users.csv"

    csv_file.write_text(
        "name,email\n"
        ",missing@gmail.com\n"
        "Aarav,invalid-email\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="No valid user records"):
        read_and_validate_csv(csv_file)


def test_read_csv_raises_when_file_does_not_exist(tmp_path):
    csv_file = tmp_path / "missing.csv"

    with pytest.raises(FileNotFoundError):
        read_and_validate_csv(csv_file)


# ---------------------------------------------------------
# 2. Database Initialization and UPSERT Tests
# ---------------------------------------------------------

def test_init_db_creates_users_table(tmp_path):
    db_file = tmp_path / "test.db"

    with sqlite3.connect(db_file) as conn:
        init_db(conn)

        result = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name = 'users'
            """
        ).fetchone()

    assert result is not None
    assert result[0] == "users"


def test_upsert_inserts_updates_and_ignores_unchanged_users(tmp_path):
    db_file = tmp_path / "test.db"

    users = [
        {"name": "Aarav", "email": "aarav@gmail.com"},
        {"name": "Priya", "email": "priya@gmail.com"},
    ]

    with sqlite3.connect(db_file) as conn:
        init_db(conn)

        # First import: two new users.
        inserted_changes = upsert_users(conn, users)

        assert inserted_changes == 2
        assert count_users(conn) == 2

        # Second import: update Aarav's name.
        updated_users = [
            {"name": "Aarav Sharma", "email": "aarav@gmail.com"},
            {"name": "Priya", "email": "priya@gmail.com"},
        ]

        update_changes = upsert_users(conn, updated_users)

        assert update_changes == 1
        assert count_users(conn) == 2

        # Third import: no changes.
        unchanged_changes = upsert_users(conn, updated_users)

        assert unchanged_changes == 0
        assert count_users(conn) == 2

        result = conn.execute(
            "SELECT name FROM users WHERE email = ?",
            ("aarav@gmail.com",),
        ).fetchone()

        assert result[0] == "Aarav Sharma"


# ---------------------------------------------------------
# 3. Database Persistence Test
# ---------------------------------------------------------

def test_database_persists_records_after_reconnecting(tmp_path):
    db_file = tmp_path / "persistent.db"

    users = [
        {"name": "Meera", "email": "meera@gmail.com"},
        {"name": "Rahul", "email": "rahul@gmail.com"},
    ]

    with sqlite3.connect(db_file) as conn:
        init_db(conn)
        upsert_users(conn, users)

    # Open a new connection to verify persistence.
    with sqlite3.connect(db_file) as conn:
        assert count_users(conn) == 2

        rows = conn.execute(
            "SELECT name, email FROM users ORDER BY email"
        ).fetchall()

    assert rows == [
        ("Meera", "meera@gmail.com"),
        ("Rahul", "rahul@gmail.com"),
    ]


# ---------------------------------------------------------
# 4. End-to-End CLI Integration Test
# ---------------------------------------------------------

def test_main_imports_csv_into_database(
    tmp_path,
    monkeypatch,
    capsys,
):
    csv_file = tmp_path / "users.csv"
    db_file = tmp_path / "users.db"

    with csv_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["name", "email"])
        writer.writeheader()
        writer.writerows([
            {"name": "Ananya", "email": "ananya@gmail.com"},
            {"name": "Vikram", "email": "vikram@gmail.com"},
        ])

    monkeypatch.setattr(
        "sys.argv",
        [
            "import_csv.py",
            "--csv",
            str(csv_file),
            "--db",
            str(db_file),
        ],
    )

    from import_csv import main

    exit_code = main()

    assert exit_code == 0
    assert db_file.exists()

    output = capsys.readouterr().out

    assert "Inserted" in output
    assert "Total users in database: 2" in output

    with sqlite3.connect(db_file) as conn:
        assert count_users(conn) == 2
