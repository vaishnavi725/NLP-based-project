"""SQLite database connection and repository helpers using parameterized queries."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

from flask import has_app_context, current_app

from config import Config


def get_db_path() -> Path:
    """Resolve the active SQLite database file path and ensure its directory exists."""
    if has_app_context() and current_app.config.get("DATABASE_PATH"):
        db_path = Path(str(current_app.config["DATABASE_PATH"]))
    else:
        db_path = Path(Config.DATABASE_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path


def get_connection() -> sqlite3.Connection:
    """Create and return a new SQLite connection with row mapping and foreign keys."""
    db_path = get_db_path()
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_cursor(
    dictionary: bool = True, commit: bool = False
) -> Generator[sqlite3.Cursor, None, None]:
    """Context manager yielding a SQLite cursor and ensuring clean resource release."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def _rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def test_connection() -> tuple[bool, str]:
    """Verify connectivity to the configured SQLite database without exposing paths."""
    try:
        with db_cursor(dictionary=False) as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return True, "Connected to SQLite database successfully."
    except sqlite3.Error:
        return False, "Database connection unavailable."


def fetch_all_faqs(
    category: str | None = None, search: str | None = None
) -> list[dict[str, Any]]:
    """Return FAQs optionally filtered by category and/or search keyword."""
    query = (
        "SELECT faq_id, question, answer, category, created_at, updated_at "
        "FROM FAQ WHERE 1=1"
    )
    params: list[Any] = []

    if category and category.lower() != "all":
        query += " AND category = ?"
        params.append(category.strip())

    if search:
        like_term = f"%{search.strip()}%"
        query += " AND (question LIKE ? OR answer LIKE ? OR category LIKE ?)"
        params.extend([like_term, like_term, like_term])

    query += " ORDER BY faq_id ASC"

    with db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        return _rows_to_dicts(cursor.fetchall())


def fetch_faq_by_id(faq_id: int) -> dict[str, Any] | None:
    """Return a single FAQ record by ID, or None if not found."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT faq_id, question, answer, category, created_at, updated_at "
            "FROM FAQ WHERE faq_id = ?",
            (faq_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row is not None else None


def fetch_categories() -> list[str]:
    """Return sorted list of distinct FAQ categories."""
    with db_cursor(dictionary=False) as cursor:
        cursor.execute("SELECT DISTINCT category FROM FAQ ORDER BY category ASC")
        return [row[0] for row in cursor.fetchall()]


def create_faq(question: str, answer: str, category: str) -> int:
    """Insert a new FAQ and return its generated faq_id."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            "INSERT INTO FAQ (question, answer, category) VALUES (?, ?, ?)",
            (question.strip(), answer.strip(), category.strip()),
        )
        return int(cursor.lastrowid)


def update_faq(faq_id: int, question: str, answer: str, category: str) -> bool:
    """Update an existing FAQ by ID. Returns True if a row was matched."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            """
            UPDATE FAQ
            SET question = ?, answer = ?, category = ?, updated_at = CURRENT_TIMESTAMP
            WHERE faq_id = ?
            """,
            (question.strip(), answer.strip(), category.strip(), faq_id),
        )
        return cursor.rowcount > 0


def delete_faq(faq_id: int) -> bool:
    """Delete an FAQ by ID. Returns True if a row was deleted."""
    with db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM FAQ WHERE faq_id = ?", (faq_id,))
        return cursor.rowcount > 0


def count_faqs() -> int:
    """Return total number of FAQs stored in the database."""
    with db_cursor(dictionary=False) as cursor:
        cursor.execute("SELECT COUNT(*) FROM FAQ")
        row = cursor.fetchone()
        return int(row[0]) if row else 0


def log_chat_interaction(
    user_question: str,
    bot_response: str,
    matched_faq_id: int | None,
    matched_category: str | None,
    similarity_score: float,
    is_answered: bool,
) -> int:
    """Persist a chatbot conversation record and return its chat_id."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            """
            INSERT INTO Chat_History (
                user_question,
                bot_response,
                matched_faq_id,
                matched_category,
                similarity_score,
                is_answered
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_question.strip(),
                bot_response,
                matched_faq_id,
                matched_category,
                round(float(similarity_score), 4),
                1 if is_answered else 0,
            ),
        )
        return int(cursor.lastrowid)


def fetch_recent_chats(limit: int = 50) -> list[dict[str, Any]]:
    """Return recent chat history entries ordered newest first."""
    with db_cursor() as cursor:
        cursor.execute(
            """
            SELECT chat_id, user_question, bot_response, matched_faq_id,
                   matched_category, similarity_score, is_answered, created_at
            FROM Chat_History
            ORDER BY created_at DESC, chat_id DESC
            LIMIT ?
            """,
            (int(limit),),
        )
        return _rows_to_dicts(cursor.fetchall())


def fetch_unanswered_queries(limit: int = 50) -> list[dict[str, Any]]:
    """Return unanswered user questions ordered newest first."""
    with db_cursor() as cursor:
        cursor.execute(
            """
            SELECT chat_id, user_question, bot_response, matched_category,
                   similarity_score, created_at
            FROM Chat_History
            WHERE is_answered = 0
            ORDER BY created_at DESC, chat_id DESC
            LIMIT ?
            """,
            (int(limit),),
        )
        return _rows_to_dicts(cursor.fetchall())


def fetch_dashboard_stats() -> dict[str, int]:
    """Return summary counts for the admin dashboard."""
    with db_cursor(dictionary=False) as cursor:
        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM FAQ),
                (SELECT COUNT(DISTINCT category) FROM FAQ),
                (SELECT COUNT(*) FROM Chat_History),
                (SELECT COUNT(*) FROM Chat_History WHERE is_answered = 0)
            """
        )
        row = cursor.fetchone() or (0, 0, 0, 0)
        return {
            "total_faqs": int(row[0] or 0),
            "total_categories": int(row[1] or 0),
            "total_chats": int(row[2] or 0),
            "unanswered_count": int(row[3] or 0),
        }


def fetch_admin_by_username(username: str) -> dict[str, Any] | None:
    """Return admin record by username."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT admin_id, username, password_hash, created_at FROM Admin WHERE username = ?",
            (username.strip(),),
        )
        row = cursor.fetchone()
        return dict(row) if row is not None else None


def fetch_admin_by_id(admin_id: int) -> dict[str, Any] | None:
    """Return admin record by admin_id."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT admin_id, username, password_hash, created_at FROM Admin WHERE admin_id = ?",
            (admin_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row is not None else None


def create_admin(username: str, password_hash: str) -> int:
    """Insert an admin account and return its admin_id."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            "INSERT INTO Admin (username, password_hash) VALUES (?, ?)",
            (username.strip(), password_hash),
        )
        return int(cursor.lastrowid)


def count_admins() -> int:
    """Return number of configured admin accounts."""
    with db_cursor(dictionary=False) as cursor:
        cursor.execute("SELECT COUNT(*) FROM Admin")
        row = cursor.fetchone()
        return int(row[0]) if row else 0
