"""Test configuration.

Set required settings *before* the app package is imported, so unit tests
can run without a real .env file (e.g. in CI). The database engine is created
lazily and never connects during unit tests.
"""

import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/bookstore",
)
