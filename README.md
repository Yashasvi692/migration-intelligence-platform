# Migration Intelligence Platform

An enterprise platform that transforms fragmented migration knowledge into structured, explainable, and reusable organizational intelligence.

## Repository Structure

```
├── backend/          # Python/FastAPI backend application
├── frontend/         # React/TypeScript frontend application
├── specifications/   # Architectural specifications (source of truth)
├── tests/            # Test suites
├── scripts/          # Utility scripts
├── docs/             # Additional documentation
├── .github/          # CI/CD workflows
├── .gitignore
├── AGENTS.md         # Engineering governance
└── TASKS.md          # Implementation roadmap
```

## Development Philosophy

This repository follows Specification-Driven Development (SDD). Architecture is defined in `specifications/` before implementation begins. Source code implements approved tasks from `TASKS.md`.

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm 9+

### Backend Setup

```bash
# Activate virtual environment
venv\Scripts\activate    # Windows
source venv/bin/activate # Unix

# Verify backend environment
python backend/src/migration_intelligence/main.py
```

### Frontend Setup

```bash
# Verify frontend environment
node frontend/src/index.js
```

### Environment Variables

Copy `.env.example` to `.env` and adjust values for your local setup:

```bash
cp .env.example .env
```

See `TASKS.md` for the implementation roadmap. See `specifications/` for the complete platform architecture.
