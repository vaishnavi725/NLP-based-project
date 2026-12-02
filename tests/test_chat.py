"""Flask routes, authentication, authorization, and FAQ CRUD API tests."""

from copy import deepcopy

import pytest
from flask_bcrypt import Bcrypt

import routes.admin_routes as admin_routes
import routes.auth_routes as auth_routes
import routes.chat_routes as chat_routes
from app import create_app
from config import Config
from database.seed_data import SAMPLE_FAQS
from nlp.chatbot_engine import chatbot_engine


@pytest.fixture()
def client(monkeypatch):
    """Configure Flask test client with an in-memory FAQ store and test admin."""
    bcrypt = Bcrypt()
    test_password_hash = bcrypt.generate_password_hash("StrongPass!23").decode("utf-8")

    faq_store = [
        {"faq_id": idx + 1, **deepcopy(item)} for idx, item in enumerate(SAMPLE_FAQS)
    ]
    next_id = {"value": len(faq_store) + 1}
    chat_logs = []

    def fake_fetch_all_faqs(category=None, search=None):
        results = list(faq_store)
        if category and category.lower() != "all":
            results = [f for f in results if f["category"] == category]
        if search:
            term = search.lower()
            results = [
                f
                for f in results
                if term in f["question"].lower()
                or term in f["answer"].lower()
                or term in f["category"].lower()
            ]
        return results

    def fake_fetch_faq_by_id(faq_id):
        return next((f for f in faq_store if f["faq_id"] == faq_id), None)

    def fake_fetch_categories():
        return sorted({f["category"] for f in faq_store})

    def fake_create_faq(question, answer, category):
        fid = next_id["value"]
        next_id["value"] += 1
        faq_store.append(
            {
                "faq_id": fid,
                "question": question,
                "answer": answer,
                "category": category,
            }
        )
        return fid

    def fake_update_faq(faq_id, question, answer, category):
        for f in faq_store:
            if f["faq_id"] == faq_id:
                f["question"] = question
                f["answer"] = answer
                f["category"] = category
                return True
        return False

    def fake_delete_faq(faq_id):
        for idx, f in enumerate(faq_store):
            if f["faq_id"] == faq_id:
                faq_store.pop(idx)
                return True
        return False

    def fake_log_chat(
        user_question,
        bot_response,
        matched_faq_id,
        matched_category,
        similarity_score,
        is_answered,
    ):
        chat_logs.append(
            {
                "chat_id": len(chat_logs) + 1,
                "user_question": user_question,
                "bot_response": bot_response,
                "matched_faq_id": matched_faq_id,
                "matched_category": matched_category,
                "similarity_score": similarity_score,
                "is_answered": 1 if is_answered else 0,
            }
        )
        return len(chat_logs)

    def fake_fetch_admin_by_username(username):
        if username == "testadmin":
            return {
                "admin_id": 1,
                "username": "testadmin",
                "password_hash": test_password_hash,
            }
        return None

    def fake_fetch_admin_by_id(admin_id):
        if admin_id == 1:
            return {
                "admin_id": 1,
                "username": "testadmin",
                "password_hash": test_password_hash,
            }
        return None

    # Patch database helpers across routes and engine
    import nlp.chatbot_engine as engine_module

    monkeypatch.setattr(engine_module, "fetch_all_faqs", fake_fetch_all_faqs)
    monkeypatch.setattr(engine_module, "log_chat_interaction", fake_log_chat)
    monkeypatch.setattr(chat_routes, "fetch_categories", fake_fetch_categories)
    monkeypatch.setattr(chat_routes, "test_connection", lambda: (True, "Mock DB OK"))

    monkeypatch.setattr(auth_routes, "fetch_admin_by_username", fake_fetch_admin_by_username)
    monkeypatch.setattr(auth_routes, "fetch_admin_by_id", fake_fetch_admin_by_id)
    monkeypatch.setattr(auth_routes, "count_admins", lambda: 1)

    monkeypatch.setattr(admin_routes, "fetch_all_faqs", fake_fetch_all_faqs)
    monkeypatch.setattr(admin_routes, "fetch_faq_by_id", fake_fetch_faq_by_id)
    monkeypatch.setattr(admin_routes, "fetch_categories", fake_fetch_categories)
    monkeypatch.setattr(admin_routes, "create_faq", fake_create_faq)
    monkeypatch.setattr(admin_routes, "update_faq", fake_update_faq)
    monkeypatch.setattr(admin_routes, "delete_faq", fake_delete_faq)
    monkeypatch.setattr(admin_routes, "fetch_recent_chats", lambda limit=25: list(reversed(chat_logs))[:limit])
    monkeypatch.setattr(
        admin_routes,
        "fetch_unanswered_queries",
        lambda limit=25: [c for c in reversed(chat_logs) if c["is_answered"] == 0][:limit],
    )
    monkeypatch.setattr(
        admin_routes,
        "fetch_dashboard_stats",
        lambda: {
            "total_faqs": len(faq_store),
            "total_categories": len({f["category"] for f in faq_store}),
            "total_chats": len(chat_logs),
            "unanswered_count": len([c for c in chat_logs if c["is_answered"] == 0]),
        },
    )

    chatbot_engine.refresh_model()

    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret-key"})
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
    assert data["faq_count"] >= 100


def test_chat_api_correct_question(client):
    res = client.post("/api/chat", json={"question": "What courses are available?"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["matched"] is True
    assert data["matched_category"] == "Courses"


def test_chat_api_empty_input(client):
    res = client.post("/api/chat", json={"question": "   "})
    assert res.status_code == 400
    data = res.get_json()
    assert data["success"] is False


def test_chat_api_unknown_question(client):
    res = client.post("/api/chat", json={"question": "Who won the chess olympiad in 1972?"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["matched"] is False
    assert data["answer"] == Config.FALLBACK_RESPONSE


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


def test_valid_admin_login_and_faq_crud_lifecycle(client):
    login_res = client.post(
        "/login",
        json={"username": "testadmin", "password": "StrongPass!23"},
    )
    assert login_res.status_code == 200
    assert login_res.get_json()["success"] is True

    # Dashboard accessible after login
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
    created_faq = create_res.get_json()["faq"]
    faq_id = created_faq["faq_id"]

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

    # Delete FAQ
    delete_res = client.delete(f"/api/admin/faqs/{faq_id}")
    assert delete_res.status_code == 200
    assert delete_res.get_json()["success"] is True

    # Admin test-chat endpoint returns similarity score and category
    diag_res = client.post(
        "/api/admin/test-chat",
        json={"question": "What are the library timings?"},
    )
    assert diag_res.status_code == 200
    diag = diag_res.get_json()
    assert diag["matched_category"] == "Library"
    assert diag["similarity_score"] > 0.5
