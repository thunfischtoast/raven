import importlib
import json
import os
import re
import uuid
from datetime import datetime
from typing import Annotated, Any

import httpx
import ollama
import openai
import requests
import tiktoken
from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from json_repair import repair_json
from pydantic import ValidationError
from requests.auth import HTTPBasicAuth
from requests.exceptions import RequestException
from sqlmodel import select

from raven_backend.database import (
    SessionDep,
    create_background_task,
    create_generation,
    delete_generation,
    get_prompting_strategy,
    get_report_collection,
    get_report_text,
    read_generation,
    read_generations_metadata,
    read_template_from_db,
    update_background_task,
)
from raven_backend.models import (
    BackgroundGenerationResponse,
    BackgroundTask,
    GenerateCollectionModel,
    GenerateModel,
    Generation,
    GenerationFilters,
    GenerationResponse,
    TaskStatus,
    TokenCountResponse,
    load_model_from_schema,
)
from raven_backend.utils.logging_config import setup_logger

# loading variables from .env file
load_dotenv()

router = APIRouter(prefix="/generations", tags=["Generations"])
logger = setup_logger(__name__)


# Explicit allowlist mapping strategy filenames (as stored in the
# PromptingStrategy.filename column) to importable module paths. This
# prevents the dynamic importlib call from resolving arbitrary
# DB-derived paths - a path-traversal / code-execution hazard if the DB
# is ever compromised. To add a new strategy: drop a module into
# raven/promptingStrategy/ and register its filename here.
ALLOWED_PROMPTING_STRATEGIES: dict[str, str] = {
    "basic_german_zeroshot.py": "raven_backend.promptingStrategy.basic_german_zeroshot",
    "detailed_english_zeroshot.py": "raven_backend.promptingStrategy.detailed_english_zeroshot",
    "detailed_german_zeroshot.py": "raven_backend.promptingStrategy.detailed_german_zeroshot",
    "german_zeroshot_with_sources.py": "raven_backend.promptingStrategy.german_zeroshot_with_sources",
    "german_zeroshot_with_sources_with_hints.py": "raven_backend.promptingStrategy.german_zeroshot_with_sources_with_hints",
}


def _load_prompting_strategy(filename: str):
    """Resolve a prompting-strategy filename via the allowlist and import it.

    Rejects anything not explicitly registered in
    ALLOWED_PROMPTING_STRATEGIES. The imported module must expose a
    ``create_prompt(input_text, template) -> str`` function.
    """
    if not filename.endswith(".py"):
        filename = filename + ".py"
    module_path = ALLOWED_PROMPTING_STRATEGIES.get(filename)
    if module_path is None:
        raise HTTPException(
            status_code=404,
            detail=f"Prompting strategy {filename!r} is not registered",
        )
    module = importlib.import_module(module_path)
    if not hasattr(module, "create_prompt"):
        raise HTTPException(
            status_code=500,
            detail=f"Prompting strategy {filename!r} is missing required function `create_prompt`",
        )
    return module


def minify_json(json_string):
    """
    Minifies a JSON string by removing unnecessary whitespace.

    Args:
        json_string (str): The JSON string to minify

    Returns:
        str: The minified JSON string

    Raises:
        ValueError: If the input is not a valid JSON string
    """
    try:
        # Parse the JSON string to validate it
        parsed_json = json.loads(json_string)

        # Convert back to string with minimal separators (no spaces)
        minified = json.dumps(parsed_json, separators=(",", ":"))

        return minified

    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON string: {e}")


def parse_response(response: str, template: str) -> tuple[bool, Any, Any]:
    validation_success = False

    try:
        if isinstance(response, str):
            # Remove leading and trailing whitespace
            cleaned = response.strip()

            # Check if string starts and ends with the same type of quotes
            if len(cleaned) >= 2:
                if (cleaned.startswith('"') and cleaned.endswith('"')) or (
                    cleaned.startswith("'") and cleaned.endswith("'")
                ):
                    # Remove the outer quotes
                    cleaned = cleaned[1:-1]

            # Unescape quotation marks
            cleaned = cleaned.replace('\\"', '"')

            response_json = json.loads(cleaned)

            if isinstance(response_json, str):
                raise json.decoder.JSONDecodeError()
        elif isinstance(response, dict):
            response_json = response
        else:
            raise ValueError(
                f"Encountered reponse of type {type(response)} while parsing, cannot handle this"
            )
    except json.decoder.JSONDecodeError:
        # Don't log the response body - it is report-derived (PHI-adjacent).
        logger.warning(
            "Broken JSON response (length=%d). Attempting automatic repair.",
            len(cleaned) if isinstance(cleaned, str) else -1,
        )
        response_repaired = repair_json(cleaned, ensure_ascii=False)
        response_json = json.loads(response_repaired)

    if isinstance(response_json, str):
        # if at this point the response is still a string, throw an error
        raise ValueError(f"Could not parse json: {response}")

    # replace empty values with None
    for key, value in response_json.items():
        if value == "":
            response_json[key] = None

    try:
        # Create dynamic model from template
        model_schema = json.loads(template)
        DynamicModel = load_model_from_schema(model_schema)
        # Validate response against the dynamic model
        validated_model = DynamicModel(**response_json)
        result_parsed_raw = validated_model.model_dump()
        # PHI hygiene: log the model name and field count, not the values.
        logger.info(
            "Parsed response into %s (%d fields)",
            DynamicModel.__name__,
            len(response_json),
        )

        validation_success = True
        # Add missing schema fields with special value
        if "properties" in model_schema:
            for field_name in model_schema["properties"].keys():
                if field_name not in response_json:
                    logger.info(f"Adding missing key: {field_name}")
                    result_parsed_raw[field_name] = "<not contained in response>"

    except ValidationError as ex:
        result_parsed_raw = {}
        logger.error(
            "Failed to validate response against dynamic model: %s",
            str(ex),
        )

    # Create the new structured result_parsed
    result_parsed = {}
    model_schema = json.loads(template)

    for key, value in result_parsed_raw.items():
        if key.endswith("__source"):
            continue  # Skip source fields, they'll be handled below

        # Find corresponding source field
        source_key = f"{key}__source"
        source_value = result_parsed_raw.get(source_key)

        result_parsed[key] = {"value": value, "source": source_value}

    return validation_success, result_parsed, result_parsed_raw


@router.get("/")
def get_generations_metadata(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
    provider: str | None = None,
    model: str | None = None,
    template_id: int | None = None,
    prompting_strategy_id: int | None = None,
    report_id: int | None = None,
    created_after: str | None = None,
    created_before: str | None = None,
    only_incomplete: bool = False,
    sort_by: str | None = None,
    sort_order: str | None = "desc",
):
    """Return metadata list of all generations with optional filters and sorting"""

    # Parse date strings if provided
    created_after_dt = None
    created_before_dt = None
    if created_after:
        try:
            created_after_dt = datetime.fromisoformat(created_after.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid created_after date format")
    if created_before:
        try:
            created_before_dt = datetime.fromisoformat(created_before.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid created_before date format")

    # Validate sort parameters
    valid_sort_fields = [
        "id",
        "provider",
        "model",
        "report_id",
        "template_id",
        "prompting_strategy_id",
        "created_at",
    ]
    valid_sort_orders = ["asc", "desc", "natural"]

    if sort_by and sort_by not in valid_sort_fields:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sort_by field. Must be one of: {valid_sort_fields}",
        )

    if sort_order not in valid_sort_orders:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sort_order. Must be one of: {valid_sort_orders}",
        )

    # Create filters object
    filters = GenerationFilters(
        provider=provider,
        model=model,
        template_id=template_id,
        prompting_strategy_id=prompting_strategy_id,
        report_id=report_id,
        created_after=created_after_dt,
        created_before=created_before_dt,
        only_incomplete=only_incomplete,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    return read_generations_metadata(
        session=session,
        offset=offset,
        limit=limit,
        order_by_desc=True,  # This will be overridden by the new sorting logic
        filters=filters,
    )


@router.get("/{generation_id}", response_model=GenerationResponse)
def get_generation(generation_id: int, session: SessionDep, return_copy: bool = False):
    """Return a specific generation by ID"""
    try:
        generation = read_generation(
            generation_id=generation_id, session=session, return_copy=return_copy
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Generation not found")

    validation_success, result_parsed, result_parsed_raw = parse_response(
        generation.response, generation.template
    )

    return GenerationResponse(
        result_parsed=result_parsed, result_parsed_raw=result_parsed_raw, generation=generation
    )


def check_ollama_available(address=None, auth=None):
    """Check if Ollama service is reachable"""
    if address is None:
        base = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        address = f"{base.rstrip('/')}/api/version"
    try:
        response = requests.get(
            address,
            timeout=2,
            auth=auth,
        )

        if response.status_code == 401:
            raise RequestException("Unauthorized")

        return response.status_code == 200
    except RequestException as e:
        logger.error("Failed to connect to Ollama service: %s", str(e))
        return False


def replace_dates(text: str) -> str:
    """Replace dates in DD.MM.YYYY format with [date]"""
    return re.sub(r"\b\d{2}\.\d{2}\.\d{4}\b", "[date]", text)


def oolama_generate_local(
    input: GenerateModel,
    prompt_template_str: str,
    session: SessionDep,
    template: str,
    sanitized_input: str,
    model: str = "llama3.2:3b",
    options: dict | None = None,
) -> GenerationResponse:
    if not check_ollama_available():
        raise ConnectionError(
            "Ollama service is not available. Please ensure it is running on localhost:11434"
        )

    logger.debug(
        "Sending to local model: model=%s prompt_length=%d", model, len(prompt_template_str)
    )

    # Set default options with temperature=0, but allow override
    default_options = {"temperature": 0}
    if options:
        default_options.update(options)

    response = ollama.generate(
        model=model,
        prompt=prompt_template_str,
        format="json",
        stream=False,
        options=default_options,
    )

    return handle_generation_result(
        input=input,
        result=response,
        prompt_template_str=prompt_template_str,
        session=session,
        template=template,
        sanitized_input=sanitized_input,
    )


async def openrouter_generate(
    input: GenerateModel,
    prompt_template_str: str,
    session: SessionDep,
    template: str,
    sanitized_input: str,
    model: str = "meta-llama/llama-3.2-3b-instruct:free",
    options: dict | None = None,
    background: bool = False,
) -> GenerationResponse:
    """Generate using OpenRouter API"""

    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500, detail="OPENROUTER_API_KEY environment variable not set"
        )

    logger.debug(
        "Sending to OpenRouter: model=%s prompt_length=%d", model, len(prompt_template_str)
    )

    # Set default options with temperature=0, but allow override
    default_options = {"temperature": 0}
    if options:
        default_options.update(options)

    client = openai.OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )

    try:
        start_time = datetime.utcnow()

        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt_template_str}],
            response_format={"type": "json_object"},
            **default_options,
        )

        end_time = datetime.utcnow()
        total_duration = int(
            (end_time - start_time).total_seconds() * 1_000_000_000
        )  # Convert to nanoseconds

        # Create a response object similar to Ollama's format
        openrouter_response = {
            "total_duration": total_duration,
            "load_duration": 0,  # Not available from OpenRouter
            "prompt_eval_count": response.usage.prompt_tokens if response.usage else 0,
            "prompt_eval_duration": 0,  # Not available from OpenRouter
            "eval_count": response.usage.completion_tokens if response.usage else 0,
            "eval_duration": total_duration,  # Use total duration as eval duration
            "response": response.choices[0].message.content,
        }

        return handle_generation_result(
            input=input,
            result=openrouter_response,
            prompt_template_str=prompt_template_str,
            session=session,
            template=template,
            sanitized_input=sanitized_input,
        )

    except Exception as e:
        logger.error(f"OpenRouter API error: {str(e)}")
        raise HTTPException(status_code=503, detail=f"OpenRouter API error: {str(e)}")


async def oolama_generate_server(
    input: GenerateModel,
    prompt_template_str: str,
    session: SessionDep,
    template: str,
    sanitized_input: str,
    model: str = "llama3.2:3b",
    options: dict | None = None,
    background: bool = False,
) -> GenerationResponse:
    logger.info("oolama_generate_server")

    # Resolve required env vars at call time - not at import time - so the app
    # starts fine even when this provider is not configured.
    ollama_server_host = os.getenv("OLLAMA_SERVER_HOST")
    ollama_server_user = os.getenv("OLLAMA_SERVER_USER")
    ollama_server_password = os.getenv("OLLAMA_SERVER_PASSWORD")
    if not ollama_server_host or not ollama_server_user or not ollama_server_password:
        raise HTTPException(
            status_code=503,
            detail="OLLAMA_SERVER_HOST/OLLAMA_SERVER_USER/OLLAMA_SERVER_PASSWORD env vars are not set",
        )

    ollama_server_auth = HTTPBasicAuth(ollama_server_user, ollama_server_password)

    if not check_ollama_available(address=ollama_server_host, auth=ollama_server_auth):
        raise ConnectionError("Ollama Server service is not available at configured OLLAMA_SERVER_HOST")

    logger.debug("Sending to Ollama Server: model=%s prompt_length=%d", model, len(prompt_template_str))

    auth = httpx.BasicAuth(ollama_server_user, ollama_server_password)

    # Set default options with temperature=0, but allow override
    default_options = {"temperature": 0}
    if options:
        default_options.update(options)

    if background:
        client = ollama.AsyncClient(host=ollama_server_host, auth=auth)

        response = await client.generate(
            model=model,
            prompt=prompt_template_str,
            format="json",
            stream=False,
            options=default_options,
        )
    else:
        client = ollama.Client(host=ollama_server_host, auth=auth)

        response = client.generate(
            model=model,
            prompt=prompt_template_str,
            format="json",
            stream=False,
            options=default_options,
        )

    return handle_generation_result(
        input=input,
        result=response,
        prompt_template_str=prompt_template_str,
        session=session,
        template=template,
        sanitized_input=sanitized_input,
    )


@router.post("/collections/{collection_id}")
async def generate_collection(
    collection_id: int,
    input: GenerateCollectionModel,
    background_tasks: BackgroundTasks,
    session: SessionDep,
) -> dict:
    """Queue all reports in a collection for generation using the specified template"""

    # Get the collection with its reports
    collection = get_report_collection(input.collection_id, session)
    if not collection:
        raise HTTPException(status_code=404, detail="Collection not found")

    # Filter out reports that already have generations if skip_existing is True
    reports_to_process = collection.reports
    if input.skip_existing:
        reports_to_process = []
        for report in collection.reports:
            # Check if a generation already exists for this report with the same criteria
            existing_generation = session.exec(
                select(Generation).where(
                    Generation.report_id == report.id,
                    Generation.template_id == input.template_id,
                    Generation.prompting_strategy_id == input.prompting_id,
                    Generation.model == input.model,
                    Generation.provider == input.provider,
                )
            ).first()

            if not existing_generation:
                reports_to_process.append(report)

    if not reports_to_process:
        return {
            "status": "success",
            "message": "No reports need generation - all already have generations with the specified criteria",
            "task_id": None,
            "collection_id": input.collection_id,
            "template_id": input.template_id,
            "queued_reports": 0,
            "skipped_reports": len(collection.reports),
            "provider": input.provider,
            "model": input.model,
        }

    task_id = str(uuid.uuid4())

    # Create task record
    task = BackgroundTask(
        id=task_id,
        task_type="collection_generation",
        status=TaskStatus.PENDING,
        total_items=len(reports_to_process),
        task_metadata={
            "collection_id": input.collection_id,
            "template_id": input.template_id,
            "prompting_strategy_id": input.prompting_id,
            "provider": input.provider,
            "model": input.model,
            "skip_existing": input.skip_existing,
            "options": input.options,
            "total_reports_in_collection": len(collection.reports),
            "skipped_reports": len(collection.reports) - len(reports_to_process),
        },
    )
    create_background_task(task, session)

    # Queue the collection generation task
    background_tasks.add_task(
        _generate_collection_task,
        task_id=task_id,
        reports=reports_to_process,
        template_id=input.template_id,
        prompting_id=input.prompting_id,
        provider=input.provider,
        model=input.model,
        options=input.options,
        session=session,
    )

    return {
        "status": "success",
        "message": f"Generation queued for {len(reports_to_process)} reports",
        "task_id": task_id,
        "collection_id": input.collection_id,
        "template_id": input.template_id,
        "queued_reports": len(reports_to_process),
        "skipped_reports": len(collection.reports) - len(reports_to_process),
        "provider": input.provider,
        "model": input.model,
    }


@router.post("/generate", response_model=GenerationResponse)
async def generate(
    session: SessionDep,
    input: GenerateModel,
):
    if input.provider not in ["ollama", "ollama_server", "openrouter"]:
        raise HTTPException(status_code=422, detail=f"Unknown provider: {input.provider}")

    # Get template from template_id if provided
    template_str = input.template
    if (template_str is None or template_str == "") and input.template_id is not None:
        template = read_template_from_db(template_id=input.template_id, session=session)
        template_str = json.dumps(template.schema_model_json)

    # Get text from report_id if provided
    input_text = input.input_text
    if (input_text is None or input_text == "") and input.report_id is not None:
        report = get_report_text(report_id=input.report_id, session=session)
        input_text = report.text

    # get the prompting strategy
    try:
        prompting_strat = get_prompting_strategy(strategy_id=input.prompting_id, session=session)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Prompting strategy not found")

    sanitized_input = replace_dates(input_text)
    imported_module = _load_prompting_strategy(prompting_strat.filename)
    prompt_template_str = imported_module.create_prompt(
        input_text=sanitized_input, template=template_str
    )

    result = await _generate_task(
        session=session,
        input=input,
        prompt_template_str=prompt_template_str,
        template=template_str,
        sanitized_input=sanitized_input,
    )

    return result


@router.post("/generate_background", response_model=BackgroundGenerationResponse)
async def generate_background(
    session: SessionDep,
    input: GenerateModel,
    background_tasks: BackgroundTasks,
):
    """
    Endpoint for background generation.
    """
    logger.info("generate_background")

    # Get template from template_id if provided
    template_str = input.template
    if (template_str is None or template_str == "") and input.template_id is not None:
        template = read_template_from_db(template_id=input.template_id, session=session)
        template_str = json.dumps(template.schema_model_json)

    # Get text from report_id if provided
    input_text = input.input_text
    if (input_text is None or input_text == "") and input.report_id is not None:
        report = get_report_text(report_id=input.report_id, session=session)
        input_text = report.text

    # get the prompting strategy
    prompting_strat = get_prompting_strategy(strategy_id=input.prompting_id, session=session)

    sanitized_input = replace_dates(input_text)
    imported_module = _load_prompting_strategy(prompting_strat.filename)
    prompt_template_str = imported_module.create_prompt(
        input_text=sanitized_input, template=template_str
    )

    task_id = str(uuid.uuid4())  # Generate a unique task ID

    # Create task record
    task = BackgroundTask(
        id=task_id,
        task_type="generation",
        status=TaskStatus.PENDING,
        total_items=1,
        task_metadata={
            "provider": input.provider,
            "model": input.model,
            "report_id": input.report_id,
            "template_id": input.template_id,
            "prompting_strategy_id": input.prompting_id,
        },
    )
    create_background_task(task, session)

    background_tasks.add_task(
        _generate_task_with_tracking,
        task_id=task_id,
        session=session,
        input=input,
        prompt_template_str=prompt_template_str,
        template=template_str,
        sanitized_input=sanitized_input,
        background=True,
    )
    return BackgroundGenerationResponse(message="Generation task queued", task_id=task_id)


async def _generate_task(
    session: SessionDep,
    input: GenerateModel,
    prompt_template_str: str,
    template: str,
    sanitized_input: str,
    background: bool = False,
):
    logger.info("_generate_task")

    if input.provider == "ollama":
        try:
            return oolama_generate_local(
                input=input,
                prompt_template_str=prompt_template_str,
                model=input.model,
                options=input.options,
                session=session,
                template=template,
                sanitized_input=sanitized_input,
            )
        except ConnectionError as e:
            logger.error("Ollama connection error: %s", str(e))
            raise HTTPException(status_code=503, detail=str(e))
    elif input.provider == "ollama_server":
        try:
            return await oolama_generate_server(
                input=input,
                prompt_template_str=prompt_template_str,
                model=input.model,
                options=input.options,
                session=session,
                template=template,
                sanitized_input=sanitized_input,
                background=background,
            )
        except ConnectionError as e:
            logger.error("Ollama connection error: %s", str(e))
            raise HTTPException(status_code=503, detail=str(e))
    elif input.provider == "openrouter":
        try:
            return await openrouter_generate(
                input=input,
                prompt_template_str=prompt_template_str,
                model=input.model,
                options=input.options,
                session=session,
                template=template,
                sanitized_input=sanitized_input,
                background=background,
            )
        except Exception as e:
            logger.error("OpenRouter API error: %s", str(e))
            raise HTTPException(status_code=503, detail=str(e))


async def _generate_task_with_tracking(
    task_id: str,
    session: SessionDep,
    input: GenerateModel,
    prompt_template_str: str,
    template: str,
    sanitized_input: str,
    background: bool = True,
):
    """Wrapper for _generate_task that includes progress tracking"""
    try:
        # Update task to running
        update_background_task(
            task_id,
            {
                "status": TaskStatus.RUNNING,
                "started_at": datetime.utcnow(),
                "progress": 0,
            },
            session,
        )

        # Run the actual generation
        result = await _generate_task(
            session=session,
            input=input,
            prompt_template_str=prompt_template_str,
            template=template,
            sanitized_input=sanitized_input,
            background=background,
        )

        # Update task to completed
        update_background_task(
            task_id,
            {
                "status": TaskStatus.COMPLETED,
                "completed_at": datetime.utcnow(),
                "progress": 100,
                "processed_items": 1,
            },
            session,
        )

        return result

    except Exception as e:
        # Update task to failed
        update_background_task(
            task_id,
            {
                "status": TaskStatus.FAILED,
                "completed_at": datetime.utcnow(),
                "error_message": str(e),
            },
            session,
        )
        logger.error(f"Background task {task_id} failed: {str(e)}")
        raise


async def _generate_collection_task(
    task_id: str,
    reports: list,
    template_id: int,
    prompting_id: int,
    provider: str,
    model: str,
    options: dict | None,
    session: SessionDep,
):
    """Process collection generation with progress tracking"""
    try:
        # Update task to running
        update_background_task(
            task_id,
            {
                "status": TaskStatus.RUNNING,
                "started_at": datetime.utcnow(),
                "progress": 0,
            },
            session,
        )

        total_reports = len(reports)
        processed = 0

        for report in reports:
            try:
                generation_input = GenerateModel(
                    report_id=report.id,
                    template_id=template_id,
                    provider=provider,
                    model=model,
                    prompting_id=prompting_id,
                    options=options,
                )

                # Use the same background generation logic as generate_background
                await _generate_single_report_in_collection(
                    session=session,
                    input=generation_input,
                )
                processed += 1

                # Update progress
                progress = int((processed / total_reports) * 100)
                update_background_task(
                    task_id,
                    {"progress": progress, "processed_items": processed},
                    session,
                )

            except Exception as e:
                logger.error(f"Failed to generate for report {report.id}: {str(e)}")
                # Continue with other reports

        # Mark as completed
        update_background_task(
            task_id,
            {
                "status": TaskStatus.COMPLETED,
                "completed_at": datetime.utcnow(),
                "progress": 100,
                "processed_items": processed,
            },
            session,
        )

    except Exception as e:
        # Update task to failed
        update_background_task(
            task_id,
            {
                "status": TaskStatus.FAILED,
                "completed_at": datetime.utcnow(),
                "error_message": str(e),
            },
            session,
        )
        logger.error(f"Collection generation task {task_id} failed: {str(e)}")
        raise


async def _generate_single_report_in_collection(
    session: SessionDep,
    input: GenerateModel,
):
    """Generate a single report within a collection using the same logic as generate_background"""
    # Get template from template_id if provided
    template_str = input.template
    if (template_str is None or template_str == "") and input.template_id is not None:
        template = read_template_from_db(template_id=input.template_id, session=session)
        template_str = json.dumps(template.schema_model_json)

    # Get text from report_id if provided
    input_text = input.input_text
    if (input_text is None or input_text == "") and input.report_id is not None:
        report = get_report_text(report_id=input.report_id, session=session)
        input_text = report.text

    # get the prompting strategy
    prompting_strat = get_prompting_strategy(strategy_id=input.prompting_id, session=session)

    sanitized_input = replace_dates(input_text)
    imported_module = _load_prompting_strategy(prompting_strat.filename)
    prompt_template_str = imported_module.create_prompt(
        input_text=sanitized_input, template=template_str
    )

    # Run the actual generation
    result = await _generate_task(
        session=session,
        input=input,
        prompt_template_str=prompt_template_str,
        template=template_str,
        sanitized_input=sanitized_input,
        background=True,
    )

    return result


def handle_generation_result(
    input: GenerateModel,
    result: ollama.GenerateResponse,
    prompt_template_str: str,
    session: SessionDep,
    template: str,
    sanitized_input: str,
) -> GenerationResponse:
    total_duration = result["total_duration"]
    load_duration = result["load_duration"]
    prompt_eval_count = result["prompt_eval_count"]
    prompt_eval_duration = result["prompt_eval_duration"]
    eval_count = result["eval_count"]
    eval_duration = result["eval_duration"]
    response = result["response"]
    validation_success = False
    # PHI hygiene: log timings and eval counts - not the response body, which
    # contains the LLM's extraction of report content.
    logger.info(
        "Ollama generation: total=%dns prompt_eval=%d eval=%d response_length=%d",
        total_duration,
        prompt_eval_count,
        eval_count,
        len(response) if isinstance(response, str) else -1,
    )

    validation_success, result_parsed, result_parsed_raw = parse_response(response, template)

    options_str = json.dumps(input.options) if input.options is not None else None

    generation = Generation(
        total_duration=total_duration,
        load_duration=load_duration,
        prompt_eval_count=prompt_eval_count,
        prompt_eval_duration=prompt_eval_duration,
        eval_count=eval_count,
        eval_duration=eval_duration,
        template=template,
        input_text=sanitized_input,
        prompt=prompt_template_str,
        prompting_strategy_id=input.prompting_id,
        response=json.dumps(response, ensure_ascii=False),
        validation_success=validation_success,
        provider=input.provider,
        model=input.model,
        template_id=input.template_id,
        report_id=input.report_id,
        options=options_str,
    )

    logger.info(
        "Creating new generation record: provider=%s, model=%s, duration=%.2fs",
        input.provider,
        input.model,
        total_duration,
    )
    create_generation(generation=generation, session=session)

    generation.response = json.loads(generation.response)

    return GenerationResponse(
        result_parsed=result_parsed, result_parsed_raw=result_parsed_raw, generation=generation
    )


@router.post("/get_token_count", response_model=TokenCountResponse)
def get_token_count(request: dict, session: SessionDep):
    input_text = request.get("input_text", "")
    template = request.get("template", "")
    model = request.get("model", "")
    prompting_id = request.get("prompting_id", 2)

    if not input_text:
        raise HTTPException(status_code=400, detail="input_text is required")
    if not model:
        raise HTTPException(status_code=400, detail="model is required")
    if not template:
        raise HTTPException(status_code=400, detail="template is required")

    # Get the prompting strategy to build the full prompt
    prompting_strat = get_prompting_strategy(strategy_id=prompting_id, session=session)

    sanitized_input = replace_dates(input_text)
    imported_module = _load_prompting_strategy(prompting_strat.filename)
    full_prompt = imported_module.create_prompt(input_text=sanitized_input, template=template)
    if model.startswith("llama3") or model.startswith("mistral-small"):
        # Llama 3.3 uses the same tokenizer as Llama 3/3.1 (cl100k_base)
        encoding = tiktoken.get_encoding("cl100k_base")
        tokens = encoding.encode(full_prompt)

        return TokenCountResponse(input_text=full_prompt, model=model, token_count=len(tokens))

    raise ValueError(f"Cannot determine tokens for model {model}")


@router.delete("/{generation_id}", response_model=dict)
def delete_generation_by_id(
    generation_id: int,
    session: SessionDep,
):
    """
    Delete a specific generation by ID
    """
    try:
        delete_generation(generation_id=generation_id, session=session)
        return {"message": "Generation deleted successfully"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to delete generation: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
