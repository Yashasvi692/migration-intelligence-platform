# Security Testing — P10.7.4

## Automated Tests

### Permission Validation (22 tests)

```bash
python -m pytest tests/test_permissions.py -v
```

### End-to-End Auth Tests

```bash
python -m pytest tests/test_e2e.py -v
```

## Security Audit

```bash
python backend/scripts/security_audit.py
python backend/scripts/secret_validator.py
```

## Dependency Vulnerability Scan

### CI Pipeline

Runs automatically on every push:

```bash
pip install pip-audit
pip-audit -r backend/requirements.txt
```

### Manual Scan

```bash
pip install pip-audit
pip-audit -r backend/requirements.txt
```

## Threat Model Coverage

| Threat                     | Mitigation                 | Verified By         |
| -------------------------- | -------------------------- | ------------------- |
| Unauthorized API access    | JWT + permission system    | Permission tests    |
| Secret key exposure        | .env gitignore + validator | secret_validator.py |
| Injection attacks          | SQLAlchemy + Pydantic      | Validation tests    |
| Dependency vulnerabilities | pip-audit in CI            | CI pipeline         |
| Rate limit bypass          | IP-based rate limiter      | Rate limiter tests  |
| Data exposure in logs      | Structured logging         | Code review         |

## Security Headers

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- `Cache-Control: no-store`

## Rate Limiting

- Default: 60 requests per minute per IP
- Disabled in test environment
- Returns 429 when exceeded
