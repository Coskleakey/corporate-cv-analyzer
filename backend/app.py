"""
app.py — Entry point for the CV Analyzer Flask application.

Registers blueprints, configures CORS, and delegates all settings
to config.py. Run directly for development; use gunicorn for production.

  Development:  python app.py
  Production:   gunicorn "app:create_app()" --workers 4 --bind 0.0.0.0:5000
"""

import logging
import os

from flask import Flask
from flask_cors import CORS

from config import config as config_map


def create_app(env: str | None = None) -> Flask:
    """
    Application factory.

    Args:
        env: One of 'development', 'production', 'testing'.
             Falls back to the FLASK_ENV environment variable,
             then to 'development'.
    """
    app = Flask(__name__)

    # ── Load config tier ───────────────────────────────────────────────────
    env = env or os.getenv("FLASK_ENV", "development")
    cfg = config_map.get(env, config_map["default"])
    app.config.from_object(cfg)
    cfg.init_app(app)

    # ── Logging ────────────────────────────────────────────────────────────
    logging.basicConfig(
        level=getattr(logging, app.config["LOG_LEVEL"], logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # ── CORS ───────────────────────────────────────────────────────────────
    origins = app.config["CORS_ORIGINS"]
    # Accept either "*" or a comma-separated list of origins
    origins_list = origins if origins == "*" else [o.strip() for o in origins.split(",")]
    CORS(app, resources={r"/api/*": {"origins": origins_list}})

    # ── Blueprints ─────────────────────────────────────────────────────────
    from routes.analyze import analyze_bp
    app.register_blueprint(analyze_bp, url_prefix="/api")

    # ── Health check ───────────────────────────────────────────────────────
    @app.get("/health")
    def health():
        return {"status": "ok", "service": "CV Analyzer API", "env": env}, 200

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=5000)