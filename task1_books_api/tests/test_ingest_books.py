
"""Unit tests for ingest_books.py."""

import sqlite3
from unittest.mock import MagicMock

import pytest
import requests

from ingest_books import (
    display_books,
    fetch_books,
    init_db,
    upsert_books,
)


@pytest.fixture
def db_conn():
    """Create an isolated in-memory database."""
    conn = sqlite3.connect(":memory:")
    init_db(conn)
    yield conn
    conn.close()


def test_fetch_books_parses_and_filters_invalid_records():
    mock_session = MagicMock()
    mock_response = MagicMock()

    mock_response.json.return_value = {
        "docs": [
            {
                "key": "/works/OL1W",
                "title": "  Clean Code  ",
                "author_name": ["Robert C. Martin"],
                "first_publish_year": 2008,
            },
            {
                "key": "/works/OL2W",
                "title": "Multi-Author Book",
                "author_name": ["Author One", "Author Two"],
                "first_publish_year": None,
            },
            {"title": "Orphan Book"},
            {"key": "/works/OL3W", "title": "   "},
        ]
    }

    mock_session.get.return_value = mock_response

    results = fetch_books(mock_session, query="software", limit=10)

    assert len(results) == 2

    assert results[0] == {
        "work_key": "/works/OL1W",
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "year": 2008,
    }

    assert results[1] == {
        "work_key": "/works/OL2W",
        "title": "Multi-Author Book",
        "author": "Author One, Author Two",
        "year": None,
    }


def test_fetch_books_handles_missing_author():
    mock_session = MagicMock()

    mock_session.get.return_value.json.return_value = {
        "docs": [
            {"key": "/works/OL99W", "title": "Mystery Manuscript"}
        ]
    }

    results = fetch_books(mock_session, query="mystery", limit=5)

    assert results[0]["author"] == "Unknown"


def test_fetch_books_propagates_http_errors():
    mock_session = MagicMock()

    mock_session.get.return_value.raise_for_status.side_effect = (
        requests.HTTPError("503 Server Error")
    )

    with pytest.raises(requests.HTTPError):
        fetch_books(mock_session, query="python", limit=5)


def test_upsert_books_inserts_and_updates_without_duplicates(db_conn):
    initial_data = [
        {
            "work_key": "/works/OL1W",
            "title": "Old Title",
            "author": "Jane Doe",
            "year": 2020,
        }
    ]

    upsert_books(db_conn, initial_data)

    updated_data = [
        {
            "work_key": "/works/OL1W",
            "title": "Updated Title",
            "author": "Jane Doe",
            "year": 2021,
        },
        {
            "work_key": "/works/OL2W",
            "title": "Second Book",
            "author": "John Smith",
            "year": 2022,
        },
    ]

    upsert_books(db_conn, updated_data)

    rows = db_conn.execute(
        """
        SELECT work_key, title, publication_year
        FROM books
        ORDER BY work_key
        """
    ).fetchall()

    assert len(rows) == 2
    assert rows[0] == ("/works/OL1W", "Updated Title", 2021)
    assert rows[1] == ("/works/OL2W", "Second Book", 2022)


def test_display_books_outputs_formatted_table(db_conn, capsys):
    upsert_books(
        db_conn,
        [
            {
                "work_key": "/works/OL1W",
                "title": "Timeless Book",
                "author": "Anonymous",
                "year": None,
            }
        ],
    )

    display_books(db_conn)

    captured = capsys.readouterr().out

    assert "Timeless Book" in captured
    assert "N/A" in captured
    assert "Total books in database: 1" in captured
