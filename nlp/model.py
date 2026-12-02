"""TF-IDF vectorization and cosine similarity matching model."""

from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import Config
from nlp.preprocessing import analyze_preprocessing, preprocess_tokens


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

    def _build_analysis(
        self,
        original_question: str,
        prep: dict[str, Any],
        matched_faq_question: str | None,
        tfidf_status: str,
        similarity_score: float,
        active_threshold: float,
        matched: bool,
        fallback_reason: str | None,
        top_matches: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "original_question": original_question,
            "preprocessed_question": prep["preprocessed_question"],
            "tokenized_words": prep["tokenized_words"],
            "stopwords_removed": prep["stopwords_removed"],
            "lemmatized_words": prep["lemmatized_words"],
            "matched_faq_question": matched_faq_question,
            "tfidf_status": tfidf_status,
            "similarity_score": round(float(similarity_score), 4),
            "similarity_threshold": round(float(active_threshold), 4),
            "matching_decision": "Matched" if matched else "Fallback",
            "fallback_reason": fallback_reason,
            "top_matches": top_matches,
        }

    def query(
        self, user_question: str, threshold: float | None = None
    ) -> dict[str, Any]:
        """Find the best matching FAQ and compute full NLP analysis diagnostics."""
        active_threshold = float(threshold) if threshold is not None else self.threshold

        if not user_question or not user_question.strip():
            prep = analyze_preprocessing("")
            reason = "Empty or whitespace-only question provided."
            return {
                "matched": False,
                "answer": "Please enter a valid question.",
                "matched_faq_id": None,
                "matched_question": None,
                "matched_category": None,
                "similarity_score": 0.0,
                "processed_query": "",
                "nlp_analysis": self._build_analysis(
                    original_question=user_question or "",
                    prep=prep,
                    matched_faq_question=None,
                    tfidf_status="Not vectorized (empty input)",
                    similarity_score=0.0,
                    active_threshold=active_threshold,
                    matched=False,
                    fallback_reason=reason,
                    top_matches=[],
                ),
            }

        if self.vectorizer is None or self.tfidf_matrix is None or not self.faqs:
            prep = analyze_preprocessing(user_question)
            reason = "No FAQs are currently loaded in the TF-IDF model."
            return {
                "matched": False,
                "answer": Config.FALLBACK_RESPONSE,
                "matched_faq_id": None,
                "matched_question": None,
                "matched_category": None,
                "similarity_score": 0.0,
                "processed_query": prep["preprocessed_question"],
                "nlp_analysis": self._build_analysis(
                    original_question=user_question,
                    prep=prep,
                    matched_faq_question=None,
                    tfidf_status="Not vectorized (FAQ model not fitted)",
                    similarity_score=0.0,
                    active_threshold=active_threshold,
                    matched=False,
                    fallback_reason=reason,
                    top_matches=[],
                ),
            }

        prep = analyze_preprocessing(user_question, vocabulary=self.vocabulary)
        processed_query = prep["preprocessed_question"]
        total_features = self.tfidf_matrix.shape[1]

        if not processed_query:
            reason = "No meaningful keywords remained after stopword removal and preprocessing."
            return {
                "matched": False,
                "answer": Config.FALLBACK_RESPONSE,
                "matched_faq_id": None,
                "matched_question": None,
                "matched_category": None,
                "similarity_score": 0.0,
                "processed_query": "",
                "nlp_analysis": self._build_analysis(
                    original_question=user_question,
                    prep=prep,
                    matched_faq_question=None,
                    tfidf_status=f"Not vectorized (0 tokens remained; vocabulary size {total_features})",
                    similarity_score=0.0,
                    active_threshold=active_threshold,
                    matched=False,
                    fallback_reason=reason,
                    top_matches=[],
                ),
            }

        query_vec = self.vectorizer.transform([processed_query])
        active_features = int(query_vec.nnz)
        if active_features > 0:
            tfidf_status = (
                f"Vectorized ({active_features} active TF-IDF feature(s) out of {total_features})"
            )
        else:
            tfidf_status = (
                f"Vectorized (0 matching TF-IDF features out of {total_features})"
            )

        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        ranked_indices = np.argsort(similarities)[::-1]
        top_matches = [
            {
                "rank": rank,
                "question": self.faqs[int(idx)].get("question", ""),
                "category": self.faqs[int(idx)].get("category", ""),
                "similarity_score": round(float(similarities[int(idx)]), 4),
                "meets_threshold": float(similarities[int(idx)]) >= active_threshold,
            }
            for rank, idx in enumerate(ranked_indices[:3], start=1)
        ]

        best_idx = int(ranked_indices[0])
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
                "nlp_analysis": self._build_analysis(
                    original_question=user_question,
                    prep=prep,
                    matched_faq_question=best_faq.get("question"),
                    tfidf_status=tfidf_status,
                    similarity_score=best_score,
                    active_threshold=active_threshold,
                    matched=True,
                    fallback_reason=None,
                    top_matches=top_matches,
                ),
            }

        if active_features == 0:
            fallback_reason = (
                f"No query terms matched the FAQ TF-IDF vocabulary "
                f"(similarity {best_score:.4f} < threshold {active_threshold:.4f})."
            )
        else:
            fallback_reason = (
                f"Highest cosine similarity ({best_score:.4f}) is below the configured "
                f"threshold ({active_threshold:.4f})."
            )

        return {
            "matched": False,
            "answer": Config.FALLBACK_RESPONSE,
            "matched_faq_id": None,
            "matched_question": None,
            "matched_category": None,
            "similarity_score": round(best_score, 4),
            "processed_query": processed_query,
            "nlp_analysis": self._build_analysis(
                original_question=user_question,
                prep=prep,
                matched_faq_question=None,
                tfidf_status=tfidf_status,
                similarity_score=best_score,
                active_threshold=active_threshold,
                matched=False,
                fallback_reason=fallback_reason,
                top_matches=top_matches,
            ),
        }
