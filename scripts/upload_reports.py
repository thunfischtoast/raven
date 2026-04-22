import hashlib
import re
from datetime import datetime, timedelta
from pathlib import Path

import httpx
import typer
from rich import print
from rich.progress import track

from raven_backend.models import ReportText
from raven_backend.utils.logging_config import setup_logger

app = typer.Typer()

logger = setup_logger(__name__)

BASE_DATE = datetime(2020, 1, 1)
FILENAME_PATTERN = re.compile(r"([0-9A-Z]+)\+(\d+)D(?:_(\d+))?\.txt$")
API_BASE_URL = "http://localhost:8001/reports"


def parse_days_from_filename(filename: str) -> int | None:
    match = FILENAME_PATTERN.match(filename)
    if match:
        return int(match.group(2))
    return None


def parse_report_number_from_filename(filename: str) -> int | None:
    match = FILENAME_PATTERN.match(filename)
    if match and match.group(3) is not None:
        return int(match.group(3))
    return 1


def calculate_date(days: int) -> datetime:
    """Calculate date by adding days to base date"""
    return (BASE_DATE + timedelta(days=days)).isoformat()


def calculate_hash(text: str) -> str:
    """Calculate SHA-256 hash of text"""
    return hashlib.sha256(text.encode()).hexdigest()


def process_text(text: str) -> str:
    return (
        text.replace("=========== REPORT TEXT ===========", "")
        .replace("========== REPORT TEXT ENDE =========", "")
        .strip()
    )


def upload_reports(folder_path: Path, collection_name: str, show_progress: bool = True) -> None:
    """
    Upload reports from text files in the given folder.
    Files must match pattern: pseudonym_<n>D.txt
    """
    if not folder_path.is_dir():
        raise ValueError(f"Path {folder_path} is not a directory")

    # Get list of files first for progress tracking
    files = list(folder_path.glob("*.txt"))
    if not files:
        logger.warning(f"No .txt files found in {folder_path}")
        return

    # Get collection ID
    with httpx.Client() as client:
        response = client.get(f"{API_BASE_URL}/collections/")
        response.raise_for_status()
        collections = response.json()

        collection = next((c for c in collections if c["name"] == collection_name), None)
        if not collection:
            raise ValueError(f"Collection '{collection_name}' not found")

        collection_id = collection["id"]
        logger.info(f"Found collection {collection_name} with ID {collection_id}")

        # Use progress bar if requested
        file_iter = track(files) if show_progress else files
        for file_path in file_iter:
            days = parse_days_from_filename(file_path.name)
            if days is None:
                logger.warning(f"Skipping file with invalid name: {file_path.name}")
                continue

            try:
                text = process_text(file_path.read_text(encoding="utf-8"))
                report_number = parse_report_number_from_filename(file_path.name)
                report = ReportText(
                    text=text,
                    date=calculate_date(days),
                    hash=calculate_hash(text),
                    patient_id=file_path.stem.split("_")[0],
                    modality="CR/DX",
                    report_number_day=report_number,
                )

                response = client.post(
                    f"{API_BASE_URL}/", json=report.model_dump(exclude_unset=True)
                )
                response.raise_for_status()
                report_id = response.json()["id"]

                # Add report to collection
                response = client.post(
                    f"{API_BASE_URL}/collections/{collection_id}/reports/{report_id}"
                )
                response.raise_for_status()
                logger.info(
                    f"Successfully uploaded {file_path.name} to collection {collection_name}"
                )

            except Exception as e:
                logger.error(f"Failed to upload {file_path.name}: {str(e)}")


@app.command()
def main(
    folder: Path = typer.Argument(
        ...,
        help="Folder containing report text files",
        exists=True,
        file_okay=False,
        dir_okay=True,
    ),
    collection: str = typer.Option(
        ...,
        "--collection",
        "-c",
        help="Name of the collection to create",
    ),
    no_progress: bool = typer.Option(
        False,
        "--no-progress",
        help="Disable progress bar",
    ),
) -> None:
    """Upload report text files to the API and add them to a collection."""
    try:
        print(f"[bold blue]Processing reports from {folder}[/bold blue]")
        upload_reports(folder, collection, show_progress=not no_progress)
        print("[bold green]Upload complete![/bold green]")
    except Exception as e:
        print(f"[bold red]Error: {str(e)}[/bold red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
