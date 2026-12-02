-- Smart College FAQ Chatbot SQLite Database Schema
-- Automatically applied to database/college_faq.db on startup

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS FAQ (
    faq_id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL UNIQUE,
    answer TEXT NOT NULL,
    category TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_faq_category ON FAQ(category);

CREATE TABLE IF NOT EXISTS Admin (
    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS Chat_History (
    chat_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_question TEXT NOT NULL,
    bot_response TEXT NOT NULL,
    matched_faq_id INTEGER NULL,
    matched_category TEXT NULL,
    similarity_score REAL NOT NULL DEFAULT 0.0 CHECK (similarity_score >= 0.0 AND similarity_score <= 1.0),
    is_answered INTEGER NOT NULL DEFAULT 1 CHECK (is_answered IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (matched_faq_id) REFERENCES FAQ(faq_id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_chat_created_at ON Chat_History(created_at);
CREATE INDEX IF NOT EXISTS idx_chat_is_answered ON Chat_History(is_answered);
