"""Main Flask application entry point for the Smart College FAQ Chatbot."""

import sqlite3

from flask import Flask, jsonify, redirect, render_template, request, url_for
from flask_cors import CORS
from flask_login import LoginManager

from config import Config
from database.seed_data import init_database
from nlp.chatbot_engine import chatbot_engine
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp, bcrypt, load_admin_user
from routes.chat_routes import chat_bp


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    CORS(app, resources={r"/api/*": {"origins": "*"}})
    bcrypt.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in as an administrator to access this page."
    login_manager.login_message_category = "warning"
    login_manager.init_app(app)
    login_manager.user_loader(load_admin_user)

    @login_manager.unauthorized_handler
    def unauthorized():
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "Authentication required. Please log in as admin.",
                    }
                ),
                401,
            )
        return redirect(url_for("auth.login", next=request.path))

    app.register_blueprint(chat_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Endpoint not found."}), 404
        return (
            render_template(
                "index.html",
                suggested_questions=Config.SUGGESTED_QUESTIONS,
                categories=[],
            ),
            404,
        )

    @app.errorhandler(500)
    def internal_error(_error):
        return jsonify({"success": False, "error": "Internal server error."}), 500

    # Automatically initialize SQLite database, tables, sample FAQs, and NLP model.
    if not app.config.get("TESTING"):
        with app.app_context():
            try:
                init_database(interactive=False)
                chatbot_engine.refresh_model()
            except sqlite3.Error:
                app.logger.exception("Failed to initialize SQLite database on startup.")

    return app


if __name__ == "__main__":
    app = create_app()
    print("Smart College FAQ Chatbot running at: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
