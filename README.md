# Smart College FAQ Chatbot Using NLP

An end-to-end web application that answers college student questions in natural language using Python, Flask, NLTK, Scikit-learn (TF-IDF + Cosine Similarity), Bootstrap 5, and MySQL—with no paid or external LLM APIs required.

---

## 1. Project Introduction

Prospective and current college students routinely ask repetitive questions regarding admissions, courses, fee structures, scholarships, examination rules, hostel accommodation, library timings, campus buses, and placements. The **Smart College FAQ Chatbot** provides instant, 24/7 conversational responses through a clean web interface backed by an NLP similarity engine and an authenticated Admin Dashboard for managing the FAQ knowledge base dynamically.

> **Disclaimer:** All 116 pre-seeded FAQ records represent clearly marked **sample college data** for demonstration and academic evaluation. Replace them via the Admin Dashboard or `database/seed_data.py` with verified institutional policies before live deployment.

---

## 2. Problem Statement

Students frequently struggle to locate specific rules across static college web pages, PDF prospectuses, and scattered noticeboards, while administrative helpdesks face high volumes of repetitive inquiries during admission and examination cycles. Keyword-only search fails when users phrase questions differently or make minor spelling errors.

---

## 3. Objectives

- Build an interactive, responsive web chatbot interface for students.
- Understand natural-language queries using an NLTK preprocessing pipeline, TF-IDF vectorization, and cosine similarity.
- Store FAQs, admin credentials, and conversation logs securely in MySQL.
- Provide an authenticated Admin Dashboard to create, edit, delete, search, and filter FAQs, inspect unanswered queries, and test NLP similarity scores.
- Automatically rebuild the TF-IDF model whenever FAQs are modified.

---

## 4. Existing System vs. Proposed System

### Existing System
- Static FAQ web pages requiring manual browsing.
- Exact keyword search that misses paraphrased questions or typos.
- Phone/in-person helpdesk queues limited to office hours.

### Proposed System
- Conversational UI with suggested question cards, typing indicator, and session chat history.
- Local NLP pipeline (lowercasing, cleaning, tokenization, stopword removal, WordNet lemmatization, domain normalization, typo tolerance, TF-IDF + cosine similarity).
- Configurable similarity threshold (`SIMILARITY_THRESHOLD=0.30`) with safe fallback handling and unanswered query logging.
- Role-protected Admin Dashboard that refreshes the live NLP model on every FAQ update.

---

## 5. Technologies Used

- **Frontend**: HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3
- **Backend**: Python 3.13, Flask 3.1, Flask-Login, Flask-Bcrypt, Flask-Cors
- **NLP**: NLTK (`punkt`, `punkt_tab`, `stopwords`, `wordnet`, `omw-1.4`), Scikit-learn (`TfidfVectorizer`, `cosine_similarity`), NumPy
- **Database**: MySQL 8.x (`mysql-connector-python`)
- **Testing & Tooling**: Pytest, Git, VS Code, Postman

---

## 6. System Architecture

```text
+-----------------------+        HTTP / JSON         +------------------------+
|  Student Browser UI   | <------------------------> |   Flask Web Server     |
|  (Bootstrap 5 + JS)   |                            |  (chat/auth/admin BPs) |
+-----------------------+                            +-----------+------------+
                                                                 |
                         +---------------------------------------+---------------------------------------+
                         |                                                                               |
                         v                                                                               v
        +-----------------------------------+                                           +---------------------------------+
        |        NLP Chatbot Engine         |                                           |       MySQL Database Layer      |
        |  - NLTK Preprocess & Lemmatize    | <---- loads / refreshes FAQs -------------|  - faqs                         |
        |  - Typo Correction (difflib)      |                                           |  - admins (bcrypt hashes)       |
        |  - TF-IDF Vectorizer (1,2-gram)   | ---- logs chat_history ------------------>|  - chat_history (FK -> faqs)    |
        |  - Cosine Similarity + Threshold  |                                           +---------------------------------+
        +-----------------------------------+
```

---

## 7. NLP Workflow

1. Receive the user's question (`POST /api/chat`).
2. Convert text to lowercase.
3. Remove special characters (`[^a-z0-9\s]`).
4. Tokenize sentences into words via `nltk.word_tokenize`.
5. Remove English stopwords (retaining key negations `no`, `nor`, `not`).
6. Apply `WordNetLemmatizer` (noun + verb passes) and lightweight domain canonicalization.
7. Apply gentle fuzzy vocabulary matching (`difflib`) for out-of-vocabulary typos.
8. Transform query and stored FAQ questions into TF-IDF vectors (`ngram_range=(1, 2)`).
9. Compute cosine similarity across all stored FAQs.
10. Return the top-matching answer if `score >= SIMILARITY_THRESHOLD`; otherwise return:
    `"Sorry, I couldn't understand your question. Please contact the college office for more information."`

---

## 8. Database Design

Defined in [database/schema.sql](database/schema.sql):

- **`faqs`**: `faq_id` (PK), `question` (UNIQUE), `answer`, `category` (INDEX), `created_at`, `updated_at`
- **`admins`**: `admin_id` (PK), `username` (UNIQUE), `password_hash`, `created_at`
- **`chat_history`**: `chat_id` (PK), `user_question`, `bot_response`, `matched_faq_id` (FK -> `faqs.faq_id` `ON DELETE SET NULL`), `matched_category`, `similarity_score` (`CHECK 0..1`), `is_answered`, `created_at`

---

## 9. Project Structure

```text
.
├── app.py
├── config.py
├── requirements.txt
├── setup_nltk.py
├── .env.example
├── .gitignore
├── README.md
├── INSTALLATION_GUIDE.md
├── API_DOCS.md
├── TEST_REPORT.md
├── database/
│   ├── __init__.py
│   ├── schema.sql
│   ├── db_connection.py
│   └── seed_data.py
├── nlp/
│   ├── __init__.py
│   ├── preprocessing.py
│   ├── model.py
│   ├── chatbot_engine.py
│   └── evaluate.py
├── routes/
│   ├── __init__.py
│   ├── chat_routes.py
│   ├── auth_routes.py
│   └── admin_routes.py
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   └── manage_faqs.html
├── static/
│   ├── css/style.css
│   ├── js/chatbot.js
│   ├── js/admin.js
│   └── images/college-logo.svg
└── tests/
    ├── __init__.py
    ├── test_nlp.py
    ├── test_chat.py
    └── test_database.py
```

---

## 10. Installation & Execution Commands

See [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md) for detailed prerequisites and troubleshooting.

```powershell
# 1. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# 2. Install Python dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Download NLTK resources
python setup_nltk.py

# 4. Configure environment variables (enter your MySQL password in .env)
Copy-Item .env.example .env

# 5. Initialize MySQL schema, 116 sample FAQs, and secure admin account
python -m database.seed_data

# 6. Run the Flask application
python app.py
```

Access the application at `http://127.0.0.1:5000`.

---

## 11. Documentation & Screenshots

- **API Documentation**: See [API_DOCS.md](API_DOCS.md).
- **Test & NLP Evaluation Report**: See [TEST_REPORT.md](TEST_REPORT.md).
- **UI Views**:
  - **Student Chatbot (`GET /`)**: Two-column responsive layout with welcome card, 7 suggested question buttons, topic badges, blue/white chat bubbles, typing indicator, and Clear Chat button.
  - **Admin Login (`GET /login`)**: Centered authentication card with bcrypt verification.
  - **Admin Dashboard (`GET /admin/dashboard`)**: 4 metric cards, live NLP testing panel showing matched category and cosine similarity score, unanswered questions table with quick-add FAQ modal, and recent conversation history.
  - **Manage FAQs (`GET /admin/faqs`)**: Searchable/filterable FAQ table with Add, Edit, and Delete modals that auto-refresh the NLP model.

---

## 12. Testing Results Summary

- **Pytest Suite (`venv\Scripts\python.exe -m pytest -v`)**: `16 passed, 1 skipped` (`test_mysql_live_connectivity` awaits `.env` MySQL credentials).
- **Labeled NLP Evaluation (`venv\Scripts\python.exe -m nlp.evaluate`)**: `22/22 (100.00%)` accuracy, `100.00%` precision, `100.00%` recall, `100.00%` F1 at threshold `0.30`.
- Full test matrix and per-query scores are documented in [TEST_REPORT.md](TEST_REPORT.md).

---

## 13. Limitations

- TF-IDF relies primarily on lexical and bigram overlap plus a domain synonym map rather than deep semantic embeddings, so highly unusual phrasing outside college vocabulary may fall back to the helpdesk prompt.
- Multi-turn conversational context (pronoun coreference across messages) is not modeled; each question is evaluated independently.
- English-only preprocessing and stopword filtering.

---

## 14. Future Enhancements

- Multilingual student query support.
- Sentence-transformer or hybrid semantic retrieval alongside TF-IDF for deeper paraphrasing.
- Analytics charts for daily query trends and top categories in the Admin Dashboard.
- Automated bulk CSV/JSON import and export for institutional FAQ updates.
