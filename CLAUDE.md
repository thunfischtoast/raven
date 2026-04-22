# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**RAVEN** (Radiological Analysis and Validation Engine with NLP) is a full-stack application for structured extraction and human evaluation of radiology reports using LLMs. It sends radiology report text through configurable prompting strategies to LLM providers (Ollama local, Ollama Server (remote), OpenRouter), parses the JSON output against a dynamic Pydantic schema (template), and provides a rating/review interface for human evaluation of the extracted data.

## Architecture

### Backend (`raven-backend/`)
- **Framework**: FastAPI with SQLModel (SQLAlchemy + Pydantic hybrid) ORM
- **Database**: PostgreSQL 17.2 (via Docker), managed with Alembic migrations
- **Package manager**: `uv` (pyproject.toml, uv.lock)
- **Python**: >=3.12
- **Entry point**: `raven-backend/raven_backend/main.py` — mounts routers, static files, Jinja2 templates
- **Key modules**:
  - `raven_backend/models.py` — All SQLModel table definitions and Pydantic request/response models in one file
  - `raven_backend/database.py` — Engine setup, `SessionDep` dependency, all CRUD functions (not split into separate repository files)
  - `raven_backend/routers/` — FastAPI routers: `generations`, `ratings`, `reports`, `templates`, `promptingstrategy`, `tasks`, `analysis`
  - `raven_backend/promptingStrategy/` — Python modules each exporting `create_prompt(input_text, template) -> str`. Dynamically imported at generation time via `importlib`
  - `raven_backend/utils/model_utils.py` — `generate_minimal_json()` creates example JSON from Pydantic models for prompts
  - `raven_backend/utils/retrofill_ratingitem_sources.py` — Typer CLI script to backfill `source` fields on existing RatingItems by reading `result_parsed` from generations via the API

### Frontend (`raven-frontend/`)
- **Framework**: Svelte 5 + TypeScript + Vite
- **UI Kit**: UIkit (loaded via CDN, types in `src/uikit.d.ts`)
- **State**: Svelte 5 runes-based stores in `src/lib/stores/` (`.svelte.ts` files)
- **API config**: `src/lib/config.ts` — defaults to `http://127.0.0.1:8000`
- **Tabs/Views**: Generations (MainView), Templates, Reports, Analysis, Tasks — tab-switched in `App.svelte`

### Infrastructure
- `docker-compose.yml` — PostgreSQL, backend container, Ollama+Caddy (basic auth reverse proxy)
- `.env` — environment variables (gitignored); DB creds default to `postgres`/`example`/`raven`
- `ollama-caddy/` — Dockerfile combining Ollama with Caddy for basic auth

## Core Data Flow

1. **Template** defines a JSON Schema (stored as `schema_model_json`) describing what fields to extract
2. **PromptingStrategy** is a Python file that builds the prompt from input text + template schema
3. **Generation** sends prompt to an LLM provider, parses JSON response using `dydantic` (dynamic Pydantic model from schema), stores result with timing metrics
4. **Rating** is created per Generation; **RatingItems** are per-field human evaluations (accept/deny with optional correct_answer). RatingItems are versioned via `revision` field
5. The backend's `result_parsed` response restructures flat LLM output into `{value, source}` objects per field — template schemas still define `__source` sibling keys (e.g. `diagnosis__source`), but the API merges each `__source` into its parent field's `source` property before returning to the frontend

## Commands

Prefer `just <target>` (see `justfile`) over raw commands when available: `just test-backend`, `just test-frontend`, `just test-e2e`, `just check`.

### Backend Development
```bash
# Start backend (from repo root, raven-backend on port 8000)
cd raven-backend && uv run fastapi dev raven_backend/main.py --port 8000

# Run all tests (requires test_database PostgreSQL DB)
cd raven-backend && uv run pytest

# Run a single test file
cd raven-backend && uv run pytest tests/test_reports.py

# Run a specific test
cd raven-backend && uv run pytest tests/test_reports.py::test_create_report -v

# Add a Python dependency
cd raven-backend && uv add <package>
```

### Database
```bash
# Start PostgreSQL (from repo root)
docker compose up db -d

# Create/upgrade schema (from raven-backend/)
cd raven-backend && uv run alembic upgrade head

# Generate new migration after model changes (from raven-backend/)
cd raven-backend && uv run alembic revision --autogenerate -m "description"
```

### Frontend Development
```bash
# Start dev server (from raven-frontend/, serves on port 5173)
cd raven-frontend && npm run dev

# Type-check
cd raven-frontend && npm run check

# Build for production
cd raven-frontend && npm run build
```

### Scripts
```bash
# Generate sample reports, templates, and prompting strategies (German, 10 reports)
cd raven-backend && uv run python ../scripts/generate_sample_reports.py

# English reports, custom count
cd raven-backend && uv run python ../scripts/generate_sample_reports.py --lang en --count 25

# Skip templates or strategies
cd raven-backend && uv run python ../scripts/generate_sample_reports.py --no-templates --no-strategies
```

## Testing

Three test layers, driven by `just` (see `CONTRIBUTING.md` for the full TDD workflow):

| Layer | Command | Location |
|-------|---------|----------|
| Backend unit + integration | `just test-backend` | `raven-backend/tests/unit/`, `raven-backend/tests/integration/` |
| Frontend unit/component | `just test-frontend` | co-located `<name>.test.ts` |
| E2E (Playwright, full stack) | `just test-e2e` / `just test-e2e-down` | `e2e/tests/NN_<name>.spec.ts` |

- Coverage floors enforced by `just`: **60% backend**, **50% frontend**. Raw `pytest` / `vitest` bypasses the gate.
- Backend integration tests use a separate Postgres DB (default `test_database`, env: `POSTGRES_TEST_*`). `conftest.py` recreates tables per test; LLMs mocked via `respx`. FastAPI `TestClient` with dependency injection swaps the session.
- Frontend uses `@testing-library/svelte` + MSW handlers in `src/test/setup.ts`.
- E2E runs against dockerized backend (`docker-compose.e2e.yml`) with env-gated `/test/reset` endpoint and real Ollama. Use `data-testid` for selectors.
- TDD is the default: write the failing test first.
- `just check` runs lint/format; `just install-hooks` installs pre-commit once.
- The `main` branch must never have failing tests. Don't assume "pre-existing" failing tests here.

## Important Patterns

- **Dynamic model creation**: Templates store JSON Schema; at runtime `dydantic.create_model_from_schema()` builds a Pydantic model. All fields are made optional via `load_model_from_schema(ignore_required=True)`.
- **Provider abstraction**: Generation routes dispatch to `oolama_generate_local`, `oolama_generate_server`, or `openrouter_generate` based on `provider` string. All normalize to the same `handle_generation_result` function.
- **Background tasks**: Collection-wide generations use FastAPI `BackgroundTasks` with a `BackgroundTask` DB model for progress tracking.
- **Response parsing**: `parse_response()` in `routers/generations.py` handles JSON repair (`json_repair` library), validation against dynamic schema, and structuring result with `{value, source}` pairs.
- **Auto-fill ratings**: `POST /ratings/{id}/auto-fill` copies rating items from other ratings of the same report when values match. The logic is modularized into helper functions (`_get_missing_keys_for_rating`, `_get_source_rating_items`, `_find_best_match`) with three match scenarios (value match, correct_answer match, copy from source).
- **All imports use `raven_backend.` prefix** (e.g., `from raven_backend.database import ...`) — the app runs from `raven-backend/`, not the repo root.


## Instructions
- **Test Driven Development**: write the failing test first, then implement.
- Keep the code simple and maintainable, prevent overengineering.
- Ask the user for design decisions if necessary.
- Do not automatically assume default design decisions.
- Frontend must use modern Svelte 5 syntax and patterns.
- Code comments should transport intent (the *why*), not restate the code. Exception: restating is OK for hard sections like complicated loops or if/else chains.
- Every class and function gets a docstring.
- CLAUDE.md holds guidelines for agents; README.md holds guidelines for humans. Keep both up to date.
