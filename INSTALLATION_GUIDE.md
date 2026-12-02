# Installation Guide — Smart College FAQ Chatbot

This guide covers complete environment setup, dependency installation, NLTK dataset setup, automatic SQLite database initialization, application startup, and troubleshooting.

---

## 1. Software Prerequisites

| Software | Requirement | Status |
| :--- | :--- | :--- |
| **Python** | 3.11+ | Installed (`Python 3.13.15`, includes built-in `sqlite3`) |
| **Visual Studio Code** | Latest | Installed (`1.148.0`) |
| **Git** | Latest | Installed (`2.56.0.windows.2`) |
| **Postman** *(optional for API testing)* | Latest | https://www.postman.com/downloads/ |

---

## 2. Python Virtual Environment Setup

Create and activate a virtual environment inside the project directory:

```powershell
python -m venv venv
venv\Scripts\activate
```

---

## 3. Dependency Installation

Upgrade `pip` and install all packages listed in [requirements.txt](file:///c:/Users/kannu/OneDrive/Desktop/nlp%20cce2/requirements.txt):

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 4. NLTK Resource Setup

Download and verify the required NLTK resources (`punkt`, `punkt_tab`, `stopwords`, `wordnet`, `omw-1.4`) into the virtual environment:

```powershell
python setup_nltk.py
```

---

## 5. Environment Configuration

Create your local `.env` file from [.env.example](file:///c:/Users/kannu/OneDrive/Desktop/nlp%20cce2/.env.example) (never commit `.env` to Git):

```env
SECRET_KEY=change_this_secret_key
DATABASE_PATH=database/college_faq.db
SIMILARITY_THRESHOLD=0.30
ADMIN_USERNAME=admin
ADMIN_PASSWORD=
```

---

## 6. SQLite Database Initialization & Secure Admin Setup

When `python app.py` starts, `init_database()` automatically:
1. Creates `database/college_faq.db` if it does not exist.
2. Applies [database/schema.sql](file:///c:/Users/kannu/OneDrive/Desktop/nlp%20cce2/database/schema.sql) (`FAQ`, `Admin`, `Chat_History`).
3. Seeds **116 sample FAQ records** if the `FAQ` table is empty (never inserting duplicates on restart).

To create your initial administrator account securely (no hardcoded passwords in source code), run:

```powershell
python -m database.seed_data
```

When prompted, enter and confirm an admin password (minimum 8 characters), or set `ADMIN_PASSWORD` in `.env` before starting the app.

---

## 7. Running the Application

```powershell
venv\Scripts\activate
python app.py
```

Open your browser at:
- **Student Chatbot UI**: `http://127.0.0.1:5000`
- **Admin Login**: `http://127.0.0.1:5000/login`
- **Health Check API**: `http://127.0.0.1:5000/api/health`

