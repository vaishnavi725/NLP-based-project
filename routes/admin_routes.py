"""Protected admin dashboard, FAQ CRUD, analytics, and NLP test routes."""

import sqlite3

from flask import Blueprint, current_app, jsonify, render_template, request
from flask_login import current_user, login_required

from database.db_connection import (
    create_faq,
    delete_faq,
    fetch_all_faqs,
    fetch_categories,
    fetch_dashboard_stats,
    fetch_faq_by_id,
    fetch_recent_chats,
    fetch_unanswered_queries,
    update_faq,
)
from nlp.chatbot_engine import chatbot_engine

admin_bp = Blueprint("admin", __name__)


def _validate_faq_payload(
    payload: dict | None,
) -> tuple[str, str, str] | tuple[None, None, None]:
    """Validate FAQ fields from request JSON."""
    if not isinstance(payload, dict):
        return None, None, None
    question = (payload.get("question") or "").strip()
    answer = (payload.get("answer") or "").strip()
    category = (payload.get("category") or "").strip()
    if not question or not answer or not category:
        return None, None, None
    if len(question) > 500 or len(category) > 100:
        return None, None, None
    return question, answer, category


@admin_bp.route("/admin/dashboard", methods=["GET"])
@login_required
def dashboard():
    """Render the admin overview dashboard."""
    stats = {
        "total_faqs": 0,
        "total_categories": 0,
        "total_chats": 0,
        "unanswered_count": 0,
    }
    recent_chats = []
    unanswered = []
    categories = []
    db_error = None

    try:
        stats = fetch_dashboard_stats()
        recent_chats = fetch_recent_chats(limit=25)
        unanswered = fetch_unanswered_queries(limit=25)
        categories = fetch_categories()
    except sqlite3.Error:
        current_app.logger.exception("Database error loading admin dashboard.")
        db_error = "Unable to load dashboard data from the database."

    return render_template(
        "dashboard.html",
        admin_username=current_user.username,
        stats=stats,
        recent_chats=recent_chats,
        unanswered=unanswered,
        categories=categories,
        threshold=chatbot_engine.threshold,
        db_error=db_error,
    )


@admin_bp.route("/admin/faqs", methods=["GET"])
@login_required
def manage_faqs():
    """Render the FAQ management page with category filter and search."""
    category = request.args.get("category", "all").strip()
    search = request.args.get("search", "").strip()
    faqs = []
    categories = []
    db_error = None

    try:
        faqs = fetch_all_faqs(category=category, search=search)
        categories = fetch_categories()
    except sqlite3.Error:
        current_app.logger.exception("Database error loading FAQs.")
        db_error = "Unable to load FAQs from the database."

    return render_template(
        "manage_faqs.html",
        admin_username=current_user.username,
        faqs=faqs,
        categories=categories,
        selected_category=category,
        search_query=search,
        db_error=db_error,
    )


@admin_bp.route("/api/admin/faqs", methods=["GET"])
@login_required
def list_faqs_api():
    """Return FAQs filtered by category and/or search keyword."""
    category = request.args.get("category", "all").strip()
    search = request.args.get("search", "").strip()
    try:
        faqs = fetch_all_faqs(category=category, search=search)
        return jsonify({"success": True, "faqs": faqs, "count": len(faqs)})
    except sqlite3.Error:
        current_app.logger.exception("Database error listing FAQs.")
        return jsonify({"success": False, "error": "Database operation failed."}), 503


@admin_bp.route("/api/admin/faqs", methods=["POST"])
@login_required
def create_faq_api():
    """Create a new FAQ in SQLite and refresh the NLP model."""
    payload = request.get_json(silent=True)
    question, answer, category = _validate_faq_payload(payload)
    if not question:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Question, answer, and category are required (question <= 500 chars, category <= 100 chars).",
                }
            ),
            400,
        )

    try:
        faq_id = create_faq(question=question, answer=answer, category=category)
        model_count = chatbot_engine.refresh_model()
        faq = fetch_faq_by_id(faq_id)
        return (
            jsonify(
                {
                    "success": True,
                    "message": "FAQ added and NLP model refreshed.",
                    "faq": faq,
                    "model_faq_count": model_count,
                }
            ),
            201,
        )
    except sqlite3.IntegrityError:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "An FAQ with this exact question already exists.",
                }
            ),
            409,
        )
    except sqlite3.Error:
        current_app.logger.exception("Database error creating FAQ.")
        return jsonify({"success": False, "error": "Database operation failed."}), 503


@admin_bp.route("/api/admin/faqs/<int:faq_id>", methods=["PUT"])
@login_required
def update_faq_api(faq_id: int):
    """Update an existing FAQ in SQLite and refresh the NLP model."""
    payload = request.get_json(silent=True)
    question, answer, category = _validate_faq_payload(payload)
    if not question:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Question, answer, and category are required (question <= 500 chars, category <= 100 chars).",
                }
            ),
            400,
        )

    try:
        updated = update_faq(
            faq_id=faq_id, question=question, answer=answer, category=category
        )
        if not updated:
            return jsonify({"success": False, "error": "FAQ not found."}), 404
        model_count = chatbot_engine.refresh_model()
        faq = fetch_faq_by_id(faq_id)
        return jsonify(
            {
                "success": True,
                "message": "FAQ updated and NLP model refreshed.",
                "faq": faq,
                "model_faq_count": model_count,
            }
        )
    except sqlite3.IntegrityError:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Another FAQ with this question already exists.",
                }
            ),
            409,
        )
    except sqlite3.Error:
        current_app.logger.exception("Database error updating FAQ.")
        return jsonify({"success": False, "error": "Database operation failed."}), 503


@admin_bp.route("/api/admin/faqs/<int:faq_id>", methods=["DELETE"])
@login_required
def delete_faq_api(faq_id: int):
    """Delete an FAQ from SQLite and refresh the NLP model."""
    try:
        deleted = delete_faq(faq_id)
        if not deleted:
            return jsonify({"success": False, "error": "FAQ not found."}), 404
        model_count = chatbot_engine.refresh_model()
        return jsonify(
            {
                "success": True,
                "message": "FAQ deleted and NLP model refreshed.",
                "model_faq_count": model_count,
            }
        )
    except sqlite3.Error:
        current_app.logger.exception("Database error deleting FAQ.")
        return jsonify({"success": False, "error": "Database operation failed."}), 503


@admin_bp.route("/api/admin/refresh-model", methods=["POST"])
@login_required
def refresh_model_api():
    """Manually trigger an NLP TF-IDF model refresh from SQLite."""
    try:
        count = chatbot_engine.refresh_model()
        return jsonify(
            {
                "success": True,
                "message": f"NLP model refreshed with {count} FAQs.",
                "faq_count": count,
            }
        )
    except sqlite3.Error:
        current_app.logger.exception("Database error refreshing NLP model.")
        return jsonify({"success": False, "error": "Database operation failed."}), 503


@admin_bp.route("/api/admin/test-chat", methods=["POST"])
@login_required
def test_chat_api():
    """Test chatbot matching in admin UI with category and similarity diagnostics."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("question"), str):
        return jsonify({"success": False, "error": "Question is required."}), 400

    question = payload["question"].strip()
    if not question:
        return jsonify({"success": False, "error": "Question cannot be empty."}), 400

    raw_threshold = payload.get("threshold")
    threshold = None
    if raw_threshold is not None and raw_threshold != "":
        try:
            threshold = float(raw_threshold)
            if not (0.0 <= threshold <= 1.0):
                return (
                    jsonify(
                        {
                            "success": False,
                            "error": "Threshold must be between 0.0 and 1.0.",
                        }
                    ),
                    400,
                )
        except (TypeError, ValueError):
            return (
                jsonify({"success": False, "error": "Invalid threshold value."}),
                400,
            )

    try:
        result = chatbot_engine.get_response(
            question, log_to_db=False, threshold=threshold
        )
        return jsonify({"success": True, "question": question, **result})
    except sqlite3.Error:
        current_app.logger.exception("Database error in admin test-chat.")
        return jsonify({"success": False, "error": "Database operation failed."}), 503


@admin_bp.route("/api/admin/chats", methods=["GET"])
@login_required
def recent_chats_api():
    """Return recent chat history and unanswered query counts."""
    try:
        return jsonify(
            {
                "success": True,
                "stats": fetch_dashboard_stats(),
                "recent_chats": fetch_recent_chats(limit=25),
                "unanswered": fetch_unanswered_queries(limit=25),
            }
        )
    except sqlite3.Error:
        current_app.logger.exception("Database error fetching chat logs.")
        return jsonify({"success": False, "error": "Database operation failed."}), 503
