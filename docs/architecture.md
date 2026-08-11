# Architecture Overview

## System Architecture

The Migration Intelligence Platform follows a layered architecture with strict dependency rules.

```
Frontend (React/TypeScript)
    │
    ▼
Backend API (FastAPI/Python)
    │
    ├── Routers (API endpoints)
    ├── Services (business logic)
    ├── Repositories (data access)
    └── Models (SQLAlchemy ORM)
            │
            ▼
Database (SQLite/PostgreSQL)
```

## Key Components

- **Connector Framework**: Ingests data from external sources
- **Context Engine**: Builds contextual models from ingested data
- **Knowledge Platform**: Manages validated migration knowledge
- **Retrieval Platform**: Retrieves evidence for reasoning
- **Migration Intelligence**: Generates migration recommendations
- **Persona Engine**: Tailors outputs to user roles
- **Backend**: Orchestrates workflows and serves API
- **Frontend**: React SPA consuming the API
- **Workspace**: User workspace management
- **Reporting**: Report generation and publishing

## Architectural Boundaries

Each subsystem owns exactly one responsibility and communicates via canonical platform artifacts. No reverse dependencies allowed.

See `specifications/` for the complete architecture specification.
