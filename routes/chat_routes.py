"""Public chatbot UI and REST API routes."""

import sqlite3

from flask import Blueprint, current_app, jsonify, render_template, request

from config import Config
from database.db_connection import fetch_categories, test_connection
from nlp.chatbot_engine import chatbot_engine
from nlp.preprocessing import ensure_nltk_resources

chat_bp = Blueprint("chat", __name__)


@chat_bp.route("/", methods=["GET"])
def index():
    """Serve the main student chatbot interface."""
    categories: list[str] = []
    try:
        categories = fetch_categories()
    except sqlite3.Error:
        categories = []

    return render_template(
        "index.html",
        suggested_questions=Config.SUGGESTED_QUESTIONS,
        categories=categories,
    )


@chat_bp.route("/api/health", methods=["GET"])
def health():
    """Report service, NLTK, NLP model, and SQLite connectivity health."""
    db_ok, db_msg = test_connection()
    nltk_ok = True
    nltk_msg = "All required NLTK resources are available."
    try:
        ensure_nltk_resources()
    except RuntimeError as exc:
        nltk_ok = False
        nltk_msg = str(exc)

    status_code = 200 if nltk_ok else 503
    return (
        jsonify(
            {
                "status": "ok" if (db_ok and nltk_ok) else "degraded",
                "flask": True,
                "nltk_ready": nltk_ok,
                "nltk_message": nltk_msg,
                "db_connected": db_ok,
                "db_message": db_msg,
                "faq_count": chatbot_engine.faq_count,
                "similarity_threshold": chatbot_engine.threshold,
            }
        ),
        status_code,
    )


@chat_bp.route("/api/suggested-questions", methods=["GET"])
def suggested_questions():
    """Return suggested questions and available FAQ categories."""
    categories: list[str] = []
    try:
        categories = fetch_categories()
    except sqlite3.Error:
        categories = []

    return jsonify(
        {
            "suggested_questions": Config.SUGGESTED_QUESTIONS,
            "categories": categories,
        }
    )


@chat_bp.route("/api/chat", methods=["POST"])
def chat():
    """Process a student's natural-language question and return the NLP match."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Invalid JSON payload."}), 400

    question = payload.get("question")
    if not isinstance(question, str) or not question.strip():
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Please enter a non-empty question.",
                }
            ),
            400,
        )

    cleaned_question = question.strip()
    if len(cleaned_question) > 500:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Question must be 500 characters or fewer.",
                }
            ),
            400,
        )

    try:
        result = chatbot_engine.get_response(cleaned_question, log_to_db=True)
    except sqlite3.Error:
        current_app.logger.exception("Database error while answering chat request.")
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Chatbot service is temporarily unable to access the database. Please try again later.",
                }
            ),
            503,
        )
    except RuntimeError as exc:
        return jsonify({"success": False, "error": str(exc)}), 500

    return jsonify(
        {
            "success": True,
            "question": cleaned_question,
            "answer": result["answer"],
            "matched": result["matched"],
            "matched_faq_id": result["matched_faq_id"],
            "matched_category": result["matched_category"],
            "similarity_score": result["similarity_score"],
            "nlp_analysis": result["nlp_analysis"],
        }
    )
