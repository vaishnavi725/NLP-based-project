"""TF-IDF vectorization and cosine similarity matching model."""

from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import Config
from nlp.preprocessing import preprocess_text, preprocess_tokens


class FAQTFIDFModel:
    """Matches natural-language questions against stored FAQ questions via TF-IDF."""

    def __init__(self, threshold: float | None = None) -> None:
        self.threshold = (
            float(threshold) if threshold is not None else Config.SIMILARITY_THRESHOLD
        )
        self.faqs: list[dict[str, Any]] = []
        self.vocabulary: set[str] = set()
        self.vectorizer: TfidfVectorizer | None = None
        self.tfidf_matrix = None

    def fit(self, faqs: list[dict[str, Any]]) -> int:
        """Fit TF-IDF vectorizer on the provided list of FAQ records."""
        self.faqs = list(faqs)
        self.vocabulary = set()

        if not self.faqs:
            self.vectorizer = None
            self.tfidf_matrix = None
            return 0

        corpus: list[str] = []
        for faq in self.faqs:
            tokens = preprocess_tokens(faq.get("question", ""))
            self.vocabulary.update(tokens)
            corpus.append(" ".join(tokens) if tokens else faq.get("question", "").lower())

        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
        return len(self.faqs)

    def query(
        self, user_question: str, threshold: float | None = None
    ) -> dict[str, Any]:
        """Find the best matching FAQ for a user question using cosine similarity."""
        active_threshold = float(threshold) if threshold is not None else self.threshold

        if not user_question or not user_question.strip():
            return {
                "matched": False,
                "answer": "Please enter a valid question.",
                "matched_faq_id": None,
                "matched_question": None,
                "matched_category": None,
                "similarity_score": 0.0,
                "processed_query": "",
            }

        if self.vectorizer is None or self.tfidf_matrix is None or not self.faqs:
            return {
                "matched": False,
                "answer": Config.FALLBACK_RESPONSE,
                "matched_faq_id": None,
                "matched_question": None,
                "matched_category": None,
                "similarity_score": 0.0,
                "processed_query": "",
            }

        processed_query = preprocess_text(user_question, vocabulary=self.vocabulary)
        if not processed_query:
            return {
                "matched": False,
                "answer": Config.FALLBACK_RESPONSE,
                "matched_faq_id": None,
                "matched_question": None,
                "matched_category": None,
                "similarity_score": 0.0,
                "processed_query": "",
            }

        query_vec = self.vectorizer.transform([processed_query])
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

        best_idx = int(np.argmax(similarities))
        best_score = float(similarities[best_idx])

        if best_score >= active_threshold:
            best_faq = self.faqs[best_idx]
            return {
                "matched": True,
                "answer": best_faq["answer"],
                "matched_faq_id": best_faq.get("faq_id"),
                "matched_question": best_faq.get("question"),
                "matched_category": best_faq.get("category"),
                "similarity_score": round(best_score, 4),
                "processed_query": processed_query,
            }

        return {
            "matched": False,
            "answer": Config.FALLBACK_RESPONSE,
            "matched_faq_id": None,
            "matched_question": None,
            "matched_category": None,
            "similarity_score": round(best_score, 4),
            "processed_query": processed_query,
        }
