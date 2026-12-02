# API Documentation — Smart College FAQ Chatbot

Base URL (local development): `http://127.0.0.1:5000`

---

## 1. Public & Chatbot Endpoints

### `GET /api/health`
Returns Flask server status, NLTK resource readiness, SQLite connection status, loaded FAQ count, and similarity threshold.

- **Response (`200 OK` or `503 Service Unavailable` if NLTK is missing):**
```json
{
  "status": "ok",
  "flask": true,
  "nltk_ready": true,
  "nltk_message": "All required NLTK resources are available.",
  "db_connected": true,
  "db_message": "Connected to SQLite database successfully.",
  "faq_count": 116,
  "similarity_threshold": 0.3
}
```

### `GET /api/suggested-questions`
Returns the starter suggested questions and available FAQ categories from SQLite.

- **Response (`200 OK`):**
```json
{
  "suggested_questions": [
    "What courses are available?",
    "How can I apply for admission?"
  ],
  "categories": ["Admissions", "Courses", "Events", "Examinations"]
}
```

### `POST /api/chat`
Processes a natural-language question using the NLTK + TF-IDF + Cosine Similarity pipeline and logs the interaction in `Chat_History`.

- **Request Body (`application/json`):**
```json
{
  "question": "What courses are available?"
}
```
- **Success Response (`200 OK`):**
```json
{
  "success": true,
  "question": "What courses are available?",
  "answer": "[Sample College Info] The college offers undergraduate and postgraduate programs including B.Tech (CSE, ECE, Mechanical, Civil), BCA, BBA, B.Com, B.Sc Data Science, M.Tech, MCA, and MBA.",
  "matched": true,
  "matched_faq_id": 11,
  "matched_category": "Courses",
  "similarity_score": 1.0,
  "nlp_analysis": {
    "original_question": "What courses are available?",
    "preprocessed_question": "course available",
    "tokenized_words": ["what", "courses", "are", "available"],
    "stopwords_removed": ["what", "are"],
    "lemmatized_words": ["course", "available"],
    "matched_faq_question": "What courses are available?",
    "tfidf_status": "Vectorized (3 active TF-IDF feature(s) out of ...)",
    "similarity_score": 1.0,
    "similarity_threshold": 0.3,
    "matching_decision": "Matched",
    "fallback_reason": null,
    "top_matches": [
      {
        "rank": 1,
        "question": "What courses are available?",
        "category": "Courses",
        "similarity_score": 1.0,
        "meets_threshold": true
      }
    ]
  }
}
```
- **Error Responses:**
  - `400 Bad Request`: Empty, non-string, or >500-character question.
  - `503 Service Unavailable`: Generic safe message if the database is temporarily unavailable.

---

## 2. Authentication Endpoints

### `POST /login`
Authenticates an admin user against the `Admin` table and creates a Flask-Login session cookie. Supports both form submission and JSON (`Content-Type: application/json`).

- **Request Body (`application/json`):**
```json
{
  "username": "admin",
  "password": "your_admin_password"
}
```
- **Responses:**
  - `200 OK`: `{"success": true, "message": "Login successful.", "username": "admin"}`
  - `400 Bad Request`: Missing username or password.
  - `401 Unauthorized`: Invalid credentials.

### `GET /logout` | `POST /logout`
Ends the authenticated admin session. Requires login.

---

## 3. Protected Admin Endpoints (`@login_required`)

Unauthenticated requests to `/api/admin/*` return `401 Unauthorized` JSON; browser requests to `/admin/*` redirect (`302`) to `/login`.

### `GET /api/admin/faqs?category=all&search=`
Lists FAQs with optional category and keyword filtering.

### `POST /api/admin/faqs`
Creates a new FAQ in SQLite and automatically refreshes the NLP TF-IDF model.

### `PUT /api/admin/faqs/<faq_id>`
Updates an existing FAQ in SQLite and automatically refreshes the NLP TF-IDF model.

### `DELETE /api/admin/faqs/<faq_id>`
Deletes an FAQ from SQLite and automatically refreshes the NLP TF-IDF model.

### `POST /api/admin/refresh-model`
Manually reloads all FAQs from SQLite and rebuilds the TF-IDF matrix.

### `POST /api/admin/test-chat`
Tests a question in the Admin Testing Interface without logging it to `Chat_History`, returning full NLP diagnostics (`matched`, `matched_faq_id`, `matched_question`, `matched_category`, `similarity_score`, `processed_query`).

### `GET /api/admin/chats`
Returns summary dashboard statistics, recent conversations, and unanswered user queries from `Chat_History`.
