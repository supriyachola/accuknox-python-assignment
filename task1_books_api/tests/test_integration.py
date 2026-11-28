
"""Integration tests for the book ingestion workflow."""

import sqlite3
from unittest.mock import MagicMock

from ingest_books import fetch_books, init_db, upsert_books


def test_fetch_and_store_books_together():
    """Verify API data can be fetched, stored and retrieved from SQLite."""

    # Mock the external API response
    mock_session = MagicMock()
    mock_response = MagicMock()

    mock_response.json.return_value = {
        "docs": [
            {
                "key": "/works/OL100W",
                "title": "Integration Testing with Python",
                "author_name": ["Test Author"],
                "first_publish_year": 2024,
            }
        ]
    }

    mock_session.get.return_value = mock_response

    # Create an isolated database
    conn = sqlite3.connect(":memory:")

    try:
        init_db(conn)

        # Fetch data and store it
        books = fetch_books(mock_session, query="testing", limit=1)
        inserted = upsert_books(conn, books)
        conn.commit()

        # Verify the stored record
        rows = conn.execute(
            "SELECT work_key, title, author, publication_year FROM books"
        ).fetchall()

        assert inserted == 1
        assert len(rows) == 1
        assert rows[0] == (
            "/works/OL100W",
            "Integration Testing with Python",
            "Test Author",
            2024,
        )
    finally:
        conn.close()


def test_repeated_fetch_updates_existing_book():
    """Verify repeated ingestion updates rather than duplicates."""

    conn = sqlite3.connect(":memory:")

    try:
        init_db(conn)

        first_data = [
            {
                "work_key": "/works/OL200W",
                "title": "Original Title",
                "author": "Author One",
                "year": 2020,
            }
        ]

        second_data = [
            {
                "work_key": "/works/OL200W",
                "title": "Updated Title",
                "author": "Author One",
                "year": 2025,
            }
        ]

        upsert_books(conn, first_data)
        upsert_books(conn, second_data)

        conn.commit()

        rows = conn.execute(
            "SELECT title, publication_year FROM books"
        ).fetchall()

        assert len(rows) == 1
        assert rows[0] == ("Updated Title", 2025)
    finally:
        conn.close()
