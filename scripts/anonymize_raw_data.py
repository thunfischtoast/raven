import hashlib
import random
import re
from datetime import datetime, timedelta
from pathlib import Path
from re import Pattern


def get_stable_random_date(
    pseudonym: str, start_date: datetime, min_days: int = 30, max_days: int = 365
) -> datetime:
    """Generate a random but stable date offset for a given pseudonym"""
    # Create a hash of the pseudonym to get a stable random number
    hash_obj = hashlib.md5(pseudonym.encode())
    hash_int = int(hash_obj.hexdigest(), 16)

    # Use the hash to generate a stable random number of days
    random.seed(hash_int)
    days_offset = random.randint(min_days, max_days)

    return start_date + timedelta(days=days_offset)


def get_date_patterns() -> list[Pattern]:
    """Return compiled regex patterns for different date formats"""
    return [
        re.compile(r"\b(\d{2})\.(\d{2})\.(\d{4})\b"),  # DD.MM.YYYY
        re.compile(r"\b(\d{2})\.(\d{2})\.(\d{2})\b"),  # DD.MM.YY
        re.compile(r"\b(\d{2})/(\d{2})/(\d{2})\b"),  # DD/MM/YY
        re.compile(r"\b(\d{2})\.(\d{2})\b"),  # DD.MM
        re.compile(r"\b(\d{2})/(\d{4})\b"),  # MM/YYYY
        re.compile(r"\b(\d{2})/(\d{2})\b"),  # MM/YY
        re.compile(r"\b(\d{2})\s*-\s*(\d{2})/(\d{2})\b"),  # MM - MM/YY
        re.compile(r"\b(\d{1})\.(\d{1})\.(\d{2})\b"),  # D.M.YY
        re.compile(r"\b(\d{2})\.(\d{1})\.(\d{2})\b"),  # DD.M.YY
        re.compile(r"\b(\d{1})\.(\d{2})\.(\d{2})\b"),  # D.MM.YY
        re.compile(r"\b(\d{1})\.(\d{1})\.(\d{4})\b"),  # D.M.YYYY
        re.compile(r"\b(\d{2})\.(\d{1})\.(\d{4})\b"),  # DD.M.YYYY
        re.compile(r"\b(\d{1})\.(\d{2})\.(\d{4})\b"),  # D.MM.YYYY
        re.compile(r"\b(\d{2}) (\d{1}) (\d{1})\.(\d{3})\b"),  # DD M Y.YYYY
    ]


def anonymize_content(content: str) -> str:
    """Replace all dates in the content with XX"""
    patterns = get_date_patterns()

    # Replace dates with XX
    for pattern in patterns:
        if pattern.pattern == r"\b(\d{2})\.(\d{2})\b":  # DD.MM pattern
            content = pattern.sub("XX.XX", content)
        elif pattern.pattern == r"\b(\d{2})/(\d{4})\b":  # MM/YYYY pattern
            content = pattern.sub("XX/XXXX", content)
        elif pattern.pattern == r"\b(\d{2})/(\d{2})\b":  # MM/YY pattern
            content = pattern.sub("XX/XX", content)
        elif pattern.pattern == r"\b(\d{2})\s*-\s*(\d{2})/(\d{2})\b":  # MM - MM/YY pattern
            content = pattern.sub("XX - XX/XX", content)
        else:  # All other patterns (DD.MM.YY, DD.MM.YYYY, etc)
            content = pattern.sub("XX.XX.XX", content)

    return content


def process_folder(input_folder: Path, output_folder: Path):
    """Process all text files in the given folder and write to output folder"""
    if not input_folder.exists():
        raise ValueError(f"Input folder path does not exist: {input_folder}")

    # Create output folder if it doesn't exist
    output_folder.mkdir(parents=True, exist_ok=True)

    # Dictionary to store the earliest date for each pseudonym
    pseudonym_dates = {}
    # Dictionary to store the new base date for each pseudonym
    new_base_dates = {}

    # First pass: find earliest date for each pseudonym
    for filepath in input_folder.glob("*.txt"):
        match = re.match(r"([^_]+)_(\d{2})_(\d{2})_(\d{2})(?:_\d+)?\.txt", filepath.name)
        if not match:
            continue

        pseudonym = match.group(1)
        day = int(match.group(2))
        month = int(match.group(3))
        year = int(match.group(4))

        try:
            date = datetime(2000 + year, month, day)
        except ValueError:
            print(f"Invalid date in filename: {filepath}")
            continue

        if pseudonym not in pseudonym_dates or date < pseudonym_dates[pseudonym]:
            pseudonym_dates[pseudonym] = date

    # Generate new base dates for each pseudonym
    for pseudonym, earliest_date in pseudonym_dates.items():
        new_base_dates[pseudonym] = get_stable_random_date(pseudonym, earliest_date)

    # Second pass: copy files with new names
    for filepath in input_folder.glob("*.txt"):
        match = re.match(r"([^_]+)_(\d{2})_(\d{2})_(\d{2})(?:_(\d+))?\.txt", filepath.name)
        if not match:
            continue

        pseudonym = match.group(1)
        day = int(match.group(2))
        month = int(match.group(3))
        year = int(match.group(4))
        index = match.group(5)

        try:
            current_date = datetime(2000 + year, month, day)
        except ValueError:
            continue

        # Calculate days difference from base date
        days_diff = (current_date - pseudonym_dates[pseudonym]).days

        # Subsequent dates - use +XD format
        new_filename = f"{pseudonym}+{days_diff}D"

        # Add index if it exists
        if index:
            new_filename += f"_{index}"

        new_filename += ".txt"

        # Read, anonymize and write the file with new name
        source = filepath
        content = source.read_text(encoding="utf-8")
        anonymized_content = anonymize_content(content)

        dest = output_folder / new_filename
        dest.write_text(anonymized_content, encoding="utf-8")
        print(f"Created: {dest.name} from {filepath.name}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        print("Usage: python anonymize_raw_data.py <input_folder> <output_folder>")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2]
    try:
        process_folder(Path(input_path), Path(output_path))
        print("Processing completed successfully.")
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)
