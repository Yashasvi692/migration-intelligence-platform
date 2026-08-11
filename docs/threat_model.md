# Threat Model — P10.1.1

## Assets

| Asset             | Description                    | Sensitivity |
| ----------------- | ------------------------------ | ----------- |
| User credentials  | Login/password pairs           | Critical    |
| JWT tokens        | Session tokens for API access  | Critical    |
| Project data      | Migration project information  | High        |
| Knowledge items   | Validated migration knowledge  | High        |
| Evidence packages | Retrieved external evidence    | Medium      |
| Configuration     | App settings including secrets | Critical    |
| Audit logs        | User action records            | Medium      |

## Threat Agents

| Agent              | Capability                           | Motivation                     |
| ------------------ | ------------------------------------ | ------------------------------ |
| External attacker  | Network access, public API           | Data theft, service disruption |
| Authenticated user | Valid API token, limited permissions | Unauthorized data access       |
| Privileged insider | Admin access                         | Data exfiltration              |

## Threats

### T1 — Unauthorized API Access

- **Risk**: High
- **Mitigation**: JWT authentication, permission-based authorization, rate limiting
- **Verification**: Permission test suite (22 tests)

### T2 — Secret Key Exposure

- **Risk**: Critical
- **Mitigation**: .env in gitignore, secret validation script, production key check
- **Verification**: Security audit script

### T3 — Injection Attacks

- **Risk**: High
- **Mitigation**: SQLAlchemy parameterized queries, Pydantic input validation
- **Verification**: Input validation tests

### T4 — Dependency Vulnerabilities

- **Risk**: Medium
- **Mitigation**: pip-audit in CI pipeline, pinned dependencies
- **Verification**: CI pipeline check

### T5 — Rate Limiting Bypass

- **Risk**: Low
- **Mitigation**: Per-IP rate limiting, host header validation
- **Verification**: Rate limiter test

### T6 — Data Exposure via Logs

- **Risk**: Medium
- **Mitigation**: Structured logging without sensitive fields, correlation IDs only

## Data Flow

```
User → Auth → JWT Token → API → Permission Check → Service → Repository → DB
         ↓                                                              ↓
    Audit Log                                                      Backup
```

## Assumptions

- Network perimeter security (firewall, TLS termination) handled by infrastructure
- Secrets rotated periodically via operational procedures
- Database access restricted to application service account
