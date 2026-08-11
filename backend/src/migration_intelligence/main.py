from __future__ import annotations

import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

_src = Path(__file__).resolve().parent.parent
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

import uuid
from collections import defaultdict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from migration_intelligence.config import settings
from migration_intelligence.core.cache import response_cache
from migration_intelligence.core.database import engine, init_db
from migration_intelligence.core.logging import (
    LOGGING_CONFIG,
    configure_logging,
    get_logger,
)
from migration_intelligence.core.metrics import record_request
from migration_intelligence.routers import (
    admin,
    ai_conversation,
    analysis,
    audit,
    context,
    files,
    intelligence,
    knowledge,
    project_config,
    project_lifecycle,
    projects,
    reporting,
    workflows,
)
from migration_intelligence.routers import (
    auth as auth_router,
)

logger = get_logger(__name__)


_rate_limit_store: dict[str, list[float]] = defaultdict(list)


def create_app() -> FastAPI:
    configure_logging(settings.debug)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await init_db()
        logger.info(
            "Application started",
            extra={"environment": settings.environment},
        )
        yield
        await engine.dispose()

    app = FastAPI(
        title="Migration Intelligence Platform",
        version="0.1.0",
        description=(
            "Enterprise platform for evidence-backed software migration intelligence"
        ),
        lifespan=lifespan,
    )

    # Correlation ID for distributed tracing
    @app.middleware("http")
    async def correlation_id(request: Request, call_next):
        correlation_id_val = (
            request.headers.get("X-Correlation-ID") or uuid.uuid4().hex[:16]
        )
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id_val
        return response

    # Security headers middleware
    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        response.headers["Cache-Control"] = "no-store"
        return response

    # Security headers middleware
    @app.middleware("http")
    async def host_validation(request: Request, call_next):
        if settings.allowed_hosts:
            host = request.headers.get("host", "")
            hostname = host.split(":")[0] if ":" in host else host
            if hostname not in settings.allowed_hosts and hostname not in (
                "localhost",
                "127.0.0.1",
                "testserver",
            ):
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid host header"},
                )
        return await call_next(request)

    # Rate limiting middleware
    @app.middleware("http")
    async def rate_limiting(request: Request, call_next):
        if settings.environment == "test":
            return await call_next(request)
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window = 60.0
        timestamps = _rate_limit_store[client_ip]
        cutoff = now - window
        while timestamps and timestamps[0] < cutoff:
            timestamps.pop(0)
        if len(timestamps) >= settings.rate_limit_per_minute:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded"},
            )
        timestamps.append(now)
        return await call_next(request)

    # Response caching for GET endpoints
    @app.middleware("http")
    async def cache_responses(request: Request, call_next):
        if request.method != "GET" or "login" in request.url.path:
            return await call_next(request)
        cache_key = f"{request.method}:{request.url.path}?{request.url.query}"
        cached = response_cache.get(cache_key)
        if cached is not None:
            return JSONResponse(content=cached, headers={"X-Cache": "HIT"})
        response = await call_next(request)
        if response.status_code == 200:
            try:
                body = response.json()
                response_cache.set(cache_key, body)
            except Exception:
                pass
        return response

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_logging(request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration = time.time() - start
        duration_ms = round(duration * 1000, 2)
        record_request(
            request.method, request.url.path, response.status_code, duration_ms
        )
        logger.info(
            "request completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    app.include_router(projects.router)
    app.include_router(project_config.router)
    app.include_router(project_lifecycle.router)
    app.include_router(workflows.router)
    app.include_router(auth_router.router)
    app.include_router(audit.router)
    app.include_router(files.router)
    app.include_router(admin.router)
    app.include_router(reporting.router)
    app.include_router(context.router)
    app.include_router(knowledge.router)
    app.include_router(intelligence.router)
    app.include_router(ai_conversation.router)
    app.include_router(analysis.router)

    @app.get("/health")
    def health():
        return {"status": "healthy"}

    return app


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run(
        "migration_intelligence.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_config=LOGGING_CONFIG,
    )


if __name__ == "__main__":
    main()
