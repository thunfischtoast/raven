import json

from raven_backend.models import load_model_from_schema
from raven_backend.utils.model_utils import generate_minimal_json


def create_prompt(input_text: str, template: str) -> str:
    template_schema = json.loads(template)

    return f"""\
    Du bist Radiologie-Experte. Analysiere den folgenden Befundbericht und extrahiere Schlüsselinformationen.

    Befundbericht: "{input_text}"

    Gib das Ergebnis im JSON Format aus.

    Pydantic Schema des Outputs:

    {template_schema}

    Das Zielformat ist:

    {generate_minimal_json(load_model_from_schema(template_schema))}
    """
