"""Application configuration loaded from environment variables."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration for the Smart College FAQ Chatbot."""

    _raw_secret = os.getenv("SECRET_KEY", "").strip()
    SECRET_KEY = (
        _raw_secret
        if _raw_secret and _raw_secret != "change_this_secret_key"
        else secrets.token_hex(32)
    )

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "college_faq_db")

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
