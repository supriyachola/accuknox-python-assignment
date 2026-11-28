"""Fetch books from the Open Library REST API, store in SQLite, and display."""
import argparse
import logging
import sqlite3
import sys
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API_URL = "https://openlibrary.org/search.json"
USER_AGENT = "BookIngestionTool/1.0 (engineering-task)"

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


def create_session() -> requests.Session:
    """Create an HTTP session with automatic retries and a custom User-Agent."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    retries = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    session.mount("https://", HTTPAdapter(max_retries=retries))
    return session


def fetch_books(session: requests.Session, query: str, limit: int) -> list[dict[str, Any]]:
    """Fetch and normalize book records from the Open Library API."""
    params = {
        "q": query,
        "limit": limit,
        "fields": "key,title,author_name,first_publish_year",
    }
    response = session.get(API_URL, params=params, timeout=15)
    response.raise_for_status()

    books = []
    for doc in response.json().get("docs", []):
        work_key = (doc.get("key") or "").strip()
        title = (doc.get("title") or "").strip()
        if not work_key or not title:
            continue

        authors = doc.get("author_name") or ["Unknown"]
        books.append({
            "work_key": work_key,
            "title": title,
            "author": ", ".join(authors),
            "year": doc.get("first_publish_year"),
        })
    return books


def init_db(conn: sqlite3.Connection) -> None:
    """Initialize the books table with a natural unique key."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            work_key TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            author TEXT NOT NULL DEFAULT 'Unknown',
            publication_year INTEGER
        )
    """)


def upsert_books(conn: sqlite3.Connection, books: list[dict[str, Any]]) -> int:
    """Insert new books or update existing records if metadata changed."""
    before = conn.total_changes
    conn.executemany(
        """
        INSERT INTO books (work_key, title, author, publication_year)
        VALUES (:work_key, :title, :author, :year)
        ON CONFLICT(work_key) DO UPDATE SET
            title = excluded.title,
            author = excluded.author,
            publication_year = excluded.publication_year
        """,
        books,
    )
    return conn.total_changes - before


def display_books(conn: sqlite3.Connection) -> None:
    """Query and print stored books in a formatted table."""
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, title, author, publication_year FROM books ORDER BY publication_year ASC NULLS LAST"
    ).fetchall()

    print(f"\n{'ID':<4} {'TITLE':<45} {'AUTHOR':<35} {'YEAR':<6}")
    print("-" * 93)
    for row in rows:
        year = row["publication_year"] or "N/A"
        print(f"{row['id']:<4} {row['title'][:43]:<45} {row['author'][:33]:<35} {year:<6}")
    print(f"\nTotal books in database: {len(rows)}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch and store books from Open Library.")
    parser.add_argument("--query", default="python", help="Search topic (default: python)")
    parser.add_argument("--limit", type=int, default=20, help="Max books to fetch (default: 20)")
    parser.add_argument("--db", default="books.db", help="SQLite DB file path (default: books.db)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    session = create_session()

    try:
        books = fetch_books(session, args.query, args.limit)
        log.info("Fetched %d valid book records for query '%s'", len(books), args.query)
    except requests.RequestException as exc:
        log.error("API request failed: %s", exc)
        return 1
    finally:
        session.close()

    try:
        with sqlite3.connect(args.db) as conn:
            init_db(conn)
            affected = upsert_books(conn, books)
            log.info("Upserted %d records into '%s'", affected, args.db)
            display_books(conn)
    except sqlite3.Error as exc:
        log.error("Database operation failed: %s", exc)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

