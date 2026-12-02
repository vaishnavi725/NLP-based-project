"""Text preprocessing pipeline using NLTK for tokenization, stopwords, and lemmatization."""

import difflib
import re
from functools import lru_cache
from typing import Any

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

_NEGATION_WORDS = {"no", "nor", "not"}

# Lightweight academic domain canonicalization after lemmatization
_DOMAIN_SYNONYMS = {
    "program": "course",
    "degree": "course",
    "syllabus": "curriculum",
    "situate": "locate",
    "address": "locate",
    "campus": "college",
    "start": "open",
    "begin": "open",
    "enroll": "admission",
    "tuition": "fee",
    "charge": "fee",
    "cost": "fee",
    "bus": "transport",
    "professor": "faculty",
    "teacher": "faculty",
    "lecturer": "faculty",
    "exam": "examination",
    "test": "examination",
    "fest": "event",
    "festival": "event",
    "cultural": "event",
    "technical": "event",
    "dorm": "hostel",
    "accommodation": "hostel",
}


def ensure_nltk_resources() -> None:
    """Verify required NLTK corpora/tokenizers are available."""
    required = [
        (["tokenizers/punkt", "tokenizers/punkt.zip"], "punkt"),
        (["tokenizers/punkt_tab", "tokenizers/punkt_tab.zip"], "punkt_tab"),
        (["corpora/stopwords", "corpora/stopwords.zip"], "stopwords"),
        (["corpora/wordnet", "corpora/wordnet.zip"], "wordnet"),
        (["corpora/omw-1.4", "corpora/omw-1.4.zip"], "omw-1.4"),
    ]
    for paths, name in required:
        found = False
        for path in paths:
            try:
                nltk.data.find(path)
                found = True
                break
            except LookupError:
                continue
        if not found:
            raise RuntimeError(
                f"Missing NLTK resource '{name}'. Run 'python setup_nltk.py' first."
            )


@lru_cache(maxsize=1)
def _get_stopwords() -> set[str]:
    ensure_nltk_resources()
    words = set(stopwords.words("english"))
    return words - _NEGATION_WORDS


@lru_cache(maxsize=1)
def _get_lemmatizer() -> WordNetLemmatizer:
    ensure_nltk_resources()
    return WordNetLemmatizer()


def clean_text(text: str) -> str:
    """Step 2 & 3: Lowercase text and remove special characters."""
    lowered = text.lower().strip()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


def correct_typos(tokens: list[str], vocabulary: set[str], cutoff: float = 0.78) -> list[str]:
    """Map out-of-vocabulary tokens to close FAQ vocabulary matches for typo tolerance."""
    if not tokens or not vocabulary:
        return tokens

    vocab_list = sorted(vocabulary)
    corrected: list[str] = []
    for token in tokens:
        if token in vocabulary or token.isdigit() or len(token) < 4:
            corrected.append(token)
            continue
        matches = difflib.get_close_matches(token, vocab_list, n=1, cutoff=cutoff)
        corrected.append(matches[0] if matches else token)
    return corrected


def analyze_preprocessing(
    text: str, vocabulary: set[str] | None = None
) -> dict[str, Any]:
    """Run Steps 2-6 and return intermediate tokens, removed stopwords, and lemmas."""
    if not text or not isinstance(text, str):
        return {
            "original_question": "" if text is None else str(text),
            "cleaned_question": "",
            "tokenized_words": [],
            "stopwords_removed": [],
            "lemmatized_words": [],
            "preprocessed_question": "",
        }

    cleaned = clean_text(text)
    if not cleaned:
        return {
            "original_question": text,
            "cleaned_question": "",
            "tokenized_words": [],
            "stopwords_removed": [],
            "lemmatized_words": [],
            "preprocessed_question": "",
        }

    ensure_nltk_resources()
    tokens = word_tokenize(cleaned)
    stop_words = _get_stopwords()
    lemmatizer = _get_lemmatizer()

    stopwords_removed: list[str] = []
    lemmatized: list[str] = []

    for token in tokens:
        if token in stop_words:
            stopwords_removed.append(token)
            continue
        if len(token) <= 1 and not token.isdigit():
            continue
        lemma = lemmatizer.lemmatize(token)
        lemma = lemmatizer.lemmatize(lemma, pos="v")
        lemma = _DOMAIN_SYNONYMS.get(lemma, lemma)
        lemmatized.append(lemma)

    if vocabulary:
        lemmatized = correct_typos(lemmatized, vocabulary)

    return {
        "original_question": text,
        "cleaned_question": cleaned,
        "tokenized_words": tokens,
        "stopwords_removed": stopwords_removed,
        "lemmatized_words": lemmatized,
        "preprocessed_question": " ".join(lemmatized),
    }


def preprocess_tokens(text: str) -> list[str]:
    """Steps 2-6: Lowercase, clean, tokenize, remove stopwords, and lemmatize."""
    return analyze_preprocessing(text)["lemmatized_words"]


def preprocess_text(text: str, vocabulary: set[str] | None = None) -> str:
    """Return space-joined preprocessed tokens, optionally applying typo correction."""
    return analyze_preprocessing(text, vocabulary=vocabulary)["preprocessed_question"]
