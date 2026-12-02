"""Application configuration loaded from environment variables."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _resolve_db_path() -> str:
    raw_path = os.getenv("DATABASE_PATH", "database/college_faq.db").strip()
    candidate = Path(raw_path) if raw_path else Path("database/college_faq.db")
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    return str(candidate)


class Config:
    """Base configuration for the Smart College FAQ Chatbot."""

    _raw_secret = os.getenv("SECRET_KEY", "").strip()
    SECRET_KEY = (
        _raw_secret
        if _raw_secret and _raw_secret != "change_this_secret_key"
        else secrets.token_hex(32)
    )

    DATABASE_PATH = _resolve_db_path()

    SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.30"))
    FALLBACK_RESPONSE = (
        "Sorry, I couldn't understand your question. "
        "Please contact the college office for more information."
    )

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    SUGGESTED_QUESTIONS = [
        "What courses are available?",
        "How can I apply for admission?",
        "What is the fee structure?",
        "Does the college provide hostel facilities?",
        "What are the placement opportunities?",
        "Where is the college located?",
        "What are the library timings?",
    ]
