"""NLP preprocessing, TF-IDF matching, and labeled evaluation tests."""

import pytest

from config import Config
from database.seed_data import SAMPLE_FAQS
from nlp.model import FAQTFIDFModel
from nlp.preprocessing import preprocess_tokens


@pytest.fixture(scope="module")
def fitted_model() -> FAQTFIDFModel:
    model = FAQTFIDFModel(threshold=Config.SIMILARITY_THRESHOLD)
    faqs_with_ids = [
        {"faq_id": idx + 1, **faq} for idx, faq in enumerate(SAMPLE_FAQS)
    ]
    model.fit(faqs_with_ids)
    return model


def test_preprocessing_steps():
    tokens = preprocess_tokens("What are the Library Timings & Rules?!")
    assert "library" in tokens
    assert "time" in tokens
    assert "rule" in tokens
    assert "what" not in tokens
    assert "the" not in tokens


def test_exact_faq_question(fitted_model: FAQTFIDFModel):
    result = fitted_model.query("What are the library timings?")
    assert result["matched"] is True
    assert result["matched_category"] == "Library"
    assert result["similarity_score"] >= 0.85
    assert "8:30 AM" in result["answer"]


def test_similar_question_different_wording(fitted_model: FAQTFIDFModel):
    result = fitted_model.query("Which degree programs can students enroll in?")
    assert result["matched"] is True
    assert result["matched_category"] == "Courses"
    assert result["similarity_score"] >= Config.SIMILARITY_THRESHOLD


def test_typo_in_user_question(fitted_model: FAQTFIDFModel):
    result = fitted_model.query("What are the libary timmings?")
    assert result["matched"] is True
    assert result["matched_category"] == "Library"
    assert result["similarity_score"] >= Config.SIMILARITY_THRESHOLD


def test_unknown_question_returns_fallback(fitted_model: FAQTFIDFModel):
    result = fitted_model.query("What is the recipe for baking a chocolate cake?")
    assert result["matched"] is False
    assert result["answer"] == Config.FALLBACK_RESPONSE
    assert result["similarity_score"] < Config.SIMILARITY_THRESHOLD


def test_empty_input_rejected(fitted_model: FAQTFIDFModel):
    result = fitted_model.query("   ")
    assert result["matched"] is False
    assert result["similarity_score"] == 0.0
    assert result["answer"] == "Please enter a valid question."


def test_labeled_dataset_evaluation(fitted_model: FAQTFIDFModel):
    """Evaluate NLP matching accuracy on a labeled 20-query test set."""
    labeled_cases = [
        # (query, expected_matched, expected_category_or_None)
        ("What courses are available?", True, "Courses"),
        ("How can I apply for admission?", True, "Admissions"),
        ("What is the fee structure?", True, "Fees"),
        ("Does the college provide hostel facilities?", True, "Hostel"),
        ("What are the placement opportunities?", True, "Placements"),
        ("Where is the college located?", True, "General information"),
        ("What are the library timings?", True, "Library"),
        ("When do admissions start for new students?", True, "Admissions"),
        ("Tell me about merit scholarships and financial aid", True, "Scholarships"),
        ("What attendance percentage is needed for semester exams?", True, "Examinations"),
        ("Does the college run bus routes for students?", True, "Transportation"),
        ("Do professors guide student research projects?", True, "Faculty"),
        ("What annual technical and cultural fests happen?", True, "Events"),
        ("How to aply for admision?", True, "Admissions"),
        ("What is the libary timming?", True, "Library"),
        ("Are hostle rooms available with wifi?", True, "Hostel"),
        ("Who won the FIFA World Cup in 2022?", False, None),
        ("What is the recipe for chocolate pasta?", False, None),
        ("How do I tune a guitar string?", False, None),
        ("Predict tomorrow's stock market price", False, None),
    ]

    correct = 0
    for query, exp_matched, exp_cat in labeled_cases:
        res = fitted_model.query(query)
        if exp_matched:
            if res["matched"] is True and res["matched_category"] == exp_cat:
                correct += 1
        else:
            if res["matched"] is False:
                correct += 1

    accuracy = correct / len(labeled_cases)
    assert accuracy >= 0.85, f"Expected >= 85% accuracy, got {accuracy:.2%}"


def test_nlp_analysis_contains_real_pipeline_details_and_top3(fitted_model: FAQTFIDFModel):
    result = fitted_model.query("What are the library timings?")
    analysis = result["nlp_analysis"]

    assert analysis["original_question"] == "What are the library timings?"
    assert analysis["tokenized_words"] == ["what", "are", "the", "library", "timings"]
    assert analysis["stopwords_removed"] == ["what", "are", "the"]
    assert analysis["lemmatized_words"] == ["library", "time"]
    assert analysis["preprocessed_question"] == "library time"
    assert analysis["matched_faq_question"] == "What are the library timings?"
    assert "Vectorized" in analysis["tfidf_status"]
    assert analysis["similarity_score"] == result["similarity_score"]
    assert analysis["similarity_threshold"] == Config.SIMILARITY_THRESHOLD
    assert analysis["matching_decision"] == "Matched"
    assert analysis["fallback_reason"] is None

    top3 = analysis["top_matches"]
    assert len(top3) == 3
    assert [m["rank"] for m in top3] == [1, 2, 3]
    assert top3[0]["similarity_score"] >= top3[1]["similarity_score"] >= top3[2]["similarity_score"]


def test_nlp_analysis_includes_fallback_reason_when_unmatched(fitted_model: FAQTFIDFModel):
    result = fitted_model.query("Who won the FIFA World Cup in 2022?")
    analysis = result["nlp_analysis"]

    assert analysis["matching_decision"] == "Fallback"
    assert analysis["matched_faq_question"] is None
    assert analysis["fallback_reason"] is not None
    assert "threshold" in analysis["fallback_reason"].lower()
    assert len(analysis["top_matches"]) == 3
