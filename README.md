# Bookstore API

A production-style **async REST API** for a bookstore — FastAPI, SQLAlchemy 2.0 (async), and PostgreSQL. JWT authentication implemented from scratch, role-based access control, cursor + offset pagination, rate limiting, and Alembic migrations.

## Features

- **Auth** — register, login, refresh, logout (refresh-token revocation), `/me`. JWT (HS256) signed and verified by hand in `app/core/security.py`; passwords hashed with bcrypt.
- **RBAC** — `user` vs `admin`; book create/update/delete require admin.
- **Books API** — list with filtering (author, min price), sorting, and both cursor and offset pagination; get / create / update / delete.
- **Data model** — authors, publishers, books, tags (many-to-many), reviews (cascade delete), users — async SQLAlchemy 2.0 with typed `Mapped` columns and a JSONB metadata column.
- **Middleware** — request IDs, request/response logging, timing headers, and per-IP rate limiting (separate, stricter limits for `/auth/*`).
- **Errors** — typed domain exceptions mapped to consistent JSON error envelopes.
- **Migrations** — Alembic, 6 incremental revisions.

## Architecture

```
app/
├── core/         # config (pydantic-settings) + JWT/password security
├── db/           # async engine/session + SQLAlchemy models
├── routers/      # auth + books endpoints
├── schemas/      # Pydantic v2 request/response models (generic ApiResponse[T])
├── middleware/   # request id, logging, timing, rate limiting
├── exceptions/   # domain errors + handlers
└── dependencies/ # pagination + sorting deps
alembic/          # migrations
```

## Quickstart (Docker)

```bash
SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))") docker compose up --build
```

Compose starts Postgres, runs `alembic upgrade head`, then serves the API. Open:

- Swagger — http://localhost:8000/docs
- Health — http://localhost:8000/health

## Local development

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

export SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
export DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/bookstore

alembic upgrade head
uvicorn app.main:app --reload
```

### Configuration

All settings come from the environment (`app/core/config.py`):

| Variable | Default | Notes |
|---|---|---|
| `SECRET_KEY` | — (required) | JWT signing key — startup fails if unset |
| `DATABASE_URL` | local Postgres | `postgresql+asyncpg://…` |
| `DB_ECHO` | `false` | log SQL |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | |

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q          # JWT + password unit tests run without a database
```

Integration tests that hit a real Postgres are skipped unless `TEST_DATABASE_URL` is set. CI runs ruff + the unit suite on every push.

## Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/auth/register` | – | Create a user |
| `POST` | `/auth/login` | – | Get access + refresh tokens |
| `POST` | `/auth/refresh` | – | New access token |
| `POST` | `/auth/logout` | – | Revoke a refresh token |
| `GET` | `/auth/me` | bearer | Current user |
| `GET` | `/books` | bearer | List / filter / sort / paginate |
| `GET` | `/books/{id}` | bearer | Get one |
| `POST` | `/books` | admin | Create |
| `PATCH` | `/books/{id}` | admin | Update |
| `DELETE` | `/books/{id}` | admin | Delete |
| `GET` | `/health`, `/ready` | – | Liveness / readiness |

## Tech stack

FastAPI · SQLAlchemy 2.0 (async) · PostgreSQL · Alembic · Pydantic v2 · bcrypt · Docker · pytest · GitHub Actions

## License

MIT — see [LICENSE](LICENSE).
