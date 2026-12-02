"""End-to-end Flask routes, SQLite persistence, auth, and FAQ CRUD tests."""

import sqlite3

import pytest
from flask_bcrypt import Bcrypt

from app import create_app
from config import Config
from database.db_connection import create_admin, fetch_recent_chats
from database.seed_data import SAMPLE_FAQS, init_database
from nlp.chatbot_engine import chatbot_engine


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Configure Flask test client backed by a fresh temporary SQLite database."""
    test_db = tmp_path / "college_faq_test.db"
    monkeypatch.setattr(Config, "DATABASE_PATH", str(test_db))

    init_database(interactive=False)

    bcrypt = Bcrypt()
    pw_hash = bcrypt.generate_password_hash("StrongPass!23").decode("utf-8")
    create_admin(username="testadmin", password_hash=pw_hash)

    chatbot_engine.refresh_model()

    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DATABASE_PATH": str(test_db),
        }
    )
    with app.test_client() as test_client:
        yield test_client


def test_home_and_health_endpoints(client):
    res_home = client.get("/")
    assert res_home.status_code == 200
    assert b"College FAQ Chatbot" in res_home.data

    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    data = res_health.get_json()
    assert data["flask"] is True
    assert data["nltk_ready"] is True
    assert data["db_connected"] is True
    assert data["faq_count"] == len(SAMPLE_FAQS)


def test_chat_api_correct_question_and_history_logging(client):
    res = client.post("/api/chat", json={"question": "What courses are available?"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["matched"] is True
    assert data["matched_category"] == "Courses"
    assert "B.Tech" in data["answer"]

    analysis = data["nlp_analysis"]
    assert analysis["original_question"] == "What courses are available?"
    assert analysis["matching_decision"] == "Matched"
    assert analysis["matched_faq_question"] == "What courses are available?"
    assert len(analysis["top_matches"]) == 3
    # Ensure no sensitive DB or admin fields are leaked in nlp_analysis
    serialized = str(analysis).lower()
    assert "password" not in serialized
    assert ".db" not in serialized
    assert "admin" not in serialized

    chats = fetch_recent_chats(limit=5)
    assert len(chats) == 1
    assert chats[0]["user_question"] == "What courses are available?"
    assert chats[0]["matched_category"] == "Courses"


def test_chat_api_empty_input(client):
    res = client.post("/api/chat", json={"question": "   "})
    assert res.status_code == 400
    data = res.get_json()
    assert data["success"] is False


def test_chat_api_unknown_question_logs_unanswered(client):
    res = client.post("/api/chat", json={"question": "Who won the chess olympiad in 1972?"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["matched"] is False
    assert data["answer"] == Config.FALLBACK_RESPONSE
    assert data["nlp_analysis"]["matching_decision"] == "Fallback"
    assert data["nlp_analysis"]["fallback_reason"] is not None
    assert len(data["nlp_analysis"]["top_matches"]) == 3

    chats = fetch_recent_chats(limit=5)
    assert len(chats) == 1
    assert chats[0]["is_answered"] == 0


def test_chat_api_hides_internal_db_details_on_error(client, monkeypatch):
    def broken_get_response(*_args, **_kwargs):
        raise sqlite3.OperationalError("secret internal path C:/private/test.db")

    monkeypatch.setattr(chatbot_engine, "get_response", broken_get_response)
    res = client.post("/api/chat", json={"question": "What courses are available?"})
    assert res.status_code == 503
    err = res.get_json()["error"]
    assert "C:/private" not in err
    assert "OperationalError" not in err


def test_unauthorized_dashboard_access_blocked(client):
    res_page = client.get("/admin/dashboard")
    assert res_page.status_code == 302
    assert "/login" in res_page.headers["Location"]

    res_api = client.get("/api/admin/faqs")
    assert res_api.status_code == 401


def test_invalid_admin_login(client):
    res = client.post(
        "/login",
        json={"username": "testadmin", "password": "WrongPassword!"},
    )
    assert res.status_code == 401
    assert res.get_json()["success"] is False


def test_valid_admin_login_faq_crud_and_chat_history(client):
    login_res = client.post(
        "/login",
        json={"username": "testadmin", "password": "StrongPass!23"},
    )
    assert login_res.status_code == 200
    assert login_res.get_json()["success"] is True

    dash_res = client.get("/admin/dashboard")
    assert dash_res.status_code == 200

    # Add FAQ
    create_res = client.post(
        "/api/admin/faqs",
        json={
            "question": "Does the college have an astronomy club?",
            "answer": "[Sample College Info] Yes, the Celestia Astronomy Club hosts stargazing nights.",
            "category": "Events",
        },
    )
    assert create_res.status_code == 201
    faq_id = create_res.get_json()["faq"]["faq_id"]

    # Immediately answerable via chatbot after auto-refresh
    chat_res = client.post("/api/chat", json={"question": "Is there an astronomy club?"})
    assert chat_res.status_code == 200
    assert "Celestia Astronomy Club" in chat_res.get_json()["answer"]

    # Modify FAQ
    update_res = client.put(
        f"/api/admin/faqs/{faq_id}",
        json={
            "question": "Does the college have an astronomy club?",
            "answer": "[Sample College Info] Updated: Celestia Astronomy Club meets every Friday evening.",
            "category": "Events",
        },
    )
    assert update_res.status_code == 200
    assert "Friday evening" in update_res.get_json()["faq"]["answer"]

    # Verify updated answer via chatbot
    chat_res_updated = client.post("/api/chat", json={"question": "Is there an astronomy club?"})
    assert chat_res_updated.status_code == 200
    assert "Friday evening" in chat_res_updated.get_json()["answer"]

    # Delete FAQ
    delete_res = client.delete(f"/api/admin/faqs/{faq_id}")
    assert delete_res.status_code == 200
    assert delete_res.get_json()["success"] is True

    # Chat history endpoint reflects persisted conversations
    history_res = client.get("/api/admin/chats")
    assert history_res.status_code == 200
    history_data = history_res.get_json()
    assert history_data["stats"]["total_chats"] >= 2
    assert len(history_data["recent_chats"]) >= 2

    # Admin test-chat endpoint returns similarity score and category
    diag_res = client.post(
        "/api/admin/test-chat",
        json={"question": "What are the library timings?"},
    )
    assert diag_res.status_code == 200
    diag = diag_res.get_json()
    assert diag["matched_category"] == "Library"
    assert diag["similarity_score"] > 0.5
