from datetime import date, datetime
from enum import Enum
from typing import Any, Union, get_args, get_origin

from pydantic import BaseModel


def generate_minimal_json(model: type[BaseModel]) -> dict[str, Any]:
    """
    Generate a minimal valid JSON example from a Pydantic model.

    Args:
        model: A Pydantic model class

    Returns:
        A dictionary containing minimal valid data matching the model template
    """
    result = {}

    for field_name, field in model.model_fields.items():
        field_type = field.annotation

        # Handle Optional types
        if get_origin(field_type) is Union:
            args = get_args(field_type)
            # Get the first non-None type
            field_type = next(arg for arg in args if arg is not type(None))

        # Generate appropriate minimal values based on type
        if field_type is str:
            result[field_name] = ""
        elif field_type is int:
            result[field_name] = 0
        elif field_type is float:
            result[field_name] = 0.0
        elif field_type is bool:
            result[field_name] = False  # False
        elif field_type == datetime:
            result[field_name] = datetime.now().isoformat()
        elif field_type == date:
            result[field_name] = date.today().isoformat()
        elif get_origin(field_type) in (list, set, tuple):
            # Handle collections first since they're not classes
            item_type = get_args(field_type)[0]
            if get_origin(item_type) is None and issubclass(item_type, BaseModel):
                result[field_name] = [generate_minimal_json(item_type)]
            else:
                # Use an empty list for simple types
                result[field_name] = []
        elif get_origin(field_type) is dict:
            # For dictionaries, create an empty dict
            result[field_name] = {}
        elif get_origin(field_type) is None and issubclass(field_type, Enum):
            # Use the first enum value
            result[field_name] = list(field_type)[0].value
        elif get_origin(field_type) is None and issubclass(field_type, BaseModel):
            # Recursively handle nested models
            result[field_name] = generate_minimal_json(field_type)
        else:
            # Default fallback
            result[field_name] = None

    return result
