# Deployment Guide

## Prerequisites

- Python 3.12+
- Node.js 18+
- Docker (optional, for containerized deployment)

## Quick Start (Development)

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp ../.env.example ../.env
python -m migration_intelligence.main

# Frontend
cd frontend
npm install
npm run dev
```

## Docker Deployment

```bash
docker-compose up -d
```

## Production Deployment

### Environment Variables

| Variable            | Description                   | Default                                                                        |
| ------------------- | ----------------------------- | ------------------------------------------------------------------------------ |
| `APP_ENV`           | Environment name              | `development`                                                                  |
| `APP_DEBUG`         | Enable debug mode             | `true`                                                                         |
| `APP_HOST`          | Bind address                  | `0.0.0.0`                                                                      |
| `APP_PORT`          | HTTP port                     | `8000`                                                                         |
| `APP_SECRET_KEY`    | JWT signing key               | Required in production                                                         |
| `APP_ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost,127.0.0.1`                                                          |
| `APP_CORS_ORIGINS`  | Comma-separated CORS origins  | `http://localhost:5173`                                                        |
| `APP_RATE_LIMIT`    | Max requests per minute       | `60`                                                                           |
| `DATABASE_URL`      | Database connection URL       | `postgresql+asyncpg://postgres:postgres@localhost:5432/migration_intelligence` |

### Security Checklist

- [ ] Generate a unique `APP_SECRET_KEY`
- [ ] Set `APP_DEBUG=false`
- [ ] Configure `APP_ALLOWED_HOSTS`
- [ ] Configure `APP_CORS_ORIGINS`
- [ ] Copy `.env.example` to `.env` and fill values
- [ ] Run `python backend/scripts/security_audit.py`
- [ ] Run `python backend/scripts/secret_validator.py`

### Database Migration

The application uses PostgreSQL with SQLAlchemy (asyncpg driver). Tables are auto-created on startup via `Base.metadata.create_all`. Schema migrations are managed with Alembic (`backend/alembic.ini`).

```bash
cd backend
alembic upgrade head
```

Tests run against a dedicated PostgreSQL test database (`migration_intelligence_test`), created automatically when the test suite starts.

## Monitoring

- Health check: `GET /health`
- Metrics: `GET /api/v1/admin/metrics`
- Audit logs: `GET /api/v1/audit/logs`
