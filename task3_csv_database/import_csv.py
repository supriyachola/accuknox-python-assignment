"""Task 3: Import user records from a CSV file into a SQLite database."""
import argparse
import csv
import logging
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
                    datefmt="%H:%M:%S")
logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def read_and_validate_csv(csv_path: Path) -> tuple[list[dict[str, str]], int]:
    """Return (valid_users, skipped_count). Validates before touching the DB."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    users, seen, skipped = [], set(), 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:  # strips Excel BOM
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV file is empty or missing a header row.")

        headers = {c.strip().lower(): c for c in reader.fieldnames if c}
        if not {"name", "email"} <= headers.keys():
            raise ValueError(f"CSV needs 'name' and 'email' columns. Found: {reader.fieldnames}")

        for row_num, row in enumerate(reader, start=2):
            name = (row.get(headers["name"]) or "").strip()
            email = (row.get(headers["email"]) or "").strip().lower()

            if not name:
                logger.warning("Row %d skipped: missing name.", row_num)
            elif not EMAIL_REGEX.match(email):
                logger.warning("Row %d skipped (%s): invalid email '%s'.", row_num, name, email)
            elif email in seen:
                logger.warning("Row %d skipped: duplicate email in CSV '%s'.", row_num, email)
            else:
                seen.add(email)
                users.append({"name": name, "email": email})
                continue
            skipped += 1

    if not users:
        raise ValueError("No valid user records found in the CSV file.")
    return users, skipped


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)


def count_users(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def upsert_users(conn: sqlite3.Connection, users: list[dict[str, str]]) -> int:
    """Insert new users; update the name if the email exists and the name changed."""
    before = conn.total_changes
    conn.executemany(
        """
        INSERT INTO users (name, email) VALUES (:name, :email)
        ON CONFLICT(email) DO UPDATE SET name = excluded.name
        WHERE users.name != excluded.name
        """,
        users,
    )
    return conn.total_changes - before


def display_users(conn: sqlite3.Connection) -> None:
    rows = conn.execute("SELECT id, name, email, created_at FROM users ORDER BY id").fetchall()
    line = "=" * 82
    print(f"\n{line}\n{'ID':<5}{'NAME':<24}{'EMAIL':<34}{'CREATED (UTC)':<19}\n{'-' * 82}")
    for id_, name, email, created in rows:
        print(f"{id_:<5}{name[:22]:<24}{email[:32]:<34}{created:<19}")
    print(f"{line}\nTotal users in database: {len(rows)}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Import user records from CSV into SQLite.")
    p.add_argument("--csv", type=Path, default=Path("users.csv"), help="Input CSV (default: users.csv)")
    p.add_argument("--db", type=Path, default=Path("users.db"), help="SQLite file (default: users.db)")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    try:
        users, skipped = read_and_validate_csv(args.csv)
        args.db.parent.mkdir(parents=True, exist_ok=True)

        with closing(sqlite3.connect(args.db)) as conn, conn:  # closes + commits/rolls back
            init_db(conn)
            before = count_users(conn)
            changes = upsert_users(conn, users)
            inserted = count_users(conn) - before
            updated = changes - inserted
            unchanged = len(users) - changes
            display_users(conn)

        print("\nIMPORT SUMMARY")
        print("-" * 32)
        print(f"Valid rows      : {len(users)}")
        print(f"Inserted        : {inserted}")
        print(f"Updated         : {updated}")
        print(f"Already present : {unchanged}")
        print(f"Rejected rows   : {skipped}")
        return 0

    except (FileNotFoundError, ValueError) as err:
        logger.error("Input error: %s", err)
    except csv.Error as err:
        logger.error("CSV parsing error: %s", err)
    except sqlite3.Error as err:
        logger.error("Database error: %s", err)
    return 1


if __name__ == "__main__":
    sys.exit(main())