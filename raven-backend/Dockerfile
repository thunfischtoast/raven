FROM python:3.12-slim

# Install system dependencies for PostgreSQL
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.5.25 /uv /bin/uv

# WORKDIR is "raven-backend/"; hatchling auto-discovers the raven_backend/ package inside it
WORKDIR /app/raven-backend

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies (project + all deps into .venv)
RUN uv sync --frozen --no-cache

# Copy application code
COPY . .

# Expose port
EXPOSE 8002

# PYTHONPATH=/app lets "from raven_backend.X import ..." resolve to /app/raven-backend/raven_backend/X.py
ENV PYTHONPATH=/app

# Use venv directly to avoid uv re-syncing at runtime
CMD ["/app/raven-backend/.venv/bin/fastapi", "run", "raven_backend/main.py", "--host", "0.0.0.0", "--port", "8002"]
