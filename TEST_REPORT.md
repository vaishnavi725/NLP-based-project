# Testing & NLP Evaluation Report

## 1. Test Environment Summary

- **Python**: `3.13.15` (`venv`)
- **Database**: Built-in `sqlite3` (real temporary SQLite databases via `pytest` `tmp_path` + live `database/college_faq.db`)
- **Test Runner**: `pytest 9.2.0`
- **NLP Stack**: `nltk 3.10.4`, `scikit-learn 1.9.1`, `numpy 2.5.5`

---

## 2. Functional Test Case Results

| Test Case ID | Test Scenario | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Correct FAQ question (`"What courses are available?"`) | Matches `Courses` FAQ from SQLite | Matched `Courses` (`score = 1.0000`) and logged in `Chat_History` | **PASS** |
| **TC-02** | Similar question with different wording | Matches expected category above `0.30` | Matched `Courses` (`score = 0.4424`) | **PASS** |
| **TC-03** | Typo in user's question (`"What are the libary timmings?"`) | Maps typo and matches `Library` FAQ | Matched `Library` (`score = 0.4590`) | **PASS** |
| **TC-04** | Unknown question | Returns fallback message & logs `is_answered = 0` | Returned fallback response & logged unanswered row | **PASS** |
| **TC-05** | Empty input | Rejected cleanly with HTTP `400` | Returned HTTP `400` | **PASS** |
| **TC-06** | FAQ addition (`POST /api/admin/faqs`) | Inserts into SQLite `FAQ`, refreshes TF-IDF model | Created (`201`) and immediately answerable via `/api/chat` | **PASS** |
| **TC-07** | FAQ modification (`PUT /api/admin/faqs/<id>`) | Updates SQLite row and refreshes TF-IDF model | Updated (`200`) and updated answer returned by `/api/chat` | **PASS** |
| **TC-08** | FAQ deletion (`DELETE /api/admin/faqs/<id>`) | Deletes SQLite row and refreshes TF-IDF model | Deleted (`200`) | **PASS** |
| **TC-09** | Admin login (`POST /login`) | Verifies bcrypt password hash from `Admin` table | Returned `200`; `/admin/dashboard` returned `200` | **PASS** |
| **TC-10** | Invalid admin login | Rejects with HTTP `401` | Returned `401` | **PASS** |
| **TC-11** | Unauthorized dashboard/API access | Redirects `/admin/dashboard` to `/login`; returns `401` on `/api/admin/faqs` | `302` redirect and `401` JSON | **PASS** |
| **TC-12** | SQLite auto-init, idempotent seeding & safe error handling | Creates `FAQ`, `Admin`, `Chat_History`, inserts `116` FAQs once, hides internal DB paths on error | All `116` FAQs seeded without duplicates; error test returned `503` without internal path leak | **PASS** |

---

## 3. Labeled NLP Evaluation Results

Executed command: `venv\Scripts\python.exe -m nlp.evaluate`

- **Dataset Size**: 22 labeled test queries (18 in-domain queries including paraphrases and typos + 4 out-of-domain negative queries)
- **Calculated Accuracy**: **22/22 (100.00%)**
- **Precision / Recall / F1**: **100.00% / 100.00% / 100.00%**
