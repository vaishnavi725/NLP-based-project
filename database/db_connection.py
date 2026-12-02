"""MySQL database connection and repository helpers using parameterized queries."""

from contextlib import contextmanager
from typing import Any, Generator

import mysql.connector
from mysql.connector import Error as MySQLError

from config import Config


def get_db_config(include_database: bool = True) -> dict[str, Any]:
    """Build connection parameters from Config."""
    params: dict[str, Any] = {
        "host": Config.DB_HOST,
        "port": Config.DB_PORT,
        "user": Config.DB_USER,
        "password": Config.DB_PASSWORD,
        "charset": "utf8mb4",
        "use_unicode": True,
    }
    if include_database:
        params["database"] = Config.DB_NAME
    return params


def get_connection(include_database: bool = True):
    """Create and return a new MySQL connection."""
    return mysql.connector.connect(**get_db_config(include_database=include_database))


@contextmanager
def db_cursor(
    dictionary: bool = True, commit: bool = False, include_database: bool = True
) -> Generator[Any, None, None]:
    """Context manager yielding a MySQL cursor and ensuring clean resource release."""
    conn = get_connection(include_database=include_database)
    cursor = conn.cursor(dictionary=dictionary)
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


def test_connection() -> tuple[bool, str]:
    """Verify connectivity to the configured MySQL database."""
    try:
        with db_cursor() as cursor:
            cursor.execute("SELECT 1 AS ok")
            cursor.fetchone()
        return True, "Connected to MySQL database successfully."
    except MySQLError as exc:
        return False, f"MySQL connection error: {exc}"


def fetch_all_faqs(category: str | None = None, search: str | None = None) -> list[dict[str, Any]]:
    """Return FAQs optionally filtered by category and/or search keyword."""
    query = (
        "SELECT faq_id, question, answer, category, created_at, updated_at "
        "FROM faqs WHERE 1=1"
    )
    params: list[Any] = []

    if category and category.lower() != "all":
        query += " AND category = %s"
        params.append(category.strip())

    if search:
        like_term = f"%{search.strip()}%"
        query += " AND (question LIKE %s OR answer LIKE %s OR category LIKE %s)"
        params.extend([like_term, like_term, like_term])

    query += " ORDER BY faq_id ASC"

    with db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        return cursor.fetchall()


def fetch_faq_by_id(faq_id: int) -> dict[str, Any] | None:
    """Return a single FAQ record by ID, or None if not found."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT faq_id, question, answer, category, created_at, updated_at "
            "FROM faqs WHERE faq_id = %s",
            (faq_id,),
        )
        return cursor.fetchone()


def fetch_categories() -> list[str]:
    """Return sorted list of distinct FAQ categories."""
    with db_cursor(dictionary=False) as cursor:
        cursor.execute("SELECT DISTINCT category FROM faqs ORDER BY category ASC")
        return [row[0] for row in cursor.fetchall()]


def create_faq(question: str, answer: str, category: str) -> int:
    """Insert a new FAQ and return its generated faq_id."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            "INSERT INTO faqs (question, answer, category) VALUES (%s, %s, %s)",
            (question.strip(), answer.strip(), category.strip()),
        )
        return int(cursor.lastrowid)


def update_faq(faq_id: int, question: str, answer: str, category: str) -> bool:
    """Update an existing FAQ by ID. Returns True if a row was matched."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE faqs SET question = %s, answer = %s, category = %s WHERE faq_id = %s",
            (question.strip(), answer.strip(), category.strip(), faq_id),
        )
        return cursor.rowcount > 0


def delete_faq(faq_id: int) -> bool:
    """Delete an FAQ by ID. Returns True if a row was deleted."""
    with db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM faqs WHERE faq_id = %s", (faq_id,))
        return cursor.rowcount > 0


def count_faqs() -> int:
    """Return total number of FAQs stored in the database."""
    with db_cursor(dictionary=False) as cursor:
        cursor.execute("SELECT COUNT(*) FROM faqs")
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
            INSERT INTO chat_history (
                user_question,
                bot_response,
                matched_faq_id,
                matched_category,
                similarity_score,
                is_answered
            )
            VALUES (%s, %s, %s, %s, %s, %s)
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
            FROM chat_history
            ORDER BY created_at DESC, chat_id DESC
            LIMIT %s
            """,
            (int(limit),),
        )
        return cursor.fetchall()


def fetch_unanswered_queries(limit: int = 50) -> list[dict[str, Any]]:
    """Return unanswered user questions ordered newest first."""
    with db_cursor() as cursor:
        cursor.execute(
            """
            SELECT chat_id, user_question, bot_response, matched_category,
                   similarity_score, created_at
            FROM chat_history
            WHERE is_answered = 0
            ORDER BY created_at DESC, chat_id DESC
            LIMIT %s
            """,
            (int(limit),),
        )
        return cursor.fetchall()


def fetch_dashboard_stats() -> dict[str, int]:
    """Return summary counts for the admin dashboard."""
    with db_cursor() as cursor:
        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM faqs) AS total_faqs,
                (SELECT COUNT(DISTINCT category) FROM faqs) AS total_categories,
                (SELECT COUNT(*) FROM chat_history) AS total_chats,
                (SELECT COUNT(*) FROM chat_history WHERE is_answered = 0) AS unanswered_count
            """
        )
        row = cursor.fetchone() or {}
        return {
            "total_faqs": int(row.get("total_faqs", 0)),
            "total_categories": int(row.get("total_categories", 0)),
            "total_chats": int(row.get("total_chats", 0)),
            "unanswered_count": int(row.get("unanswered_count", 0)),
        }


def fetch_admin_by_username(username: str) -> dict[str, Any] | None:
    """Return admin record by username."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT admin_id, username, password_hash, created_at FROM admins WHERE username = %s",
            (username.strip(),),
        )
        return cursor.fetchone()


def fetch_admin_by_id(admin_id: int) -> dict[str, Any] | None:
    """Return admin record by admin_id."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT admin_id, username, password_hash, created_at FROM admins WHERE admin_id = %s",
            (admin_id,),
        )
        return cursor.fetchone()


def create_admin(username: str, password_hash: str) -> int:
    """Insert an admin account and return its admin_id."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            "INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
            (username.strip(), password_hash),
        )
        return int(cursor.lastrowid)


def count_admins() -> int:
    """Return number of configured admin accounts."""
    with db_cursor(dictionary=False) as cursor:
        cursor.execute("SELECT COUNT(*) FROM admins")
        row = cursor.fetchone()
        return int(row[0]) if row else 0
