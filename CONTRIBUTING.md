# Contributing to RAVEN

Thanks for your interest. This guide covers local development, testing, and the PR workflow.

## Dev Environment

See the README for initial setup (Postgres via Docker, Python 3.12 + `uv`, Node for the frontend).

After cloning, install the pre-commit hooks once:

```bash
just install-hooks
```

## Test Workflow

RAVEN uses three test layers:

| Layer | Speed | Command |
|-------|-------|---------|
| Backend unit + integration | seconds | `just test-backend` |
| Frontend unit | seconds | `just test-frontend` |
| End-to-end (Playwright, real Ollama) | minutes | `just test-e2e` |

`just test` runs both unit suites with coverage floors enforced (60% backend, 50% frontend). `just check` runs all linters and formatters.

## TDD Workflow

We practice test-driven development for all new and changed code:

1. Write a failing test that specifies the behavior.
2. Run the relevant command (`just test-backend` / `just test-frontend`) and confirm the test fails for the expected reason.
3. Write the minimal code to make the test pass.
4. Re-run and confirm green.
5. Refactor if needed. Tests still green.
6. Commit.

If you're tempted to skip step 1 "because the change is trivial," the test is still the cheapest way to specify intent and lock the behavior against future regressions. Write it.

Run `just test-e2e` locally before opening a PR that touches user-facing flows.

## Commit Messages

We use Conventional Commits loosely: `feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`, `style:`, scoped with a subsystem where useful (`feat(backend): ...`, `fix(frontend): ...`).

## Coverage Floors

- Backend: ≥ 60% line coverage
- Frontend: ≥ 50% line coverage

These are enforced when you run `just test-backend` / `just test-frontend` (not on raw `pytest` / `vitest`). Please don't lower them; if adding a new file makes coverage hard to maintain, add tests for that file in the same PR.

## Writing New Tests

**Backend:**
- Unit tests (no DB, no network): `raven-backend/tests/unit/test_<thing>.py`. Fast. Ideal for pure logic like parsers, matchers, utilities.
- Integration tests (real Postgres, mocked LLMs via `respx`): `raven-backend/tests/integration/test_<feature>.py`. Use the `client` and `respx_mock` fixtures from `conftest.py`.

**Frontend:**
- Store/util tests: co-locate next to the source file as `<name>.test.ts`.
- Component tests: `<ComponentName>.test.ts` next to the component. Use `@testing-library/svelte`'s `render` and `screen`. MSW handlers are auto-set up via `src/test/setup.ts`; extend `src/test/mocks/handlers.ts` when a test needs a new endpoint.

**E2E:**
- Add `e2e/tests/NN_<name>.spec.ts`. Prefer structural assertions (counts, round-trips) over content assertions (LLM output drifts). Use `data-testid` attributes for stable selectors. Add them to Svelte components when needed.

## When You Find a Bug

1. Write a failing test that reproduces it.
2. Fix the bug.
3. Confirm the test now passes.
4. Commit the test and the fix together.

This locks the bug against regression.

## Dropping Coverage Floors

If a test needs to be temporarily skipped, mark it `@pytest.mark.skip(reason=...)` or `it.skip(...)` and open an issue. Do not lower the coverage thresholds in config: that erodes the safety net.
