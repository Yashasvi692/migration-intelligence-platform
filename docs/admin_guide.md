# Administrator Guide — Migration Intelligence Platform

## Installation

See `deployment.md` for installation instructions.

## Configuration

All configuration is done through environment variables (`.env` file):

| Variable            | Purpose                                             |
| ------------------- | --------------------------------------------------- |
| `APP_SECRET_KEY`    | JWT signing key — **must be unique per deployment** |
| `APP_DEBUG`         | Enable debug mode (set to `false` in production)    |
| `APP_ALLOWED_HOSTS` | Restrict allowed hostnames                          |
| `APP_CORS_ORIGINS`  | Allowed CORS origins                                |
| `APP_RATE_LIMIT`    | Max requests per minute per IP                      |

## User Management

Users are currently defined in `services/auth.py`. To add/remove users:

1. Edit the `AuthService.__init__` method
2. Assign appropriate roles: `ADMIN`, `ANALYST`, `ENGINEER`, `VIEWER`
3. Restart the application

### Role Permissions

| Role     | Permissions                                   |
| -------- | --------------------------------------------- |
| Admin    | Full access to all features                   |
| Analyst  | Read/update projects, reports, metrics        |
| Engineer | Create/read/update projects, workflows, files |
| Viewer   | Read-only access to projects, files, metrics  |

## Backup and Restore

### Creating a Backup

```bash
python backend/scripts/backup.py backup
```

### Listing Backups

```bash
python backend/scripts/backup.py list
```

### Restoring

```bash
python backend/scripts/backup.py restore <backup_filename>
```

## Monitoring

### Health Check

```bash
curl http://localhost:8000/health
```

### Metrics

```bash
curl http://localhost:8000/api/v1/admin/metrics
```

### Audit Logs

```bash
curl -H "Authorization: Bearer <admin_token>" http://localhost:8000/api/v1/audit/logs
```

## Security

### Running Security Audit

```bash
python backend/scripts/security_audit.py
```

### Validating Secrets

```bash
python backend/scripts/secret_validator.py
```

## Maintenance

### Rebuild Semantic Index

The semantic search index is rebuilt automatically when new knowledge items are indexed. To force a rebuild:

```python
from migration_intelligence.services.semantic_index import build_index
await build_index(session)
```

### Log Rotation

Logs are output to stdout. Configure your container orchestration or process manager for log rotation.
