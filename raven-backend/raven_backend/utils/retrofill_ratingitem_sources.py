#!/usr/bin/env python3
"""
Script to analyze and report potential source field updates for rating items.

For all ratings with ID in the specified range, this script:
1. Gets all rating items for each rating via API
2. Gets the corresponding generation via API
3. Checks if the generation has source fields for the rating item keys
4. Reports what the source field should be updated to
5. Outputs findings to a CSV file
6. Caches parsed generations to improve performance
"""

import csv
from datetime import datetime

import requests
import typer
from rich.console import Console
from rich.progress import Progress

# Configuration
API_BASE_URL = "http://localhost:8000"
console = Console()
app = typer.Typer()


def get_rating_items_by_max_id(max_id: int) -> list:
    """Get all rating items with ID <= max_id via API."""
    # Note: This assumes there's an API endpoint to get rating items
    # Since the current API doesn't have this endpoint, we'll need to get them through ratings
    # This is a simplified approach - in practice you might need to iterate through ratings

    # For now, we'll make a simple request and handle the case where we need to build this
    try:
        response = requests.get(f"{API_BASE_URL}/rating-items", params={"max_id": max_id})
        if response.status_code == 200:
            return response.json()
        else:
            print(f"API request failed with status {response.status_code}")
            return []
    except requests.RequestException as e:
        print(f"Error calling API: {e}")
        return []


def get_generation_by_id(generation_id: int) -> dict | None:
    """Get a generation by ID via API."""
    try:
        response = requests.get(f"{API_BASE_URL}/generations/{generation_id}")
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to get generation {generation_id}: status {response.status_code}")
            return None
    except requests.RequestException as e:
        print(f"Error getting generation {generation_id}: {e}")
        return None


def get_rating_by_id(rating_id: int) -> dict | None:
    """Get a rating by ID via API."""
    try:
        response = requests.get(f"{API_BASE_URL}/ratings/{rating_id}")
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to get rating {rating_id}: status {response.status_code}")
            return None
    except requests.RequestException as e:
        print(f"Error getting rating {rating_id}: {e}")
        return None


def get_rating_items_for_rating(rating_id: int) -> list:
    """Get all rating items for a specific rating via API."""
    try:
        response = requests.get(f"{API_BASE_URL}/ratings/{rating_id}/items")
        if response.status_code == 200:
            return response.json()
        else:
            print(
                f"Failed to get rating items for rating {rating_id}: status {response.status_code}"
            )
            return []
    except requests.RequestException as e:
        print(f"Error getting rating items for rating {rating_id}: {e}")
        return []


def parse_generation_response(generation_data: dict, cache: dict[int, dict]) -> dict:
    """Parse a generation's response and cache the result."""
    generation_id = generation_data["generation"]["id"]

    if generation_id in cache:
        return cache[generation_id]

    try:
        # Use the already parsed result_parsed from the API response
        result_parsed = generation_data.get("result_parsed", {})
        cache[generation_id] = result_parsed
        return result_parsed
    except Exception as e:
        print(f"Warning: Failed to parse generation {generation_id}: {e}")
        cache[generation_id] = {}
        return {}


def get_all_ratings_with_items_in_range(min_rating_id: int, max_rating_id: int) -> list:
    """
    Get all ratings with IDs in the specified range and their rating items.
    Returns a list of tuples: (rating_data, rating_items)
    """
    ratings_with_items = []

    for rating_id in range(min_rating_id, max_rating_id + 1):
        try:
            # Get rating data
            rating_data = get_rating_by_id(rating_id)
            if not rating_data:
                continue

            # Get rating items for this rating
            rating_items = get_rating_items_for_rating(rating_id)

            if rating_items:
                # Add generation_id to each item for convenience
                for item in rating_items:
                    item["generation_id"] = rating_data["generation_id"]

                ratings_with_items.append((rating_data, rating_items))

        except requests.RequestException:
            # Skip this rating ID and continue
            continue

    return ratings_with_items


@app.command()
def main(
    max_rating_id: int = typer.Option(443, help="Maximum rating ID to process (inclusive)"),
    min_rating_id: int = typer.Option(308, help="Minimum rating ID to process (inclusive)"),
    output: str = typer.Option("source_analysis.csv", help="Output CSV file path"),
    api_url: str = typer.Option("http://localhost:8000", help="Base URL for the API"),
):
    """Analyze source fields in rating items (read-only)"""

    global API_BASE_URL
    API_BASE_URL = api_url

    generation_cache: dict[int, dict] = {}
    findings = []

    try:
        console.print(f"Fetching ratings in ID range {min_rating_id} to {max_rating_id} via API...")

        # Get all ratings in the specified range and their rating items
        ratings_with_items = get_all_ratings_with_items_in_range(min_rating_id, max_rating_id)

        # Count total rating items to process
        total_items = sum(len(items) for _, items in ratings_with_items)

        console.print(
            f"Processing {total_items} rating items from {len(ratings_with_items)} ratings with ID {min_rating_id} to {max_rating_id}"
        )

        processed_count = 0
        potential_updates = 0

        with Progress() as progress:
            task = progress.add_task("[green]Processing rating items...", total=total_items)

            for rating_data, rating_items in ratings_with_items:
                generation_id = rating_data["generation_id"]

                # Get the generation data once per rating (more efficient)
                generation_data = get_generation_by_id(generation_id)
                if not generation_data:
                    # Skip all items in this rating if we can't get generation data
                    progress.update(task, advance=len(rating_items))
                    continue

                # Parse the generation response (using cache)
                parsed_response = parse_generation_response(generation_data, generation_cache)

                # Process all rating items for this rating
                for rating_item in rating_items:
                    processed_count += 1
                    progress.update(task, advance=1)

                    # Check current source value
                    current_source = rating_item.get("source", "")

                    # Look for the source field in the structured response
                    key = rating_item["key"]
                    source_value = None

                    if key in parsed_response and isinstance(parsed_response[key], dict):
                        source_value = parsed_response[key].get("source")

                    # Determine if this would be an update
                    should_update = False
                    new_source_value = ""

                    if source_value is not None and str(source_value).strip():
                        new_source_value = str(source_value).strip()
                        # Check if this would be a change
                        if not current_source or current_source.strip() != new_source_value:
                            should_update = True
                            potential_updates += 1

                    # Record the finding
                    finding = {
                        "rating_item_id": rating_item["id"],
                        "rating_id": rating_item["rating_id"],
                        "generation_id": generation_id,
                        "key": rating_item["key"],
                        "current_source": current_source,
                        "found_source_value": new_source_value,
                        "would_update": should_update,
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                    findings.append(finding)

        # Write findings to CSV
        with open(output, "w", newline="", encoding="utf-8") as csvfile:
            fieldnames = [
                "rating_item_id",
                "rating_id",
                "generation_id",
                "key",
                "current_source",
                "found_source_value",
                "would_update",
                "timestamp",
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(findings)

        console.print(f"[green]Wrote {len(findings)} findings to {output}")

        console.print("\n[bold]Summary:[/bold]")
        console.print(f"- Processed: {processed_count} rating items")
        console.print(f"- Total findings: {len(findings)}")
        console.print(f"- Potential updates: {potential_updates}")
        console.print(f"- Cached generations: {len(generation_cache)}")
        console.print(f"- Analysis saved to: {output}")

    except Exception as e:
        console.print(f"[red]Error: {e}")
        raise typer.Exit(1)


@app.command()
def generate_sql(
    csv_file: str = typer.Option("source_analysis.csv", help="Input CSV file path"),
    output_sql: str = typer.Option("update_sources.sql", help="Output SQL file path"),
):
    """Generate SQL UPDATE statements from CSV analysis results"""

    try:
        # Read the CSV file
        updates = []
        total_rows = 0

        with open(csv_file, encoding="utf-8") as csvfile:
            reader = csv.DictReader(csvfile)

            for row in reader:
                total_rows += 1

                # Only process rows where would_update is True
                if row["would_update"].lower() == "true":
                    rating_item_id = row["rating_item_id"]
                    new_source = row["found_source_value"]

                    # Escape single quotes in the source value for SQL
                    escaped_source = new_source.replace("'", "''")

                    # Generate UPDATE statement
                    sql_statement = f"UPDATE rating_items SET source = '{escaped_source}' WHERE id = {rating_item_id};"
                    updates.append(sql_statement)

        # Write SQL statements to file
        with open(output_sql, "w", encoding="utf-8") as sqlfile:
            sqlfile.write("-- SQL UPDATE statements for rating item sources\n")
            sqlfile.write(f"-- Generated from: {csv_file}\n")
            sqlfile.write(f"-- Generated at: {datetime.utcnow().isoformat()}\n")
            sqlfile.write(f"-- Total updates: {len(updates)}\n\n")

            sqlfile.write("BEGIN TRANSACTION;\n\n")

            for sql_statement in updates:
                sqlfile.write(sql_statement + "\n")

            sqlfile.write("\n-- Uncomment the line below to commit the transaction\n")
            sqlfile.write("-- COMMIT;\n")
            sqlfile.write("\n-- Or uncomment this line to rollback\n")
            sqlfile.write("-- ROLLBACK;\n")

        console.print(f"[green]Generated SQL file: {output_sql}")
        console.print("\n[bold]Summary:[/bold]")
        console.print(f"- Total CSV rows processed: {total_rows}")
        console.print(f"- UPDATE statements generated: {len(updates)}")

    except FileNotFoundError:
        console.print(f"[red]Error: CSV file '{csv_file}' not found")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Error generating SQL: {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
