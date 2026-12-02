# API Documentation — Smart College FAQ Chatbot

Base URL (local development): `http://127.0.0.1:5000`

---

## 1. Public & Chatbot Endpoints

### `GET /api/health`
Returns Flask server status, NLTK resource readiness, MySQL connection status, loaded FAQ count, and similarity threshold.

- **Response (`200 OK` or `503 Service Unavailable` if NLTK is missing):**
```json
{
  "status": "ok",
  "flask": true,
  "nltk_ready": true,
  "nltk_message": "All required NLTK resources are available.",
  "db_connected": true,
  "db_message": "Connected to MySQL database successfully.",
  "faq_count": 116,
  "similarity_threshold": 0.3
}
```

### `GET /api/suggested-questions`
Returns the starter suggested questions and available FAQ categories from MySQL.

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
Processes a natural-language question using the NLTK + TF-IDF + Cosine Similarity pipeline and logs the interaction in `chat_history`.

- **Request Body (`application/json`):**
```json
{
  "question": "What are the library timings?"
}
```
- **Success Response (`200 OK`):**
```json
{
  "success": true,
  "question": "What are the library timings?",
  "answer": "[Sample College Info] The Central Library operates Monday to Saturday from 8:30 AM to 8:00 PM...",
  "matched": true,
  "matched_faq_id": 65,
  "matched_category": "Library",
  "similarity_score": 1.0
}
```
- **Error Responses:**
  - `400 Bad Request`: Empty, non-string, or >500-character question.
  - `503 Service Unavailable`: Database unavailable when initializing/querying.

---

## 2. Authentication Endpoints

### `POST /login`
Authenticates an admin user and creates a Flask-Login session cookie. Supports both form submission and JSON (`Content-Type: application/json`).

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
Creates a new FAQ in MySQL and automatically refreshes the NLP TF-IDF model.
- **Request Body:**
```json
{
  "question": "Does the college have an astronomy club?",
  "answer": "[Sample College Info] Yes, the astronomy club meets weekly.",
  "category": "Events"
}
```
- **Responses:** `201 Created`, `400 Bad Request`, `409 Conflict` (duplicate question).

### `PUT /api/admin/faqs/<faq_id>`
Updates an existing FAQ and automatically refreshes the NLP TF-IDF model.
- **Responses:** `200 OK`, `400 Bad Request`, `404 Not Found`, `409 Conflict`.

### `DELETE /api/admin/faqs/<faq_id>`
Deletes an FAQ and automatically refreshes the NLP TF-IDF model.
- **Responses:** `200 OK`, `404 Not Found`.

### `POST /api/admin/refresh-model`
Manually reloads all FAQs from MySQL and rebuilds the TF-IDF matrix.

### `POST /api/admin/test-chat`
Tests a question in the Admin Testing Interface without logging it to `chat_history`, returning full NLP diagnostics (`matched`, `matched_faq_id`, `matched_question`, `matched_category`, `similarity_score`, `processed_query`).
- **Request Body:**
```json
{
  "question": "How do I get hostel accommodation?",
  "threshold": 0.3
}
```

### `GET /api/admin/chats`
Returns summary dashboard statistics, recent conversations, and unanswered user queries.
