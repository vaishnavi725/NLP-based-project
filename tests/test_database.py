"""SQLite database schema, seeding idempotency, and connectivity tests."""

from pathlib import Path

import database.db_connection as db_conn
from config import Config
from database.seed_data import SAMPLE_FAQS, init_database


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


def test_schema_sql_contains_required_sqlite_tables():
    schema_path = Path(__file__).resolve().parent.parent / "database" / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS FAQ" in sql
    assert "CREATE TABLE IF NOT EXISTS Admin" in sql
    assert "CREATE TABLE IF NOT EXISTS Chat_History" in sql
    assert "FOREIGN KEY (matched_faq_id) REFERENCES FAQ(faq_id)" in sql


def test_sqlite_auto_init_and_idempotent_seeding(tmp_path, monkeypatch):
    test_db = tmp_path / "test_college_faq.db"
    monkeypatch.setattr(Config, "DATABASE_PATH", str(test_db))

    first = init_database(interactive=False)
    assert test_db.exists()
    assert first["total_faqs"] == len(SAMPLE_FAQS)

    ok, msg = db_conn.test_connection()
    assert ok is True
    assert "SQLite" in msg

    # Second startup must not insert duplicate FAQs
    second = init_database(interactive=False)
    assert second["inserted_faqs"] == 0
    assert second["total_faqs"] == len(SAMPLE_FAQS)

    faqs = db_conn.fetch_all_faqs()
    assert len(faqs) == len(SAMPLE_FAQS)
    assert len(db_conn.fetch_categories()) == 12
