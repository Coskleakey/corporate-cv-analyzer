"""
config.py — Centralised configuration for the CV Analyzer Flask app.

All environment variables are read here. app.py pulls from this class
so no os.getenv() calls are scattered across the codebase.

Usage in app.py:
    from config import Config
    app.config.from_object(Config)

Environment tiers:
    DevelopmentConfig  — debug on, verbose logging
    ProductionConfig   — debug off, tighter CORS, gunicorn-ready
    TestingConfig      — in-memory, no external calls
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Base configuration — shared across all environments."""

    # ── Flask core ─────────────────────────────────────────────────────────
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
    DEBUG: bool = False
    TESTING: bool = False

    # ── File upload ────────────────────────────────────────────────────────
    MAX_CONTENT_LENGTH: int = 10 * 1024 * 1024   # 10 MB
    ALLOWED_EXTENSIONS: set = {"pdf"}
    UPLOAD_FOLDER: str = os.path.join(os.path.dirname(__file__), "uploads")

    # ── CORS ───────────────────────────────────────────────────────────────
    # Comma-separated origins, e.g. "http://localhost:5173,https://app.example.com"
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:5173")

    # ── Google Gemini LLM ──────────────────────────────────────────────────
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    LLM_TIMEOUT_SECONDS: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "30"))

    # ── Logging ────────────────────────────────────────────────────────────
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    @staticmethod
    def init_app(app):
        """Hook for environment-specific app initialisation."""
        # Ensure upload folder exists at startup
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


class DevelopmentConfig(Config):
    """Local development — debug on, all origins allowed."""
    DEBUG = True
    CORS_ORIGINS = "*"
    LOG_LEVEL = "DEBUG"


class ProductionConfig(Config):
    """Production — debug off, strict CORS, expects real SECRET_KEY."""
    DEBUG = False
    LOG_LEVEL = "WARNING"

    @classmethod
    def init_app(cls, app):
        Config.init_app(app)
        # Warn loudly if secret key is still the default
        if app.config["SECRET_KEY"] == "dev-secret-change-in-production":
            import warnings
            warnings.warn(
                "SECRET_KEY is set to the default development value. "
                "Set a strong SECRET_KEY environment variable before deploying.",
                stacklevel=2,
            )


class TestingConfig(Config):
    """Test suite — no LLM calls, small upload limit."""
    TESTING = True
    DEBUG = True
    GEMINI_API_KEY = ""          # ensure LLM is never called in tests
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024   # 1 MB


# ── Config selector ────────────────────────────────────────────────────────────
config: dict = {
    "development": DevelopmentConfig,
    "production":  ProductionConfig,
    "testing":     TestingConfig,
    "default":     DevelopmentConfig,
}