# Smart College FAQ Chatbot Using NLP

An end-to-end web application that answers college student questions in natural language using Python, Flask, NLTK, Scikit-learn (TF-IDF + Cosine Similarity), Bootstrap 5, and Python's built-in **SQLite (`sqlite3`)**—with zero external database servers or paid LLM APIs required.

---

## 1. Project Introduction

Prospective and current college students routinely ask repetitive questions regarding admissions, courses, fee structures, scholarships, examination rules, hostel accommodation, library timings, campus buses, and placements. The **Smart College FAQ Chatbot** provides instant conversational responses through a responsive web interface backed by an NLP similarity engine, SQLite persistence (`database/college_faq.db`), and an authenticated Admin Dashboard.

> **Disclaimer:** All 116 pre-seeded FAQ records represent clearly marked **sample college data** for demonstration and academic evaluation.

---

## 2. Technologies Used

- **Frontend**: HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3
- **Backend**: Python 3.13, Flask 3.1, Flask-Login, Flask-Bcrypt, Flask-Cors
- **NLP**: NLTK (`punkt`, `punkt_tab`, `stopwords`, `wordnet`, `omw-1.4`), Scikit-learn (`TfidfVectorizer`, `cosine_similarity`), NumPy
- **Database**: SQLite (`sqlite3` built into Python, stored at `database/college_faq.db`)
- **Testing & Tooling**: Pytest, Git, VS Code

---

## 3. System Architecture & NLP Workflow

1. Receive user question via `POST /api/chat`.
2. Lowercase and clean special characters.
3. Tokenize via `nltk.word_tokenize`.
4. Remove English stopwords (retaining key negations `no`, `nor`, `not`).
5. Lemmatize (`WordNetLemmatizer`) + apply lightweight domain canonicalization + fuzzy typo correction (`difflib`).
6. Transform query and stored SQLite FAQ questions into TF-IDF vectors (`ngram_range=(1, 2)`).
7. Calculate cosine similarity across stored FAQs.
8. Return the matching answer if `similarity_score >= SIMILARITY_THRESHOLD` (`0.30`); otherwise return the college office fallback message and log as unanswered in `Chat_History`.

---

## 4. Database Design (`database/schema.sql`)

- **`FAQ`**: `faq_id` (PK), `question` (UNIQUE), `answer`, `category` (INDEX), `created_at`, `updated_at`
- **`Admin`**: `admin_id` (PK), `username` (UNIQUE), `password_hash`, `created_at`
- **`Chat_History`**: `chat_id` (PK), `user_question`, `bot_response`, `matched_faq_id` (FK -> `FAQ.faq_id` `ON DELETE SET NULL`), `matched_category`, `similarity_score`, `is_answered`, `created_at`

---

## 5. Quick Start

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python setup_nltk.py
python -m database.seed_data   # Creates secure admin password interactively
python app.py
```

Open `http://127.0.0.1:5000` in your browser.
