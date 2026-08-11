# API Reference

## Base URL

All API endpoints are prefixed with `/api/v1/`.

## Authentication

Most endpoints require authentication via Bearer token.

```
Authorization: Bearer <token>
```

### Login

```
POST /api/v1/auth/login?username=admin&password=admin
```

Returns a token and user role.

### Current User

```
GET /api/v1/auth/me
```

## Projects

| Method | Path                    | Description    |
| ------ | ----------------------- | -------------- |
| POST   | `/api/v1/projects`      | Create project |
| GET    | `/api/v1/projects`      | List projects  |
| GET    | `/api/v1/projects/{id}` | Get project    |
| PATCH  | `/api/v1/projects/{id}` | Update project |
| DELETE | `/api/v1/projects/{id}` | Delete project |

## Project Configuration

| Method | Path                           | Description   |
| ------ | ------------------------------ | ------------- |
| PUT    | `/api/v1/projects/{id}/config` | Upsert config |
| GET    | `/api/v1/projects/{id}/config` | Get config    |
| PATCH  | `/api/v1/projects/{id}/config` | Update config |
| DELETE | `/api/v1/projects/{id}/config` | Delete config |

## Project Lifecycle

| Method | Path                                         | Description       |
| ------ | -------------------------------------------- | ----------------- |
| POST   | `/api/v1/projects/{id}/lifecycle/transition` | Transition status |
| POST   | `/api/v1/projects/{id}/lifecycle/archive`    | Archive project   |
| GET    | `/api/v1/projects/{id}/lifecycle/history`    | Get history       |

## Workflows

| Method | Path                             | Description      |
| ------ | -------------------------------- | ---------------- |
| POST   | `/api/v1/workflows`              | Create workflow  |
| GET    | `/api/v1/workflows`              | List workflows   |
| GET    | `/api/v1/workflows/{id}`         | Get workflow     |
| POST   | `/api/v1/workflows/{id}/execute` | Execute workflow |
| POST   | `/api/v1/workflows/{id}/cancel`  | Cancel workflow  |

## Reporting

| Method | Path                                 | Description   |
| ------ | ------------------------------------ | ------------- |
| POST   | `/api/v1/projects/{id}/reports`      | Create report |
| GET    | `/api/v1/projects/{id}/reports`      | List reports  |
| GET    | `/api/v1/projects/{id}/reports/{id}` | Get report    |
| PATCH  | `/api/v1/projects/{id}/reports/{id}` | Update report |
| DELETE | `/api/v1/projects/{id}/reports/{id}` | Delete report |

## Admin

| Method | Path                    | Description   |
| ------ | ----------------------- | ------------- |
| GET    | `/health`               | Health check  |
| GET    | `/api/v1/admin/config`  | Get config    |
| PUT    | `/api/v1/admin/config`  | Update config |
| GET    | `/api/v1/admin/metrics` | Get metrics   |

## Audit

| Method | Path                  | Description     |
| ------ | --------------------- | --------------- |
| GET    | `/api/v1/audit/logs`  | Get audit logs  |
| GET    | `/api/v1/audit/stats` | Get audit stats |

## Files

| Method | Path                    | Description   |
| ------ | ----------------------- | ------------- |
| POST   | `/api/v1/files/upload`  | Upload file   |
| GET    | `/api/v1/files/{id}`    | Get file      |
| DELETE | `/api/v1/files/{id}`    | Delete file   |
| POST   | `/api/v1/files/cleanup` | Cleanup files |

## Response Format

All API responses follow the `StandardResponse` envelope:

```json
{
    "success": true,
    "data": { ... },
    "error": null,
    "pagination": { "offset": 0, "limit": 100, "total": 42 }
}
```

## Error Format

```json
{
  "detail": {
    "code": "NOT_FOUND",
    "message": "Project not found"
  }
}
```

## Status Codes

| Code | Description         |
| ---- | ------------------- |
| 200  | Success             |
| 201  | Created             |
| 400  | Bad request         |
| 401  | Unauthorized        |
| 403  | Forbidden           |
| 404  | Not found           |
| 422  | Validation error    |
| 429  | Rate limit exceeded |
