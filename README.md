# RAVEN - Radiological Analysis and Validation Engine with NLP

A full-stack research tool for structured extraction and human evaluation of radiology reports using LLMs (Ollama / OpenRouter).

---

> **PHI and authentication warning**
>
> RAVEN is a **research artifact**, not a certified medical device or clinical information system. Out of the box it ships with a single-tenant API-key check (`RAVEN_API_KEY`) and nothing more (no multi-user authentication, no audit logging, no encryption at rest).
>
> **Do not point RAVEN at real protected health information (PHI) without an external auth layer or network proxy in front of it**, and without reading [`SECURITY.md`](SECURITY.md) first.

---

## What RAVEN does

- Ingests free-text radiology reports via a REST API or the web UI.
- Applies a configurable **prompting strategy** (a plain Python file) to build the LLM prompt from the report text and a field schema.
- Sends the prompt to an LLM provider: **Ollama local**, **Ollama Server** (remote Ollama instance with basic auth), or **OpenRouter**.
- Parses the JSON response against a **dynamic Pydantic schema** derived from the template, with automatic JSON repair.
- Stores the result and presents a **rating / review UI** where annotators accept, reject, or correct each extracted field.

Architecture details: see [CLAUDE.md](CLAUDE.md).

## What RAVEN is NOT

- Not a medical device: no regulatory approval of any kind.
- Not multi-tenant: one API key, one trust boundary, no per-user access control.
- Not a replacement for a clinical information system or PACS integration.
- Not compliance-certified (not HIPAA-compliant, not GDPR Art. 32 ready out of the box).
- Not safe to expose to the public internet without a reverse proxy and access controls.

See [`SECURITY.md`](SECURITY.md) for the full threat model and the two supported deployment configurations.

## Requirements

- **Python ≥ 3.12** managed via [`uv`](https://github.com/astral-sh/uv)
- **PostgreSQL 17.2** (a container is provided via Docker Compose)
- **Node ≥ 20 / npm** for the frontend
- **Docker** if you want the Ollama or database containers
- An **Ollama endpoint** (local or remote) or an **OpenRouter API key**

## 5-Minute Quickstart

```bash
git clone https://github.com/thunfischtoast/raven
cd raven

# Copy env template and fill in the required values
cp .env.example .env
# Required: set POSTGRES_PASSWORD to something non-default
# Optional: set RAVEN_API_KEY to enable bearer-token auth

# Start Postgres and (local) Ollama
docker compose up db ollama -d

# Pull a model into the Ollama container (e.g. llama3.2)
docker compose exec ollama ollama pull llama3.2:3b

# Install Python dependencies, migrate the database, and start the backend
cd raven-backend
uv sync
uv run alembic upgrade head
uv run fastapi dev raven_backend/main.py --port 8000
```

In a separate terminal:

```bash
cd raven-frontend
npm install
npm run dev
```

Then open:
- **Frontend UI**: http://localhost:5173
- **API docs (Swagger)**: http://localhost:8000/docs

If `RAVEN_API_KEY` is set, clients must send `Authorization: Bearer <key>` on every request except the docs, static assets, and the `/providers` endpoint.

## Sample Data

Generate sample radiology reports, templates, and prompting strategies and push them to the API. Existing entries are skipped automatically.

```bash
# German reports (default), 10 reports, with templates and strategies
cd raven-backend && uv run python ../scripts/generate_sample_reports.py

# English reports, custom count
cd raven-backend && uv run python ../scripts/generate_sample_reports.py --lang en --count 25

# Skip template or strategy creation
cd raven-backend && uv run python ../scripts/generate_sample_reports.py --no-templates --no-strategies

# Custom API URL
cd raven-backend && uv run python ../scripts/generate_sample_reports.py --api-url http://localhost:8080
```

Options: `--lang` (de / en), `--count`, `--api-url` (default `http://127.0.0.1:8000`), `--no-templates`, `--no-strategies`.

## Testing

RAVEN has three test layers. The [`just`](https://github.com/casey/just) task runner is the supported entry point: install it once, then all commands are one-liners. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full TDD workflow.

```bash
# One-time: install pre-commit hooks
just install-hooks

# One-time before `just test-e2e`: install Playwright deps in e2e/
cd e2e && npm ci && cd ..

# Fast backend unit + integration tests (requires a running Postgres)
just test-backend

# Frontend unit / component tests (Vitest + @testing-library/svelte)
just test-frontend

# Both of the above with coverage gates (60% backend, 50% frontend)
just test

# End-to-end tests: spins up the full stack in Docker and runs Playwright
just test-e2e

# Tear down the E2E stack
just test-e2e-down

# Lint + format checks across the repo
just check
```

Test locations:
- **Backend unit**: `raven-backend/tests/unit/test_<thing>.py`
- **Backend integration**: `raven-backend/tests/integration/test_<feature>.py`
- **Frontend**: co-located `<name>.test.ts` next to each source file; MSW handlers in `raven-frontend/src/test/mocks/handlers.ts`
- **E2E**: `e2e/tests/NN_<name>.spec.ts`

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the dev environment setup, TDD workflow, commit message conventions, and coverage floor policy.

## Citation

For more details see our paper in [Informatics in Medicine Unlocked](https://www.sciencedirect.com/science/article/pii/S2352914826000250). If you use this tool please cite it as follows

Römer, C., Heindel, W., Helfen, A., Köhler, M., Eßeling, R., Meier, N., Varghese, J. & Pöhler, G. H. (2026). RAVEN: An open-source assessment framework for automated entity extraction in structured radiology reporting. Informatics in Medicine Unlocked, 63, 101755. https://doi.org/10.1016/j.imu.2026.101755


## License

MIT, see [`LICENSE`](LICENSE).

## Acknowledgements

Ollama start script from https://github.com/panoskorovesis/secure-ollama-server
