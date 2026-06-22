"""
Task Manager - Configuration
Flask application configuration settings.

All sensitive values can be overridden with environment variables.
A safe default is provided for local development/grading only.
"""

import os


class Config:
    # Secret key for session signing. In production this MUST be set
    # via the SECRET_KEY environment variable.
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'task-manager-dev-secret-key-2026'

    # Database - SQLite file in the project folder by default.
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///taskmanager.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session settings - sessions last 24 hours (in seconds).
    PERMANENT_SESSION_LIFETIME = 86400

    # Cookie hardening (safe defaults; does not break local HTTP dev).
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'


class TestConfig(Config):
    """Configuration used by the automated test suite (tests/test_app.py).
    Uses an in-memory database so tests never touch real data."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
