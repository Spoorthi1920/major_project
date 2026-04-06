"""GaiaGuard Telangana — Flask application factory."""

from __future__ import annotations

import logging

from flask import Flask, jsonify
from flask_cors import CORS

from app.alerts_service import init_mail
from app.config import Config
from app.db_contacts import init_db
from app.routes import bp

logger = logging.getLogger(__name__)


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.setdefault("JSON_SORT_KEYS", False)

    init_mail(app)
    try:
        init_db()
    except Exception:
        logger.exception("Contacts DB init failed (continuing)")

    app.register_blueprint(bp)

    CORS(
        app,
        resources={r"/*": {"origins": ["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000"]}},
        supports_credentials=True,
        allow_headers=["Content-Type", "X-Admin-Token"],
    )

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "GaiaGuard Telangana"})

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def server_err(e):
        return jsonify({"error": "Internal server error"}), 500

    return app
