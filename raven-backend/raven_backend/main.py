import io
import logging
import os
import zipfile
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal

import pandas as pd
import uvicorn
from dotenv import load_dotenv
from fastapi import Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from raven_backend.utils.logging_config import setup_logger

# loading variables from .env file
load_dotenv()

logger = setup_logger(__name__)


from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import select

from raven_backend.database import SessionDep
from raven_backend.models import Generation, PromptingStrategy, Rating, RatingItem, ReportText
from raven_backend.routers import (
    analysis,
    generations,
    promptingstrategy,
    ratings,
    reports,
    tasks,
    templates,
)

origins = [
    "http://localhost",
    "http://127.0.0.1",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:8001",
    "http://127.0.0.1:8001",
    "http://localhost:8002",
    "http://127.0.0.1:8002",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


@asynccontextmanager
async def lifespan(app):
    """Handle application startup and shutdown"""
    # Startup
    logger.info("Application starting up...")

    yield

    # Shutdown
    logger.info("Application shutting down gracefully...")


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(generations.router)
app.include_router(templates.router)
app.include_router(ratings.router)
app.include_router(reports.router)
app.include_router(promptingstrategy.router)
app.include_router(tasks.router)
app.include_router(analysis.router)

if os.environ.get("ENV") == "e2e":
    from raven_backend.routers import test_reset

    app.include_router(test_reset.router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- API-key auth middleware (OSS release 0.2) -----------------------------
# Single-tenant Bearer token. If RAVEN_API_KEY is set, every request except
# a small allowlist of static / docs paths must present a matching Bearer
# token. If it is UNSET, the app runs without auth - suitable only for
# local, single-user, non-PHI use (see SECURITY.md / README).
_RAVEN_API_KEY = os.environ.get("RAVEN_API_KEY")
_AUTH_EXEMPT_PATHS = {"/", "/docs", "/redoc", "/openapi.json", "/providers"}
_AUTH_EXEMPT_PREFIXES = ("/static/", "/test/")  # /test/* is already env-gated


if _RAVEN_API_KEY:
    logger.info("RAVEN_API_KEY is set - API-key auth is enforced.")
else:
    logger.warning(
        "RAVEN_API_KEY is NOT set - the API is unauthenticated. "
        "This is only appropriate for local, single-user, non-PHI use. "
        "See SECURITY.md."
    )


def _warn_missing_provider_env() -> None:
    """Log a warning for each provider that is unusable because its env vars are missing.

    Providers are selected per-request, so we can't fail-fast - but surfacing this
    at startup beats the first 503 at request time.
    """
    if not os.environ.get("OPENROUTER_API_KEY"):
        logger.warning("OPENROUTER_API_KEY is NOT set - the 'openrouter' provider will return 503.")
    ollama_server_missing = [
        v for v in ("OLLAMA_SERVER_HOST", "OLLAMA_SERVER_USER", "OLLAMA_SERVER_PASSWORD") if not os.environ.get(v)
    ]
    if ollama_server_missing:
        logger.warning(
            "OLLAMA_SERVER_* env vars missing (%s) - the 'ollama_server' provider will return 503.",
            ", ".join(ollama_server_missing),
        )


_warn_missing_provider_env()


@app.middleware("http")
async def api_key_middleware(request: Request, call_next):
    """Reject requests without a valid Bearer token when RAVEN_API_KEY is set."""
    if _RAVEN_API_KEY is None:
        return await call_next(request)
    path = request.url.path
    if path in _AUTH_EXEMPT_PATHS or path.startswith(_AUTH_EXEMPT_PREFIXES):
        return await call_next(request)
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or token != _RAVEN_API_KEY:
        return JSONResponse(status_code=401, content={"detail": "Missing or invalid API key"})
    return await call_next(request)


templates = Jinja2Templates(directory="templates")

# prevent self-trigger of watchfiles on the log file
watchfiles_logger = logging.getLogger("watchfiles.main")
watchfiles_logger.setLevel(logging.WARNING)


@app.get("/")
def read_root(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/providers")
def get_providers():
    """Return list of available providers"""
    return {
        "providers": [
            {
                "id": "ollama",
                "name": "Ollama Local",
                "description": "Local LLM using Ollama",
                "models": [
                    {
                        "id": "llama3.2:3b",
                        "name": "Llama 3.2 3B",
                    },
                    {
                        "id": "llama3.2:1b",
                        "name": "Llama 3.2 1B",
                    },
                    {
                        "id": "gemma3:1b",
                        "name": "Gemma 3 1B",
                    },
                    {
                        "id": "qwen2:0.5b",
                        "name": "Qwen 2 0.5B",
                    },
                ],
            },
            {
                "id": "ollama_server",
                "name": "Ollama Server",
                "description": "Ollama running on a remote server",
                "models": [
                    {"id": "mistral-small3.2:24b", "name": "Mistral Small 3.2 24B"},
                    {"id": "gemma3n:e4b", "name": "Gemma 3n Effective 4B"},
                    {"id": "llama3.3:70b", "name": "Llama 3.3 70B"},
                    {"id": "llama3.2:3b", "name": "Llama 3.2 3B"},
                ],
            },
            {
                "id": "openrouter",
                "name": "OpenRouter",
                "description": "Access to various models via OpenRouter API",
                "models": [
                    {
                        "id": "meta-llama/llama-3.2-3b-instruct:free",
                        "name": "Llama 3.2 3B Instruct (Free)",
                    },
                    {
                        "id": "meta-llama/llama-3.2-1b-instruct:free",
                        "name": "Llama 3.2 1B Instruct (Free)",
                    },
                    {
                        "id": "microsoft/phi-3-mini-128k-instruct:free",
                        "name": "Phi-3 Mini 128K (Free)",
                    },
                    {"id": "google/gemma-2-9b-it:free", "name": "Gemma 2 9B IT (Free)"},
                    {
                        "id": "meta-llama/llama-3.1-8b-instruct:free",
                        "name": "Llama 3.1 8B Instruct (Free)",
                    },
                    {
                        "id": "mistralai/mistral-7b-instruct:free",
                        "name": "Mistral 7B Instruct (Free)",
                    },
                ],
            },
        ]
    }


@app.get("/export/database")
def export_database(
    session: SessionDep,
    format: Literal["csv", "excel", "parquet"] = Query(default="csv", description="Export format"),
):
    """Export database tables in specified format within a ZIP archive"""

    # Create a BytesIO buffer for the ZIP file
    zip_buffer = io.BytesIO()

    def export_table_data(data, columns, filename_base):
        """Helper function to export table data in the specified format"""
        if not data:
            return None

        # Create DataFrame
        df = pd.DataFrame(data, columns=columns)

        if format == "csv":
            buffer = io.StringIO()
            df.to_csv(buffer, index=False)
            return f"{filename_base}.csv", buffer.getvalue()
        elif format == "excel":
            buffer = io.BytesIO()
            df.to_excel(buffer, index=False, engine="openpyxl")
            return f"{filename_base}.xlsx", buffer.getvalue()
        elif format == "parquet":
            buffer = io.BytesIO()
            df.to_parquet(buffer, index=False)
            return f"{filename_base}.parquet", buffer.getvalue()

    def get_model_columns(model_class):
        """Extract column names from SQLModel class"""
        return list(model_class.model_fields.keys())

    def model_to_row(instance):
        """Convert SQLModel instance to list of values"""
        return [getattr(instance, field) for field in get_model_columns(type(instance))]

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        # Export Generation table
        generations = session.exec(select(Generation)).all()
        if generations:
            columns = get_model_columns(Generation)
            data = [model_to_row(gen) for gen in generations]

            result = export_table_data(data, columns, "generations")
            if result:
                filename, content = result
                zip_file.writestr(filename, content)

        # Export Rating table
        ratings = session.exec(select(Rating)).all()
        if ratings:
            columns = get_model_columns(Rating)
            data = [model_to_row(rating) for rating in ratings]

            result = export_table_data(data, columns, "ratings")
            if result:
                filename, content = result
                zip_file.writestr(filename, content)

        # Export RatingItem table
        rating_items = session.exec(select(RatingItem)).all()
        if rating_items:
            columns = get_model_columns(RatingItem)
            data = [model_to_row(item) for item in rating_items]

            result = export_table_data(data, columns, "rating_items")
            if result:
                filename, content = result
                zip_file.writestr(filename, content)

        # Export ReportText table
        reports = session.exec(select(ReportText)).all()
        if reports:
            columns = get_model_columns(ReportText)
            data = [model_to_row(report) for report in reports]

            result = export_table_data(data, columns, "report_texts")
            if result:
                filename, content = result
                zip_file.writestr(filename, content)

        # Export PromptingStrategy table
        strategies = session.exec(select(PromptingStrategy)).all()
        if strategies:
            columns = get_model_columns(PromptingStrategy)
            data = [model_to_row(strategy) for strategy in strategies]

            result = export_table_data(data, columns, "prompting_strategies")
            if result:
                filename, content = result
                zip_file.writestr(filename, content)

    # Reset buffer position
    zip_buffer.seek(0)

    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"database_export_{format}_{timestamp}.zip"

    # Return as streaming response
    return StreamingResponse(
        io.BytesIO(zip_buffer.read()),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
