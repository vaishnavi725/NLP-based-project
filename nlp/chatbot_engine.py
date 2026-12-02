"""Thread-safe chatbot engine coordinating SQLite FAQs, NLP model, and logging."""

import threading
from typing import Any

from config import Config
from database.db_connection import fetch_all_faqs, log_chat_interaction
from nlp.model import FAQTFIDFModel


class ChatbotEngine:
    """Manages FAQ loading, model refresh, query matching, and chat history persistence."""

    def __init__(self, threshold: float | None = None) -> None:
        self._lock = threading.RLock()
        self._model = FAQTFIDFModel(
            threshold=threshold if threshold is not None else Config.SIMILARITY_THRESHOLD
        )
        self._loaded = False

    @property
    def faq_count(self) -> int:
        with self._lock:
            return len(self._model.faqs)

    @property
    def threshold(self) -> float:
        with self._lock:
            return self._model.threshold

    def load_faqs(self, faqs: list[dict[str, Any]]) -> int:
        """Fit the NLP model from an explicit FAQ list (useful for tests or offline mode)."""
        with self._lock:
            count = self._model.fit(faqs)
            self._loaded = True
            return count

    def refresh_model(self) -> int:
        """Reload FAQs from SQLite and refit the TF-IDF model."""
        faqs = fetch_all_faqs()
        return self.load_faqs(faqs)

    def ensure_loaded(self) -> None:
        """Lazily load FAQs from SQLite if the model has not yet been fitted."""
        with self._lock:
            if not self._loaded:
                self.refresh_model()

    def get_response(
        self,
        user_question: str,
        log_to_db: bool = True,
        threshold: float | None = None,
    ) -> dict[str, Any]:
        """Answer a user question and optionally log the interaction to SQLite."""
        cleaned_input = (user_question or "").strip()
        if not cleaned_input:
            return {
                "matched": False,
                "answer": "Please enter a question before sending.",
                "matched_faq_id": None,
                "matched_question": None,
                "matched_category": None,
                "similarity_score": 0.0,
                "processed_query": "",
            }

        with self._lock:
            if not self._loaded:
                self.refresh_model()
            result = self._model.query(cleaned_input, threshold=threshold)

        if log_to_db:
            try:
                log_chat_interaction(
                    user_question=cleaned_input,
                    bot_response=result["answer"],
                    matched_faq_id=result["matched_faq_id"],
                    matched_category=result["matched_category"],
                    similarity_score=result["similarity_score"],
                    is_answered=result["matched"],
                )
            except Exception:
                # Avoid failing a chat response if chat logging encounters a transient error.
                pass

        return result


chatbot_engine = ChatbotEngine()
