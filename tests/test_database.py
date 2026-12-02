"""Database schema, dataset validation, and MySQL connectivity tests."""

from pathlib import Path

import pytest
from mysql.connector import Error as MySQLError

from config import Config
import database.db_connection as db_conn
from database.seed_data import SAMPLE_FAQS


def test_sample_dataset_exceeds_100_records_and_covers_categories():
    assert len(SAMPLE_FAQS) >= 100
    categories = {faq["category"] for faq in SAMPLE_FAQS}
    expected_categories = {
        "Admissions",
        "Courses",
        "Fees",
        "Examinations",
        "Placements",
        "Scholarships",
        "Hostel",
        "Library",
        "Transportation",
        "Faculty",
        "Events",
        "General information",
    }
    assert expected_categories.issubset(categories)


def test_schema_sql_contains_required_tables():
    schema_path = Path(__file__).resolve().parent.parent / "database" / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS faqs" in sql
    assert "CREATE TABLE IF NOT EXISTS admins" in sql
    assert "CREATE TABLE IF NOT EXISTS chat_history" in sql
    assert "FOREIGN KEY (matched_faq_id) REFERENCES faqs(faq_id)" in sql


def test_mysql_live_connectivity():
    """Verify live MySQL connection when .env credentials are configured."""
    if not Config.DB_PASSWORD or Config.DB_PASSWORD == "your_mysql_password":
        pytest.skip(
            "MySQL credentials not configured in .env yet (DB_PASSWORD missing)."
        )

    ok, msg = db_conn.test_connection()
    assert ok, msg
