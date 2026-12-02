# Installation Guide — Smart College FAQ Chatbot

This guide covers complete environment setup, dependency installation, NLTK dataset setup, MySQL initialization, application startup, and troubleshooting.

---

## 1. Software Prerequisites

| Software | Requirement | Verified Status on This Machine | Official Download Link |
| :--- | :--- | :--- | :--- |
| **Python** | 3.11+ | Installed (`Python 3.13.15`) | https://www.python.org/downloads/ |
| **Visual Studio Code** | Latest | Installed (`1.148.0`) | https://code.visualstudio.com/download |
| **MySQL Server** | 8.0+ | Installed & Running (`MySQL Server 8.4` v8.4.3, service `MySQL84`; `mysql.exe` not on `PATH`) | https://dev.mysql.com/downloads/mysql/ |
| **MySQL Workbench** | 8.0+ | **Not properly installed** (`MySQLWorkbench.exe` missing from `C:\Program Files\MySQL\MySQL Workbench 8.0\`) | https://dev.mysql.com/downloads/workbench/ |
| **Git** | Latest | Installed (`2.56.0.windows.2`) | https://git-scm.com/downloads |
| **Postman** | Latest | **Not installed** | https://www.postman.com/downloads/ |

### Manual Installation Notes for Missing / Incomplete Software

1. **MySQL Workbench**: Download and run the official installer from https://dev.mysql.com/downloads/workbench/ (or repair via `MySQL Installer for Windows`).
2. **Postman**: Download and install Postman Desktop from https://www.postman.com/downloads/ for testing REST API endpoints (`/api/chat`, `/api/admin/faqs`, `/login`).
3. **Optional `mysql` CLI on Windows PATH**: Add `C:\Program Files\MySQL\MySQL Server 8.4\bin` to your Windows System `Path` environment variable so `mysql` runs directly in PowerShell/CMD without typing the full path.

---

## 2. Python Virtual Environment Setup

Create and activate a virtual environment inside the project directory:

### Windows (PowerShell / CMD)

```powershell
python -m venv venv
venv\Scripts\activate
```

### Linux / macOS

```bash
python3 -m venv venv
source venv/bin/activate
```

---

## 3. Dependency Installation

Upgrade `pip` and install all packages listed in `requirements.txt`:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Verify installed packages:

```powershell
pip list
```

---

## 4. NLTK Resource Setup

Download and verify the required NLTK resources (`punkt`, `punkt_tab`, `stopwords`, `wordnet`, `omw-1.4`) into the virtual environment:

```powershell
python setup_nltk.py
```

Expected output:

```text
punkt downloaded successfully
punkt_tab downloaded successfully
stopwords downloaded successfully
wordnet downloaded successfully
omw-1.4 downloaded successfully
Functional NLP check passed (tokens=6, lemma('courses')='course')
```

---

## 5. MySQL Configuration

1. Ensure the MySQL Windows service (`MySQL84` or `MySQL80`) is running.
2. Create your local `.env` file by copying `.env.example` (never commit `.env` to GitHub):

```powershell
Copy-Item .env.example .env
```

3. Edit `.env` and fill in your actual MySQL password and a strong `SECRET_KEY`:

```env
SECRET_KEY=replace_with_a_long_random_secret_key
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_actual_mysql_password
DB_NAME=college_faq_db
SIMILARITY_THRESHOLD=0.30
ADMIN_USERNAME=admin
ADMIN_PASSWORD=
```

4. *(Optional manual SQL setup via MySQL CLI or Workbench)*:

```sql
CREATE DATABASE college_faq_db;
```

```bash
mysql -u root -p college_faq_db < database/schema.sql
```

*(Note: `python -m database.seed_data` also creates `college_faq_db` and applies `database/schema.sql` automatically.)*

---

## 6. Database Initialization & Secure Admin Creation

Run the initialization script with the virtual environment activated:

```powershell
python -m database.seed_data
```

This script:
1. Connects to MySQL using `.env` credentials.
2. Creates the `college_faq_db` database if it does not exist.
3. Creates `faqs`, `admins`, and `chat_history` tables from `database/schema.sql`.
4. Inserts **116 sample college FAQ records** across 12 categories idempotently.
5. Creates the initial administrator account securely:
   - If `ADMIN_PASSWORD` is left blank in `.env` (recommended), the script securely prompts you to enter and confirm a password (minimum 8 characters) using `getpass` without echoing characters or storing plaintext passwords in source code.
   - Password hashes are stored using `Flask-Bcrypt`.

---

## 7. Running the Application

```powershell
# Activate virtual environment
venv\Scripts\activate

# Install requirements
pip install -r requirements.txt

# Initialize database and sample FAQs
python -m database.seed_data

# Start Flask application
python app.py
```

Open your browser at:

- **Student Chatbot UI**: `http://127.0.0.1:5000`
- **Admin Login**: `http://127.0.0.1:5000/login`
- **Health Check API**: `http://127.0.0.1:5000/api/health`

---

## 8. Troubleshooting Common Errors

| Issue | Likely Cause | Resolution |
| :--- | :--- | :--- |
| `mysql : The term 'mysql' is not recognized` | MySQL `bin` directory is not in Windows `PATH` | Add `C:\Program Files\MySQL\MySQL Server 8.4\bin` to System `PATH` or use `"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe"` |
| `1045 (28000): Access denied for user 'root'@'localhost'` | Missing or incorrect `DB_PASSWORD` in `.env` | Create `.env` from `.env.example` and enter your actual MySQL `root` password |
| `2003 (HY000): Can't connect to MySQL server` | MySQL service is stopped | Start `MySQL84` in Windows Services (`services.msc`) |
| `LookupError: Resource 'punkt_tab' not found` | NLTK datasets not downloaded | Run `python setup_nltk.py` inside the active `venv` |
| `401 Unauthorized` on `/api/admin/*` | Not authenticated as admin | Log in via `/login` with your created admin credentials |
