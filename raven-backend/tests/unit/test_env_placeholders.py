"""Guards against committing real-looking default credentials in .env.example.

Audit item 0.4: replace weak defaults with <change-me> placeholders.
"""

from pathlib import Path

WEAK_VALUES = {"example", "password", "changeme", "admin", "root"}


def test_env_example_contains_no_weak_defaults():
    repo_root = Path(__file__).parents[3]
    content = (repo_root / ".env.example").read_text(encoding="utf-8")
    for line in content.splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        _, _, value = line.partition("=")
        value = value.strip().strip('"').strip("'").lower()
        assert value not in WEAK_VALUES, f"Weak default in .env.example: {line}"
