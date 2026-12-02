"""Evaluate NLP FAQ matching accuracy on a labeled test dataset."""

from typing import Any

from config import Config
from database.seed_data import SAMPLE_FAQS
from nlp.model import FAQTFIDFModel

LABELED_TEST_SET: list[tuple[str, bool, str | None]] = [
    ("What courses are available?", True, "Courses"),
    ("How can I apply for admission?", True, "Admissions"),
    ("What is the fee structure?", True, "Fees"),
    ("Does the college provide hostel facilities?", True, "Hostel"),
    ("What are the placement opportunities?", True, "Placements"),
    ("Where is the college located?", True, "General information"),
    ("What are the library timings?", True, "Library"),
    ("Which degree programs can students enroll in?", True, "Courses"),
    ("When do admissions start for new students?", True, "Admissions"),
    ("Tell me about merit scholarships and financial aid", True, "Scholarships"),
    ("What attendance percentage is needed for semester exams?", True, "Examinations"),
    ("Does the college run bus routes for students?", True, "Transportation"),
    ("Do professors guide student research projects?", True, "Faculty"),
    ("What annual technical and cultural fests happen?", True, "Events"),
    ("How to aply for admision?", True, "Admissions"),
    ("What is the libary timming?", True, "Library"),
    ("Are hostle rooms available with wifi?", True, "Hostel"),
    ("What are placment oportunities?", True, "Placements"),
    ("Who won the FIFA World Cup in 2022?", False, None),
    ("What is the recipe for chocolate pasta?", False, None),
    ("How do I tune a guitar string?", False, None),
    ("Predict tomorrow's stock market price", False, None),
]


def run_evaluation(threshold: float | None = None) -> dict[str, Any]:
    """Run labeled NLP evaluation and return calculated metrics."""
    active_threshold = threshold if threshold is not None else Config.SIMILARITY_THRESHOLD
    model = FAQTFIDFModel(threshold=active_threshold)
    faqs = [{"faq_id": idx + 1, **faq} for idx, faq in enumerate(SAMPLE_FAQS)]
    model.fit(faqs)

    results = []
    correct = 0
    tp = fp = tn = fn = 0

    for query, expected_matched, expected_category in LABELED_TEST_SET:
        pred = model.query(query)
        pred_matched = pred["matched"]
        pred_cat = pred["matched_category"]

        if expected_matched:
            is_correct = pred_matched and (pred_cat == expected_category)
            if pred_matched:
                tp += 1
            else:
                fn += 1
        else:
            is_correct = not pred_matched
            if not pred_matched:
                tn += 1
            else:
                fp += 1

        if is_correct:
            correct += 1

        results.append(
            {
                "query": query,
                "expected_matched": expected_matched,
                "expected_category": expected_category,
                "predicted_matched": pred_matched,
                "predicted_category": pred_cat,
                "similarity_score": pred["similarity_score"],
                "correct": is_correct,
            }
        )

    total = len(LABELED_TEST_SET)
    accuracy = correct / total if total else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    return {
        "total": total,
        "correct": correct,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "threshold": active_threshold,
        "details": results,
    }


if __name__ == "__main__":
    summary = run_evaluation()
    print(f"Threshold: {summary['threshold']}")
    print(
        f"Accuracy: {summary['correct']}/{summary['total']} ({summary['accuracy']:.2%}) | "
        f"Precision: {summary['precision']:.2%} | Recall: {summary['recall']:.2%} | F1: {summary['f1']:.2%}"
    )
    print("-" * 96)
    for row in summary["details"]:
        status = "PASS" if row["correct"] else "FAIL"
        print(
            f"[{status}] {row['query']:54s} | exp={str(row['expected_category']):19s} "
            f"| pred={str(row['predicted_category']):19s} | score={row['similarity_score']:.4f}"
        )
