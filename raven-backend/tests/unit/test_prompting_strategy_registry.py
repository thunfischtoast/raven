"""Guards the prompting-strategy allowlist in routers.generations.

Audit item 0.3 replaced the `importlib.import_module("raven_backend." + dbstring)`
pattern with an explicit allowlist. These tests make sure the allowlist
can't silently drift out of sync with the actual modules on disk.
"""

from pathlib import Path

import pytest
from fastapi import HTTPException

from raven_backend.routers.generations import (
    ALLOWED_PROMPTING_STRATEGIES,
    _load_prompting_strategy,
)


def test_registry_covers_every_module_on_disk():
    """Every .py in raven_backend/promptingStrategy/ (except __init__) must be registered."""
    strategies_dir = Path(__file__).parents[2] / "raven_backend" / "promptingStrategy"
    disk = {p.name for p in strategies_dir.glob("*.py") if p.name != "__init__.py"}
    registered = set(ALLOWED_PROMPTING_STRATEGIES)
    missing = disk - registered
    assert not missing, (
        f"Strategies exist on disk but are not in the allowlist: {sorted(missing)}. "
        "Add them to ALLOWED_PROMPTING_STRATEGIES in raven_backend/routers/generations.py."
    )


def test_registry_points_at_resolvable_modules():
    """Every module path in the registry must be importable."""
    import importlib

    for filename, module_path in ALLOWED_PROMPTING_STRATEGIES.items():
        module = importlib.import_module(module_path)
        assert hasattr(module, "create_prompt"), (
            f"{filename} -> {module_path} is registered but its module has no `create_prompt`"
        )


def test_load_prompting_strategy_rejects_unknown_filename():
    with pytest.raises(HTTPException) as excinfo:
        _load_prompting_strategy("definitely_not_registered.py")
    assert excinfo.value.status_code == 404


def test_load_prompting_strategy_rejects_traversal_attempt():
    """A DB-stored filename cannot escape the allowlist - even a path traversal."""
    with pytest.raises(HTTPException) as excinfo:
        _load_prompting_strategy("../../os.py")
    assert excinfo.value.status_code == 404


def test_load_prompting_strategy_accepts_filename_without_py_suffix():
    """The registry is keyed by filenames ending in .py, but the DB column
    historically sometimes omits the suffix - the helper must handle both."""
    # pick any real registered strategy
    sample = next(iter(ALLOWED_PROMPTING_STRATEGIES))
    stem = sample[:-3]  # strip .py
    module = _load_prompting_strategy(stem)
    assert hasattr(module, "create_prompt")
