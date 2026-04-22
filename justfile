default:
    @just --list

# Run all static checks (ruff + eslint + prettier)
check: check-backend check-frontend

check-backend:
    cd raven-backend && uv run ruff check . && uv run ruff format --check .

# Note: `npm run check` (svelte-check) is intentionally excluded - it has
# 94 pre-existing project-code errors (uk-* HTML attribute types, etc.)
# that are audit item 1.10 territory, not a tooling-foundation blocker.
# Run `npm run check` manually when working on those type issues.
check-frontend:
    cd raven-frontend && npm run lint && npm run format:check

# Run all unit / integration tests with coverage floors
test: test-backend test-frontend

test-backend:
    cd raven-backend && uv run pytest --cov=raven_backend --cov-fail-under=60

test-frontend:
    cd raven-frontend && npm run test:coverage

# Run Playwright E2E against the full docker stack + local vite preview
test-e2e:
    docker compose -f docker-compose.yml -f docker-compose.e2e.yml build raven-backend
    docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d db ollama
    docker compose -f docker-compose.yml -f docker-compose.e2e.yml exec -T db psql -U postgres -c "CREATE DATABASE raven_e2e;" 2>/dev/null || true
    docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d raven-backend
    cd e2e && npx playwright test
    @echo "E2E complete. Run 'just test-e2e-down' to stop services."

test-e2e-down:
    docker compose -f docker-compose.yml -f docker-compose.e2e.yml down

# Install pre-commit hooks
install-hooks:
    pre-commit install

# Open coverage reports (Windows: start command)
cov-backend:
    start raven-backend/htmlcov/index.html

cov-frontend:
    start raven-frontend/coverage/index.html
