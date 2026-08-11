# Troubleshooting Guide — Migration Intelligence Platform

## Application Won't Start

### Symptoms

- Error messages on startup
- Port already in use
- Database connection errors

### Solutions

1. **Port conflict**: Change `APP_PORT` in `.env` or kill the process on that port
2. **Database error**: Ensure `DATABASE_URL` is correct and the database is accessible
3. **Missing dependencies**: Run `pip install -r requirements.txt`

## Authentication Issues

### "Authentication required" (401)

- You are not logged in. Call `POST /api/v1/auth/login` first.
- Your token may have expired. Log in again.

### "Missing required permission" (403)

- Your account does not have the required role/permission.
- Contact an administrator to upgrade your role.

### Invalid Token

- Tokens expire after 60 minutes. Get a new token by logging in again.
- If using custom tokens, ensure they follow the `mock_token_username_role` format.

## API Errors

### 429 Too Many Requests

- You have exceeded the rate limit (default: 60 requests per minute).
- Wait and retry your request.

### 422 Validation Error

- Check that your request body matches the expected schema.
- Ensure all required fields are provided.

### 500 Internal Server Error

- Check the application logs for the full error message.
- Report the issue including the `X-Correlation-ID` from the response headers.

## Performance Issues

### Slow Search Results

- The semantic search index may need rebuilding (admin function).
- Large datasets may benefit from increasing server resources.

### Frontend Loading Slowly

- Ensure you are on a stable network connection.
- Clear browser cache and reload.

## Database Issues

### Data Loss

- Restore from the latest backup: `python backend/scripts/backup.py restore <backup>`
- Check audit logs for unauthorized access.

### Migration Errors

- The application auto-creates tables on startup.
- For manual migrations, use Alembic: `alembic upgrade head`

## Getting Help

When reporting issues, include:

1. The `X-Correlation-ID` from the response headers
2. The full error message and stack trace
3. Steps to reproduce the issue
4. Your user role and the endpoint being accessed
