import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import requests
import typer

from anonymize_raw_data import process_folder
from upload_reports import calculate_hash, process_text


def parse_filename_info(filename: str) -> tuple[str | None, int | None, datetime | None]:
    """Parse pseudonym, report number, and date from filename.

    Handles both formats:
    - Original: <pseudonym>_DD_MM_YY_<report_number>.txt
    - Anonymized: <pseudonym>+XD_<report_number>.txt (where X is days since 2020-01-01)

    Returns (pseudonym, report_number, date)
    """
    # Handle original format: pseudonym_DD_MM_YY_report_number.txt
    match = re.match(r"([^_]+)_(\d{2})_(\d{2})_(\d{2})(?:_(\d+))?\.txt", filename)
    if match:
        pseudonym = match.group(1)
        day = int(match.group(2))
        month = int(match.group(3))
        year = int(match.group(4))
        report_number = int(match.group(5)) if match.group(5) else None

        try:
            date = datetime(2000 + year, month, day)
        except ValueError:
            date = None

        return pseudonym, report_number, date

    # Handle anonymized format: pseudonym+XD_report_number.txt
    match = re.match(r"([^+]+)\+(\d+)D(?:_(\d+))?\.txt", filename)
    if match:
        pseudonym = match.group(1)
        days_offset = int(match.group(2))
        report_number = int(match.group(3)) if match.group(3) else None

        # Calculate date as days since 2020-01-01
        base_date = datetime(2020, 1, 1)
        date = base_date + timedelta(days=days_offset)

        return pseudonym, report_number, date

    return None, None, None


def get_reports_stepwise(base_url: str, limit: int = 100) -> list[dict[str, Any]]:
    offset = 0
    all_reports = []

    while True:
        response = requests.get(f"{base_url}/reports", params={"offset": offset, "limit": limit})
        response.raise_for_status()
        result = response.json()

        reports = result["items"]
        all_reports.extend(reports)

        if result["count"] < limit:
            break
        offset += result["count"]

    return all_reports


def create_report(base_url: str, report_data: dict[str, Any]) -> dict[str, Any]:
    """Create a new report in the database"""
    response = requests.post(f"{base_url}/reports/", json=report_data)
    response.raise_for_status()
    return response.json()


def create_collection(base_url: str, collection_name: str) -> dict[str, Any]:
    """Create a new report collection"""
    collection_data = {"name": collection_name, "is_public": False}
    response = requests.post(f"{base_url}/reports/collections/", json=collection_data)
    response.raise_for_status()
    return response.json()


def add_report_to_collection(base_url: str, collection_id: int, report_id: int):
    """Add a report to a collection"""
    response = requests.post(f"{base_url}/reports/collections/{collection_id}/reports/{report_id}")
    response.raise_for_status()
    return response.json()


def upload_missing_reports(
    sync_report_path: Path,
    base_url: str = "http://localhost:8001",
    collection_id: int | None = None,
    collection_name: str | None = None,
    dry_run: bool = False,
):
    """Upload reports that don't exist in the database from sync_report.json"""

    # Validate collection parameters
    if collection_id is None and collection_name is None:
        raise ValueError("Either collection_id or collection_name must be provided")
    if collection_id is not None and collection_name is not None:
        raise ValueError("Only one of collection_id or collection_name should be provided")

    # Load sync report
    try:
        with open(sync_report_path) as f:
            sync_report = json.load(f)
    except FileNotFoundError:
        raise ValueError(f"Sync report file not found: {sync_report_path}")
    except json.JSONDecodeError:
        raise ValueError(f"Invalid JSON in sync report file: {sync_report_path}")

    # Find reports that don't exist in the database
    missing_reports = [item for item in sync_report["data"] if not item["exists"]]

    if not missing_reports:
        typer.echo("No missing reports found in sync report")
        return

    if dry_run:
        typer.echo(f"[DRY RUN] Found {len(missing_reports)} missing reports that would be uploaded")
    else:
        typer.echo(f"Found {len(missing_reports)} missing reports to upload")

    # Create collection if needed
    if collection_name:
        if dry_run:
            typer.echo(f"[DRY RUN] Would create new collection: {collection_name}")
            collection_id = -1  # Placeholder for dry run
        else:
            try:
                typer.echo(f"Creating new collection: {collection_name}")
                collection = create_collection(base_url, collection_name)
                collection_id = collection["id"]
                typer.echo(f"Created collection with ID: {collection_id}")
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 422:
                    typer.echo(f"Collection '{collection_name}' may already exist", err=True)
                raise

    uploaded_count = 0
    failed_uploads = []

    label = "[DRY RUN] Processing reports" if dry_run else "Uploading reports"
    with typer.progressbar(missing_reports, label=label) as progress:
        for item in progress:
            try:
                # Read the file content
                file_path = Path(item["input_path"])
                if not file_path.exists():
                    failed_uploads.append(f"{item['filename']}: File not found")
                    continue

                content = file_path.read_text(encoding="utf-8")
                processed_content = process_text(content)
                file_hash = calculate_hash(processed_content)

                # Parse date from filename
                filename_date = None
                if item["filename_date"]:
                    filename_date = datetime.fromisoformat(item["filename_date"])

                # Create report data
                report_data = {
                    "text": processed_content,
                    "hash": file_hash,
                    "patient_id": item["pseudonym"],
                    "date": filename_date.isoformat()
                    if filename_date
                    else datetime.utcnow().isoformat(),
                    "modality": None,  # Could be extracted from filename if needed
                    "report_number_day": item["filename_report_number"] or 1,
                }

                if dry_run:
                    # In dry run mode, just show what would be created
                    typer.echo(
                        f"[DRY RUN] Would create report: {item['filename']} (patient: {item['pseudonym']}, hash: {file_hash[:8]}...)"
                    )
                    if collection_id:
                        typer.echo(f"[DRY RUN] Would add to collection ID: {collection_id}")
                else:
                    # Create the report
                    created_report = create_report(base_url, report_data)

                    # Add to collection if specified
                    if collection_id:
                        add_report_to_collection(base_url, collection_id, created_report["id"])

                uploaded_count += 1

            except Exception as e:
                failed_uploads.append(f"{item['filename']}: {str(e)}")

    # Report results
    if dry_run:
        typer.echo(f"[DRY RUN] Would upload {uploaded_count} reports")
        if collection_id and collection_id != -1:
            typer.echo(f"[DRY RUN] Would add reports to collection ID: {collection_id}")
        elif collection_name:
            typer.echo(f"[DRY RUN] Would add reports to new collection: {collection_name}")
    else:
        typer.echo(f"Successfully uploaded {uploaded_count} reports")
        if collection_id:
            typer.echo(f"Added reports to collection ID: {collection_id}")

    if failed_uploads:
        prefix = "[DRY RUN] Would fail to upload" if dry_run else "Failed to upload"
        typer.echo(f"{prefix} {len(failed_uploads)} reports:")
        for failure in failed_uploads:
            typer.echo(f"  - {failure}", err=True)


def main(
    input_dir: Path,
    base_url: str = "http://localhost:8001",
    output_path: Path = Path("data/sync_report.json"),
):
    """Check input files against existing database reports"""
    files = list(input_dir.glob("*.txt"))
    typer.echo(f"Processing {len(files)} files in {input_dir}")

    try:
        typer.echo("Fetching existing reports...")
        reports = get_reports_stepwise(base_url)
        hash_map = {r["hash"]: r for r in reports}
        typer.echo(f"Found {len(reports)} existing reports")
    except Exception as e:
        typer.echo(f"Failed to get reports: {str(e)}", err=True)
        raise typer.Exit(code=1)

    results = []

    with typer.progressbar(files) as _files:
        for filepath in _files:
            try:
                content = filepath.read_text(encoding="utf-8")
                processed_content = process_text(content)
                file_hash = calculate_hash(processed_content)
                report = hash_map.get(file_hash)

                # Parse pseudonym, report number, and date from filename
                pseudonym, filename_report_number, filename_date = parse_filename_info(
                    filepath.name
                )
                patient_id_matches = report and report["patient_id"] == pseudonym

                # Check if report number matches
                # True if no report number in filename, or if it matches the database value
                report_number_matches = report and (
                    filename_report_number is None
                    or report["report_number_day"] == filename_report_number
                )

                # Check if date matches (compare only the date part, not time)
                date_matches = None
                if report and filename_date:
                    try:
                        # Parse the database date string to datetime
                        db_date = datetime.fromisoformat(report["date"].replace("Z", "+00:00"))
                        date_matches = filename_date.date() == db_date.date()
                    except (ValueError, KeyError):
                        date_matches = False

                # Overall match status - true if all individual matches are true
                matches = (
                    bool(report)
                    and patient_id_matches
                    and report_number_matches
                    and (date_matches is True)
                )

                results.append(
                    {
                        "input_path": str(filepath.resolve()),
                        "filename": filepath.name,
                        "pseudonym": pseudonym,
                        "hash": file_hash,
                        "exists": bool(report),
                        "patient_id_matches": patient_id_matches,
                        "report_number_matches": report_number_matches,
                        "date_matches": date_matches,
                        "matches": matches,
                        "filename_report_number": filename_report_number,
                        "filename_date": filename_date.isoformat() if filename_date else None,
                        "report": report
                        and {
                            "id": report["id"],
                            "patient_id": report["patient_id"],
                            "report_number_day": report["report_number_day"],
                            "date": report["date"],
                            "expected_date": filename_date.isoformat() if filename_date else None,
                        },
                    }
                )
            except UnicodeDecodeError:
                typer.echo(f"Skipping non-UTF8 file: {filepath}", err=True)
            except Exception as e:
                typer.echo(f"Error processing {filepath}: {str(e)}", err=True)

    # Create summary with problems
    problems = []
    hash_to_files = {}

    # Group files by hash to find duplicates
    for result in results:
        file_hash = result["hash"]
        if file_hash not in hash_to_files:
            hash_to_files[file_hash] = []
        hash_to_files[file_hash].append(result["filename"])

    # Find problems: exists=True but matches=False
    for result in results:
        if result["exists"] and not result["matches"]:
            filename = result["filename"]
            issues = []

            if not result["patient_id_matches"]:
                issues.append("patient_id mismatch")
            if not result["report_number_matches"]:
                issues.append("report_number mismatch")
            if result["date_matches"] is False:
                issues.append("date mismatch")

            problem_desc = f"{filename}: {', '.join(issues)}"
            problems.append(problem_desc)

    # Find duplicate hashes
    for file_hash, filenames in hash_to_files.items():
        if len(filenames) > 1:
            problems.append(f"Duplicate hash {file_hash[:8]}...: {', '.join(filenames)}")

    # Create structured report
    report = {
        "summary": {
            "total_files": len(results),
            "existing_reports": sum(1 for r in results if r["exists"]),
            "matching_reports": sum(1 for r in results if r["matches"]),
            "problems": problems,
        },
        "data": results,
    }

    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)

    typer.echo(f"Results written to {output_path}")
    typer.echo(
        f"Summary: {len(results)} files, {len([r for r in results if r['exists']])} exist, {len([r for r in results if r['matches']])} match"
    )
    if problems:
        typer.echo(f"Found {len(problems)} problems - see {output_path} for details")


app = typer.Typer()


@app.command("check")
def check_command(
    input_dir: Path = typer.Argument(..., help="Directory containing anonymized text files"),
    base_url: str = "http://localhost:8001",
    output_path: Path = typer.Option(
        "data/sync_report.json", help="Output path for the sync report JSON file"
    ),
):
    """Check input files against existing database reports"""
    main(input_dir, base_url, output_path)


@app.command("anonymize")
def anonymize_command(
    input_dir: Path = typer.Argument(..., help="Directory containing raw text files to anonymize"),
    output_dir: Path = typer.Argument(..., help="Directory to write anonymized files"),
):
    """Anonymize raw text files using the anonymization process"""
    try:
        process_folder(input_dir, output_dir)
        typer.echo(f"Anonymization completed. Files written to {output_dir}")
    except Exception as e:
        typer.echo(f"Error during anonymization: {str(e)}", err=True)
        raise typer.Exit(code=1)


@app.command("upload")
def upload_command(
    sync_report_path: Path = typer.Argument(..., help="Path to sync_report.json file"),
    base_url: str = typer.Option("http://localhost:8001", help="Base URL of the API server"),
    collection_id: int | None = typer.Option(
        None, "--collection-id", help="ID of existing collection to add reports to"
    ),
    collection_name: str | None = typer.Option(
        None, "--collection-name", help="Name of new collection to create"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Show what would be uploaded without actually doing it"
    ),
):
    """Upload missing reports from sync_report.json to the database"""
    try:
        upload_missing_reports(sync_report_path, base_url, collection_id, collection_name, dry_run)
    except Exception as e:
        typer.echo(f"Error during upload: {str(e)}", err=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
