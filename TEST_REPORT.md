# Testing & NLP Evaluation Report

## 1. Test Environment Summary

- **Python**: `3.13.15` (virtual environment `venv`)
- **Test Runner**: `pytest 9.2.0`
- **NLP Stack**: `nltk 3.10.4`, `scikit-learn 1.9.1`, `numpy 2.5.5`
- **Database Note**: Application/API/CRUD tests (`tests/test_chat.py`) run against an in-memory repository mock so all routes, auth guards, and model refresh flows are verified without requiring plaintext MySQL credentials in code. Live MySQL connectivity (`tests/test_database.py::test_mysql_live_connectivity`) is skipped until `.env` is configured with the user's MySQL password.

---

## 2. Functional Test Case Results

| Test Case ID | Test Scenario | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Correct FAQ question (`"What are the library timings?"`) | Matches `Library` FAQ with high similarity (`>= 0.85`) | Matched `Library` FAQ (`score = 1.0000`) | **PASS** |
| **TC-02** | Similar question with different wording (`"Which degree programs can students enroll in?"`) | Matches `Courses` FAQ above `0.30` threshold | Matched `Courses` FAQ (`score = 0.4424`) | **PASS** |
| **TC-03** | Typo in user's question (`"What are the libary timmings?"`) | Typo normalization maps tokens and matches `Library` FAQ | Matched `Library` FAQ (`score = 0.4590`) | **PASS** |
| **TC-04** | Unknown question (`"What is the recipe for baking a chocolate cake?"`) | Score below `0.30`, returns fallback office message | Returned exact fallback response (`matched = False`) | **PASS** |
| **TC-05** | Empty input (`"   "`) | Rejected cleanly with validation message / HTTP `400` | NLP returns validation prompt; `/api/chat` returns `400` | **PASS** |
| **TC-06** | FAQ addition (`POST /api/admin/faqs`) | Inserts FAQ, refreshes NLP model, immediately answerable | Created (`201`) and matched by `/api/chat` | **PASS** |
| **TC-07** | FAQ modification (`PUT /api/admin/faqs/<id>`) | Updates FAQ record and refreshes NLP model | Updated (`200`) with new answer reflected | **PASS** |
| **TC-08** | FAQ deletion (`DELETE /api/admin/faqs/<id>`) | Removes FAQ record and refreshes NLP model | Deleted (`200`) | **PASS** |
| **TC-09** | Admin login (`POST /login` with valid credentials) | Authenticates hashed password and grants dashboard access | Returned `200`, `/admin/dashboard` returned `200` | **PASS** |
| **TC-10** | Invalid admin login (`POST /login` with wrong password) | Rejects login with HTTP `401` | Returned `401` (`success: false`) | **PASS** |
| **TC-11** | Unauthorized dashboard/API access | Redirects `/admin/dashboard` to `/login`; returns `401` for `/api/admin/faqs` | `/admin/dashboard` -> `302` to `/login`; `/api/admin/faqs` -> `401` | **PASS** |
| **TC-12** | Live MySQL database connectivity | Connects to `college_faq_db` with `.env` credentials | Skipped in automated run pending user `.env` MySQL password; schema/seed script verified (`116` FAQs, `3` tables); live probe to `127.0.0.1:3306` confirmed MySQL 8.4 is listening | **SKIPPED (Pending `.env` password)** |

---

## 3. Labeled NLP Evaluation Results

Executed command: `venv\Scripts\python.exe -m nlp.evaluate`

- **Dataset Size**: 22 labeled test queries (18 in-domain queries including paraphrases and typos + 4 out-of-domain negative queries)
- **Similarity Threshold**: `0.30`
- **Calculated Accuracy**: **22/22 (100.00%)**
- **Precision**: **100.00%**
- **Recall**: **100.00%**
- **F1 Score**: **100.00%**

| Query | Expected Category | Predicted Category | Cosine Similarity | Result |
| :--- | :--- | :--- | :--- | :--- |
| `What courses are available?` | Courses | Courses | `1.0000` | PASS |
| `How can I apply for admission?` | Admissions | Admissions | `1.0000` | PASS |
| `What is the fee structure?` | Fees | Fees | `1.0000` | PASS |
| `Does the college provide hostel facilities?` | Hostel | Hostel | `1.0000` | PASS |
| `What are the placement opportunities?` | Placements | Placements | `1.0000` | PASS |
| `Where is the college located?` | General information | General information | `1.0000` | PASS |
| `What are the library timings?` | Library | Library | `1.0000` | PASS |
| `Which degree programs can students enroll in?` | Courses | Courses | `0.4424` | PASS |
| `When do admissions start for new students?` | Admissions | Admissions | `0.7743` | PASS |
| `Tell me about merit scholarships and financial aid` | Scholarships | Scholarships | `0.6717` | PASS |
| `What attendance percentage is needed for semester exams?` | Examinations | Examinations | `0.5170` | PASS |
| `Does the college run bus routes for students?` | Transportation | Transportation | `0.6027` | PASS |
| `Do professors guide student research projects?` | Faculty | Faculty | `0.7075` | PASS |
| `What annual technical and cultural fests happen?` | Events | Events | `0.6159` | PASS |
| `How to aply for admision?` | Admissions | Admissions | `1.0000` | PASS |
| `What is the libary timming?` | Library | Library | `0.4590` | PASS |
| `Are hostle rooms available with wifi?` | Hostel | Hostel | `0.6776` | PASS |
| `What are placment oportunities?` | Placements | Placements | `1.0000` | PASS |
| `Who won the FIFA World Cup in 2022?` | None | None | `0.0000` | PASS |
| `What is the recipe for chocolate pasta?` | None | None | `0.0000` | PASS |
| `How do I tune a guitar string?` | None | None | `0.0000` | PASS |
| `Predict tomorrow's stock market price` | None | None | `0.0000` | PASS |
