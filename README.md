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

### AI Providers

The backend supports multiple LLM providers behind the `AIProvider` interface:

| Provider          | Type key     | Required env var     | Default model           |
| ----------------- | ------------ | -------------------- | ----------------------- |
| OpenAI            | `openai`     | `OPENAI_API_KEY`     | `gpt-4o-mini`           |
| OpenRouter        | `openrouter` | `OPENROUTER_API_KEY` | `openai/gpt-4o-mini`    |
| Local (LM Studio) | `local`      | —                    | `local-model`           |
| Mock (testing)    | `mock`       | —                    | `mock-model`            |
| Google Gemini     | `gemini`     | `GEMINI_API_KEY`     | `gemini-2.5-flash-lite` |

Select the active provider with `LLM_PROVIDER` (defaults to `mock`). Configure the Gemini model with `LLM_MODEL`. See `.env.example` for all options.

See `TASKS.md` for the implementation roadmap. See `specifications/` for the complete platform architecture.
