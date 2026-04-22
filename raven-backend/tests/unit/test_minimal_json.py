"""Unit tests for backend.utils.model_utils.generate_minimal_json."""

from datetime import date, datetime
from enum import StrEnum
from typing import Optional  # noqa: UP007

from pydantic import BaseModel

from raven_backend.utils.model_utils import generate_minimal_json


def test_primitive_fields():
    class M(BaseModel):
        s: str
        i: int
        f: float
        b: bool

    out = generate_minimal_json(M)
    assert out == {"s": "", "i": 0, "f": 0.0, "b": False}


def test_datetime_and_date_fields_are_iso_strings():
    class M(BaseModel):
        dt: datetime
        d: date

    out = generate_minimal_json(M)
    datetime.fromisoformat(out["dt"])
    date.fromisoformat(out["d"])


def test_optional_field_uses_inner_type():
    class M(BaseModel):
        x: Optional[str] = None  # noqa: UP045

    out = generate_minimal_json(M)
    assert out == {"x": ""}


def test_list_of_primitives_is_empty_list():
    class M(BaseModel):
        items: list[str]

    out = generate_minimal_json(M)
    assert out == {"items": []}


def test_list_of_models_has_one_minimal_instance():
    class Inner(BaseModel):
        name: str

    class Outer(BaseModel):
        children: list[Inner]

    out = generate_minimal_json(Outer)
    assert out == {"children": [{"name": ""}]}


def test_nested_model_recurses():
    class Inner(BaseModel):
        name: str
        count: int

    class Outer(BaseModel):
        inner: Inner

    out = generate_minimal_json(Outer)
    assert out == {"inner": {"name": "", "count": 0}}


def test_enum_uses_first_value():
    class Severity(StrEnum):
        MILD = "mild"
        SEVERE = "severe"

    class M(BaseModel):
        level: Severity

    out = generate_minimal_json(M)
    assert out == {"level": "mild"}


def test_unknown_type_falls_back_to_none():
    class Weird:
        pass

    class M(BaseModel):
        w: Weird

        model_config = {"arbitrary_types_allowed": True}

    out = generate_minimal_json(M)
    assert out == {"w": None}
