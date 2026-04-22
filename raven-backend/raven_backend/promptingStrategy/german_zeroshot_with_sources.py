import json

from raven_backend.models import load_model_from_schema
from raven_backend.utils.model_utils import generate_minimal_json


def create_prompt(input_text: str, template: str) -> str:
    template_schema = json.loads(template)

    return f"""\
    Du bist Radiologie-Experte.
    Analysiere den folgenden Befundbericht und extrahiere Schlüsselinformationen.
    Wenn sich das Feld aus dem Befundbericht nicht füllen lässt, dann lass es leer.

    Wenn es für ein Feld ein zusätzliches Feld mit dem Schlüssel `<key>__source` gibt, dann gib hier die Textstellen aus dem Befundbericht wörtlich zurück, welche für die Entscheidung von dem `key`-Feld entscheidend waren.
    Gib auch sources für "false" / negative Antworten, wenn möglich.

    ** Befundbericht**

    {input_text}

    ** Ausgabe **
    Gib das Ergebnis im JSON Format aus.
    Befolge die Datentypen des Ausgabeschemas.

    Bei Boolean-Fragen gib `false` aus, wenn sich die Frage aus dem Befundbericht heraus klar verneinen lässt, sonst lass es leer.
    Bei Fragen mit einem enum wähle aus den vorgegebenen Werten aus oder lass das Feld leer, wenn sich keine Aussage treffen lässt.

    Pydantic Schema des Outputs:

    {template_schema}

    Das Zielformat ist:

    {generate_minimal_json(load_model_from_schema(template_schema))}
    """
